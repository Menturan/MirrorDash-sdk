# AGENTS.md

How to work on `mirrordash-sdk` itself (not on a module made with it). The SDK creates, checks and releases modules for [MirrorDash](https://github.com/Menturan/MirrorDash): Python 3.14, click, stdlib first, `uv`.

## Layout

| Path | What it does |
|------|--------------|
| `mirrordash_sdk/cli.py` | the click commands: `quickstart`, `create-module`, `guide`, `validate`, `check`, `screenshot`, `release`, `register`, `dev-setup`, `start` |
| `mirrordash_sdk/scaffolder.py` | `create_module`: writes a module from `templates/` |
| `mirrordash_sdk/validator.py` | `validate`: checks a module's structure and conformity |
| `mirrordash_sdk/schema_checks.py` | checks of `config_schema.json`, used by the validator |
| `mirrordash_sdk/check.py` | `check`: the module's tests, `validate` and ruff, with one summary |
| `mirrordash_sdk/screenshot.py`, `screenshot_page.py` | `screenshot`: a picture of the module's card on a local mirror |
| `mirrordash_sdk/release.py` | `release`: version, tag, push and GitHub Release of a module |
| `mirrordash_sdk/manager.py` | `register`, `dev-setup`, `start`: the local mirror |
| `mirrordash_sdk/templates/` | what a new module is made of (`common`, `module`, and `agents` with `--agents`) |
| `mirrordash_sdk/MODULE_AGENTS.md` | the rules for AI agents building modules; `guide` prints it, and it ships in the wheel |
| `MODULE_GUIDE.md` | how modules work, for people: a tutorial, then the reference; the one place that explains the helpers, settings and events |
| `scripts/release.py` | releases the SDK itself |

## Run and test

```bash
uv sync
uv run pytest -q    # the tests also generate a module and run its own tests; CI runs the same
```

There is no linter configured. `mirrordash_sdk/templates/` holds the tests of generated modules; they only run inside a generated module, not from here.

## Rules

- The templates, the validator and both guides must follow the MirrorDash core (`../mymagicmirror`: `ARCHITECTURE.md` for how modules work, `DESIGN.md` for the look). If the core changes a rule for modules, change it here too.
- Say each thing once. `MODULE_GUIDE.md` explains how modules work; `MODULE_AGENTS.md` holds only the rules for agents and links to the guide part that explains. A template README or `AGENTS.md` is copied into every module, so its links to the guide are full GitHub URLs.
- A new module must not get an `AGENTS.md` unless `--agents` is given. No default, no prompt.
- Small diffs, plain English, no new dependencies without a reason. Code, docs and commits in English.

## Release

`python3 scripts/release.py X.Y.Z --dry-run` shows what it would do and changes nothing; run it again without `--dry-run` to release. It needs a clean `master` equal to `origin/master`, runs the tests, sets the version in `pyproject.toml` and `uv.lock`, commits `chore: release vX.Y.Z`, pushes master and the tag `vX.Y.Z`. GitHub Actions (`.github/workflows/publish.yml`) then tests, builds and publishes to PyPI. Without a version it asks for one; the version in `pyproject.toml` can be released as it is once, if it has no tag.
