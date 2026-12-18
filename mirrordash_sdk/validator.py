import ast
import json
import re
import sys
from datetime import date
from pathlib import Path

from mirrordash_sdk.schema_checks import CORE_FIELDS, preferred_width_problem, schema_errors, schema_warnings

MIN_VERSION = re.compile(r"^\d+(\.\d+){0,2}$")  # "0.12": a plain minimum, not a specifier like ">=0.12"
CHOICE_KEY = re.compile(r"^[a-z0-9_]{1,64}$")  # the core's choices.py SETTING_KEY: the method's name is made from it


def choice_setting_problems(properties: dict, plugin_content: str) -> list[str]:
    """What keeps a list, search or fields setting ("format": "list" / "search" / "fields") from working: a key
    the method name can't be made from, a type other than object, or no async settings_<format>_<key> in
    plugin.py. Settings in a list setting's items count too."""
    fields = [(key, prop) for key, prop in properties.items() if isinstance(prop, dict)]
    for prop in list(properties.values()):
        items = prop.get("items") if isinstance(prop, dict) else None
        if isinstance(items, dict) and isinstance(items.get("properties"), dict):
            fields += [(key, sub) for key, sub in items["properties"].items() if isinstance(sub, dict)]
    problems = []
    for key, prop in fields:
        kind = prop.get("format")
        if kind not in ("list", "search", "fields"):
            continue
        if not CHOICE_KEY.match(key):
            problems.append(f'the {kind} setting "{key}" needs a key of a-z, 0-9 and _ only: its method is named from it')
            continue
        if prop.get("type") != "object":
            problems.append(f'the {kind} setting "{key}" needs "type": "object" (it is saved as an object)')
        args = "self, item, query" if kind == "search" else "self, item"
        if not re.search(rf"async\s+def\s+settings_{kind}_{key}\s*\(", plugin_content):
            problems.append(f'the {kind} setting "{key}" needs "async def settings_{kind}_{key}({args})" in plugin.py')
    return problems


