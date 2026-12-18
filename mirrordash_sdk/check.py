"""`mirrordash-sdk check`: the module's tests, the validator and ruff, each run even if an earlier one failed."""
import subprocess
from pathlib import Path

from .validator import validate_module


def run_command(name: str, command: list[str], path: Path) -> bool:
    """Run a command in the module's folder, its output going straight to the terminal."""
    print(f"\n=== {name}: {' '.join(command)} ===", flush=True)
    try:
        return subprocess.run(command, cwd=path).returncode == 0
    except FileNotFoundError:
        print(f"'{command[0]}' is not installed, so {name} could not run. Install uv: https://docs.astral.sh/uv/")
        return False


def run_checks(path: Path) -> bool:
    """Print every step's output and a summary; True when all passed."""
    results = {"pytest": run_command("pytest", ["uv", "run", "pytest", "-q"], path)}
    print("\n=== validate ===")
    results["validate"] = validate_module(str(path), exit_on_fail=False)
    results["ruff"] = run_command("ruff", ["uvx", "ruff", "check", "."], path)
    print("\n" + " / ".join(f"{name} {'✓' if ok else '✗'}" for name, ok in results.items()))
    failed = list(results.values()).count(False)
    print("All checks passed" if not failed else f"{failed} check{'s' if failed > 1 else ''} failed")
    return not failed
