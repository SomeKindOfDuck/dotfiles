#!/usr/bin/python3
"""Restore selected keyboard preferences without erasing unrelated shortcuts."""
import argparse
import json
from pathlib import Path
from gi.repository import Gio, GLib


def check():
    wm = Gio.Settings.new("org.gnome.desktop.wm.keybindings")
    inputs = Gio.Settings.new("org.gnome.desktop.input-sources")
    media = Gio.Settings.new("org.gnome.settings-daemon.plugins.media-keys")
    terminal = False
    for path in media.get_strv("custom-keybindings"):
        item = Gio.Settings.new_with_path("org.gnome.settings-daemon.plugins.media-keys.custom-keybinding", path)
        terminal |= (item.get_string("binding") == "<Alt>Return" and
                     item.get_string("command") in ("alacritty", str(Path.home() / ".cargo/bin/alacritty"), str(Path.home() / ".local/bin/alacritty")))
    return (wm.get_strv("close") == ["<Alt>BackSpace"] and
            not any(key.lower() == "<alt>space" for key in wm.get_strv("activate-window-menu")) and
            inputs.get_value("sources").unpack() == [("ibus", "mozc-jp"), ("xkb", "jp")] and
            "ctrl:nocaps" in inputs.get_strv("xkb-options") and terminal)


def apply(backup):
    previous = []

    def put(settings, key, value):
        old = settings.get_value(key)
        previous.append({"schema": settings.props.schema_id, "path": settings.props.path,
                         "key": key, "value": old.print_(True)})
        # Save before changing anything; this file is also a gsettings restore recipe.
        backup.parent.mkdir(parents=True, exist_ok=True)
        backup.write_text(json.dumps(previous, indent=2) + "\n")
        if old != value and not settings.set_value(key, value):
            raise RuntimeError("Setting is not writable: " + key)

    wm = Gio.Settings.new("org.gnome.desktop.wm.keybindings")
    put(wm, "close", GLib.Variant("as", ["<Alt>BackSpace"]))
    # GNOME otherwise consumes the tmux prefix before it reaches the terminal.
    menu_keys = [key for key in wm.get_strv("activate-window-menu") if key.lower() != "<alt>space"]
    put(wm, "activate-window-menu", GLib.Variant("as", menu_keys))
    inputs = Gio.Settings.new("org.gnome.desktop.input-sources")
    put(inputs, "sources", GLib.Variant("a(ss)", [("ibus", "mozc-jp"), ("xkb", "jp")]))
    options = [v for v in inputs.get_strv("xkb-options") if not v.startswith(("ctrl:", "caps:"))]
    put(inputs, "xkb-options", GLib.Variant("as", options + ["ctrl:nocaps"]))
    media = Gio.Settings.new("org.gnome.settings-daemon.plugins.media-keys")
    paths = list(media.get_strv("custom-keybindings"))
    schema = "org.gnome.settings-daemon.plugins.media-keys.custom-keybinding"
    target = None
    for path in paths:
        item = Gio.Settings.new_with_path(schema, path)
        if item.get_string("name") == "Alacritty" or item.get_string("command") in ("alacritty", str(Path.home() / ".cargo/bin/alacritty"), str(Path.home() / ".local/bin/alacritty")):
            target = item
        elif item.get_string("binding") == "<Alt>Return":
            raise RuntimeError("Alt+Return is already assigned to a different custom shortcut; review it in GNOME Settings.")
    if target is None:
        i = 0
        base = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/"
        while f"{base}custom{i}/" in paths:
            i += 1
        path = f"{base}custom{i}/"
        paths.append(path)
        target = Gio.Settings.new_with_path(schema, path)
    put(target, "name", GLib.Variant("s", "Alacritty"))
    put(target, "command", GLib.Variant("s", str(Path.home() / ".local/bin/alacritty")))
    put(target, "binding", GLib.Variant("s", "<Alt>Return"))
    put(media, "custom-keybindings", GLib.Variant("as", paths))
    Gio.Settings.sync()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backup", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        raise SystemExit(0 if check() else 1)
    if args.backup is None:
        parser.error("--backup is required when applying settings")
    apply(args.backup)
