"""The catalog's two preview jobs run unattended: media starts each as a list of arguments with
no shell between, without the caller's desktop and with no terminal; each finishes without
reading the stdin it is given and leaves one offscreen picture per catalog item, hello-deck
(a deck, drawn by the live layer's offscreen renderer) included.

bromigOS is not on this machine, so standins.py stands in for its renderers; the stand-ins load
each file with bromigOS's own loaders (widgets/plugins.py load, live/live/plugins.py
deck_class), copied unchanged from a pinned commit and checked here by sha256 (StandIns).
"""
import hashlib
import os
import struct
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import media  # noqa: E402
import standins  # noqa: E402
from standins import DESKTOP  # noqa: E402

JOBS = ("theme-previews", "widget-previews")
PROBE = b"bytes on the job's stdin: a job that reads them takes them out of the pipe\n"
SHELLS = {"bash", "sh", "dash", "zsh", "ksh", "fish"}


def picture(path):
    """-> (kind, width, height) of a PNG or a JPEG, read from its header; None if it is neither."""
    data = Path(path).read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
        w, h = struct.unpack(">II", data[16:24])
        return "png", w, h
    if data[:2] == b"\xff\xd8" and data.endswith(b"\xff\xd9"):
        i = 2
        while i + 4 <= len(data) and data[i] == 0xFF:
            marker, size = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return "jpeg", w, h
            i += 2 + size
    return None


class Env(unittest.TestCase):
    """Stand-ins on PATH (and BROMIGOS_LIVE_OFFSCREEN), and a desktop in this process's env."""

    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.tmp = Path(self.t.name)
        self.made = standins.install(self.tmp / "bin")
        self.saved = dict(os.environ)
        os.environ.update(DESKTOP)
        os.environ["PATH"] = f"{self.tmp / 'bin'}{os.pathsep}{os.environ.get('PATH', '')}"
        os.environ["BROMIGOS_LIVE_OFFSCREEN"] = str(self.made["offscreen.py"])
        self.m = media.Manifest(ROOT)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.saved)
        self.t.cleanup()

    def assets(self, name):
        found = [a for a in self.m.assets if a.get("job") == name]
        self.assertTrue(found, f"no asset uses {name}")
        return found

    def assert_one_picture_each(self, name, work):
        assets = self.assets(name)
        drawn = sorted(p.name for p in work.iterdir() if picture(p))
        self.assertEqual(drawn, sorted(a["pick"] for a in assets), f"{name}: not one picture per catalog item")
        for a in assets:
            got = picture(work / a["pick"])
            self.assertIsNotNone(got, f"{name}: {a['pick']} is not a PNG or JPEG")
            kind, w, h = got
            self.assertEqual(kind, {"png": "png", "jpg": "jpeg"}[a["pick"].rsplit(".", 1)[1]], a["pick"])
            self.assertGreater(w * h, 0, a["pick"])
            committed = ROOT / a["out"][0]
            if kind == "png" and committed.is_file():
                # the catalog's own picture's size: a widget at its LAYOUT, the deck at 1280x720
                self.assertEqual((w, h), picture(committed)[1:], f"{a['pick']} drawn at another size")


    def assert_no_shell_between(self, name, work):
        for a in self.assets(name):
            rec = work / (Path(a["pick"]).stem + ".parents")
            self.assertTrue(rec.is_file(), f"{name}: no renderer drew {a['pick']}")
            chain = [line.split(" ", 1) for line in rec.read_text().splitlines() if line]
            pids = [int(p) for p, _ in chain]
            self.assertIn(os.getpid(), pids, f"{name}: {a['pick']}'s renderer was not started from this test")
            between = [prog for p, prog in chain[:pids.index(os.getpid())]]
            self.assertFalse(SHELLS & set(between),
                             f"{name}: a shell ran between media and the renderer of {a['pick']}: {between}")


