# MirrorDash SDK

Build modules for [MirrorDash](https://github.com/Menturan/MirrorDash): small panels on the mirror, such as weather, a calendar or your own data.

## Quick start

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). Then one command creates a module, sets up a local mirror with it, starts it and opens it in your browser:

```bash
uvx mirrordash-sdk quickstart mirrordash-my-widget
```

The module shows example data right away. Change it in `mirrordash-my-widget/mirrordash_my_widget/`: save a file and the mirror shows the change by itself. Stop it with `Ctrl+C`, start it again with `uvx mirrordash-sdk start` in the module's folder. The admin page of this local mirror is at `http://localhost:8000/admin`, password `mirrordash`.

**New to this?** The [module guide](https://github.com/Menturan/mirrordash-sdk/blob/master/MODULE_GUIDE.md) walks you through building a real module step by step, in about half an hour.

**Building with an AI?** Give it this, with your idea filled in:

```text
Build a MirrorDash module that shows <what, and where the data comes from>. Start with `uvx mirrordash-sdk guide` and follow it. Ask me before you choose anything I haven't said.
```

## What you get

A module with every part a module can have, each marked `── <part> ──` in its code, template and tests: settings of every kind, fetching from an API with example data until there's a key, a device on the home network, saving files, its own web address, the mirror's button and public messages to other modules, GPIO pins, and a script that stays calm while a video plays. Its README lists each part's settings and texts: keep what you need, delete the rest. It shows its data with the mirror's component library (`http://localhost:8000/design`), so it needs no CSS, and every part has its tests (`uv run pytest`).

## Commands

```bash
uvx mirrordash-sdk quickstart <name>                   # everything below in one go
uvx mirrordash-sdk create-module <name>                # just create the module
uvx mirrordash-sdk dev-setup -e                        # a local mirror (.venv) with this module on it
uvx mirrordash-sdk start                               # start the local mirror: http://localhost:8000/
uvx mirrordash-sdk check                               # tests, validate and ruff, with one summary
uvx mirrordash-sdk screenshot                          # card.png: what the card looks like on the mirror
uvx mirrordash-sdk validate .                          # check the module before you push it
uvx mirrordash-sdk release 1.0.0                       # a new version mirrors can install
```

## Share your module

Push it to GitHub once, then run `uvx mirrordash-sdk release 1.0.0` for every version: it tags the version, makes the **GitHub Release** and puts the `mirrordash-module` topic on the repository, which mirrors need to list it. Mirrors install the module from its Git URL under **Admin → Modules** and offer updates when you make a new release. Nothing is built or uploaded anywhere else. The steps, test versions (`1.10.0rc1`) and the release notes are in [MODULE_GUIDE.md, part 11](https://github.com/Menturan/mirrordash-sdk/blob/master/MODULE_GUIDE.md#11-sharing-your-module).

## Learn more

- **[MODULE_GUIDE.md](https://github.com/Menturan/mirrordash-sdk/blob/master/MODULE_GUIDE.md)**: a step-by-step tutorial, then everything else: the component library, `fetch_json`/`fetch`, settings, translations, testing, sharing, troubleshooting.
- **[MODULE_AGENTS.md](https://github.com/Menturan/mirrordash-sdk/blob/master/mirrordash_sdk/MODULE_AGENTS.md)**: the rules for AI coding agents (`uvx mirrordash-sdk guide` prints them).
- `http://localhost:8000/design` while your local mirror runs: the component library, every building block with code to copy.

## Developing the SDK itself

See [AGENTS.md](AGENTS.md): the layout, how to run the tests and how a release is made.
