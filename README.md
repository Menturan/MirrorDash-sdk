# MirrorDash SDK

Build modules for [MirrorDash](https://github.com/Menturan/MirrorDash): small panels on the mirror, such as weather, a calendar or your own data.

## Quick start

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). Then one command creates a module, sets up a local mirror with it, starts it and opens it in your browser:

```bash
uvx mirrordash-sdk quickstart mirrordash-my-widget
```

The module shows example data right away. Change it in `mirrordash-my-widget/mirrordash_my_widget/`: save a file and the mirror shows the change by itself. Stop it with `Ctrl+C`, start it again with `uvx mirrordash-sdk start` in the module's folder. The admin page of this local mirror is at `http://localhost:8000/admin`, password `mirrordash`.

**New to this?** The [module guide](https://github.com/Menturan/MirrorDash-sdk/blob/master/MODULE_GUIDE.md) walks you through building a real module step by step, in about half an hour.

**Building with an AI?** Give it this, with your idea filled in:

```text
Build a MirrorDash module that shows <what, and where the data comes from>. Start with `uvx mirrordash-sdk guide` and follow it. Ask me before you choose anything I haven't said.
```

## What you get

A module with every part a module can have, each marked `── <part> ──` in its code, template and tests: settings of every kind, fetching from an API with example data until there's a key, a device on the home network, saving files, its own web address, the mirror's button and public messages to other modules, GPIO pins, and a script that stays calm while a video plays. Its README lists each part's settings and texts: keep what you need, delete the rest. It shows its data with the mirror's component library (`http://localhost:8000/design`), so it needs no CSS, and every part has its tests (`uv run pytest`).

## Commands

```bash
uvx mirrordash-sdk quickstart <name>                  # everything below in one go
uvx mirrordash-sdk create-module <name>               # just create the module
uvx mirrordash-sdk dev-setup -e                        # a local mirror (.venv) with this module on it
uvx mirrordash-sdk start                               # start the local mirror: http://localhost:8000/
uvx mirrordash-sdk validate .                          # check the module before you push it
uvx mirrordash-sdk release 1.0.0                       # a new version mirrors can install
```

## Share your module

Push it to GitHub once, then run `uvx mirrordash-sdk release 1.0.0` for every version. It sets the version in `pyproject.toml`, tags it `v1.0.0`, pushes, makes the **GitHub Release** and puts the `mirrordash-module` topic on the repository, which mirrors need to list it (with the [`gh`](https://cli.github.com/) tool, or it tells you what to do by hand). Mirrors install the module from its Git URL under **Admin → Modules**, and offer updates when you make a new release. A version like `1.10.0rc1` (`aN`, `bN`, `rcN`) is released as a test version (a GitHub pre-release): mirrors only offer it when the owner switches on **Test versions** in that module's settings, under **Applies to the whole module**. The release text is the module's changelog: it lists the commit subjects since the last tag (the `chore`, `test`, `ci`, `build`, `refactor` and `style` ones left out), and the command lets you keep that or write your own; `--notes TEXT` or `--notes-file PATH` gives the text up front, and a run without a terminal takes the generated notes. Write commit subjects for mirror owners, because they become the release notes, e.g. `fix(settings): the source is OpenWeatherMap`. Nothing needs to be built or uploaded anywhere else. Details: [MODULE_GUIDE.md, part 11](https://github.com/Menturan/MirrorDash-sdk/blob/master/MODULE_GUIDE.md#11-sharing-your-module).

## Learn more

- **[MODULE_GUIDE.md](https://github.com/Menturan/MirrorDash-sdk/blob/master/MODULE_GUIDE.md)**: a step-by-step tutorial, then everything else: the component library, `fetch_json`/`fetch`, settings, translations, testing, sharing, troubleshooting.
- **[MODULE_AGENTS.md](https://github.com/Menturan/MirrorDash-sdk/blob/master/mirrordash_sdk/MODULE_AGENTS.md)**: the same rules, short, for AI coding agents (`uvx mirrordash-sdk guide` prints them).
- `http://localhost:8000/design` while your local mirror runs: the component library, every building block with code to copy.

## Developing the SDK itself

```bash
uv sync && uv run pytest   # the tests also generate a module and run its tests
```

Releases: `python3 scripts/release.py` (try `--dry-run` first). It checks master and the tests, sets the version, pushes and tags `vX.Y.Z`; GitHub Actions then tests, builds and publishes it to PyPI.
