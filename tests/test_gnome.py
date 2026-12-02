# Run with GSETTINGS_BACKEND=memory /usr/bin/python3 -m unittest discover -s tests.
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import os


@unittest.skipUnless(os.environ.get("GSETTINGS_BACKEND") == "memory", "requires isolated in-memory GSettings")
class GnomeTest(unittest.TestCase):
    def test_preserves_unrelated_shortcut_and_can_run_twice(self):
        from gi.repository import Gio
        spec = importlib.util.spec_from_file_location("gnome", Path(__file__).resolve().parent.parent / "scripts/setup-gnome.py")
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        wm = Gio.Settings.new("org.gnome.desktop.wm.keybindings")
        wm.set_strv("activate-window-menu", ["<Alt>space", "<Super>F10"])
        previous_menu = wm.get_value("activate-window-menu").print_(True)
        media = Gio.Settings.new("org.gnome.settings-daemon.plugins.media-keys")
        path = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom0/"
        custom = Gio.Settings.new_with_path("org.gnome.settings-daemon.plugins.media-keys.custom-keybinding", path)
        custom.set_string("name", "Keep me")
        custom.set_string("command", "existing-tool")
        custom.set_string("binding", "<Super>F10")
        media.set_strv("custom-keybindings", [path])
        with tempfile.TemporaryDirectory() as d:
            module.apply(Path(d) / "first.json")
            module.apply(Path(d) / "second.json")
            self.assertEqual(len(media.get_strv("custom-keybindings")), 2)
            self.assertEqual(custom.get_string("command"), "existing-tool")
            self.assertEqual(wm.get_strv("activate-window-menu"), ["<Super>F10"])
            self.assertTrue(module.check())
            records = json.loads((Path(d) / "first.json").read_text())
            self.assertTrue(any(row["key"] == "custom-keybindings" for row in records))
            self.assertTrue(any(row["key"] == "activate-window-menu" and row["value"] == previous_menu
                                for row in records))
            wm.set_strv("activate-window-menu", ["<Alt>space"])
            self.assertFalse(module.check(), "GNOME must not consume the tmux prefix")


if __name__ == "__main__":
    unittest.main()
