# AGENTS.md

This is a MirrorDash module: a panel on the mirror, built with `mirrordash-sdk`.

Rules for AI agents: run `uvx mirrordash-sdk guide` and read it before changing anything. It is always the version of the rules that matches the SDK the module was made with.

Commands:

```bash
uvx mirrordash-sdk check               # tests, validate and ruff, with one summary
uvx mirrordash-sdk screenshot          # card.png: what the card looks like on the mirror
uvx mirrordash-sdk dev-setup -e        # set up a local mirror with this module on it
uvx mirrordash-sdk start               # start it: http://localhost:8000/ (admin password: mirrordash)
uvx mirrordash-sdk release X.Y.Z       # tag and publish a new version
```