def validate_module(path_str: str, exit_on_fail: bool = True) -> bool:
    try:
        import tomllib
    except ImportError:
        print("Error: tomllib is required (Python 3.11+). Please run with Python 3.11 or newer.", file=sys.stderr)
        if exit_on_fail:
            sys.exit(1)
        return False

    path = Path(path_str).resolve()
    print(f"Validating module at: {path}\n")

    pyproject_path = path / "pyproject.toml"
    if not pyproject_path.exists():
        print(f"  [✗] pyproject.toml not found. Is this a Python project directory?", file=sys.stderr)
        if exit_on_fail:
            sys.exit(1)
        return False

    has_errors = False
    has_warnings = False

    # 1. Parse pyproject.toml
    try:
        with open(pyproject_path, "rb") as f:
            pyproject_data = tomllib.load(f)
        print("  [✓] pyproject.toml is valid TOML")
    except Exception as e:
        print(f"  [✗] Failed to parse pyproject.toml: {e}", file=sys.stderr)
        if exit_on_fail:
            sys.exit(1)
        return False

    # Check project name
    proj_name = pyproject_data.get("project", {}).get("name", "")
    if not proj_name:
        print("  [✗] Project name not defined in pyproject.toml")
        has_errors = True
    else:
        if not proj_name.startswith("mirrordash-"):
            print(f"  [!] Warning: Project name '{proj_name}' does not start with 'mirrordash-' prefix.")
            has_warnings = True
        else:
            print(f"  [✓] Project name '{proj_name}' is valid")

    # Check requires-python
    requires_python = pyproject_data.get("project", {}).get("requires-python", "")
    if not requires_python:
        print("  [!] Warning: 'requires-python' is not specified in pyproject.toml.")
        has_warnings = True
    else:
        print(f"  [✓] requires-python is specified: '{requires_python}'")

    # Check entry point
    entry_points = pyproject_data.get("project", {}).get("entry-points", {}).get("mirrordash.modules", {})
    if not entry_points:
        print("  [✗] No entry point registered under [project.entry-points.\"mirrordash.modules\"]")
        has_errors = True
        package_python_name = None
        class_name = None
    else:
        entry_name, entry_val = list(entry_points.items())[0]
        print(f"  [✓] Found entry point: {entry_name} = {entry_val}")
        if ":" not in entry_val:
            print("  [✗] Entry point target must be in format 'package.module:Class'")
            has_errors = True
            package_python_name = None
            class_name = None
        else:
            module_path, class_name = entry_val.split(":", 1)
            package_python_name = module_path.split(".", 1)[0]

    # 2. Check Package Directory
    package_dir = None
    if package_python_name:
        package_dir = path / package_python_name
        if not package_dir.exists() or not package_dir.is_dir():
            print(f"  [✗] Package directory '{package_python_name}' not found under project root.")
            has_errors = True
            package_dir = None
        else:
            print(f"  [✓] Package directory '{package_python_name}' exists")

    if package_dir:
        # Check __init__.py
        init_file = package_dir / "__init__.py"
        if not init_file.exists():
            print("  [✗] __init__.py not found in package directory.")
            has_errors = True
        else:
            print("  [✓] __init__.py exists")

        # Check plugin.py
        plugin_file = package_dir / "plugin.py"
        if not plugin_file.exists():
            print("  [✗] plugin.py not found in package directory.")
            has_errors = True
            plugin_content = ""
        else:
            print("  [✓] plugin.py exists")
            # Read and inspect plugin.py
            with open(plugin_file, "r", encoding="utf-8") as f:
                plugin_content = f.read()

            if class_name and f"class {class_name}" not in plugin_content:
                print(f"  [✗] Entrypoint class '{class_name}' is not defined in plugin.py.")
                has_errors = True
            elif class_name:
                print(f"  [✓] Entrypoint class '{class_name}' exists in plugin.py")

            # Check CancelledError (a module without its own run_loop has nothing to let through)
            if "def run_loop" in plugin_content and "CancelledError" not in plugin_content:
                print("  [✗] plugin.py does not appear to catch and re-raise asyncio.CancelledError.")
                print("      Every MirrorDash module run_loop must handle CancelledError cleanly (MODULE_AGENTS.md, Fetching and the Event Loop).")
                has_errors = True
            elif "def run_loop" in plugin_content:
                print("  [✓] plugin.py references CancelledError (clean shutdown support)")

        # The admin page's preview: sample answers in preview/fixtures.json, each file beside it
        fixtures_file = package_dir / "preview" / "fixtures.json"
        if fixtures_file.exists():
            try:
                fixtures = json.loads(fixtures_file.read_text(encoding="utf-8"))
                answers = fixtures.get("answers")
                if not isinstance(answers, dict):
                    raise ValueError('it needs "answers": {"<host + path pattern>": "<file in preview/>"}')
                if "captured" in fixtures:
                    date.fromisoformat(fixtures["captured"])
                missing = [name for name in answers.values()
                           if not isinstance(name, str) or "/" in name or name.startswith(".")
                           or not (package_dir / "preview" / name).is_file()]
                if missing:
                    print(f"  [✗] preview/fixtures.json names files that aren't in preview/: {missing}")
                    has_errors = True
                else:
                    print(f"  [✓] preview/fixtures.json has {len(answers)} sample answer(s) for the admin page's preview")
            except (ValueError, TypeError, AttributeError) as fe:
                print(f"  [✗] preview/fixtures.json is invalid: {fe}")
                has_errors = True
        else:
            print("  [!] Warning: no preview/fixtures.json: the admin page previews this module only as the mirror shows it now.")
            has_warnings = True

        # Check config_schema.json or plugin.py config_schema attribute
        schema_file = package_dir / "config_schema.json"
        has_schema = False
        schema_data = None
        if schema_file.exists():
            try:
                with open(schema_file, "r", encoding="utf-8") as sf:
                    schema_data = json.load(sf)
                print("  [✓] config_schema.json exists and is valid JSON")
                has_schema = True
            except Exception as se:
                print(f"  [✗] config_schema.json exists but is invalid JSON: {se}")
                has_errors = True
        else:
            # Check plugin.py
            if (package_dir / "plugin.py").exists() and f"config_schema" in plugin_content:
                print("  [✓] Inline config_schema attribute detected in plugin.py")
                has_schema = True
            else:
                print("  [!] Warning: No config_schema.json or inline config_schema attribute found.")
                print("      The module will only get the standard settings (enabled, position, …).")
                has_warnings = True

        # The oldest MirrorDash the module needs (the mirror refuses an install or update on an older one)
        if isinstance(schema_data, dict) and "requires_mirrordash" in schema_data:
            minimum = schema_data["requires_mirrordash"]
            if isinstance(minimum, str) and MIN_VERSION.match(minimum):
                print(f"  [✓] requires_mirrordash: MirrorDash {minimum} or newer")
            else:
                print(f'  [✗] "requires_mirrordash" must be a version like "0.12" (the oldest MirrorDash that works), not {minimum!r}')
                has_errors = True

        # The width the module wants on an Auto card (the owner's % always wins)
        if isinstance(schema_data, dict) and "preferred_width" in schema_data:
            if problem := preferred_width_problem(schema_data["preferred_width"]):
                print(f"  [✗] {problem}")
                has_errors = True
            else:
                print(f"  [✓] preferred_width: {schema_data['preferred_width']}")

        # Validate schema details if config_schema.json is present
        if schema_data:
            properties = schema_data.get("properties", {})
            # The core adds these to every module's settings form; a module redeclaring them is ignored
            redeclared = [p for p in CORE_FIELDS if p in properties]
            if redeclared:
                print(f"  [!] Warning: config_schema declares settings the core already provides: {redeclared}")
                print("      Remove them; the admin form ignores them and uses the core's own fields.")
                has_warnings = True
            else:
                print("  [✓] config_schema leaves the standard settings (enabled, position, …) to the core")
            # A key typed into the admin page shows in plain text unless the field says it's a password
            secret_words = ("key", "token", "secret", "password")
            unmasked = [name for name, prop in properties.items()
                        if any(word in name.lower() for word in secret_words)
                        and isinstance(prop, dict) and prop.get("format") != "password"]
            if unmasked:
                print(f"  [!] Warning: these settings look secret but show in plain text: {unmasked}")
                print('      Add "format": "password" to each so the admin page hides what is typed.')
                has_warnings = True
            if setting_errors := schema_errors(properties):
                print("  [✗] config_schema.json settings that break:")
                for line in setting_errors:
                    print(f"      {line}")
                has_errors = True
            # Misspelt keywords and formats, enums without words, defaults missing, show_if naming nothing
            if setting_warnings := schema_warnings(properties):
                print("  [!] Warning: config_schema.json settings to fix:")
                for line in setting_warnings:
                    print(f"      {line}")
                has_warnings = True
            else:
                print("  [✓] config_schema.json settings use only keywords and formats the admin page knows")
            # What the module shows in Home Assistant (MQTT): read by the core's own rules, which leave out
            # what they don't take (MirrorDash 0.10.0 or newer)
            exposes = schema_data.get("exposes")
            if exposes is not None:
                try:
                    from mirrordash_core.features.mqtt.bridge import declarations
                except ImportError:
                    declarations = None
                if not isinstance(exposes, dict):
                    print('  [✗] "exposes" must be an object: {"name": {"type": "sensor"}, …}')
                    has_errors = True
                elif declarations:
                    taken = declarations(schema_data)
                    if dropped := sorted(set(exposes) - set(taken)):
                        print(f"  [!] Warning: the mirror leaves these out of \"exposes\": {dropped}")
                        print("      Check the name (letters, digits, - and _), the type and its options (MODULE_GUIDE part 9).")
                        has_warnings = True
                    controlled = [n for n, e in taken.items() if e["control"]]
                    if controlled and "on_control" not in plugin_content:
                        print(f"  [!] Warning: {controlled} can be controlled, but plugin.py has no on_control(name, value)")
                        has_warnings = True
                    if taken and not dropped:
                        print(f"  [✓] exposes {len(taken)} entit{'y' if len(taken) == 1 else 'ies'} to Home Assistant")
            # List and search settings (MirrorDash 0.13) and fields settings (0.19): settings_list_<key> / settings_search_<key> / settings_fields_<key>
            choice_problems = choice_setting_problems(properties, plugin_content)
            for problem in choice_problems:
                print(f"  [✗] {problem}")
            has_errors = has_errors or bool(choice_problems)

        # Check templates/widget.html
        templates_dir = package_dir / "templates"
        if not templates_dir.exists() or not templates_dir.is_dir():
            print("  [!] Warning: 'templates' directory not found.")
            has_warnings = True
        else:
            html_files = list(templates_dir.glob("*.html"))
            if not html_files:
                print("  [✗] No HTML template files (*.html) found in templates directory.")
                has_errors = True
            else:
                print(f"  [✓] Templates folder contains {len(html_files)} template(s): {[f.name for f in html_files]}")
                for html_file in html_files:
                    with open(html_file, "r", encoding="utf-8") as hf:
                        h_content = hf.read()
                    if "show_header" not in h_content:
                        print(f"  [!] Warning: Template {html_file.name} does not reference 'show_header' context variable.")
                        has_warnings = True

        # Check translations/en.json
        translations_dir = package_dir / "translations"
        if not translations_dir.exists() or not translations_dir.is_dir():
            print("  [!] Warning: 'translations' directory not found.")
            has_warnings = True
        else:
            en_json = translations_dir / "en.json"
            if not en_json.exists():
                print("  [✗] English fallback translation file (translations/en.json) not found.")
                has_errors = True
            else:
                try:
                    with open(en_json, "r", encoding="utf-8") as tf:
                        json.load(tf)
                    print("  [✓] Fallback translation file translations/en.json is valid JSON")
                except Exception as te:
                    print(f"  [✗] translations/en.json is invalid JSON: {te}")
                    has_errors = True

        # An own HTTP client misses what self.fetch gives: sleeping while the screen is off, the last answer offline
        # ponytail: a plain import list; an import through a helper package or importlib slips past
        http_clients = ("requests", "httpx", "aiohttp", "urllib.request", "urllib3", "http.client", "pycurl", "websockets")
        own_fetching = []
        for py_file in sorted(package_dir.rglob("*.py")):
            if "tests" in py_file.relative_to(package_dir).parts:
                continue
            try:
                tree = ast.parse(py_file.read_text(encoding="utf-8"))
            except (SyntaxError, UnicodeDecodeError):
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
                else:
                    continue
                hit = next((n for n in names if any(n == c or n.startswith(c + ".") for c in http_clients)), None)
                if hit:
                    own_fetching.append(f"{py_file.relative_to(path)}:{node.lineno} ({hit})")
        if own_fetching:
            print(f"  [!] Warning: the module fetches data with its own HTTP client: {', '.join(own_fetching)}")
            print("      Use self.fetch_json / self.fetch instead. Your own client doesn't pause while the screen is off")
            print("      (it keeps calling the API at night) and has no offline fallback.")
            has_warnings = True
        else:
            print("  [✓] Fetches data through self.fetch / self.fetch_json")

        # A never-ending animation redraws the whole screen 60 times a second, all day: a Pi 3 runs warm on it
        # ponytail: a text search per line; an animation built from a string in JS, or split over lines, slips past
        # steps() redraws only when the value changes: a smooth scroll of one pixel per step costs about a quarter
        # (measured on a Pi 3, core ARCHITECTURE #37), so it gets the mild warning
        never_ending = re.compile(r"animation[^;{}]*\binfinite\b|requestAnimationFrame")
        endless, stepped = [], []
        for web_file in sorted(package_dir.rglob("*")):
            if web_file.suffix not in (".html", ".css", ".js") or "tests" in web_file.relative_to(package_dir).parts:
                continue
            for lineno, line in enumerate(web_file.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if never_ending.search(line):
                    where = f"{web_file.relative_to(path)}:{lineno}"
                    (stepped if "steps(" in line and "requestAnimationFrame" not in line else endless).append(where)
        if endless:
            print(f"  [!] WARNING — NEVER-ENDING ANIMATION: {', '.join(endless)}")
            print("      An infinite CSS animation or a requestAnimationFrame loop makes the mirror redraw the whole")
            print("      screen 60 times a second, day and night: the Raspberry Pi runs hot and uses more power.")
            print("      Let the card stand still between updates: step with setInterval and a short transition")
            print("      (a ticker that moves one item every few seconds), or show motion only while something loads.")
            print("      A requestAnimationFrame loop also drops video frames while a video plays. If the motion must")
            print("      stay, say so in your README and give the owner a setting to turn it off.")
            has_warnings = True
        if stepped:
            print(f"  [!] Warning: never-ending animation with steps(): {', '.join(stepped)}")
            print("      It redraws only on each step, about a quarter of a smooth one at one pixel per step, but")
            print("      never stops. Stepping one item every few seconds (setInterval and a short transition) costs less.")
            has_warnings = True
        if not endless and not stepped:
            print("  [✓] No never-ending animations (the card stands still between updates)")

    # 3. Check README.md and screenshot.png
    readme_file = path / "README.md"
    if not readme_file.exists():
        print("  [✗] README.md not found in module directory.")
        has_errors = True
    else:
        print("  [✓] README.md exists")
        with open(readme_file, "r", encoding="utf-8") as rf:
            readme_content = rf.read()
        if "screenshot.png" not in readme_content:
            print("  [!] Warning: README.md does not reference 'screenshot.png'.")
            has_warnings = True
        else:
            print("  [✓] README.md references screenshot.png")

    screenshot_file = path / "screenshot.png"
    if not screenshot_file.exists():
        print("  [!] Warning: screenshot.png not found in module directory.")
        print("      Add a picture of the module named screenshot.png; your README shows it on GitHub.")
        has_warnings = True
    else:
        print("  [✓] screenshot.png exists")

    # Conclusion
    print("\nValidation Complete:")
    if has_errors:
        print("  STATUS: FAIL (Fix errors before distributing / enabling)")
        if exit_on_fail:
            sys.exit(1)
        return False
    elif has_warnings:
        print("  STATUS: PASS WITH WARNINGS (Ready, but clean up warnings for best practice)")
    else:
        print("  STATUS: PASS (100% MirrorDash Compliant)")
    return True


def validate_json(path_str: str) -> dict:
    """Run validate_module and return what it printed as {"ok", "errors", "warnings", "passed"}.
    ponytail: reads the "[✓]/[✗]/[!]" lines back, so the text and the JSON can't drift apart; a line indented
    further belongs to the entry above it. Upgrade path: make validate_module collect results itself."""
    import contextlib
    import io

    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        ok = validate_module(path_str, exit_on_fail=False)
    found = {"[✓]": [], "[✗]": [], "[!]": []}
    last = None
    for line in out.getvalue().splitlines():
        if line.startswith("  [") and line[2:5] in found:
            last = found[line[2:5]]
            last.append(line[6:].strip())
        elif line.startswith("      ") and last:
            last[-1] += "\n" + line.strip()
        else:
            last = None
    return {"ok": ok, "errors": found["[✗]"], "warnings": found["[!]"], "passed": found["[✓]"]}
