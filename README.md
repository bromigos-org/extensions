<p align="center">
  <img src=".github/assets/bromigos-lockup.svg" alt="Bromigos, the network" width="360">
</p>

# bromigOS extensions

[![check](https://github.com/bromigos-org/extensions/actions/workflows/check.yml/badge.svg)](https://github.com/bromigos-org/extensions/actions/workflows/check.yml)

This repository is the catalog of extensions for bromigOS. An extension adds one thing
to the desktop, such as a theme, a widget or a tool for VECTOR, bromigOS's desktop AI.
Each extension is a git repository, or a folder in one, with a manifest file named
`bromigos-ext.toml`.

The catalog is one file, `index.toml`, with an entry per extension. The `bromigos ext`
command reads it to search and to install by name. The theme switcher reads it too, and
shows the catalog's themes after your own.

This repository also holds working examples, previews and the check that CI runs. See
[What's in this repository](#whats-in-this-repository).

<p align="center">
  <img src="previews/mire.jpg" alt="The Mire theme: the bromigOS desktop over a night bayou, with panels and a terminal" width="32%">
  <img src="previews/tidewell.jpg" alt="The Tidewell theme: the bromigOS desktop over the sea at night, with panels and a terminal" width="32%">
  <img src="previews/teal-glass.jpg" alt="The Teal Glass example theme: the bromigOS desktop in teal on slate" width="32%">
</p>
<p align="center"><sub>Three of the catalog's themes: Mire, Tidewell and the Teal Glass example. Each picture is the theme switcher's own preview.</sub></p>

## Find and install an extension

```sh
bromigos ext search                   # list every extension in the catalog
bromigos ext search --kind theme      # list only the themes
bromigos ext info hello-deck          # show what it would install and the permissions it asks for
bromigos ext install hello-deck       # install it by name
```

A theme installs straight away, because it is only data. Anything else shows its parts
and the permissions it declares, then installs only if you type yes at a terminal.
When the install finishes, it tells you how to start what you installed.

To browse in a window instead, run `bromigos extensions`, or open Extensions from the
app launcher.

Updating, removing and disabling extensions are covered in the bromigOS manual's
[Extensions](https://github.com/bromigos-org/bromigOS/blob/main/manual/src/extensions.md)
page.

## Kinds of extension

Each part of an extension has a kind. One extension can provide several parts.

| Kind | What it adds | Example here |
|---|---|---|
| `theme` | Colours, backgrounds, or a painted world | [teal-glass](examples/teal-glass) |
| `live-deck` | A deck, a full-screen hologram you open with `bromigos-live plugin NAME` | [hello-deck](examples/hello-deck) |
| `live-layer` | A shader layer drawn over the live background | |
| `widget` | A panel on the desktop | [load-panel](examples/load-panel), [moon-phase](examples/moon-phase) |
| `vector-tool` | Tools that VECTOR can call | [uptime-tool](examples/uptime-tool) |
| `vector-memory` | A memory store for VECTOR | |
| `vector-skill` | A skill, a Markdown guide that VECTOR loads when a question needs it | |
| `homelab-adapter` | Support for one kind of homelab service | [this-host](examples/this-host) |
| `command` | A new `bromigos GROUP NAME` command | |
| `hook` | A program that runs after every `bromigos theme set` | |

Every kind has a starter. `bromigos ext new KIND NAME` makes one, so the kinds without an
example here are one command away.

## Make an extension

Start from a starter. It works as soon as it is created.

```sh
bromigos ext new live-deck my-deck        # create ./my-deck, a deck that already runs
bromigos ext validate my-deck             # check the manifest, the parts and the permissions
bromigos ext install --copy ./my-deck     # install the folder as it is, uncommitted edits included
```

Edit the files, then run `bromigos ext update my-deck` to install your changes. To start a
theme from one you already have, run `bromigos theme new NAME --from wick`, with any
installed theme in place of `wick`.

The README in each example says how to try that kind. The full reference is bromigOS's
[docs/extensions.md](https://github.com/bromigos-org/bromigOS/blob/main/docs/extensions.md).
It covers the manifest, permissions, the install ledger, updates and how VECTOR's guard
treats extensions.

## Publish an extension

1. Push it to a git repository. Put `bromigos-ext.toml` at the repository's root, or in a
   folder. Add a licence and a README. If it has commands or hooks, commit them as
   executable.
2. Tag a release, so people can pin it.

   ```sh
   git tag v1.0.0 && git push --tags
   ```

Anyone can now install it from its URL, for example
`bromigos ext install https://github.com/you/thing@v1.0.0`. If the extension is in a
folder, they add `--path FOLDER`. Without a tag, an install follows your default branch.

## List an extension in this catalog

Listing an extension here lets people find it with `bromigos ext search`, and in the
widget gallery's **Get more widgets**, and install it by name. To list one, add an entry
to `index.toml` and a preview, run `tools/check.py`, and open a pull request.
[CONTRIBUTING.md](CONTRIBUTING.md) has each step, the entry's fields, and what reviewers
look for.

The check reads the listing, not the code. When someone installs an extension that
runs code, they see its declared permissions first and decide for themselves.

All nine of bromigOS's own themes ship with it: Wick (the default), the Mire and Tidewell
worlds, and the colour themes Rime, Sunder, Cinder, Lowtown, Highwind and Deepvein. They
are listed with `bundled = true` so search shows them, and there is nothing to install.

## How the previews are kept

Every picture this repository shows, everything under `previews/` and the logo at the top
of this README, is tracked in two files. Together they say how each picture is drawn and
whether it is out of date.

- `media.toml` lists every picture and what it is drawn from. Each entry gives the file it
  writes, what it shows and where, its licence, and how it is made: for a preview, the job
  that draws it headless (`bromigos theme previews`, `bromigos-widgets render`, or for a deck
  the live layer's offscreen renderer). It also
  names its sources, the files here whose change makes it stale (`sources`), and the
  bromigOS paths it is drawn from (`upstream`).
- `media.lock.json` records the drawn files. For each picture it keeps the git id of each
  file as it was last drawn, a digest of its sources at that moment, the commit it was
  drawn from, and when.

`python3 tools/media/media.py status` compares the two with the files as they are now. It
lists each picture as fresh, stale (a source changed after it was drawn), unverified (the
picture changed without being drawn again), missing or unlocked.
`python3 tools/media/media.py run --only ID` draws one again and updates the lock. It needs
bromigOS installed, and no display server. Each preview job is a list of arguments
(`tools/media/jobs/`) that media starts with no shell, without the caller's `DISPLAY`,
`WAYLAND_DISPLAY`, Hyprland instance and session bus, and with stdin closed, so it runs
unattended: the renderers draw offscreen, on a headless machine as on a desktop, never on the
desktop itself, and nothing waits on a terminal. The theme previews and the hello deck still
need EGL for the live layer's frame. [CONTRIBUTING.md](CONTRIBUTING.md) says how to add an entry for a new
preview.

The media workflow, `.github/workflows/media.yml`, checks them on every pull request and
every push to main. It runs the tool's tests, then `python3 tools/media/media.py check`.
That fails when a picture under `previews/` or `.github/assets/` has no entry in
`media.toml`, when an entry lacks a required field, or when a source matches no file. A
stale picture does not fail it: the run's summary lists it, so it can be drawn again.

## What's in this repository

| Path | What it is |
|---|---|
| `index.toml` | The catalog |
| `examples/` | Working extensions: one for each of five kinds, made with `bromigos ext new`, and a second widget, Moon Phase |
| `previews/` | The pictures that search and the theme switcher show |
| `media.toml` | Every picture here and what it is drawn from. See [How the previews are kept](#how-the-previews-are-kept) |
| `media.lock.json` | The drawn files, and the sources each was drawn from |
| `tools/media/` | The tool that checks and draws the pictures, and its tests |
| `schema/` | JSON Schemas for `bromigos-ext.toml` and `index.toml` |
| `tools/check.py` | The catalog check |
| `tools/test_check.py` | Tests for the catalog check |
| `.forgejo/workflows/lab-checks.yml` | The same check and the pictures' list on our own Git server, where a change lands on `main` only once they have passed; GitHub has a copy |
| `.github/workflows/check.yml` | The CI job that runs the check |
| `.github/workflows/media.yml` | The CI job that checks the pictures' list |
| `.github/assets/` | The logo at the top of this README |
| `.github/ISSUE_TEMPLATE/` | The forms for a bug report or a listing request |
| `.github/pull_request_template.md` | The checklist a pull request starts with |
| `CONTRIBUTING.md` | How to list an extension, what the check tests, and what reviewers look for |
| `SECURITY.md` | How to report a harmful extension or a security problem, privately |
| `CODE_OF_CONDUCT.md` | The Contributor Covenant, the rules for taking part here |

To get completion and checks while you edit a manifest, point your editor's TOML schema
setting at `schema/bromigos-ext.schema.json`.

## Licence

MIT OR Apache-2.0, at your option. See `LICENSE-MIT` and `LICENSE-APACHE`. Each example
is under the same terms. An extension listed from elsewhere keeps its own licence.
