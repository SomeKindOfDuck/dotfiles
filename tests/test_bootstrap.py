import argparse
from contextlib import ExitStack
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("bootstrap", REPO / "scripts/bootstrap.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class BootstrapTest(unittest.TestCase):
    def test_rejects_archive_path_and_symlink_escape(self):
        for name, target in [("../escaped", None), ("link", "../outside")]:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                archive = root / "bad.tar"
                with tarfile.open(archive, "w") as t:
                    item = tarfile.TarInfo(name)
                    if target:
                        item.type = tarfile.SYMTYPE
                        item.linkname = target
                    else:
                        item.size = 4
                    t.addfile(item, None if target else io.BytesIO(b"data"))
                (root / "output").mkdir()
                with self.assertRaises(RuntimeError):
                    module.extract(archive, root / "output")
                self.assertFalse((root / "escaped").exists())

    def test_checksum_mismatch_does_not_install(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "download"
            path.write_bytes(b"corrupt download")
            with self.assertRaises(RuntimeError):
                module.verify(path, hashlib.sha256(b"expected download").hexdigest())

    def test_replacing_link_preserves_original_for_restore(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            setup = module.Bootstrap(argparse.Namespace(), home=root)
            old, new, link = root / "old", root / "new", root / ".local/bin/tool"
            old.write_text("original"); new.write_text("replacement")
            link.parent.mkdir(parents=True); link.symlink_to(old)
            setup.link(link, new)
            saved = setup.backup / "files/.local/bin/tool"
            self.assertEqual(saved.resolve(), old)
            self.assertEqual(link.resolve(), new)
            setup.link(link, new)
            self.assertEqual(saved.resolve(), old)
            self.assertEqual(old.read_text(), "original")

    def test_dry_run_cannot_launch_installers_or_create_state(self):
        with mock.patch("sys.argv", ["bootstrap.py", "--dry-run"]), \
             mock.patch.object(module.subprocess, "run", side_effect=AssertionError("mutation")), \
             mock.patch.object(module.Path, "mkdir", side_effect=AssertionError("mutation")), \
             mock.patch.object(module, "Bootstrap", side_effect=AssertionError("installation")):
            self.assertEqual(module.main(), 0)

    def test_version_matching_is_exact(self):
        with mock.patch.object(module, "capture", return_value="tool v1.2.30"):
            self.assertFalse(module.version_matches("tool", "1.2.3"))
        with mock.patch.object(module, "capture", return_value="tool v1.2.3 (build abc)"):
            self.assertTrue(module.version_matches("tool", "1.2.3"))

    def test_fresh_setup_has_cargo_before_source_builds(self):
        with tempfile.TemporaryDirectory() as d, ExitStack() as patches:
            root = Path(d)
            setup = module.Bootstrap(argparse.Namespace(), home=root)
            setup.config, setup.data = root / ".config", root / ".local/share"
            installer = root / "checksum-rustup-init"
            installer.write_bytes(b"verified installer")
            original_run, original_read = module.run, Path.read_text
            installations = []

            def run_with_installer(args, **kwargs):
                if Path(args[0]).name == "rustup-init":
                    self.assertEqual(Path(args[0]).read_bytes(), installer.read_bytes())
                    installations.append(args)
                    rust_bin = root / ".cargo/bin"
                    rust_bin.mkdir(parents=True)
                    for tool in ("cargo", "rustc"):
                        command = rust_bin / tool
                        command.write_text("#!/bin/sh\nprintf '%s\\n' '" + tool + " " + module.SPEC["rust"] + "'\n")
                        command.chmod(0o755)
                    return subprocess.CompletedProcess(args, 0)
                return original_run(args, **kwargs)

            def build_sources():
                # Git's Makefile resolves Cargo through PATH, not an absolute path.
                self.assertTrue(module.version_matches("cargo", module.SPEC["rust"]),
                                "Cargo must be usable before Git's make starts")

            def read_text(path, *args, **kwargs):
                if path == Path("/etc/os-release"):
                    return 'ID=ubuntu\nVERSION_ID="26.04"\n'
                return original_read(path, *args, **kwargs)

            patches.enter_context(mock.patch.dict(os.environ, {"PATH": "/usr/bin:/bin", "SUDO_USER": ""}))
            patches.enter_context(mock.patch.object(module.Path, "home", return_value=root))
            patches.enter_context(mock.patch.object(module.Path, "read_text", read_text))
            patches.enter_context(mock.patch.object(module.platform, "machine", return_value="x86_64"))
            patches.enter_context(mock.patch("sys.argv", ["bootstrap.py", "--user-only", "--no-desktop"]))
            patches.enter_context(mock.patch.object(module, "Bootstrap", return_value=setup))
            patches.enter_context(mock.patch.object(module, "run", side_effect=run_with_installer))
            patches.enter_context(mock.patch.object(setup, "download", return_value=installer))
            patches.enter_context(mock.patch.object(setup, "source_tools", side_effect=build_sources))
            # Rust is needed even if there are no Cargo applications left to install.
            for stage in ("apt", "binaries", "cargo", "fonts", "settings", "python_and_r", "editor", "desktop", "shell", "ai"):
                patches.enter_context(mock.patch.object(setup, stage))
            patches.enter_context(mock.patch.object(setup, "check", return_value=0))
            self.assertEqual(module.main(), 0)
            setup.rust()
            self.assertEqual(len(installations), 1)
            self.assertEqual(installer.read_bytes(), b"verified installer")

    def test_incompatible_download_does_not_replace_working_command(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            setup = module.Bootstrap(argparse.Namespace(), home=root)
            command = root / ".local/bin/example"
            command.parent.mkdir(parents=True)
            command.write_text("working original")
            archive = root / "download"
            archive.write_text("incompatible executable")
            asset = {"version": "1.2.3", "sha256": "checked", "format": "binary",
                     "root": ".", "bins": {"example": "example"}}
            with mock.patch.object(module, "SPEC", {"assets": {"example": asset}}), \
                 mock.patch.object(module.shutil, "which", return_value=None), \
                 mock.patch.object(setup, "download", return_value=archive), \
                 mock.patch.object(module, "version_matches", return_value=False):
                with self.assertRaises(RuntimeError):
                    setup.binaries()
            self.assertEqual(command.read_text(), "working original")

    def test_launcher_can_replace_binary_link_without_changing_binary(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            setup = module.Bootstrap(argparse.Namespace(), home=root)
            binary, link = root / "binary", root / ".local/bin/tool"
            binary.write_bytes(b"\x7fELF\xff\x00")
            link.parent.mkdir(parents=True)
            link.symlink_to(binary)
            setup.write(link, "#!/bin/sh\nexec /usr/bin/true\n")
            self.assertFalse(link.is_symlink())
            self.assertEqual(binary.read_bytes(), b"\x7fELF\xff\x00")
            self.assertEqual((setup.backup / "files/.local/bin/tool").resolve(), binary)


if __name__ == "__main__":
    unittest.main()
