#!/usr/bin/python3
"""Rebuild this user's terminal environment on Ubuntu LTS x86_64."""
import argparse
import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import pwd
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

REPO = Path(__file__).resolve().parent.parent
SPEC = json.loads((REPO / "setup/terminal.json").read_text())


def run(args, **kwargs):
    print("+ " + shlex.join(map(str, args)), flush=True)
    return subprocess.run(list(map(str, args)), check=True, **kwargs)


def capture(args):
    return subprocess.check_output(list(map(str, args)), text=True, stderr=subprocess.DEVNULL).strip()


def version_matches(binary, version, args=None):
    try:
        output = capture([binary] + (args or ["--version"]))
        return re.search(r"(?<![\d.])v?" + re.escape(version) + r"(?![\d.])", output) is not None
    except (OSError, subprocess.CalledProcessError):
        return False


def verify(path, expected):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != expected:
        raise RuntimeError(f"SHA256 mismatch: {path} (expected {expected}, got {digest})")


def extract(archive, destination):
    """Reject archive entries escaping the destination, including link targets."""
    root = destination.resolve()

    def inside(name):
        path = (root / name).resolve()
        if not path.is_relative_to(root):
            raise RuntimeError(f"Unsafe archive path: {name}")

    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as z:
            for item in z.infolist():
                inside(item.filename)
                if (item.external_attr >> 16) & 0o170000 == 0o120000:
                    raise RuntimeError("ZIP symlinks are not supported")
            z.extractall(root)
    else:
        with tarfile.open(archive) as t:
            for item in t.getmembers():
                inside(item.name)
                if item.isdev() or item.isfifo():
                    raise RuntimeError(f"Unsafe archive type: {item.name}")
                if item.issym():
                    inside(str(Path(item.name).parent / item.linkname))
                elif item.islnk():
                    inside(item.linkname)
            # Validate entries again during extraction, after any earlier links exist.
            for item in t.getmembers():
                inside(item.name)
                t.extract(item, root)


