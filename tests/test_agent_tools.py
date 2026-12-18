"""validate --json, check and screenshot, with no network, browser or real server."""
import json
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from mirrordash_sdk import check, screenshot
from mirrordash_sdk.cli import main


def make_module(runner) -> Path:
    runner.invoke(main, ["create-module", "mirrordash-demo"])
    return Path("mirrordash-demo")


def test_validate_json_ok_and_failing():
    runner = CliRunner()
    with runner.isolated_filesystem():
        module = make_module(runner)
        good = runner.invoke(main, ["validate", str(module), "--json"])
        data = json.loads(good.output)  # only one JSON object on stdout
        assert good.exit_code == 0 and data["ok"] and data["errors"] == []
        assert any("pyproject.toml is valid" in line for line in data["passed"])

        (module / "mirrordash_demo" / "plugin.py").unlink()
        bad = runner.invoke(main, ["validate", str(module), "--json"])
        data = json.loads(bad.output)
        assert bad.exit_code == 1 and not data["ok"]
        assert any("plugin.py not found" in line for line in data["errors"])
        assert set(data) == {"ok", "errors", "warnings", "passed"}


def step(returncode):
    return MagicMock(returncode=returncode)


def test_check_summary_and_exit_code(tmp_path, capsys):
    with patch.object(check.subprocess, "run", side_effect=[step(0), step(0)]), \
            patch.object(check, "validate_module", return_value=True):
        assert check.run_checks(tmp_path) is True
    assert "pytest ✓ / validate ✓ / ruff ✓" in capsys.readouterr().out

    # a failing step doesn't stop the later ones
    with patch.object(check.subprocess, "run", side_effect=[step(1), step(0)]) as run, \
            patch.object(check, "validate_module", return_value=False):
        assert check.run_checks(tmp_path) is False
    out = capsys.readouterr().out
    assert "pytest ✗ / validate ✗ / ruff ✓" in out and "2 checks failed" in out
    assert run.call_count == 2


def test_check_without_uv(tmp_path, capsys):
    with patch.object(check.subprocess, "run", side_effect=FileNotFoundError), \
            patch.object(check, "validate_module", return_value=True):
        assert check.run_checks(tmp_path) is False
    assert "is not installed" in capsys.readouterr().out


def screenshot_module(tmp_path) -> Path:
    (tmp_path / ".venv").mkdir()
    (tmp_path / "pyproject.toml").write_text('[project.entry-points."mirrordash.modules"]\ndemo = "demo.plugin:Demo"\n')
    return tmp_path


def run_screenshot(tmp_path, answering, page_returncode):
    """take_screenshot with the mirror answering or not; returns (result, the started server, calls)."""
    server = MagicMock()
    server.poll.return_value = None
    with patch.object(screenshot.shutil, "which", return_value="/usr/bin/uv"), \
            patch.object(screenshot, "is_answering", return_value=answering), \
            patch.object(screenshot, "start_dev_mirror", return_value=server) as start, \
            patch.object(screenshot, "wait_until_answering", return_value=True), \
            patch.object(screenshot.subprocess, "run", side_effect=[step(0), step(page_returncode)]) as run:
        result = screenshot.take_screenshot(screenshot_module(tmp_path), Path("card.png"), 1080, 1920)
    return result, server, start, run


def test_screenshot_uses_a_running_mirror(tmp_path):
    result, server, start, run = run_screenshot(tmp_path, answering=True, page_returncode=0)
    assert result is True
    start.assert_not_called()
    assert "demo" in run.call_args_list[1].args[0]  # the instance id reaches the page script


def test_screenshot_starts_and_stops_its_own_mirror(tmp_path):
    result, server, start, run = run_screenshot(tmp_path, answering=False, page_returncode=0)
    assert result is True
    start.assert_called_once()
    server.terminate.assert_called_once()


def test_screenshot_stops_its_mirror_when_the_shot_fails(tmp_path):
    result, server, start, run = run_screenshot(tmp_path, answering=False, page_returncode=1)
    assert result is False
    server.terminate.assert_called_once()


def test_screenshot_kills_a_server_that_will_not_stop():
    server = MagicMock()
    server.wait.side_effect = [subprocess.TimeoutExpired("x", 10), None]
    screenshot.stop(server)
    server.kill.assert_called_once()


def test_screenshot_without_venv_says_what_to_do(tmp_path, capsys):
    (tmp_path / "pyproject.toml").write_text("")
    with patch.object(screenshot.shutil, "which", return_value="/usr/bin/uv"), \
            patch.object(screenshot, "is_answering", return_value=False):
        assert screenshot.take_screenshot(tmp_path, Path("card.png"), 1080, 1920) is False
    assert "dev-setup -e" in capsys.readouterr().out
