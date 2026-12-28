#!/usr/bin/env python3
"""The theme-previews job: the theme switcher's own picture of the desktop wearing each theme.

    tools/media/jobs/theme-previews.py OUT ID[,ID...]

An id with a folder under examples/ is drawn from that folder (`--dir`); any other id is a
theme bundled with bromigOS, drawn by name. Each picture is OUT/ID.jpg. `bromigos theme
previews` draws in its own headless compositor; this runs it with no shell, no desktop and stdin
closed (headless.py).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from headless import ROOT, args, run_all  # noqa: E402

NAME = "theme-previews"


def steps(out, ids):
    for t in ids:
        dest = str(out / f"{t}.jpg")
        if (ROOT / "examples" / t).is_dir():
            yield t, ["bromigos", "theme", "previews", "--dir", f"examples/{t}", "--out", dest]
        else:
            yield t, ["bromigos", "theme", "previews", t, "--out", dest]


def main(argv):
    out, ids = args(argv, NAME)
    return run_all(NAME, steps(out, ids))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