class Bootstrap:
    def __init__(self, args, home=None):
        self.args = args
        self.home = Path.home() if home is None else Path(home)
        self.bin = self.home / ".local/bin"
        self.cache = self.home / ".cache/dotfiles/downloads"
        self.tools = self.home / ".local/share/dotfiles/tools"
        self.backup = self.home / ".local/state/dotfiles/bootstrap" / datetime.datetime.now(
            datetime.timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
        self.config = Path(os.environ.get("XDG_CONFIG_HOME", self.home / ".config"))
        self.data = Path(os.environ.get("XDG_DATA_HOME", self.home / ".local/share"))
        self.chezmoi = None

    def save(self, path):
        """Save an individual replaced file/link once; never traverse whole home directories."""
        path = Path(path)
        if not path.is_relative_to(self.home):
            raise RuntimeError(f"Refusing to replace a file outside home: {path}")
        dest = self.backup / "files" / path.relative_to(self.home)
        if (path.exists() or path.is_symlink()) and not (dest.exists() or dest.is_symlink()):
            dest.parent.mkdir(parents=True, exist_ok=True)
            if path.is_dir() and not path.is_symlink():
                raise RuntimeError(f"Refusing to replace a directory: {path}")
            shutil.copy2(path, dest, follow_symlinks=False)

    def write(self, path, value):
        if path.is_file() and path.read_bytes() == value.encode():
            return
        self.save(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".dotfiles-new")
        temporary.unlink(missing_ok=True)
        temporary.write_text(value)
        temporary.replace(path)

    def link(self, path, target):
        if path.is_symlink() and path.resolve() == target.resolve():
            return
        self.save(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".dotfiles-new")
        temporary.unlink(missing_ok=True)
        temporary.symlink_to(target)
        temporary.replace(path)

    def download(self, name):
        asset = SPEC["assets"][name]
        self.cache.mkdir(parents=True, exist_ok=True)
        path = self.cache / (asset["sha256"] + "-" + asset["url"].rsplit("/", 1)[1])
        if not path.exists():
            tmp = path.with_name(path.name + ".part")
            run(["curl", "--fail", "--location", "--retry", "3", "--connect-timeout", "20",
                 "--output", tmp, asset["url"]])
            verify(tmp, asset["sha256"])
            tmp.replace(path)
        verify(path, asset["sha256"])
        return path

    def apt(self):
        packages = SPEC["apt"] + ([] if self.args.no_desktop else SPEC["apt_desktop"])
        missing = []
        for name in packages:
            try:
                if capture(["dpkg-query", "-W", "-f=${Status}", name]) == "install ok installed":
                    continue
            except subprocess.CalledProcessError:
                pass
            missing.append(name)
        if missing:
            sudo = [] if os.geteuid() == 0 else ["sudo"]
            run(sudo + ["apt-get", "update"])
            run(sudo + ["apt-get", "install", "-y", "--no-remove", "--no-install-recommends"] + missing)

    def binaries(self):
        for name, asset in SPEC["assets"].items():
            if "bins" not in asset:
                continue
            existing = shutil.which(name)
            # Snap entry points must remain Snap entry points, never symlink their payloads.
            if (existing and (name == "chezmoi" or Path(existing) == self.bin / name)
                    and version_matches(existing, asset["version"], asset.get("version_args"))):
                print(f"Already installed: {name} {asset['version']}")
                if name == "chezmoi":
                    self.chezmoi = existing
                continue
            destination = self.tools / f"{name}-{asset['version']}"
            marker = destination / ".dotfiles-complete"
            if not marker.exists():
                self.tools.mkdir(parents=True, exist_ok=True)
                with tempfile.TemporaryDirectory(dir=self.tools) as d:
                    unpacked = Path(d) / "unpacked"
                    unpacked.mkdir()
                    archive = self.download(name)
                    kind = asset.get("format", "archive")
                    if kind in ("binary", "gzip"):
                        payload = gzip.decompress(archive.read_bytes()) if kind == "gzip" else archive.read_bytes()
                        (unpacked / name).write_bytes(payload)
                    else:
                        extract(archive, unpacked)
                    source = unpacked / asset["root"]
                    for relative in asset["bins"].values():
                        (source / relative).chmod(0o755)
                    if destination.exists():
                        raise RuntimeError(f"Incomplete install at {destination}; move it aside and retry")
                    source.rename(destination)
                marker.write_text(asset["sha256"] + "\n")
            if not version_matches(destination / asset["bins"][name], asset["version"], asset.get("version_args")):
                raise RuntimeError(f"{name} {asset['version']} failed its version check")
            for binary, relative in asset["bins"].items():
                self.link(self.bin / binary, destination / relative)
            if name == "chezmoi":
                self.chezmoi = str(self.bin / name)

    def source_tools(self):
        for package in SPEC["source"]:
            name, version = package["name"], package["version"]
            destination = self.tools / f"{name}-{version}"
            marker = destination / ".dotfiles-complete"
            if not marker.exists():
                self.tools.mkdir(parents=True, exist_ok=True)
                with tempfile.TemporaryDirectory(dir=self.tools) as d:
                    source = Path(d)
                    extract(self.download(name + "-source"), source)
                    source /= SPEC["assets"][name + "-source"]["root"]
                    configure = ["./configure", "--prefix=" + str(destination)]
                    flags = ["NO_GETTEXT=YesPlease", "NO_TCLTK=YesPlease"] if name == "git" else []
                    if name == "git":
                        configure.append("--without-tcltk")
                    run(configure, cwd=source)
                    run(["make", "-j4"] + flags, cwd=source)
                    run(["make", "install"] + flags, cwd=source)
                marker.write_text(SPEC["assets"][name + "-source"]["sha256"] + "\n")
            if not version_matches(destination / "bin" / name, version, ["-V"] if name == "tmux" else None):
                raise RuntimeError(f"{name} {version} failed its version check")
            if name == "tmux":
                launcher = (REPO / "setup/tmux-launcher.sh").read_text().replace("@VERSION@", version)
                self.write(self.bin / name, launcher)
                (self.bin / name).chmod(0o755)
            else:
                self.link(self.bin / name, destination / "bin" / name)

    def rust(self):
        # Git also uses Cargo, even when all Cargo-installed applications exist.
        cargo = self.home / ".cargo/bin/cargo"
        if not cargo.exists():
            downloaded = self.download("rustup")
            # rustup selects installer/proxy mode from its executable's basename.
            with tempfile.TemporaryDirectory(dir=downloaded.parent) as d:
                installer = Path(d) / "rustup-init"
                shutil.copy2(downloaded, installer)
                installer.chmod(0o755)
                run([installer, "-y", "--no-modify-path", "--profile", "minimal", "--default-toolchain", SPEC["rust"]])
        rustc = self.home / ".cargo/bin/rustc"
        if not version_matches(rustc, SPEC["rust"]):
            run([self.home / ".cargo/bin/rustup", "toolchain", "install", SPEC["rust"], "--profile", "minimal"])
            run([self.home / ".cargo/bin/rustup", "default", SPEC["rust"]])
        run([cargo, "+" + SPEC["rust"], "--version"])

    def cargo(self):
        selected = [p for p in SPEC["cargo"] if not (self.args.no_desktop and p.get("desktop"))]
        missing = [p for p in selected if not version_matches(self.bin / p["bin"], p["version"])]
        cargo = self.home / ".cargo/bin/cargo"
        for package in missing:
            destination = self.tools / f"{package['package']}-{package['version']}"
            if not version_matches(destination / "bin" / package["bin"], package["version"]):
                run([cargo, "+" + SPEC["rust"], "install", "--locked", "--root", destination,
                     "--version", package["version"], package["package"]])
            self.link(self.bin / package["bin"], destination / "bin" / package["bin"])
            # Existing desktop shortcuts may still refer to the old Cargo path.
            self.link(self.home / ".cargo/bin" / package["bin"], destination / "bin" / package["bin"])

    def fonts(self):
        if self.args.no_desktop:
            return
        destination = self.data / "fonts/Hack"
        with tempfile.TemporaryDirectory() as d:
            extract(self.download("font"), Path(d))
            for source in Path(d).glob("*.ttf"):
                target = destination / source.name
                if target.exists() and target.read_bytes() == source.read_bytes():
                    continue
                self.save(target)
                destination.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
        run(["fc-cache", "-f", destination])

    def settings(self):
        self.backup.mkdir(parents=True, exist_ok=True, mode=0o700)
        cmd = [self.chezmoi, "--source", REPO, "--destination", self.home]
        targets = capture(cmd + ["managed", "--include=files,symlinks", "--path-style=absolute", "--nul-path-separator"])
        absent = []
        for name in targets.split("\0"):
            if not name:
                continue
            path = Path(name)
            if not (path.exists() or path.is_symlink()):
                absent.append(name)
            self.save(path)
        (self.backup / "new-files.json").write_text(json.dumps(absent, indent=2) + "\n")
        run(cmd + ["apply", "--force"])
        legacy = self.config / "alacritty/alacritty.yml"
        if legacy.exists():
            self.save(legacy)
            legacy.unlink()
        chez_config = self.config / "chezmoi/chezmoi.toml"
        if not chez_config.exists():
            # Persist this checkout when the caller cloned it somewhere nonstandard.
            self.write(chez_config, 'sourceDir = ' + json.dumps(str(REPO)) + '\numask = 0o022\n[git]\n  autoAdd = false\n  autoCommit = false\n  autoPush = false\n[add]\n  secrets = "error"\n')

    def python_and_r(self):
        run(["bash", REPO / "scripts/setup-python.sh"])
        run(["Rscript", "--vanilla", REPO / "scripts/setup-r.R"])

    def editor(self):
        extensions = self.config / "coc/extensions"
        extensions.mkdir(parents=True, exist_ok=True)
        wanted = SPEC["coc"]
        missing = []
        for name, version in wanted.items():
            package = extensions / "node_modules" / name / "package.json"
            if not package.exists() or json.loads(package.read_text())["version"] != version:
                missing.append(f"{name}@{version}")
        if missing:
            for filename in ("package.json", "package-lock.json"):
                self.save(extensions / filename)
            if not (extensions / "package.json").exists():
                shutil.copy2(REPO / "setup/coc/package.json", extensions / "package.json")
                shutil.copy2(REPO / "setup/coc/package-lock.json", extensions / "package-lock.json")
                run(["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"], cwd=extensions)
            else:
                # Preserve additional extensions installed by the user.
                run(["npm", "install", "--save-exact", "--ignore-scripts", "--no-audit", "--no-fund"] + missing, cwd=extensions)
        # Julia was explicitly deselected. Other user extensions stay installed.
        package = extensions / "package.json"
        if package.exists() and "coc-julia" in json.loads(package.read_text()).get("dependencies", {}):
            for filename in ("package.json", "package-lock.json"):
                self.save(extensions / filename)
            run(["npm", "uninstall", "--ignore-scripts", "--no-audit", "--no-fund", "coc-julia"], cwd=extensions)
        self.lua_server()
        self.save(self.config / "nvim/lazy-lock.json")
        run(["nvim", "--headless", "--cmd", "let g:dotfiles_bootstrap = 1",
             "+lua dofile(vim.env.DOTFILES_NVIM_SETUP)"],
            env=os.environ | {"DOTFILES_NVIM_SETUP": str(REPO / "scripts/setup-nvim.lua")})

    def lua_server(self):
        destination = self.config / "coc/extensions/coc-lua-data/lua-language-server"
        asset = SPEC["assets"]["luals"]
        if version_matches(destination / "bin/lua-language-server", asset["version"]):
            return
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destination.parent) as d:
            unpacked = Path(d) / "unpacked"
            unpacked.mkdir()
            extract(self.download("luals"), unpacked)
            if not version_matches(unpacked / "bin/lua-language-server", asset["version"]):
                raise RuntimeError("Lua language server failed its version check")
            if destination.exists() or destination.is_symlink():
                self.backup.mkdir(parents=True, exist_ok=True)
                shutil.move(destination, self.backup / "lua-language-server-original")
            unpacked.rename(destination)
        self.write(destination.parent / "db.json", json.dumps({
            "installed-version": asset["version"],
            "installed-version-published-at": int(datetime.datetime.fromisoformat(asset["published_at"].replace("Z", "+00:00")).timestamp() * 1000),
        }, indent=2) + "\n")

    def desktop(self):
        if self.args.no_desktop:
            return
        self.write(self.data / "applications/Alacritty.desktop", "[Desktop Entry]\nType=Application\nName=Alacritty\nComment=Terminal emulator\nExec=" + str(self.bin / "alacritty") + "\nIcon=utilities-terminal\nTerminal=false\nCategories=System;TerminalEmulator;\n")
        if os.environ.get("DBUS_SESSION_BUS_ADDRESS") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            run(["/usr/bin/python3", REPO / "scripts/setup-gnome.py", "--backup", self.backup / "gnome.json"])
        else:
            print("GNOME settings deferred: run bootstrap.sh again in your GNOME desktop session.")

    def shell(self):
        user = pwd.getpwuid(os.getuid())
        target = str(self.bin / "fish")
        if not self.args.no_chsh and user.pw_shell != target:
            (self.backup / "login-shell.txt").write_text(user.pw_shell + "\n")
            sudo = ["sudo"] if os.geteuid() else []
            if target not in Path("/etc/shells").read_text().splitlines():
                run(sudo + ["tee", "-a", "/etc/shells"], input=target + "\n", text=True)
            run(sudo + ["chsh", "-s", target, user.pw_name])

    def ai(self):
        if not self.args.with_ai:
            return
        if not version_matches("codex", SPEC["ai"]["codex"]):
            run(["npm", "install", "--global", "--prefix", self.home / ".local/npm", "@openai/codex@" + SPEC["ai"]["codex"]])
        if not version_matches("claude", SPEC["ai"]["claude"]):
            installer = self.backup / "claude-install.sh"
            run(["curl", "--fail", "--location", "--retry", "3", "--output", installer, "https://claude.ai/install.sh"])
            run(["bash", installer, SPEC["ai"]["claude"]])

    def check(self):
        failures = []

        def report(label, ok):
            print(("OK    " if ok else "CHECK ") + label)
            if not ok:
                failures.append(label)

        for name, asset in SPEC["assets"].items():
            if "bins" in asset:
                report(f"{name} {asset['version']}", version_matches(name, asset["version"], asset.get("version_args")))
        for package in SPEC["source"]:
            name = package["name"]
            report(f"{name} {package['version']}", version_matches(name, package["version"], ["-V"] if name == "tmux" else None))
        for p in SPEC["cargo"]:
            if not (self.args.no_desktop and p.get("desktop")):
                report(f"{p['bin']} {p['version']}", version_matches(p["bin"], p["version"]))
        for name in ("fish", "tmux", "direnv", "fzf", "npm", "R", "pynvim-python", "isort", "ipython", "clangd"):
            report(name, shutil.which(name) is not None)
        try:
            if capture(["Rscript", "--vanilla", "-e", 'cat(getRversion() < "4.5")']) == "TRUE":
                report("radian 0.6.6 (held)", version_matches("radian", "0.6.6"))
            else:
                print("SKIP  radian: held release is incompatible with R >= 4.5; use R")
        except (OSError, subprocess.CalledProcessError):
            report("R/radian compatibility", False)
        report("Python 3.11.15 (default)", version_matches(self.bin / "python", "3.11.15"))
        for name, version in SPEC["coc"].items():
            path = self.config / "coc/extensions/node_modules" / name / "package.json"
            report(f"{name} {version}", path.exists() and json.loads(path.read_text()).get("version") == version)
        lua_version = SPEC["assets"]["luals"]["version"]
        report("Lua language server " + lua_version, version_matches(
            self.config / "coc/extensions/coc-lua-data/lua-language-server/bin/lua-language-server", lua_version))
        lock = json.loads((REPO / "private_dot_config/nvim/lazy-lock.json").read_text())
        for name, entry in lock.items():
            try:
                ok = capture(["git", "-C", self.data / "nvim/lazy" / name, "rev-parse", "HEAD"]) == entry["commit"]
            except (OSError, subprocess.CalledProcessError):
                ok = False
            report("Neovim plugin: " + name, ok)
        for filename in ("coc.nvim/build/index.js", "telescope-fzf-native.nvim/build/libfzf.so"):
            report("Neovim build: " + filename, (self.data / "nvim/lazy" / filename).is_file())
        for name in ("python", "r", "lua", "vim"):
            report("Tree-sitter: " + name, (self.data / "nvim/site/parser" / (name + ".so")).is_file())
            report("Tree-sitter highlights: " + name,
                   (self.data / "nvim/site/queries" / name / "highlights.scm").is_file())
        try:
            report("R languageserver " + SPEC["r_languageserver"], capture(["Rscript", "--vanilla", "-e", '.libPaths(c(path.expand("~/.local/share/dotfiles/r-library"), .libPaths())); cat(as.character(packageVersion("languageserver")))']) == SPEC["r_languageserver"])
        except (OSError, subprocess.CalledProcessError):
            report("R languageserver " + SPEC["r_languageserver"], False)
        if not self.args.no_desktop:
            try:
                report("Hack Nerd Font", "Hack Nerd Font" in capture(["fc-match", "-f", "%{family}", "Hack Nerd Font"]))
            except (OSError, subprocess.CalledProcessError):
                report("Hack Nerd Font", False)
            if os.environ.get("DBUS_SESSION_BUS_ADDRESS") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
                result = subprocess.run(["/usr/bin/python3", str(REPO / "scripts/setup-gnome.py"), "--check"],
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                report("GNOME keybindings and Japanese input", result.returncode == 0)
            else:
                print("SKIP  GNOME settings: check again in a desktop session")
        if not self.args.no_chsh:
            report("fish login shell", pwd.getpwuid(os.getuid()).pw_shell == str(self.bin / "fish"))
        if self.args.with_ai:
            for name, version in SPEC["ai"].items():
                report(name + " " + version, version_matches(name, version))
        try:
            diff = capture([self.chezmoi or "chezmoi", "--source", REPO, "--destination", self.home, "diff"])
            report("chezmoi source matches live settings", not diff)
        except (OSError, subprocess.CalledProcessError):
            report("chezmoi source matches live settings", False)
        return 1 if failures else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="show stages without changes or downloads")
    mode.add_argument("--check", action="store_true", help="read-only audit; exit 1 if anything needs attention")
    parser.add_argument("--no-desktop", action="store_true", help="skip Alacritty, fonts, GNOME and Japanese input")
    parser.add_argument("--no-chsh", action="store_true", help="keep the login shell")
    parser.add_argument("--with-ai", action="store_true", help="also install Codex and Claude Code; logins are separate")
    parser.add_argument("--user-only", action="store_true", help="update user tools/settings without apt or changing the login shell")
    args = parser.parse_args()
    if args.user_only:
        args.no_chsh = True
    if args.dry_run:
        print("Target: " + SPEC["platform"])
        print("1. apt: " + ("skipped (--user-only)" if args.user_only else " ".join(SPEC["apt"] + ([] if args.no_desktop else SPEC["apt_desktop"]))))
        print("2. Pinned, SHA256-verified user tools: " + ", ".join(name for name, asset in SPEC["assets"].items() if "bins" in asset))
        print("3. Rust/Cargo " + SPEC["rust"] + " (required before building Git)")
        print("   Source builds: " + ", ".join(p["name"] + " " + p["version"] for p in SPEC["source"]))
        print("   Cargo applications: " + ", ".join(p["package"] + " " + p["version"] for p in SPEC["cargo"] if not (args.no_desktop and p.get("desktop"))))
        print("4. Backup managed settings, then chezmoi apply")
        print("5. uv Python/REPL tools, R languageserver; locked Neovim plugins and CoC extensions")
        if not args.no_desktop:
            print("6. Hack Nerd Font " + SPEC["assets"]["font"]["version"] + "; Alacritty launcher; GNOME Alt+Return, Alt+BackSpace, Caps→Ctrl, release Alt+Space for tmux, Mozc/Japanese input")
        if not args.no_chsh:
            print("7. Set login shell to fish (new login required)")
        if args.with_ai:
            print("8. Codex / Claude Code (no credentials copied)")
        print("No changes made. Existing project environments are outside the setup scope.")
        return 0
    os.environ["PATH"] = os.pathsep.join([str(Path.home() / ".local/npm/bin"), str(Path.home() / ".local/bin"), str(Path.home() / ".cargo/bin"), os.environ["PATH"]])
    setup = Bootstrap(args)
    if args.check:
        return setup.check()
    if os.environ.get("SUDO_USER"):
        raise RuntimeError("Run bootstrap.sh as your login user, without sudo. It requests sudo only for system packages/chsh.")
    release = dict(line.split("=", 1) for line in Path("/etc/os-release").read_text().splitlines() if "=" in line)
    if release.get("ID", "").strip('"') != "ubuntu" or release.get("VERSION_ID", "").strip('"') not in SPEC["ubuntu_versions"] or platform.machine() != "x86_64":
        raise RuntimeError("Supported target: " + SPEC["platform"])
    if setup.config != setup.home / ".config" or setup.data != setup.home / ".local/share":
        raise RuntimeError("This chezmoi layout requires the standard ~/.config and ~/.local/share directories.")
    setup.backup.mkdir(parents=True, mode=0o700)
    print(f"Backup: {setup.backup}", flush=True)
    if not args.user_only:
        setup.apt()
    setup.binaries()
    setup.rust()
    setup.source_tools()
    setup.cargo()
    setup.fonts()
    setup.settings()
    setup.python_and_r()
    setup.editor()
    setup.desktop()
    setup.shell()
    setup.ai()
    status = setup.check()
    print(f"Backup: {setup.backup}")
    print("Open a new login session to use fish and the desktop keybindings.")
    return status


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RuntimeError, OSError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
