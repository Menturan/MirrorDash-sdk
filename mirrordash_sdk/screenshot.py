"""`mirrordash-sdk screenshot`: a picture of the module's card, so an AI agent (or you) can see it."""
import os
import shutil
import subprocess
import tempfile
import time
import tomllib
import urllib.request
from pathlib import Path

from .manager import DEV_URL

PAGE_SCRIPT = Path(__file__).with_name("screenshot_page.py")
START_TIMEOUT = 60  # seconds the dev mirror gets to answer


def is_answering(url: str) -> bool:
    try:
        urllib.request.urlopen(url, timeout=2).close()
        return True
    except OSError:
        return False


def instance_id(path: Path) -> str:
    """The module's instance id on the dev mirror: its entry point's name (register_module's config key)."""
    entry_points = tomllib.loads((path / "pyproject.toml").read_text(encoding="utf-8"))["project"]["entry-points"]["mirrordash.modules"]
    return next(iter(entry_points))


def start_dev_mirror(path: Path, log) -> subprocess.Popen:
    venv_python = path / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    return subprocess.Popen([str(venv_python), "-m", "mirrordash_core.main"], cwd=path, stdout=log, stderr=subprocess.STDOUT,
                            env={**os.environ, "MIRRORDASH_DEV": "1"})


def stop(server: subprocess.Popen) -> None:
    server.terminate()
    try:
        server.wait(timeout=10)
    except subprocess.TimeoutExpired:
        server.kill()
        server.wait()


def wait_until_answering(server: subprocess.Popen, url: str) -> bool:
    deadline = time.monotonic() + START_TIMEOUT
    while time.monotonic() < deadline and server.poll() is None:
        if is_answering(url):
            return True
        time.sleep(1)
    return False


def take_screenshot(path: Path, out: Path, width: int, height: int) -> bool:
    path = path.resolve()
    card_png = path / out
    screen_png = card_png.with_name(f"{card_png.stem}-screen.png")
    if not shutil.which("uv"):
        print("uv is needed to fetch the headless browser. Install it: https://docs.astral.sh/uv/")
        return False
    own_mirror = not is_answering(DEV_URL)
    if own_mirror and not (path / ".venv").exists():
        print("No .venv here, so there is no local mirror to start. Run `mirrordash-sdk dev-setup -e` first.")
        return False

    print("Making sure Chromium is installed (the first run downloads it, about 150 MB)...")
    if subprocess.run(["uv", "run", "--no-project", "--with", "playwright", "playwright", "install", "chromium"]).returncode != 0:
        print("Could not install Chromium for Playwright.")
        return False

    server = log_file = None
    try:
        if own_mirror:
            log_path = Path(tempfile.mkdtemp(prefix="mirrordash-screenshot-")) / "mirror.log"
            print(f"No mirror answers at {DEV_URL}; starting one (log: {log_path})...")
            log_file = open(log_path, "wb")
            server = start_dev_mirror(path, log_file)
            if not wait_until_answering(server, DEV_URL):
                print(f"The mirror did not answer within {START_TIMEOUT} seconds. End of its log:")
                print("\n".join(log_path.read_text(errors="replace").splitlines()[-30:]))
                return False
        else:
            print(f"Using the mirror already running at {DEV_URL}")
        command = ["uv", "run", "--no-project", "--with", "playwright", "python", str(PAGE_SCRIPT),
                   DEV_URL, instance_id(path), str(card_png), str(screen_png), str(width), str(height)]
        card_ok = subprocess.run(command).returncode == 0
    finally:
        if server:
            stop(server)
        if log_file:
            log_file.close()
    if screen_png.exists():
        print(f"Whole screen: {screen_png}")
    if card_ok:
        print(f"Card: {card_png}")
    else:
        print("The card stayed empty (or the browser failed): check the module's plugin.py, and that the mirror at "
              f"{DEV_URL} is this module's (`mirrordash-sdk start` in this folder).")
    return card_ok