class DirectLaunch(Env):
    """The job's own argv, started here with a pipe holding bytes as its stdin."""

    def launch(self, name, extra_env=None):
        work = self.tmp / "out" / name
        work.mkdir(parents=True)
        argv, env, _ = media.job_command(self.m, name, self.assets(name), work)
        env = {**env, **(extra_env or {})}
        r, w = os.pipe()
        os.write(w, PROBE)
        watch = os.dup(r)
        try:
            p = subprocess.run(argv, cwd=ROOT, env=env, stdin=r, capture_output=True, text=True, timeout=120)
            os.close(r)
            os.set_blocking(watch, False)
            try:
                left = os.read(watch, len(PROBE) + 1)
            except BlockingIOError:
                left = b""
        finally:
            os.close(w)
            os.close(watch)
        self.assertEqual(p.returncode, 0, f"{name} failed:\n{p.stderr}")
        self.assertEqual(left, PROBE, f"{name} read its stdin")
        return work, argv

    def test_no_shell_between_the_test_and_any_renderer(self):
        # each renderer records the processes it ran under; a `bash -c` (or a job script with
        # shell=True) would show up between this test and the renderer
        for name in JOBS:
            with self.subTest(job=name):
                work, _ = self.launch(name)
                self.assert_no_shell_between(name, work)

    def test_jobs_finish_without_reading_stdin_one_picture_each(self):
        for name in JOBS:
            with self.subTest(job=name):
                work, _ = self.launch(name)
                self.assert_one_picture_each(name, work)

    def test_jobs_started_with_a_desktop_still_hide_it(self):
        # started by hand from a desktop terminal (the desktop's variables in their env), the job
        # scripts themselves keep it from every renderer: the stand-ins fail when one reaches them
        for name in JOBS:
            with self.subTest(job=name):
                work, _ = self.launch(name, DESKTOP)
                self.assert_one_picture_each(name, work)

    def test_hello_deck_is_drawn(self):
        self.assertIn("hello-deck", [a["make"] for a in self.assets("widget-previews")])
        work, _ = self.launch("widget-previews")
        self.assertEqual(picture(work / "hello-deck.png"), ("png", 1280, 720))
        self.assertEqual((work / "hello-deck.demo").read_text().strip(), "1", "the deck drew without OFF_DEMO=1")


class MediaRun(Env):
    """media.run_job itself, with this process's stdin a pipe holding bytes."""

    def with_stdin(self, fn):
        try:
            saved = os.dup(0)
        except OSError:                    # started with stdin closed (some CI runners):
            saved = None                   # hold fd 0 so the pipe below doesn't land on it
            os.open(os.devnull, os.O_RDONLY)
        r, w = os.pipe()
        os.write(w, PROBE)
        os.close(w)
        os.dup2(r, 0)
        os.close(r)
        try:
            out = fn()
            os.set_blocking(0, False)
            try:
                left = os.read(0, len(PROBE) + 1)
            except BlockingIOError:
                left = b""
        finally:
            if saved is None:
                os.close(0)
            else:
                os.dup2(saved, 0)
                os.close(saved)
        return out, left

    def test_both_jobs_through_media(self):
        for name in JOBS:
            with self.subTest(job=name):
                keep = self.tmp / "keep"
                (work, ok), left = self.with_stdin(
                    lambda: media.run_job(self.m, name, self.assets(name), dry=False, keep=str(keep)))
                self.assertTrue(ok, f"{name} failed")
                self.assertEqual(left, PROBE, f"{name} read media's stdin")
                self.assert_one_picture_each(name, work)
                self.assert_no_shell_between(name, work)

    def test_a_headless_job_gets_no_stdin(self):
        # a job that does read its stdin: media hands a headless one /dev/null, never the caller's
        repo = self.tmp / "repo"
        repo.mkdir()
        (repo / "media.toml").write_text(textwrap.dedent('''\
            format = 1
            repo = "test"
            licence = "MIT"
            public = true
            [jobs.reads]
            run = ["python3", "-c", "import sys; open(sys.argv[1] + '/got', 'wb').write(sys.stdin.buffer.read())", "{out}"]
            headless = true
            [[assets]]
            id = "one"
            out = ["one.png"]
            shows = "one"
            how = "render"
            job = "reads"
            pick = "got"
            sources = ["media.toml"]
        '''))
        m = media.Manifest(repo)
        (work, ok), left = self.with_stdin(
            lambda: media.run_job(m, "reads", m.assets, dry=False, keep=str(self.tmp / "keep")))
        self.assertTrue(ok)
        self.assertEqual((work / "got").read_bytes(), b"", "the headless job was handed the caller's stdin")
        self.assertEqual(left, PROBE)


