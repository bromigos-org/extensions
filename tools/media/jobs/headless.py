"""What the preview jobs share: run a renderer with no shell, no display and no terminal.

The jobs in media.toml run these scripts as an argv list, so `media run` starts them without
`bash -c`; they in turn start `bromigos` and `bromigos-widgets` (or the live layer's offscreen renderer) directly. Every renderer gets the
environment of the job without the caller's desktop (DISPLAY, WAYLAND_DISPLAY, WAYLAND_SOCKET,
Hyprland's instance, the session bus: it draws offscreen or in its own headless compositor,
never on a desktop that happens to be there) and with stdin closed, so nothing waits on a
terminal or takes what the caller's stdin holds. media.toml marks both jobs `headless = true`, so media.py starts
the scripts themselves the same way. Standard library only.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ID = re.compile(r"[a-z0-9][a-z0-9._-]*")          # media.py problems(): an asset id
DISPLAY_VARS = ("DISPLAY", "WAYLAND_DISPLAY", "WAYLAND_SOCKET", "HYPRLAND_INSTANCE_SIGNATURE",
                "DBUS_SESSION_BUS_ADDRESS")
# A job script started some other way than `media run` (by hand, from a desktop terminal) drops
# the desktop too, so nothing it does later can reach it.
for _v in DISPLAY_VARS:
    os.environ.pop(_v, None)


def headless_env(extra=None):
    env = {k: v for k, v in os.environ.items() if k not in DISPLAY_VARS}
    env.update(extra or {})
    return env


def args(argv, name):
    """OUT and IDS from the command line (media.toml passes {out} {ids}), else MEDIA_OUT and MEDIA_IDS."""
    out = argv[1] if len(argv) > 1 else os.environ.get("MEDIA_OUT", "")
    ids = argv[2] if len(argv) > 2 else os.environ.get("MEDIA_IDS", "")
    if not out:
        raise SystemExit(f"{name}: usage: {name} OUT ID[,ID...] (or MEDIA_OUT and MEDIA_IDS)")
    ids = [i for i in ids.split(",") if i]
    if not ids:
        raise SystemExit(f"{name}: no ids to draw")
    # each id names a file or folder (examples/ID, OUT/ID.png): one plain path component, as
    # media.py's own id rule, never a path that leads elsewhere ("/x", "../x", "a/b")
    bad = [i for i in ids if not ID.fullmatch(i)]
    if bad:
        raise SystemExit(f"{name}: not an id (lower case letters, digits, '.', '_', '-'): {', '.join(bad)}")
    # absolute before anything runs: the renderers run from the repository root, not from here
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    return out, ids


def run_all(name, steps, extra_env=None):
    """Run each (id, argv) or (id, argv, env for that one) with no shell; 0 when every one
    worked. A missing tool is said plainly."""
    failed = []
    for ident, argv, *own in steps:
        env = headless_env({**(extra_env or {}), **(own[0] if own else {})})
        if argv is None:
            failed.append(ident)
            continue
        if not shutil.which(argv[0], path=env.get("PATH")):
            print(f"{name}: {argv[0]} is not installed (it comes with bromigOS); {ident} not drawn",
                  file=sys.stderr)
            failed.append(ident)
            continue
        print(f"{name}: {ident}: {' '.join(argv)}", flush=True)
        r = subprocess.run(argv, cwd=ROOT, env=env, stdin=subprocess.DEVNULL)
        if r.returncode:
            print(f"{name}: {ident} failed ({r.returncode})", file=sys.stderr)
            failed.append(ident)
    if failed:
        print(f"{name}: not drawn: {', '.join(failed)}", file=sys.stderr)
        return 1
    return 0
