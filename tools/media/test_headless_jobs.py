"""The catalog's preview jobs (media.toml's theme-previews and widget-previews) run headlessly:
started from a shell that has a desktop (DISPLAY, WAYLAND_DISPLAY, a session bus, Hyprland),
the renderers they call see none of it, so they draw offscreen on a machine with no display
server and never on the caller's desktop.

The renderers are bromigOS's, which this machine does not have, so stand-ins take their place
(standins.py says, for each, where the real command's arguments and refusals are defined): on
PATH, `bromigos theme previews` and `bromigos-widgets render`; by BROMIGOS_LIVE_OFFSCREEN, the
live layer's offscreen renderer, which draws a deck (bromigos-widgets refuses one). Each
accepts only the arguments the real command takes, fails on any other, loads a plugin file
with bromigOS's own loader code, and fails when a display or session variable reaches it.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import media  # noqa: E402
import standins  # noqa: E402
from standins import DESKTOP  # noqa: E402


class HeadlessJobs(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        bin_ = Path(self.t.name) / "bin"
        made = standins.install(bin_)
        self.saved = dict(os.environ)
        os.environ.update(DESKTOP)
        os.environ["PATH"] = f"{bin_}{os.pathsep}{os.environ.get('PATH', '')}"
        os.environ["BROMIGOS_LIVE_OFFSCREEN"] = str(made["offscreen.py"])
        self.m = media.Manifest(ROOT)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.saved)
        self.t.cleanup()

    def run_job(self, name):
        assets = [a for a in self.m.assets if a.get("job") == name]
        self.assertTrue(assets, f"no asset uses {name}")
        keep = Path(self.t.name) / "out"
        work, ok = media.run_job(self.m, name, assets, dry=False, keep=str(keep))
        self.assertTrue(ok, f"{name} failed with a desktop in the caller's environment")
        for a in assets:
            self.assertTrue((work / a["pick"]).is_file(), f"{name} drew no {a['pick']}")

    def test_theme_previews_run_without_a_display(self):
        self.run_job("theme-previews")

    def test_widget_previews_run_without_a_display(self):
        self.run_job("widget-previews")

    def test_widget_previews_keep_demo_readings(self):
        # Dropping the desktop must not drop what the job sets for the picture: the widget job
        # draws with demo readings (BROMIGOS_WIDGETS_DEMO=1 for a widget, OFF_DEMO=1 for a deck,
        # which the offscreen renderer draws), never the machine's own.
        self.run_job("widget-previews")
        for a in (a for a in self.m.assets if a.get("job") == "widget-previews"):
            seen = (Path(self.t.name) / "out" / "widget-previews" / f"{a['make']}.demo").read_text().strip()
            self.assertEqual(seen, "1", f"{a['id']} drew without demo readings")


if __name__ == "__main__":
    unittest.main()
