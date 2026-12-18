import json
import sys

import click
from importlib.resources import files
from pathlib import Path

from .scaffolder import create_module
from .check import run_checks
from .screenshot import take_screenshot
from .validator import validate_json, validate_module
from .release import release_module
from .manager import (
    register_module,
    dev_setup_logic,
    open_when_ready,
    start_server_logic,
)

@click.group()
def main():
    """MirrorDash developer CLI and tools."""
    pass

@main.command("quickstart")
@click.argument("name")
@click.option("--description", "-d", default="A custom module for MirrorDash", help="Module description")
@click.option("--author", "-a", default="MirrorDash Developer", help="Module author name")
@click.option("--agents", is_flag=True, help="Add an AGENTS.md for AI coding agents")
def quickstart_cmd(name, description, author, agents):
    """Create a module, set up a local mirror with it, start it and open it in the browser."""
    target = create_module(name, description, author, agents=agents)
    dev_setup_logic(str(target), editable=True)
    print("\nStarting the mirror; the browser opens when it's up. Stop it with Ctrl+C.")
    open_when_ready()
    start_server_logic(str(target))

@main.command("create-module")
@click.argument("name")
@click.option("--description", "-d", default="A custom module for MirrorDash", help="Module description")
@click.option("--author", "-a", default="MirrorDash Developer", help="Module author name")
@click.option("--icon", "-i", default=None, help="FontAwesome class OR path to a custom SVG file")
@click.option("--agents", is_flag=True, help="Add an AGENTS.md for AI coding agents")
@click.option("--dry-run", is_flag=True, help="Preview generated files without creating them")
def create_module_cmd(name, description, author, icon, agents, dry_run):
    """Create a module with every part a module can have, ready to keep or delete."""
    create_module(name, description, author, icon, dry_run, agents)

@main.command("guide")
def guide_cmd():
    """Print the rules for AI coding agents (MODULE_AGENTS.md of this SDK version)."""
    click.echo((files("mirrordash_sdk") / "MODULE_AGENTS.md").read_text(encoding="utf-8"), nl=False)

@main.command("validate")
@click.argument("path", default=".", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--json", "as_json", is_flag=True, help="Print one JSON object (ok, errors, warnings, passed) instead of text")
def validate_cmd(path, as_json):
    """Validate a module's structure and conformity."""
    if not as_json:
        validate_module(str(path))
        return
    result = validate_json(str(path))
    click.echo(json.dumps(result, ensure_ascii=False))
    sys.exit(0 if result["ok"] else 1)

@main.command("check")
@click.option("--path", "-p", default=".", type=click.Path(exists=True, file_okay=False, path_type=Path), help="The module's folder (default: .)")
def check_cmd(path):
    """Run the module's tests, the validator and ruff; exit 0 only when all three pass."""
    sys.exit(0 if run_checks(path) else 1)

@main.command("screenshot")
@click.option("--path", "-p", default=".", type=click.Path(exists=True, file_okay=False, path_type=Path), help="The module's folder (default: .)")
@click.option("--out", "-o", default="card.png", type=click.Path(dir_okay=False, path_type=Path), help="The card's picture (default: card.png in the module folder); the whole screen goes beside it as <name>-screen.png")
@click.option("--width", default=1080, show_default=True, help="Screen width in pixels")
@click.option("--height", default=1920, show_default=True, help="Screen height in pixels")
def screenshot_cmd(path, out, width, height):
    """Take a picture of the module's card on a local mirror (uses the one running, or starts one)."""
    sys.exit(0 if take_screenshot(path, out, width, height) else 1)

@main.command("release")
@click.argument("version", required=False)
@click.option("--path", "-p", default=".", type=click.Path(exists=True, file_okay=False, path_type=Path), help="The module's folder (default: .)")
@click.option("--dry-run", is_flag=True, help="Show what it would do, change nothing")
@click.option("--notes", help="The release notes, used as is (default: made from the commit subjects)")
@click.option("--notes-file", type=click.Path(exists=True, dir_okay=False, path_type=Path), help="Read the release notes from this file")
def release_cmd(version, path, dry_run, notes, notes_file):
    """Release a new version of the module, e.g. `release 1.0.2`: sets it in pyproject.toml, tags it,
    pushes and makes the GitHub Release that mirrors install from.

    A version ending in aN, bN or rcN (e.g. `release 1.10.0rc1`) is a test version: it becomes a GitHub
    pre-release. Mirrors only offer it when the owner switches on "Test versions" in that module's
    settings (under "Applies to the whole module"). A plain X.Y.Z is a normal release.

    The GitHub Release text is the module's changelog. Without --notes or --notes-file it is made from the
    commit subjects since the last tag, and you choose to keep it or write your own (a script, with no
    terminal, takes the generated notes)."""
    release_module(path, version, dry_run, notes_file.read_text().strip() if notes_file else notes)

@main.command("register")
@click.argument("path", default=".", type=click.Path(exists=True, file_okay=False, path_type=Path))
def register_cmd(path):
    """Install module in editable mode and register in config.json."""
    register_module(str(path))

@main.command("dev-setup")
@click.option("--path", "-p", default=".", type=click.Path(file_okay=False, path_type=Path), help="Target directory for the environment (default: .)")
@click.option("--core-git", help="Install MirrorDash core from a specific Git URL instead of PyPI")
@click.option("--editable", "-e", is_flag=True, help="Automatically install and register the module in editable mode after setup")
def dev_setup_cmd(path: Path, core_git: str, editable: bool):
    """Set up a local development environment (venv + core installation)."""
    dev_setup_logic(str(path), core_git, editable)

@main.command("start")
@click.option("--path", "-p", default=".", type=click.Path(file_okay=False, path_type=Path), help="Project or environment root (default: .)")
def start_cmd(path: Path):
    """Start the MirrorDash application."""
    start_server_logic(str(path))

if __name__ == "__main__":
    main()
