"""Stand-ins for bromigOS's preview renderers, for the media tests (test_headless_jobs.py,
test_unattended_jobs.py). This machine, like CI, has no bromigOS, so each test puts these on
PATH (or names them by BROMIGOS_LIVE_OFFSCREEN) in place of the real commands. Each takes only
the arguments the real command takes and fails on any other, fails when a display or session
variable reaches it (DESKTOP), loads a plugin file with bromigOS's own loader code, and writes a
real picture (a PNG of the panel's or the frame's size, a small JPEG for a theme).

  bromigos theme previews (NAME | --dir DIR) --out FILE
      bromigOS desktop/bin/bromigos-theme-previews:3 (its args line), :80 (--dir, --out),
      :106-108 (unknown options refused), :126-128 (a --dir without colors.toml refused, after
      realpath) and :153 (a theme that failed exits 1), at REAL_COMMIT.
  bromigos-widgets render FILE.py OUT.png [--ticks N] [--size WxH]
      bromigOS widgets/bromigos-widgets:90-98 (render and its options) and widgets/plugins.py
      render() (:274-297: a .py target goes through load(realpath) at :283; W and H from --size,
      the LAYOUT, else the panel's width and height at :296-297). load() itself is the real one (VENDORED).
  offscreen.py plugin:NAME OUT.png [T...]
      bromigOS live/tools/offscreen.py:141-142 (KIND OUT), :42 (OFF_W, OFF_H; 2560x1440 by
      default), :279-294 (a .png takes frame times), live/live/overlays.py:1018-1020 and :1065
      (plugin:NAME is live.plugins.deck_class(NAME), then called with cfg, data, w, h). The deck
      is found by the real live/live/__init__.py (PLUGINS from BROMIGOS_LIVE_PLUGINS) and loaded
      by the real live/live/plugins.py deck_class() (VENDORED).

The loader files under testdata/bromigOS/ are copied unchanged from bromigOS at REAL_COMMIT;
test_unattended_jobs.py checks their sha256 (VENDORED). Only what those files import and this
machine lacks is stubbed (STUBS): panels.Panel (bromigOS widgets/panels.py:41), numpy and
OpenGL.GL (imported by live/live/plugins.py, used only to draw), live.deckkit's Deck3D, TAU and
frame_panel (live/live/deckkit.py:27, :75, :361) and live.glkit.col (live/live/glkit.py:32).
A stub has nothing but the names, so a file that needs anything else from them fails to load.

Each stand-in also takes whatever is already waiting on its stdin (a renderer or a compositor
it starts may read a terminal): a job that hands its own stdin to a renderer loses those
bytes, and the tests see it. Beside each picture a stand-in records two things for the tests:
NAME.parents, the processes it was started under (pid and program, read from /proc, nearest
first), so a test sees whether a shell stood between it and the renderer; and NAME.demo, the
demo switch the renderer saw (BROMIGOS_WIDGETS_DEMO for a widget, OFF_DEMO for a deck).
"""
import base64
import stat
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
REAL = HERE / "testdata" / "bromigOS"
REAL_COMMIT = "03217d7402c2da7e91c138f50a06957ba17e2ee4"   # bromigos-org/bromigOS main, read 2026-12-28
VENDORED = {
    "widgets/plugins.py": "9d22efc7f394708badf48d53fe1cdcce6eb25de752a53c5ab185e5f0a6a112c4",
    "live/live/__init__.py": "f2637a8089ae7a0e228b5b1863876c459cc9a797a3a4ec701d20d680d190facb",
    "live/live/plugins.py": "02b62efcd61975c91555a0156d4f4e2847896734e8911727b5457d0020145f52",
}

DESKTOP = {
    "DISPLAY": ":0",
    "WAYLAND_DISPLAY": "wayland-1",
    "WAYLAND_SOCKET": "7",
    "HYPRLAND_INSTANCE_SIGNATURE": "abc_123_456",
    "DBUS_SESSION_BUS_ADDRESS": "unix:path=/run/user/1000/bus",
}

# The themes bromigOS bundles (its themes/ folder at c35fb1d, read 2026-12-25, and the same at REAL_COMMIT): a NAME outside
# them is not a theme the real command can draw, and it fails that theme (exit 1).
BUNDLED = ("catppuccin-mocha cinder deepvein dracula everforest gruvbox highwind kanagawa lowtown "
           "mire nord rime rose-pine sunder tidewell tokyo-night wick wick-mire wick-tidewell").split()

