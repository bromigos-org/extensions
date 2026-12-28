#!/usr/bin/env python3
"""The widget-previews job: each example widget or deck drawn offscreen, with demo readings.

    tools/media/jobs/widget-previews.py OUT ID[,ID...]

Each id is a folder under examples/; its picture is OUT/ID.png.
- widget.py (a panels.Panel): `bromigos-widgets render examples/ID/widget.py OUT/ID.png` at its
  default size, with BROMIGOS_WIDGETS_DEMO=1 (steady made-up readings, not this machine's).
- deck.py (a live-layer deck, DECK = ...): bromigos-widgets refuses a deck (bromigOS
  widgets/plugins.py, load), so it is drawn by the live layer's offscreen renderer as a deck
  plugin, `offscreen.py plugin:ID OUT/ID.png 2`, with the deck copied into a throwaway plugin
  folder named by BROMIGOS_LIVE_PLUGINS (<folder>/decks/ID.py), OFF_DEMO=1 (a made-up machine)
  and OFF_W/OFF_H 1280x720 (the catalog picture's size). The renderer is
  $BROMIGOS_LIVE_OFFSCREEN, else where bromigos-live installs it.
Both run with no shell, no desktop and stdin closed (headless.py).
"""
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from headless import ROOT, args, run_all  # noqa: E402

NAME = "widget-previews"
# where bromigos-live installs it, executable (bromigOS packaging/bromigos-live/PKGBUILD, package())
OFFSCREEN = "/usr/lib/bromigos/live/tools/offscreen.py"


def steps(out, ids, plugins):
    for w in ids:
        folder = ROOT / "examples" / w
        if (folder / "widget.py").is_file():
            yield w, ["bromigos-widgets", "render", f"examples/{w}/widget.py", str(out / f"{w}.png")], \
                {"BROMIGOS_WIDGETS_DEMO": "1"}
        elif (folder / "deck.py").is_file():
            decks = Path(plugins) / "decks"
            decks.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(folder / "deck.py", decks / f"{w}.py")
            yield w, [os.environ.get("BROMIGOS_LIVE_OFFSCREEN") or OFFSCREEN, f"plugin:{w}", str(out / f"{w}.png"), "2"], \
                {"BROMIGOS_LIVE_PLUGINS": str(plugins), "OFF_DEMO": "1", "OFF_W": "1280", "OFF_H": "720"}
        else:
            print(f"{NAME}: examples/{w} has no widget.py or deck.py", file=sys.stderr)
            yield w, None


def main(argv):
    out, ids = args(argv, NAME)
    with tempfile.TemporaryDirectory(prefix="widget-previews-plugins.") as plugins:
        return run_all(NAME, steps(out, ids, plugins))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
