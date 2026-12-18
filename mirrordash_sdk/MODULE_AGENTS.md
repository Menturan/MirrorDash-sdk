# MODULE_AGENTS.md — MirrorDash Module AI Agent Guide

The rules for an AI coding agent that creates, changes or tests a MirrorDash module. Read them before you touch a module. This file holds the rules; [MODULE_GUIDE.md](https://github.com/Menturan/mirrordash-sdk/blob/master/MODULE_GUIDE.md) holds how everything works (the helpers, the settings keywords, the events). "Guide part N" below means that numbered part of it: read the part before you use what it describes.

---

## 0. How to Work With the User

1. **Ask, don't assume.** Before you choose the data source, a default, what happens in an edge case (no data, no network, midnight, an empty list) or anything the user hasn't said, ask a short question with the options and your pick first. One question too many costs less than a module built the wrong way.
2. **Show the look before you build it.** For a new card or a change to how one looks, show a picture first (`uvx mirrordash-sdk screenshot`, or a mockup) and wait for a yes.
3. **Done means tried, and say what wasn't.** Report what you ran and saw, and name what you could not check: `screenshot` uses Chromium on your computer, while the mirror runs WPE WebKit on a Raspberry Pi 3 with little memory, so speed, GPU use and small rendering differences are only known on a real mirror.
4. **The least code that works.** Don't build what wasn't asked for. Reuse what the SDK and the mirror give (`self.fetch_json`, the component library, the settings formats) before you write your own. Many small files with one clear purpose, each one a beginner can read in one sitting. Mark a deliberate shortcut with a `ponytail:` comment that names its limit and the way up. Non-trivial logic gets a test.
5. **Choose libraries on purpose.** Weigh what a library replaces against its upkeep and its cost on the Pi: every instance runs in its own process with its own copy, and a library that has to compile builds on the mirror. Neither add one nor refuse one by reflex.

---

## 1. Environment and Scaffolding

Never build a module by hand. Create it, then delete the parts it doesn't need:

```bash
uvx mirrordash-sdk create-module mirrordash-<name> --description "<description>" --agents
```

`--agents` adds an `AGENTS.md` that points back to these rules; leave it out only if the user doesn't want the file. `uvx mirrordash-sdk guide` prints this file, always the version that matches your SDK. The module comes with every part a module can have, each marked `── <part> ──` in `plugin.py`, `widget.html` and the tests; its README lists each part's settings and texts. Delete a part with its settings, texts and tests, and keep the rest as written.

From the module's folder:

```bash
uvx mirrordash-sdk dev-setup -e    # a local mirror (.venv) with the module on it
uvx mirrordash-sdk start           # http://localhost:8000/, admin password mirrordash; reloads on save
uvx mirrordash-sdk check           # tests, validate and ruff; one summary, exit code 0 only when all pass
uvx mirrordash-sdk screenshot      # card.png (the card) and card-screen.png (the whole mirror); starts a local mirror if none runs
```

`quickstart mirrordash-<name> --agents` does create, `dev-setup -e` and `start` in one go and opens the browser. Run `check` until it passes, and open `card.png` after every change you can see: does the card show what the user asked for, at a glance from two metres? `validate --json` gives the validator's findings as JSON.

### Modules to Learn From

Before you write a part, read how a published module does it (all at `https://github.com/Menturan/<module>`):

| To do this | Read |
|---|---|
| A public JSON API without a key | `mirrordash-krisinformation` (`self.fetch_json`, `preview/fixtures.json`) |
| An API key setting | `mirrordash-weather` (`"format": "password"`, keeps the last good answer) |
| RSS / Atom feeds | `mirrordash-news` (ElementTree, several feeds at once) |
| iCalendar feeds | `mirrordash-calendar` (webcal and https, parallel fetches) |
| A login with OAuth | `mirrordash-now-playing-spotify` (PKCE, no client secret, its own `/login` route) |
| A choice list filled by the module | `mirrordash-tv` (`settings_list_source`), `mirrordash-skolmatsedel` (two lists, the second depends on the first) |
| Settings fields made by the module | `mirrordash-foreground-theme` (`settings_fields_settings`) |
| Its own web address | `mirrordash-heads-up` (`POST /show` in `sources/web.py`) |
| A background loop | `mirrordash-tv` (`run_loop`) |
| Events from other modules or hardware | `mirrordash-foreground-theme` (subscribes to `hardware.motion`), `mirrordash-homeassistant` (publishes shared entities) |
| The smallest module, with a script in the card | `mirrordash-clock` |

---

## 2. Coding Rules

### Fetching and the Event Loop

1. **Fetch with `self.fetch_json` / `self.fetch`** (guide part 5): never write your own HTTP code (`requests`, `httpx`, `urllib`, `aiohttp`); `validate` warns about it. Put API keys in `headers` or the body, never in the URL. Show `data` when there is any and a `.module-message` when `error` is set. Never put the render time in the HTML: identical HTML isn't redrawn, changing HTML is. In tests: `module.fetch_json = AsyncMock(return_value=(data, None))`.
2. **Never block the event loop.** `render()` and a module's own `run_loop` run on the mirror's event loop: no `requests`, `urllib.request.urlopen` or `time.sleep()`. Offload synchronous network or disk reads with `await asyncio.to_thread(sync_func, ...)`.
3. **No loop unless you need one.** A module with `async def render()` and no `run_loop` is shown every `self.interval` seconds and at once after `self.changed.set()`. Write `run_loop` only for your own timing (a ticking clock, a stream, a time of day), sleep there only with `await asyncio.sleep(...)`, and re-raise `asyncio.CancelledError` after any cleanup (`validate` checks for it).
4. **The helpers come after `__init__`.** `self.render_template`, `self.translate`, `self.fetch_json`, `self.fetch`, `self.gpio` and `self.expose` don't exist inside `__init__`; use them from `render` or `run_loop` (guide part 13 lists them all).

### Tests That Involve Time

Fake the clock: one fixed moment for the whole suite (pass `now` into your functions, or patch `datetime`/`time.monotonic` in the test), away from midnight, week, month and daylight-saving changes, and let a test set its own moment when it needs another. Never compute an expectation from the real current time, so a test passes on every day and at every hour.

### Saving Files

The root filesystem is read-only on a mirror: never write next to your code or relative to `__file__`. Use `config["data_dir"]` (kept, backed up) and `config["cache_dir"]` (may be cleared); each instance has its own, and no other folder is writable (guide part 8).

### Data Sources

- **Check the source, don't trust its documentation.** Field names, units and when the data changes are only known from real answers: fetch one, and save a made-up copy of it as the preview's sample. Find out when a feed moves to the next day or week (often midnight UTC, not local time) instead of guessing, and treat "nothing for today" as a failed fetch to try again, not as an empty day.
- **Use what you may use.** Follow the source's terms. If a service refuses an API key, don't dig in its web page's JavaScript for hidden addresses or tokens. A module ships ready-made sources (streams, feeds) only when their terms allow it; others the owner adds as their own source.
- **Modules don't know each other.** Share data under generic names (a reading, a message, an event) that any module can send or hear, not under another module's name: the weather module reads "an outdoor temperature", not "Home Assistant" (guide part 9, *Readings*).
- **Secrets in files are backed up as they are.** A token you save in `config["data_dir"]` (an OAuth refresh token, say) goes into the owner's backups unencrypted. Save only what you must, and say so in the README.

### The Sandbox

Every instance runs in its own process as its own user (guide part 3). So: no `sudo`; no home network except the addresses in `"format": "lan-url"` settings; no GPIO chip (`gpiod`, `gpiozero` and `RPi.GPIO` don't work: ask for pins with `await self.gpio([27], output=True)`); I²C, SPI and sound playback work, a microphone never (stop playing in `on_shown(False)`). A class `router` is served without a login: check a secret yourself. A public event is named `<package>.<what>` and every module can read it, so it never holds a secret. Hardware, video and Home Assistant are guide part 9.

---

## 3. Localization and Globals

Never hardcode a language, a unit or a time zone: read `config["globals"]` (`language`, `timezone`, `time_format`, `temperature_unit`, `distance_unit`, `latitude`, `longitude`; guide part 6) and give `.get` a default, since there is none in a test. Put the module's texts in `translations/` (`en.json` always, other languages beside it; the mirror falls back to English) and read them with `self.translate("key", "default")` in Python or `translations` in a template (guide part 7).

---

## 4. UI Design and Styling

Every module follows the mirror's design system, so all of them look like one calm display. The details are guide part 4; the rules:

- **Component library first.** Start every layout from `http://localhost:8000/design` and copy its markup (`.module-header`, `.display-xl`, `.data-list`, `.stats-grid`, `.module-message`, `.flex-*`, `.text-*` and the rest). No CSS needed for these.
- **No background colour** on the module: it floats on black. For your own CSS use the tokens (`--color-high-contrast`, `--color-standard-gray`, `--color-dimmed-charcoal`), put it in a `<style>` block in the template, and use Lucide icons (`<i data-lucide="cloud-rain"></i>`), never emoji.
- **No fixed pixel widths.** Swedish or German text can be twice as long as English: flex or grid, `min-width: 0`, ellipsis. In the `background` or `foreground` position the card is see-through and `--md-layer-size` is `100%`: size with `var(--md-layer-size, 40vw)`.
- **Avoid motion that never ends** (advised against, not forbidden; the owner decides). An `infinite` animation or a `requestAnimationFrame` loop redraws the whole screen 60 times a second and drops video frames; `validate` warns about both. A module that keeps moving says so in its README and has a setting to turn the motion off or down. Between updates the card stands still.
- **Keep the GPU memory small.** A Pi 3 has a 256 MB GPU pool and the mirror uses most of it. Each full-screen layer (a big animated or `will-change` element, a `background`/`foreground` card) costs a texture of its size, about 8 MB per 1920×1080: keep a module's layers under about 25 MB together. The number of layers costs, not what is drawn inside one: draw many shapes in one layer, never one layer per shape. Too much and the screen's renderer crashes.
- **Scripts run in a shadow DOM.** A template `<script>` gets `root`: query from it and keep timers on it (`clearInterval(root._timer); root._timer = setInterval(...)`). Never use `document.querySelector`, `document.currentScript` (null there) or globals (two instances would share them).

---

## 5. Settings (`config_schema.json`)

`config_schema.json` sits next to `plugin.py`; the core reads it as a file and never imports the module, so a `config_schema` in the class isn't read. Every keyword and format is in guide part 6 (and drawn at `/design#forms`); `validate` warns about unknown ones. The rules:

- **The `type` picks the box, the `format` changes it; never the key's name.** Secrets (keys, tokens, passwords) get `"format": "password"`, an address on the home network `"format": "lan-url"`.
- **Every setting has a title, a one-line `description` (60 characters at most) and a `default`.** The mirror hands the module each default until the owner saves another, so read `config["key"]` and don't repeat the default in code. Anything longer goes in `"help"`.
- **A dropdown is `enum` with `enum_titles`** (the words the owner reads). Settings for one choice only get `show_if`, settings out of the way `group`; prefer both to a nested object.
- **Don't declare what the core already draws:** `instance_name`, `enabled`, `position`, `carousel_group`, `carousel_interval`, `show_in_privacy`, `schedule`, the heading and size settings. To change the default of `show_header`, `heading`, `opacity_percent` or `overflow`, name it with only a `default`. For width, set the top-level `"preferred_width": "28rem"` (only when the module needs one). `max_width`, `max_height`, `z_index` and `opacity` are gone (`validate` fails).
- **Choices from outside the module** are `"type": "object"` with `"format": "list"` or `"search"` and a method `async def settings_list_<key>(self, item)` / `settings_search_<key>(self, item, query)`; boxes only the module can know are `"format": "fields"` with `settings_fields_<key>(self, item)`. Key: a-z, 0-9 and `_`; `raise ValueError("…")` shows its text under the field (guide part 6).
- **The admin page is English only:** titles, descriptions and those errors in English; `translations/` are for the mirror.
- **Say which MirrorDash the module needs:** `"requires_mirrordash": "<version>"` at the top, a plain version like `"0.14"` (not `>=0.14`), the oldest MirrorDash that has every feature the module uses (the list is in guide part 13). The template sets it.
- **Words for the form:** the look setting is `layout` titled "Look"; a secret is titled "API key" or "Access token"; a unit goes in `"unit"`, not the title; no group of one setting.

---

## 6. Checklist for a Module Commit

1. The folder name uses hyphens, the package name underscores (the Hatchling layout `create-module` makes).
2. The `README.md` at the module root has a clear description, step-by-step setup for any API key or token, and a `screenshot.png` at the repository root that it shows. `screenshot`'s `card.png` is a good start.
3. `<package>/preview/` is current: `fixtures.json` and a made-up sample answer for every address `render()` fetches, so the admin page's preview shows real-looking data; `{"answers": {}}` for a module that fetches nothing (guide part 5, *Sample answers for the preview*). No keys, no copied third-party text.
4. `uvx mirrordash-sdk check` passes, and you have looked at `card.png`.
5. Share through GitHub only (guide part 11): commit, then `uvx mirrordash-sdk release X.Y.Z`. A version ending in `aN`, `bN` or `rcN` is a test version. Don't publish modules to PyPI. Commit subjects become the release notes, so write them for mirror owners: `fix(settings): the source is OpenWeatherMap`.