# A 16x9 JPEG (one dark green colour): what the theme stand-in writes.
JPEG = base64.b64decode(
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDABALDA4MChAODQ4SERATGCgaGBYWGDEjJR0oOjM9PDkzODdASFxOQERX"
    "RTc4UG1RV19iZ2hnPk1xeXBkeFxlZ2P/2wBDARESEhgVGC8aGi9jQjhCY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2Nj"
    "Y2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2P/wAARCAAJABADASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAA"
    "AAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAk"
    "M2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKT"
    "lJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QA"
    "HwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdh"
    "cRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hp"
    "anN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk"
    "5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDjqKKKDA//2Q==")

COMMON = f'''\
import errno, os, select, struct, sys, types, zlib
DESKTOP = {sorted(DESKTOP)!r}
REAL = {str(REAL)!r}
for v in DESKTOP:
    if v in os.environ:
        sys.exit(f"stand-in: {{v}} reached the renderer")
try:                                       # no fd 0 at all: the one stdin there is nothing to take from
    os.fstat(0)
    STDIN = True
except OSError as e:
    if e.errno != errno.EBADF:
        raise
    STDIN = False
while STDIN and select.select([0], [], [], 0)[0] and os.read(0, 65536):   # take what waits on it;
    pass                                   # any error reading it fails the stand-in


def png(path, w, h):
    w, h = int(w), int(h)
    if w < 1 or h < 1:
        sys.exit(f"stand-in: no picture of {{w}}x{{h}}")
    rows = b"".join(b"\\x00" + b"\\x08\\x20\\x10" * w for _ in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    with open(path, "wb") as f:
        f.write(b"\\x89PNG\\r\\n\\x1a\\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def parents(out):
    """Write OUT's stem + .parents: one line per ancestor process, "pid program", nearest first."""
    lines, pid = [], os.getppid()
    while pid > 1:
        try:
            with open(f"/proc/{{pid}}/cmdline", "rb") as f:
                argv0 = f.read().split(b"\\0")[0].decode(errors="replace")
            with open(f"/proc/{{pid}}/stat") as f:
                ppid = int(f.read().rsplit(")", 1)[1].split()[1])
        except OSError:
            break
        lines.append(f"{{pid}} {{os.path.basename(argv0)}}")
        pid = ppid
    with open(os.path.splitext(out)[0] + ".parents", "w") as f:
        f.write("\\n".join(lines) + "\\n")


def stub(name, **names):
    m = types.ModuleType(name)
    m.__dict__.update(names)
    sys.modules[name] = m
    return m
'''

THEME = COMMON + f'''
BUNDLED = {BUNDLED!r}
JPEG = {JPEG!r}
a = sys.argv[1:]
if a[:2] != ["theme", "previews"]:
    print("stand-in: only 'theme previews' is stood in for", file=sys.stderr); sys.exit(2)
a = a[2:]
name = d = out = None
while a:
    x = a.pop(0)
    if x in ("--dir", "--out"):
        if not a or not a[0]:
            print(f"stand-in: {{x}} needs a value", file=sys.stderr); sys.exit(2)
        v = a.pop(0)
        if x == "--dir":
            v = os.path.realpath(v)
            if not os.path.exists(os.path.join(v, "colors.toml")):
                sys.exit(f"bromigos theme previews: {{v}} has no colors.toml (not a theme directory)")
            d = v
        else:
            out = v
    elif x.startswith("-"):
        sys.exit(f"bromigos theme previews: unknown option {{x}} (--help)")
    elif name is None:
        name = x
    else:
        print("stand-in: one theme only", file=sys.stderr); sys.exit(2)
if not out:
    print("stand-in: no --out", file=sys.stderr); sys.exit(2)
if (name is None) == (d is None):
    print("stand-in: NAME or --dir DIR, one of them", file=sys.stderr); sys.exit(2)
if name is not None and name not in BUNDLED:
    print(f"  {{name}} FAILED: no such theme", file=sys.stderr); sys.exit(1)
with open(out, "wb") as f:
    f.write(JPEG)
parents(out)
'''