class StandIns(Env):
    """The stand-ins refuse what bromigOS's real loaders refuse, because they are those loaders."""

    def run_(self, *argv, env=None):
        return subprocess.run([str(a) for a in argv], cwd=ROOT, capture_output=True, text=True, timeout=60,
                              stdin=subprocess.DEVNULL,
                              env={k: v for k, v in {**os.environ, **(env or {})}.items() if k not in DESKTOP})

    def test_loaders_are_bromigos_own(self):
        for rel, digest in standins.VENDORED.items():
            got = hashlib.sha256((standins.REAL / rel).read_bytes()).hexdigest()
            self.assertEqual(got, digest, f"testdata/bromigOS/{rel} is not bromigOS {standins.REAL_COMMIT}'s")

    def test_widgets_refuse_a_deck(self):
        out = self.tmp / "deck.png"
        p = self.run_(self.made["bromigos-widgets"], "render", "examples/hello-deck/deck.py", out)
        self.assertNotEqual(p.returncode, 0, "bromigos-widgets drew a deck")
        self.assertFalse(out.exists())

    def test_widgets_refuse_a_file_with_no_panel(self):
        f = self.tmp / "nopanel.py"
        f.write_text("class NotAPanel:\n    width, height = 10, 10\n")
        p = self.run_(self.made["bromigos-widgets"], "render", f, self.tmp / "x.png")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("no panels.Panel subclass", p.stderr)

    def test_widgets_draw_a_widget_at_its_layout(self):
        out = self.tmp / "moon.png"
        p = self.run_(self.made["bromigos-widgets"], "render", "examples/moon-phase/widget.py", out)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(picture(out), ("png", 380, 172))

    def deck_folder(self, name, text):
        decks = self.tmp / "plugins" / "decks"
        decks.mkdir(parents=True, exist_ok=True)
        (decks / f"{name}.py").write_text(text)
        return {"BROMIGOS_LIVE_PLUGINS": str(self.tmp / "plugins"), "XDG_DATA_HOME": str(self.tmp / "data")}

    def test_offscreen_refuses_a_file_with_no_deck(self):
        env = self.deck_folder("nodeck", "X = 1\n")
        p = self.run_(self.made["offscreen.py"], "plugin:nodeck", self.tmp / "x.png", "2", env=env)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("defines no DECK", p.stderr)

    def test_offscreen_refuses_a_deck_not_installed(self):
        env = self.deck_folder("other", (ROOT / "examples/hello-deck/deck.py").read_text())
        p = self.run_(self.made["offscreen.py"], "plugin:hello-deck", self.tmp / "x.png", "2", env=env)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("no deck plugin", p.stderr)

    def test_offscreen_refuses_a_widget(self):
        env = self.deck_folder("load-panel", (ROOT / "examples/load-panel/widget.py").read_text())
        p = self.run_(self.made["offscreen.py"], "plugin:load-panel", self.tmp / "x.png", "2", env=env)
        self.assertNotEqual(p.returncode, 0, "the offscreen renderer took a widget for a deck")

    def test_each_refuses_the_desktop(self):
        cases = [(self.made["bromigos"], "theme", "previews", "wick", "--out", self.tmp / "w.jpg"),
                 (self.made["bromigos-widgets"], "render", "examples/load-panel/widget.py", self.tmp / "l.png")]
        env = self.deck_folder("hello-deck", (ROOT / "examples/hello-deck/deck.py").read_text())
        cases.append((self.made["offscreen.py"], "plugin:hello-deck", self.tmp / "d.png", "2"))
        for argv in cases:
            self.assertEqual(self.run_(*argv, env=env).returncode, 0, argv)
            for var, value in DESKTOP.items():
                p = subprocess.run([str(a) for a in argv], cwd=ROOT, capture_output=True, text=True,
                                   timeout=60, stdin=subprocess.DEVNULL,
                                   env={**{k: v for k, v in os.environ.items() if k not in DESKTOP}, **env,
                                        var: value})
                self.assertNotEqual(p.returncode, 0, f"{argv[0].name} ran with {var} set")
                self.assertIn("reached the renderer", p.stderr)

    def test_theme_stand_in_refuses_what_the_real_one_does(self):
        bad = [("theme", "previews", "--dir", "examples/load-panel", "--out", self.tmp / "x.jpg"),   # no colors.toml
               ("theme", "previews", "no-such-theme", "--out", self.tmp / "x.jpg"),
               ("theme", "previews", "wick", "--force-colour", "--out", self.tmp / "x.jpg"),
               ("theme", "previews", "wick")]
        for argv in bad:
            self.assertNotEqual(self.run_(self.made["bromigos"], *argv).returncode, 0, argv)
        p = self.run_(self.made["bromigos"], "theme", "previews", "--dir", "examples/teal-glass", "--out",
                      self.tmp / "t.jpg")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(picture(self.tmp / "t.jpg")[0], "jpeg")


    def test_offscreen_refuses_a_deck_it_cannot_make(self):
        # overlays.offscreen makes the deck as cls(cfg, data, w, h) (bromigOS live/live/overlays.py:1065)
        for label, text in (("takes no arguments", "class D:\n    def __init__(self):\n        pass\nDECK = D\n"),
                            ("needs a fifth", "class D:\n    def __init__(self, cfg, data, w, h, more):\n"
                                              "        pass\nDECK = D\n"),
                            ("not callable", "DECK = 3\n")):
            with self.subTest(deck=label):
                env = self.deck_folder("odd", text)
                out = self.tmp / "odd.png"
                p = self.run_(self.made["offscreen.py"], "plugin:odd", out, "2", env=env)
                self.assertNotEqual(p.returncode, 0, f"the deck renderer drew a DECK that {label}")
                self.assertIn("TypeError", p.stderr)
                self.assertFalse(out.exists())

    def test_offscreen_makes_a_deck_built_on_deck3d(self):
        env = self.deck_folder("plain", "from live.deckkit import Deck3D\nclass P(Deck3D):\n    pass\nDECK = P\n")
        p = self.run_(self.made["offscreen.py"], "plugin:plain", self.tmp / "p.png", "2", env=env)
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_widgets_refuse_a_panel_they_cannot_make(self):
        # render() makes the panel with the real make(): cls(spec), or cls(spec, wake=...) when the
        # constructor takes wake (bromigOS widgets/plugins.py:264-272, :295)
        head = "from panels import Panel\nclass P(Panel):\n    width, height = 300, 100\n"
        for label, init in (("takes no spec", "    def __init__(self):\n        pass\n"),
                            ("needs more", "    def __init__(self, cfg, other):\n        pass\n")):
            with self.subTest(panel=label):
                f = self.tmp / "odd_panel.py"
                f.write_text(head + init + "PANEL = P\n")
                out = self.tmp / "odd.png"
                p = self.run_(self.made["bromigos-widgets"], "render", f, out)
                self.assertNotEqual(p.returncode, 0, f"bromigos-widgets drew a panel that {label}")
                self.assertIn("TypeError", p.stderr)
                self.assertFalse(out.exists())

    def test_widgets_make_a_panel_that_takes_wake(self):
        f = self.tmp / "wake_panel.py"
        f.write_text("from panels import Panel\nclass P(Panel):\n    width, height = 300, 100\n"
                     "    def __init__(self, cfg=None, wake=None):\n        super().__init__(cfg)\n"
                     "        assert wake is not None\nPANEL = P\n")
        p = self.run_(self.made["bromigos-widgets"], "render", f, self.tmp / "w.png")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(picture(self.tmp / "w.png"), ("png", 300, 100))

    def stand_in_cases(self):
        env = self.deck_folder("hello-deck", (ROOT / "examples/hello-deck/deck.py").read_text())
        return env, [(self.made["bromigos"], "theme", "previews", "wick", "--out", self.tmp / "w.jpg"),
                     (self.made["bromigos-widgets"], "render", "examples/load-panel/widget.py", self.tmp / "l.png"),
                     (self.made["offscreen.py"], "plugin:hello-deck", self.tmp / "d.png", "2")]

    def test_stdin_probe_takes_a_closed_stdin(self):
        # no fd 0 at all (EBADF) is the one stdin the probe expects to fail on, and lets pass
        env, cases = self.stand_in_cases()
        for argv in cases:
            with self.subTest(stand_in=argv[0].name):
                # a small launcher closes its fd 0 and execs the stand-in, which so starts with none
                close0 = "import os, sys\nos.close(0)\nos.execv(sys.argv[1], sys.argv[1:])"
                p = subprocess.run([sys.executable, "-c", close0, *[str(a) for a in argv]], cwd=ROOT,
                                   capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL,
                                   env={k: v for k, v in {**os.environ, **env}.items() if k not in DESKTOP})
                self.assertEqual(p.returncode, 0, p.stderr)

    def test_stdin_probe_fails_on_any_other_error(self):
        # a stdin that is open and select() calls readable but read() refuses (a file opened
        # write-only: EBADF from read) is not an unread pipe: the stand-in must fail, not draw
        env, cases = self.stand_in_cases()
        for argv in cases:
            with self.subTest(stand_in=argv[0].name):
                fd = os.open(self.tmp / "write-only", os.O_WRONLY | os.O_CREAT)
                try:
                    p = subprocess.run([str(a) for a in argv], cwd=ROOT, capture_output=True, text=True,
                                       timeout=60, stdin=fd,
                                       env={k: v for k, v in {**os.environ, **env}.items() if k not in DESKTOP})
                finally:
                    os.close(fd)
                self.assertNotEqual(p.returncode, 0, f"{argv[0].name} drew with an unreadable stdin")
                self.assertIn("Bad file descriptor", p.stderr)
                self.assertFalse(argv[-1].exists() if argv[-1] != "2" else argv[-2].exists())


