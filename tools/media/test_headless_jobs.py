"""The catalog's preview jobs (media.toml's theme-previews and widget-previews) run headlessly:
started from a shell that has a desktop (DISPLAY, WAYLAND_DISPLAY, a session bus, Hyprland),
the renderers they call see none of it, so they draw offscreen on a machine with no display
server and never on the caller's desktop.

The renderers are bromigOS's, which this machine does not have, so stand-ins take their place
on PATH. Each accepts only the arguments the real command takes and fails on any other, and
fails when a display or session variable reaches it:

  bromigos theme previews (NAME | --dir DIR) --out FILE
      bromigOS desktop/bin/bromigos-theme-previews:3 (its args line), :80 (--dir, --out), :106-108
      (unknown flags refused), :127-128 (a --dir without colors.toml refused) and :153 (a theme
      that failed exits 1), at bromigos-org/bromigOS c35fb1d, read 2026-12-25.
  bromigos-widgets render FILE.py OUT.png
      bromigOS widgets/bromigos-widgets:28 (usage) and :90-97 (render), widgets/plugins.py:274-287
      (a target that is neither a panel nor an existing plugin file is refused), at bf3105a and
      unchanged at c35fb1d.
"""
import os
import stat
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import media  # noqa: E402

DESKTOP = {
    "DISPLAY": ":0",
    "WAYLAND_DISPLAY": "wayland-1",
    "WAYLAND_SOCKET": "7",
    "HYPRLAND_INSTANCE_SIGNATURE": "abc_123_456",
    "DBUS_SESSION_BUS_ADDRESS": "unix:path=/run/user/1000/bus",
}

GUARD = "for v in " + " ".join(DESKTOP) + """; do
  if [ -n "${!v+x}" ]; then echo "stand-in: $v reached the renderer" >&2; exit 3; fi
done
"""

# The themes bromigOS bundles (its themes/ folder at c35fb1d, read 2026-12-25): a NAME outside
# them is not a theme the real command can draw, and it fails that theme (exit 1).
BUNDLED = ("catppuccin-mocha cinder deepvein dracula everforest gruvbox highwind kanagawa lowtown "
           "mire nord rime rose-pine sunder tidewell tokyo-night wick wick-mire wick-tidewell")

BROMIGOS = "#!/bin/bash\n" + f"BUNDLED='{BUNDLED}'\n" + GUARD + textwrap.dedent('''\
    [ "$1 $2" = "theme previews" ] || { echo "stand-in: only 'theme previews' is stood in for" >&2; exit 2; }
    shift 2
    name= dir= out=
    while [ $# -gt 0 ]; do
      case $1 in
        --dir) [ -f "$2/colors.toml" ] || { echo "$2 has no colors.toml (not a theme directory)" >&2; exit 1; }; dir=$2; shift 2;;
        --out) [ -n "$2" ] || exit 2; out=$2; shift 2;;
        -*) echo "stand-in: unknown flag $1" >&2; exit 2;;
        *) [ -z "$name" ] || exit 2; name=$1; shift;;
      esac
    done
    [ -n "$out" ] || { echo "stand-in: no --out" >&2; exit 2; }
    [ -n "$name" ] && [ -n "$dir" ] && { echo "stand-in: NAME and --dir together" >&2; exit 2; }
    [ -n "$name$dir" ] || { echo "stand-in: no theme named" >&2; exit 2; }
    if [ -n "$name" ]; then
      case " $BUNDLED " in *" $name "*) ;; *) echo "  $name FAILED: no such theme" >&2; exit 1;; esac
    fi
    printf 'theme %s%s\\n' "$name" "$dir" > "$out"
''')

WIDGETS = "#!/bin/bash\n" + GUARD + textwrap.dedent('''\
    [ "$1" = render ] && [ $# -eq 3 ] || { echo "stand-in: render FILE OUT only" >&2; exit 2; }
    case $2 in *.py) ;; *) echo "stand-in: not a plugin file: $2" >&2; exit 2;; esac
    [ -f "$2" ] || { echo "no panel or plugin '$2'" >&2; exit 1; }
    printf 'widget %s\\n' "$2" > "$3"
    printf '%s\\n' "${BROMIGOS_WIDGETS_DEMO-unset}" > "${3%.png}.demo"
''')


class HeadlessJobs(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        bin_ = Path(self.t.name) / "bin"
        bin_.mkdir()
        for name, text in (("bromigos", BROMIGOS), ("bromigos-widgets", WIDGETS)):
            p = bin_ / name
            p.write_text(text)
            p.chmod(p.stat().st_mode | stat.S_IXUSR)
        self.saved = dict(os.environ)
        os.environ.update(DESKTOP)
        os.environ["PATH"] = f"{bin_}{os.pathsep}{os.environ.get('PATH', '')}"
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
        # draws with demo readings (BROMIGOS_WIDGETS_DEMO=1), never the machine's own.
        self.run_job("widget-previews")
        for a in (a for a in self.m.assets if a.get("job") == "widget-previews"):
            seen = (Path(self.t.name) / "out" / "widget-previews" / f"{a['make']}.demo").read_text().strip()
            self.assertEqual(seen, "1", f"{a['id']} drew without demo readings")


if __name__ == "__main__":
    unittest.main()
