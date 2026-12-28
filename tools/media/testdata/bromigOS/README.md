# bromigOS's plugin loaders, for the media tests

Copied unchanged from [bromigos-org/bromigOS](https://github.com/bromigos-org/bromigOS) at
commit 03217d7402c2da7e91c138f50a06957ba17e2ee4 (read 2026-12-28), under its licence (MIT or
Apache-2.0, as this repository):

- `widgets/plugins.py`: how bromigos-widgets loads a widget file (`load`, `render`).
- `live/live/__init__.py`, `live/live/plugins.py`: where the live layer finds a deck
  (`PLUGINS`) and how it loads one (`deck_class`).

`tools/media/standins.py` runs them in the stand-ins for bromigOS's renderers, and
`tools/media/test_unattended_jobs.py` checks their sha256 against `standins.VENDORED`. To move
to a newer bromigOS, copy the three files from it again and update `REAL_COMMIT` and
`VENDORED` together. They are never run outside the tests.