class JobIds(Env):
    """A job script takes only plain ids: one that is a path never reaches a file name."""

    BAD = ("/tmp/evil", "../evil", "a/b", "..", "Wick", "x y", "-x")

    def run_job_script(self, name, ids, via_env=False):
        out = self.tmp / "out"
        argv = [sys.executable, str(HERE / "jobs" / f"{name}.py")]
        env = {k: v for k, v in os.environ.items() if k not in DESKTOP}
        if via_env:
            env.update(MEDIA_OUT=str(out), MEDIA_IDS=ids)
        else:
            argv += [str(out), ids]
        return subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, timeout=60,
                              stdin=subprocess.DEVNULL, env=env), out

    def test_an_absolute_id_writes_nothing_outside(self):
        # the cited case: widget-previews copied examples/ID/deck.py to <plugins>/decks/ID.py, so an
        # absolute ID named a file anywhere; theme-previews built OUT/ID.jpg the same way
        target = self.tmp / "elsewhere" / "evil"
        target.parent.mkdir()
        for name in JOBS:
            for via_env in (False, True):
                with self.subTest(job=name, via_env=via_env):
                    p, out = self.run_job_script(name, f"load-panel,{target}", via_env)
                    self.assertNotEqual(p.returncode, 0, f"{name} took {target} as an id")
                    self.assertIn("not an id", p.stderr)
                    self.assertEqual(list(target.parent.iterdir()), [], f"{name} wrote outside its folders")
                    self.assertFalse(out.exists() and any(out.iterdir()), f"{name} drew before refusing")

    def test_every_path_shaped_id_is_refused(self):
        for name in JOBS:
            for bad in self.BAD:
                with self.subTest(job=name, id=bad):
                    p, _ = self.run_job_script(name, bad)
                    self.assertNotEqual(p.returncode, 0)
                    self.assertIn("not an id", p.stderr)

    def test_the_catalog_ids_are_taken(self):
        for name in JOBS:
            for a in self.assets(name):
                self.assertTrue(standins_id_ok(a["make"]), f"{a['make']} would be refused")


def standins_id_ok(ident):
    sys.path.insert(0, str(HERE / "jobs"))
    import headless  # noqa: PLC0415
    return bool(headless.ID.fullmatch(ident))


if __name__ == "__main__":
    unittest.main()