WIDGETS = COMMON + '''
a = sys.argv[1:]
if len(a) < 3 or a[0] != "render":
    print("stand-in: only 'render TARGET OUT' is stood in for", file=sys.stderr); sys.exit(2)
target, out, opts = a[1], a[2], a[3:]
size = None
while opts:
    o = opts.pop(0)
    if o in ("--ticks", "--size") and opts:
        v = opts.pop(0)
        if o == "--size":
            size = [int(x) for x in v.lower().split("x")]
        else:
            int(v)
    else:
        print(f"stand-in: unknown option {o}", file=sys.stderr); sys.exit(2)
if not target.endswith(".py"):
    print("stand-in: only a plugin file is stood in for, not a core panel by name", file=sys.stderr); sys.exit(2)


class Panel:                               # bromigOS widgets/panels.py:41 (the name the loader checks)
    width, height = 470, 200               # panels.py:44-45

    def __init__(self, cfg=None):          # panels.py:145-146
        self.cfg = cfg or {}


stub("panels", Panel=Panel)
stub("draw")
sys.path.insert(0, os.path.join(REAL, "widgets"))
import plugins as PL                        # the real widgets/plugins.py
cls, layout = PL.load(os.path.realpath(target))
# as render() (plugins.py:283-297; make() at :264-272): the panel is made by the real make(),
# so a constructor that cannot take the spec (or wake=) fails here as it does there; then W, H
# from --size, the spec, else the panel's own width and height
cfg = dict(layout)
panel = PL.make(cls, cfg, lambda p: None)
w, h = size or (None, None)
w = int(w or cfg.get("width") or panel.width)
h = int(h or cfg.get("height") or panel.height)
png(out, w, h)
parents(out)
with open(out[:-4] + ".demo" if out.endswith(".png") else out + ".demo", "w") as f:
    f.write(os.environ.get("BROMIGOS_WIDGETS_DEMO", "unset") + "\\n")
'''

OFFSCREEN = COMMON + '''
a = sys.argv[1:]
if len(a) < 2:
    sys.exit("stand-in: offscreen.py KIND OUT ...")
kind, out, times = a[0], a[1], a[2:]
if not kind.startswith("plugin:"):
    print("stand-in: only plugin:NAME is stood in for", file=sys.stderr); sys.exit(2)
if not out.endswith(".png"):
    print("stand-in: only a .png is stood in for", file=sys.stderr); sys.exit(2)
[float(t) for t in times]
W, H = int(os.environ.get("OFF_W", 2560)), int(os.environ.get("OFF_H", 1440))
stub("numpy")
stub("OpenGL").GL = stub("OpenGL.GL")
sys.path.insert(0, os.path.join(REAL, "live"))      # as offscreen.py puts live/ first
import live                                         # the real live/live/__init__.py


class Deck3D:                               # live/live/deckkit.py:75, built on overlays.Base
    def __init__(self, cfg, data, w, h, app=None, **kw):   # live/live/overlays.py:49 (Base)
        self.cfg, self.data, self.W, self.H, self.app = cfg, data, w, h, app

    def poll_every(self, fn, every, name):  # live/live/deckkit.py:110 (starts a thread there)
        pass


live.deckkit = stub("live.deckkit", TAU=6.283185307179586, Deck3D=Deck3D, frame_panel=lambda *a, **k: None)
live.glkit = stub("live.glkit", col=lambda name, a=1.0: (1.0, 1.0, 1.0, a))
from live.plugins import deck_class                 # the real live/live/plugins.py
cls = deck_class(kind.split(":", 1)[1])
# overlays.offscreen (overlays.py:1065) makes the deck: cls(cfg, data, w, h); one that cannot be
# made so fails here as it does there
deck = cls({}, None, W, H)
png(out, W, H)
parents(out)
with open(out[:-4] + ".demo", "w") as f:
    f.write(os.environ.get("OFF_DEMO", "unset") + "\\n")
'''


def install(folder):
    """Write the three stand-ins into folder: bromigos and bromigos-widgets (for PATH) and
    offscreen.py (for BROMIGOS_LIVE_OFFSCREEN). -> {name: path}."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    made = {}
    for name, text in (("bromigos", THEME), ("bromigos-widgets", WIDGETS), ("offscreen.py", OFFSCREEN)):
        p = folder / name
        p.write_text(f"#!{sys.executable}\n" + textwrap.dedent(text))
        p.chmod(p.stat().st_mode | stat.S_IXUSR)
        made[name] = p
    return made
