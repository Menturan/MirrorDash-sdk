# Build a MirrorDash module

A **module** is one small panel on the mirror: the time, the weather, your calendar. You write it in
Python and HTML. Python decides *what* to show (for example, fetches the weather), and a small HTML file
decides *how* it looks.

This guide takes you from nothing to a finished module you can share. Part 1 and 2 are a hands-on
tutorial; the rest is reference you can come back to.

**You need:** basic Python (functions, classes, dictionaries), a terminal, and
[uv](https://docs.astral.sh/uv/getting-started/installation/) (a tool that installs Python packages).
For sharing your module at the end, you also need a GitHub account. Words in *italics* are explained in
[Words used in this guide](#words-used-in-this-guide) at the end.

## Contents

1. [Your first module (5 minutes)](#1-your-first-module-5-minutes)
2. [Tutorial: show the weather outside](#2-tutorial-show-the-weather-outside)
3. [How a module works](#3-how-a-module-works)
4. [Design: the component library](#4-design-the-component-library)
5. [Fetching data](#5-fetching-data)
6. [Settings](#6-settings)
7. [Translations](#7-translations)
8. [Saving files](#8-saving-files)
9. [Hardware, video, web addresses and Home Assistant](#9-hardware-video-web-addresses-and-home-assistant)
10. [Testing](#10-testing)
11. [Sharing your module](#11-sharing-your-module)
12. [Troubleshooting](#12-troubleshooting)
13. [Reference: what the mirror gives your module](#13-reference-what-the-mirror-gives-your-module)
14. [Words used in this guide](#words-used-in-this-guide)

---

## 1. Your first module (5 minutes)

Open a terminal in the folder where you keep your projects and run:

```bash
uvx mirrordash-sdk quickstart mirrordash-outside
```

This one command:

1. creates the folder `mirrordash-outside` with a working module in it,
2. sets up a small MirrorDash mirror on your computer (in `mirrordash-outside/.venv`),
3. adds your module to that mirror,
4. starts the mirror and opens it in your browser at `http://localhost:8000/`.

**You should see:** a panel with the title **OUTSIDE**, a big **21**, the rows **Min 18** and **Max 24**,
and the line *"Example data. Add an API key in the module's settings."* That is your module, showing
example data.

Good to know:

- **Stop the mirror** with `Ctrl+C` in the terminal. **Start it again** from the module's folder:
  ```bash
  cd mirrordash-outside
  uvx mirrordash-sdk start
  ```
- **Changes show up by themselves.** While the mirror runs, save a file in the module and the mirror
  restarts and shows the change after a few seconds. You don't need to reload the browser.
- **The admin page** of your local mirror is at `http://localhost:8000/admin`, password `mirrordash`.
  That's where users change your module's settings.
- **The component library** is at `http://localhost:8000/design`: every building block you can use for
  the look, with code to copy. More in [part 4](#4-design-the-component-library).
- **Every part a module can have is already in it**, marked `── <part> ──` in `plugin.py`, `widget.html`
  and the tests: settings, fetching, saving files, its own web address, messages, GPIO pins and more. The
  module's `README.md` lists each part's settings and texts. Delete what you don't need; the tutorial
  below starts over from a small `plugin.py` instead.

---

## 2. Tutorial: show the weather outside

In six small steps you turn the example into a real module that shows the temperature, wind and humidity
outside. Keep the mirror running (part 1) and the browser open next to your editor. After each step,
save and look at the browser.

The files you will change are in `mirrordash-outside/mirrordash_outside/`.

### Step 1: Change the title

Open `mirrordash_outside/translations/en.json`. It holds the texts your module shows, in English. Change
the title:

```json
"title": "Outside",
```

(Leave the other lines as they are.)

**You should see:** nothing new yet, the title was already "Outside". Try `"Weather outside"` instead,
save, and watch the title change. Then change it back to `"Outside"`.

### Step 2: Fetch real data

The example data comes from `plugin.py`. Now it should fetch real weather from
[Open-Meteo](https://open-meteo.com), a free weather service that needs no API key. Replace everything
in `mirrordash_outside/plugin.py` with:

```python
# Open-Meteo: free weather data, no API key needed (https://open-meteo.com)
URL = "https://api.open-meteo.com/v1/forecast"


def parse(data: dict, show_wind: bool) -> dict:
    """Pick what to show from Open-Meteo's answer: one big value and a few rows."""
    now = data["current"]
    rows = [("Humidity", f"{now['relative_humidity_2m']} %")]
    if show_wind:
        rows.insert(0, ("Wind", f"{now['wind_speed_10m']} km/h"))
    return {"value": f"{round(now['temperature_2m'])}°", "rows": rows}


class OutsideModule:
    def __init__(self, config):
        self.config = config
        self.name = "mirrordash_outside"
        self.interval = config["interval"]  # the schema's default until the owner saves another (part 6)
        self.show_wind = config.get("show_wind", True)  # not in the schema until step 4, so .get with a default
        # Where the mirror is: set once for the whole mirror, under Settings in the admin page
        self.latitude = config.get("globals", {}).get("latitude", 59.33)
        self.longitude = config.get("globals", {}).get("longitude", 18.07)

    async def render(self) -> str:
        data, error = await self.fetch_json(URL, params={
            "latitude": self.latitude,
            "longitude": self.longitude,
            "current": "temperature_2m,wind_speed_10m,relative_humidity_2m",
        })
        message = self.translate("fetch_failed", "Couldn't update.") if error else None
        shown = parse(data, self.show_wind) if data else None
        return self.render_template("widget.html", data=shown, message=message, icon="cloud-off")
```

What it does, from the bottom up:

- `render()` asks Open-Meteo for the current weather with `self.fetch_json` (a helper the mirror gives
  every module, see [part 5](#5-fetching-data)), turns the answer into what to show with `parse()`, and
  fills in `templates/widget.html` with it.
- There is no loop to write: the mirror calls `render()`, shows what it returns, waits `interval` seconds
  (600 = 10 minutes) and starts over. If `render()` fails, the error is logged and it's tried again at the
  next round.
- If `render()` returns an empty string, the card is hidden entirely (no box, no gap between the other
  cards) until it next returns content: that is how a module says it has nothing to show right now.
- `__init__()` reads the module's settings from `config`. The mirror's own location (latitude and
  longitude) comes from the mirror's global settings.

The example also had a setting for an API key, which this module doesn't need. Replace everything in
`mirrordash_outside/config_schema.json` with:

```json
{
  "title": "Outside",
  "description": "The weather outside, right now.",
  "type": "object",
  "properties": {
    "interval": {
      "type": "integer",
      "default": 600,
      "title": "Update interval",
      "unit": "s",
      "description": "Time between updates."
    }
  }
}
```

**You should see:** the real temperature outside (in Stockholm, the default location), with
**Wind** and **Humidity** below it. The example-data line is gone.

### Step 3: Change the look with the component library

The rows are a *data list*. Let's show wind and humidity side by side instead, as a *stats grid*:

1. Open `http://localhost:8000/design` and scroll to **Extended Layout Elements → Stats Grid**. That's
   the look we want.
2. Its code shows the pattern: a `stats-grid` with one `stats-grid__item` per value.

Replace everything in `mirrordash_outside/templates/widget.html` with:

```html
<div class="flex-column">
    {% if show_header %}
    <h2 class="module-header">{{ heading or translations.get("title", "Outside") }}</h2>
    {% endif %}
    {% if data %}
    <span class="display-lg">{{ data.value }}</span>
    <div class="stats-grid">
        {% for label, value in data.rows %}
        <div class="stats-grid__item">
            <span class="stats-grid__value">{{ value }}</span>
            <span class="stats-grid__label">{{ label }}</span>
        </div>
        {% endfor %}
    </div>
    {% endif %}
    {% if message %}
    <div class="module-message"><i data-lucide="{{ icon }}"></i><span>{{ message }}</span></div>
    {% endif %}
</div>
```

The `{{ ... }}` and `{% ... %}` parts are *Jinja*: `{{ data.value }}` puts in a value from Python, and
`{% if %}` / `{% for %}` show parts only when needed or once per row.

**You should see:** the temperature, and wind and humidity next to each other underneath.

### Step 4: Add a setting

Users should be able to turn the wind off. Settings are described in `config_schema.json`; the admin
page builds a form from it. Add a `show_wind` setting: replace everything in
`mirrordash_outside/config_schema.json` with:

```json
{
  "title": "Outside",
  "description": "The weather outside, right now.",
  "type": "object",
  "properties": {
    "show_wind": {
      "type": "boolean",
      "default": true,
      "title": "Show wind",
      "description": "Show the wind speed."
    },
    "interval": {
      "type": "integer",
      "default": 600,
      "title": "Update interval",
      "unit": "s",
      "description": "Time between updates."
    }
  }
}
```

`plugin.py` already reads it: `self.show_wind = config.get("show_wind", True)`. Now that the schema has it,
`config["show_wind"]` does too: the mirror hands your module each setting's default until one is saved.

Now try it as a user would:

1. Open `http://localhost:8000/admin` and log in with `mirrordash`.
2. Open **Modules**, find **Outside** and press **Settings**.
3. Turn **Show wind** off, then press **Save changes** at the bottom.

**You should see:** the mirror shows only the humidity. Turn it on again and the wind comes back.

### Step 5: Run the tests

Tests check that your module still works after a change, without starting the mirror. Replace everything
in `tests/test_plugin.py` (in the module's main folder, next to `pyproject.toml`) with:

```python
from unittest.mock import AsyncMock, MagicMock

import pytest

from mirrordash_outside.plugin import OutsideModule, parse

ANSWER = {"current": {"temperature_2m": 13.8, "wind_speed_10m": 14.8, "relative_humidity_2m": 79}}


def make_module(**settings):
    """The module as the mirror sets it up, with the mirror's helpers replaced by fakes."""
    module = OutsideModule({"interval": 600, **settings})  # the mirror hands the schema's defaults
    module.render_template = MagicMock(side_effect=lambda name, **context: context)  # returns what the template gets
    module.translate = lambda key, default=None: default
    module.fetch_json = AsyncMock(return_value=(ANSWER, None))
    return module


def test_parse_rounds_the_temperature_and_can_leave_out_the_wind():
    assert parse(ANSWER, show_wind=True) == {"value": "14°", "rows": [("Wind", "14.8 km/h"), ("Humidity", "79 %")]}
    assert parse(ANSWER, show_wind=False)["rows"] == [("Humidity", "79 %")]


@pytest.mark.asyncio
async def test_shows_the_weather():
    shown = await make_module().render()
    assert shown["data"]["value"] == "14°"
    assert shown["message"] is None


@pytest.mark.asyncio
async def test_says_so_when_it_cant_update():
    module = make_module()
    module.fetch_json.return_value = (None, "offline")
    shown = await module.render()
    assert shown["data"] is None
    assert shown["message"] == "Couldn't update."
```

Then, in the module's folder:

```bash
uv run pytest
```

**You should see:** `3 passed`. Break something on purpose (for example, change `round(` to `int(` in
`parse()`), run the tests again and see one fail. Change it back.

### Step 6: Share it

Check the module, then follow [part 11](#11-sharing-your-module) to put it on GitHub:

```bash
uvx mirrordash-sdk validate .
```

**You should see:** `STATUS: PASS WITH WARNINGS`. The only warning is the missing `screenshot.png`; take
a screenshot of your module in the browser (or run `uvx mirrordash-sdk screenshot`) and save it as
`screenshot.png` in the module's folder.

You've built a real module. The rest of this guide explains each part in more detail.

---

## 3. How a module works

A module made with `create-module` or `quickstart` looks like this:

```
mirrordash-outside/                  the module's folder (and later its GitHub repository)
├── pyproject.toml                   name, version, and how the mirror finds the module
├── README.md                        what it does and how to set it up, for users
├── mirrordash_outside/              the module's code
│   ├── plugin.py                    Python: what to show, and when
│   ├── templates/widget.html        HTML: how it looks
│   ├── config_schema.json           its settings in the admin page
│   ├── translations/en.json         its texts (sv.json etc. for other languages)
│   └── icon.svg                     its icon in the admin page
└── tests/test_plugin.py             its tests
```

**What happens when the mirror starts:**

1. The mirror finds your module through the *entry point* in `pyproject.toml` (`create-module` writes it
   for you).
2. It creates your class: `OutsideModule(config)`. `config` holds the module's settings.
3. It gives the object its helpers (`self.render_template`, `self.translate`, `self.fetch_json`, and more:
   [part 13](#13-reference-what-the-mirror-gives-your-module)). They don't exist yet inside `__init__`, so use
   them from `render`.
4. It calls `await render()` and shows the HTML it returns, then again every `interval` seconds, and at
   once when something calls `self.changed.set()` (a button, a value sent to the module).

**Your own loop:** a module that keeps its own time (a clock that ticks, a stream, a time of day) writes
`async def run_loop(self, broadcast_func)` instead. The mirror then runs only that, as long as the mirror
does; it sends HTML with `await broadcast_func(self.name, html)`.

**`async` and `await`:** the mirror runs all modules at the same time. `async def` marks a function that
can wait without blocking the others, and `await` is where it waits: for data (`await self.fetch_json(...)`),
for the screen (`await broadcast_func(...)`) or for time (`await asyncio.sleep(...)`). Never use
`time.sleep()` or `requests`: they block the whole mirror.

**When your module stops and starts again:**

- When the user changes one of your module's settings, the mirror stops your module and creates it again
  with the new settings. That's why you read settings in `__init__`. Moving it on the screen restarts
  nothing.
- With your own `run_loop`: if it crashes, the mirror logs the error and starts it again after 5 seconds,
  then 10, 20 and so on, at most every 5 minutes. Catch errors inside the loop so one bad answer doesn't
  stop the module. When the mirror stops, `run_loop` gets an `asyncio.CancelledError`. Let it through with
  `except asyncio.CancelledError: raise` (`mirrordash-sdk validate` checks for it).

**Where your module runs:** apart from MirrorDash, in a sandbox: each copy of your module in a process of
its own, as a user of its own. On a mirror that means:

- It reaches the **internet**, but not the mirror's own pages and not devices on the **home network**,
  except the addresses the owner typed in a setting marked `"format": "lan-url"` (see [part 6](#6-settings)).
- It writes only in its `data_dir` and `cache_dir` ([part 8](#8-saving-files)). It can't read MirrorDash's
  settings, passwords or logins, nor another module's settings or files, and it has no `sudo`.
- It can use **I²C and SPI**, and the free **GPIO** pins it asks the mirror for with `self.gpio` (see
  [part 9](#9-hardware-video-web-addresses-and-home-assistant)), and it can **play sound**, but not use the
  camera or a microphone.
- The mirror never runs your code to show the admin page: it reads `config_schema.json`, `icon.svg` and
  `translations/` as files. A schema written in the Python class isn't read.

---

## 4. Design: the component library

**Start every design at `http://localhost:8000/design`** (while your local mirror runs). It's the
mirror's component library: every building block, how it looks, and the HTML to copy. Everything there
works in your module, except the parts marked *"The mirror's own UI"*.

How to use it:

1. Find a component that looks like what you want to show.
2. Press **Copy** and paste the code into `templates/widget.html`.
3. Replace the example texts with your values: `{{ data.value }}`, or `{% for %}` for one row per item.

The most useful components:

| Component | Use it for |
| :--- | :--- |
| `module-header` | The module's title, at the top. Write `{% if show_header %}<h2 class="module-header">{{ heading or translations.title }}</h2>{% endif %}`: the core draws the "Show heading" and "Heading text" settings, the owner's text wins over your title. |
| `display-xl`, `display-lg` | One big number: a time, a temperature. |
| `data-list` | Rows with a label on the left and a value on the right. Can show up/down values in color. |
| `stats-grid` | Two or three values side by side, each with a small label. |
| `forecast-grid` | Days in a row, each with a name, an icon and a value (a weather forecast). |
| `agenda-list` | Things that happen on a date: calendar events, deliveries. |
| `gauge-bar` | How full something is, as a bar: a battery, a download. |
| `alert-callout` | A warning that must stand out. |
| `status-indicator` | A small green or red dot: online or not. |
| `module-message` | A quiet line with an icon: "Couldn't update", "Nothing today", "Add an API key". |
| `flex-row`, `flex-column`, `flex-row-between` | Putting things next to or under each other. |
| `text-primary`, `text-secondary`, `text-dimmed` | White, gray and dark gray text. |

**Icons:** find one at [lucide.dev/icons](https://lucide.dev/icons) and use its name:
`<i data-lucide="cloud-rain"></i>`. The mirror draws it.

**Rules for the mirror's look** (the component library already follows them):

- **No background color** on your module: it floats on the black mirror.
- **Full-screen modules** (a photo behind everything, snow in front): the owner can put a module in the
  `background` or `foreground` position. There the card is see-through and fills
  the screen edge to edge. Your CSS can't see where its card sits, so the mirror tells it: a card there has
  `--md-layer-size: 100%`. Size your content with it, and its box size as the fallback:
  `width: var(--md-layer-size, 40vw); height: var(--md-layer-size, auto)` fills the screen in a layer and
  is a box anywhere else. Let the owner choose how bright it is and how much moves; the foreground never
  gets clicks.
- **No fixed widths** like `width: 150px` on text: Swedish or German words are often longer than English.
- **Avoid motion that never ends.** It isn't forbidden, but it's strongly advised against: an
  `infinite` CSS animation or a `requestAnimationFrame` loop makes the mirror redraw the whole screen
  60 times a second, day and night, and the Raspberry Pi runs hot. It also costs video: while a video
  plays the mirror pauses your CSS animations, but not your own JavaScript, and every redraw a script
  causes drops a frame of the video. Best, your card stands still between updates. A ticker steps
  instead: `setInterval` every few seconds and a short `transition`. Motion is fine while something
  loads, if it stops. `mirrordash-sdk validate` warns.
  If it really must keep moving (falling snow, a smooth scroll): `steps()` with one whole pixel per
  step, no `mask-image` and `will-change: transform` draws only when it moves, about a quarter of the
  cost (validate warns mildly). Say so in your README and give the owner a setting to turn the motion
  off or down: it's their mirror and their choice.
- **Keep the GPU memory small.** A Pi 3 has a 256 MB GPU pool and the mirror uses most of it. Each
  full-screen layer (a big animated or `will-change` element, a `background` or `foreground` card) costs a
  texture of its size, about 8 MB per 1920×1080: keep a module's layers under about 25 MB together. The
  number of layers costs, not what is drawn inside one: draw many shapes in one layer, never one layer per
  shape. Too much and the screen's renderer crashes.
- The mirror's browser is **WebKit** (like Safari), not Chrome. Plain HTML, CSS and JavaScript work; avoid
  brand-new or Chrome-only features.

**When the library isn't enough:** add a `<style>` block to `widget.html`. Your styles only affect your
module, because each module lives in its own *shadow DOM*: styles from outside don't get in, and yours
don't get out. Use the mirror's colors through its variables, for example
`color: var(--color-high-contrast)` (white), `var(--color-standard-gray)` (gray) or
`var(--color-dimmed-charcoal)` (dark gray).

**JavaScript:** a `<script>` in `widget.html` gets a variable `root`: your module's own part of the page.
Find your elements with `root.querySelector(...)`, not `document.querySelector(...)` (which can't see
inside your module). The script runs again each time you broadcast new HTML, so keep timers on `root`:

```html
<div class="display-xl clock"></div>
<script>
  const el = root.querySelector('.clock');
  clearInterval(root._timer);  // stop the timer from the previous update
  root._timer = setInterval(() => { el.textContent = new Date().toLocaleTimeString(); }, 1000);
</script>
```

Scripts run only in `<script>` tags, never in `onclick=`-style attributes. On a mirror they run only if the
owner allows them for your module: a script can read what the other modules show, so the admin page asks
(*Run its scripts on the mirror* in the module's settings). While you develop, they always run. Make your
card read well without them, or say in your README why it needs them.

---

## 5. Fetching data

Fetch everything through the mirror's two helpers, never with your own HTTP client (`requests`, `httpx`,
`urllib`, …). They have a timeout, don't block the mirror, pause while the screen is off, and remember the
last good answer, so the module keeps showing data when the internet is gone, even after a restart.
`mirrordash-sdk validate` warns about an own HTTP client.

What the answer is decides which one:

| The answer is | Use | `data` is |
| :--- | :--- | :--- |
| JSON | `await self.fetch_json(url, ...)` | the parsed JSON (dict or list) |
| Anything else: RSS, ICS, XML, text | `await self.fetch(url, ...)` | bytes (`data.decode()` for text) |

```python
data, error = await self.fetch_json(
    "https://api.example.com/v1/current",
    headers={"Authorization": f"Bearer {self.config['api_key']}"},  # an API key goes in a header
    params={"q": "Stockholm"},                                       # becomes ?q=Stockholm
    timeout=10,
)
```

Both take the same arguments, with the same names as in `requests`:

| Argument | What it does |
| :--- | :--- |
| `headers={...}` | Extra headers, such as an API key. |
| `params={...}` | Added to the URL: `params={"q": "Stockholm"}` becomes `?q=Stockholm`. |
| `method="POST"` | Any HTTP method; `"GET"` if left out. |
| `json={...}` | A JSON body (sets `Content-Type: application/json`). |
| `data={...}` | A form body; or `data=b"..."` sent as it is. Not together with `json`. |
| `timeout=10` | Seconds before it gives up with `"offline"`. |
| `max_age=600` | Reuse a saved answer younger than this many seconds, without a call. Left out: the module's `interval`. `0`: always call. |
| `cache=False` | For calls whose answer holds secrets (OAuth token endpoints): nothing is saved, and a failure returns no old answer. |

```python
# A GraphQL API (they read with POST)
data, error = await self.fetch_json("https://api.example.com/graphql", method="POST",
                                    json={"query": "{ departures(stop: 9001) { time line } }"})
# An RSS feed
data, error = await self.fetch("https://example.com/news.xml")
items = parse_feed(data) if data else []
```

It always gives back two things: `data` (the answer) and `error` (what went wrong, or `None`).

| `error` | Meaning | `data` |
| :--- | :--- | :--- |
| `None` | It worked. | The answer. |
| `"rejected"` | The service said no (401/403): usually a wrong or missing API key. | The last good answer, or `None`. |
| `"offline"` | No answer: no internet, the service is down, or it took too long. | The last good answer, or `None`. |
| `"http <code>"` | Another error from the service, for example `"http 429"`: too many requests. | The last good answer, or `None`. |
| `"invalid"` | `fetch_json` only: the answer wasn't JSON. | The last good answer, or `None`. |

- **Show what you have, and say what's wrong:** show `data` when there is any, and a `module-message` when
  `error` is set, like the tutorial does.
- **API keys go in `headers` (or the body), never in the URL.** The mirror never writes headers or the body
  to its log, so the key stays secret. Most APIs say in their documentation which header they want (`Authorization`,
  `X-Api-Key`, …). Let the user enter the key as a setting (see [part 6](#6-settings)).
- **No retries:** a failed fetch is simply tried again at the next `interval`. Keep the interval within
  what the service allows; free APIs often allow a request every few minutes.
- **A restart doesn't call again.** The mirror restarts every module when a setting is saved, and after an
  update or a reboot. An answer younger than `self.interval` is reused (`error` is `None`), so the module
  keeps to its schedule, a paid API too. `max_age=0` makes a call happen anyway (an *Update now* button).
  After a restart the next call can come up to two intervals after the last one, once.
- **At a time of day** (a lunch menu at 10:30): sleep until the next 10:30, and let `max_age` be the time
  since the last one, so an answer from after it is reused and an older one is fetched:
  ```python
  def since_last(hour: int, minute: int) -> float:
      now = datetime.now()
      last = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
      return (now - (last if last <= now else last - timedelta(days=1))).total_seconds()

  async def run_loop(self, broadcast_func):
      while True:
          data, error = await self.fetch_json(URL, max_age=since_last(10, 30))
          await broadcast_func(self.name, self.render_template("widget.html", data=data))
          await asyncio.sleep(24 * 3600 - since_last(10, 30))  # until the next 10:30
  ```
- **The same HTML isn't sent twice:** the screen only redraws a module when its HTML changes. So don't
  put the time of rendering in it ("updated 10:42"): then it changes every time, and the module redraws
  (restarting its icons and scrolling) on every round. The time of the data is fine, and the answer has it:
  ```python
  answer = await self.fetch_json(URL)
  data, error = answer
  answer.fetched_at  # when the data was downloaded (a datetime), also for a saved answer; None without data
  ```
- **The answer's headers** are there too, read in any case. A busy service says
  how long to wait in a 429's `Retry-After`; then `data` is the last good answer and the headers are the 429's:
  ```python
  answer = await self.fetch_json(URL)
  if answer[1] == "http 429":
      self.pause_until = time.monotonic() + int(answer.headers.get("Retry-After", 60))
  ```
  They are empty when no call was made (a saved answer reused, the admin page's preview) or nothing answered.
- **The last good answer is per request:** the same URL with another method or body (two GraphQL queries)
  has its own.
- **It waits while the screen is off.** A sleeping mirror calls no APIs: `fetch`/`fetch_json` returns when the
  screen is on again, so a fetch that fell due at night happens once, on waking. A module that must keep
  fetching in the dark (a data logger) sets `keep_running = True` on its class.
- **The module `create-module` makes** already has all of this: an API key setting, example data until a
  key is entered, and a message for every error.

### Sample answers for the preview

The admin page shows your card beside its settings, as the unsaved settings would draw it.
It runs your `render()` once with those settings, but `fetch`/`fetch_json` don't go out: they answer
from sample answers you put in `preview/` in your package. No API is called and no key leaves the form.

```
mirrordash_my_widget/preview/fixtures.json
mirrordash_my_widget/preview/current.json
```

```json
{
  "captured": "2026-11-02",
  "answers": {
    "api.example.com/v1/current": "current.json",
    "*/api/states/*": "one_state.json"
  }
}
```

- **A pattern per address:** host and path (no `https://`, no query), with `*` for any part. The first
  pattern that matches answers; no match answers as if offline (`error == "offline"`).
- **Dates stay current:** every date in the files (`2026-11-02`, and `20261102T0800` in iCalendar) moves on
  by the days since `captured`, so a forecast or a calendar still shows days to come. A Unix timestamp
  doesn't move.
- **Made up, not copied:** the files ship with your module. No keys, no one's real data, no articles or
  headlines from someone else's feed.
- **A module that fetches nothing** writes `{"answers": {}}`, so the admin page knows it can preview it.
- **Without `preview/fixtures.json`** the admin page shows the card the mirror shows now instead.
- **In the preview** your module's `self.expose` goes nowhere, `self.gpio` raises `RuntimeError` (as for a
  pin the mirror holds) and events you publish reach no one, so a relay can't switch from a preview.
  `validate` checks that every file `fixtures.json` names is there.
- **A login of your own** (an OAuth service, a pairing) isn't there in the preview: its `data_dir` is a new,
  empty folder. `config.get("preview")` is `True` there, so skip the login and let
  the sample answers draw the card, instead of showing how to log in.

---

## 6. Settings

`config_schema.json` describes your module's settings. The admin page builds a form from it, and your
module gets the values in `config` (read them in `__init__`):

```json
{
  "title": "Outside",
  "description": "The weather outside, right now.",
  "type": "object",
  "properties": {
    "city":      { "type": "string",  "default": "Stockholm", "title": "City", "description": "Which city to show." },
    "api_key":   { "type": "string",  "default": "", "format": "password", "title": "API key", "description": "Your key from the service." },
    "show_wind": { "type": "boolean", "default": true, "title": "Show wind", "description": "Show the wind speed." }
  }
}
```

```python
self.city = config["city"]
```

**One rule picks the box: the `type`, changed by the `format`.** Each setting has a `type`, a `default`, a
`title` and a `description`. The mirror hands your module every setting's `default` until the owner saves
another value, so write each default once, in the schema, and read
`config["city"]`. The top `title` is the module's name in the admin page, `description` the line under it.

| You want | Write | The owner sees |
| :--- | :--- | :--- |
| Text | `"type": "string"` | a text box |
| Several lines of text | `"type": "string", "format": "textarea"` | a big text box |
| A number | `"type": "integer"` (or `"number"`) | a number box |
| A number on a slider | `+ "format": "slider", "minimum": 0, "maximum": 100` (`"step"` optional) | a slider |
| A number with a unit | `"unit": "s"` (`"s"`, `"min"`, `"h"` or `"%"`; the value stays a number) | the unit after the box, so the title needs none |
| A slider whose minimum means something | `"min_label": "Auto"` on a slider | the slider shows that text instead of the number at its minimum |
| Yes or no | `"type": "boolean"` | a switch |
| One of a few choices | `"enum": ["list", "grid"], "enum_titles": ["Rows", "Side by side"]` | a dropdown |
| Several of a few choices | `"type": "array", "items": {"type": "string", "enum": [...]}` | boxes to tick |
| Several of the installed modules | `"type": "array", "items": {"type": "string", "enum_source": "installed_modules"}` (no `enum`) | boxes to tick, one per other installed module, by its title; the value is its package name (`mirrordash_x`). Modules installed later are unticked; one that is uninstalled drops out of the saved value |
| A list the owner fills in | `"type": "array", "items": {"type": "object", "title": "Station", "properties": {...}}` | rows to add, fold and move, each with any box in this table (not files); `items.title` names the button ("Add station") |
| A secret (key, token) | `"format": "password"` | dots, with Show |
| An address at home | `"format": "lan-url"` | a box; your module may reach only these addresses at home |
| A colour | `"format": "color"` | a colour picker (swatches in a list's row) |
| A Lucide icon | `"format": "icon"` | a box suggesting the names, the icon drawn beside it |
| A time | `"format": "time"` | `HH:MM`, or blank |
| Photos the owner uploads | `{"format": "files", "accept": "image", "max_files": 500}` (no `type`, no `default`) | an upload button |
| Choices from outside (schools, places) | `"type": "object", "format": "list"` or `"search"` | a dropdown, or a box with suggestions (below) |
| Boxes only your module can know (a device's readings) | `"type": "object", "format": "fields"` | the boxes your module returns, drawn as the form's own (below) |
| A rule on what is typed | `"required": ["url"]` beside `properties`; `minimum`/`maximum`, `minLength`/`maxLength`, `pattern` + `pattern_message` | the error before saving; the mirror refuses to save it |
| A longer explanation | `"help": "Find the ID under Settings, Devices & services."` beside a one-line `description` | an info button after the title opens it in a popup (plain text) |
| A setting only for one choice | `"show_if": {"source": ["immich"]}` (a switch: `[true]`) | it shows only while that setting has one of the values |
| A setting for everything but some choices | `"show_if": {"source": {"not": [""]}}` | it shows while that setting has none of the values (here: while it is not empty) |
| A text shown under a switch | `"copy_value": "mymodule.{entity_id}"` on a `boolean` (`{entity_id}` is the value of another setting of the same form or list row; `<entity_id>` while it is empty) | while the switch is on, a "Shared as" row shows the text with a copy button, e.g. an event name the owner must type into another module |
| Settings out of the way | `"group": "Advanced"` on each | a section that opens with a click |
| The same for every instance (an account, a server) | + `"shared": true` | the owner sets it once; an instance may use its own |

Every row is on `http://localhost:8000/design#forms`, drawn with its JSON beside it: copy from there.

- **Keep `description` to one short line** (60 characters at most, so it fits a phone; `validate` warns above
  that) and leave it out when the title says it all. Put anything longer (examples, payload formats, edge cases)
  in `help`.
- **The admin page is in English only:** write titles, descriptions, `help` and the errors you `raise` in English.
  `translations/` ([part 7](#7-translations)) are for what the mirror shows.
- **The key's name never changes the box:** a setting named `token` is a text box until it says
  `"format": "password"`. `mirrordash-sdk validate` warns about a secret-looking key without it, an `enum`
  without `enum_titles` (the owner would read `open_meteo` as "Open meteo"), a setting without a default,
  and a keyword or format it doesn't know (a typo the admin page would pass over in silence).
- **What `config` holds:** each setting at its saved value or its default. A `lan-url` never saved is `""`
  (its default is only a hint in the form), a list or search choice never made is `{}`. A setting without
  a default is missing: read it with `config.get(...)`.
- **Hidden by `show_if`**, a setting keeps its saved value: `config["immich_url"]` is there whatever is picked.
  Name another setting beside it (a dropdown, a text box or a switch); with several, all must match.
- **Prefer `show_if` and `group` to a nested `"type": "object"`**: a nested object moves the keys
  (`config["advanced"]["timeout"]`), the others keep them where they are.
- **A list's rows** get the same boxes as the form, `show_if` (naming a field of the same row) and `group`
  too; a `lan-url` in a row opens that address to your module, and a backup without a password leaves out a
  `password` in a row.
- **Don't add these yourself:** `instance_name` (the owner's name for one), `enabled`, `position`,
  `carousel_group`, `carousel_interval`, `show_in_privacy` and `schedule`. The mirror adds them to every
  module's form, together with the heading, size and opacity settings below.
  `max_width`, `max_height`, `z_index` and `opacity` are gone (`mirrordash-sdk validate` fails on them): use
  `preferred_width` and the settings below; stacking follows the module order.
- **Words for the form:** a setting that picks how the module looks is `layout`,
  titled "Look"; a secret is titled "API key" or "Access token" (the service's name goes in the description);
  a unit goes in `"unit"`, never in the title ("Update interval", not "Update Interval (Seconds)");
  a group of one setting is no group, drop it. `mirrordash-sdk validate` warns about the last two.

### Heading, size and defaults the core draws

Every module gets these settings from the core, so don't write them:

| Setting | What it does |
| :--- | :--- |
| `show_header` | "Show heading": your template shows the title only `{% if show_header %}`. |
| `heading` | "Heading text": the owner's own title; blank means yours. Write `{{ heading or translations.title }}`. |
| `width_percent`, `height_percent` | The card's size, 0 (Auto) to 100 % of the usable screen. The owner's alone: a module can't give a default (validate fails), it states `preferred_width` instead (below). |
| `opacity_percent` | 10 to 100 %. |
| `overflow` | "When it doesn't fit": `scroll` (default) or `fade` (below). |

Your module may change the **default** of one of them by naming it in `config_schema.json` with a `default`
and nothing else of substance (`type`, `title` and `description` are allowed, the core draws the field). The
owner can always change it:

```json
"show_header": {"default": false},
"overflow":    {"default": "fade"}
```

A radio with no heading and a news list that animates its own overflow are the examples. `mirrordash-sdk validate` warns when such an
entry holds more than a default.

**Preferred width.** A module thinks in content, the owner in screen. If your module reads badly when it is
narrow (a calendar, a table), declare the width it wants as a top-level key of `config_schema.json`, next to
`requires_mirrordash`:

```json
"preferred_width": "28rem"
```

It is a string of a positive number and `rem` (it follows the text size and the screen scale); anything else
fails `mirrordash-sdk validate`. Only set it when the module needs a certain width; a clock or a one-line
status is better without. How it plays out:

| Owner's width | Card width |
| :--- | :--- |
| a % (Custom) | exactly that % of the usable screen; the owner's % always wins |
| Auto, module has `preferred_width` | `min(preferred_width, 100 % of the usable screen)`, a definite width |
| Auto, no `preferred_width` | shrinks to its content, at most 1/3 of the usable screen |

Height is unchanged: Auto is at most 1/2 of the usable screen, Custom is the owner's %.

**Your CSS fills the card and shrinks gracefully.** The card's width is definite (unless Auto without a
`preferred_width`), so:

- Use `max-width: 100%` and no fixed widths in px; let the content wrap.
- Fill the width, and use container queries (`@container (max-width: 20rem) { ... }`) or `cqi` units to drop
  a column or shrink the type when the card gets narrow, down to a sensible minimum.
- Design for the card being cut short in height too, with the most important rows first.

**When it doesn't fit.** Content taller than the card is handled by the core's `overflow` setting, which the
owner sees as "When it doesn't fit": `scroll` (the default) shows the top for a few seconds, scrolls slowly
to the end, pauses, fades back to the top and repeats; `fade` fades the content out at the bottom. With
reduced motion it fades. The `.module-header` stays put while the rest scrolls, so use that class for the
heading. A module that animates its own overflow (a news ticker) sets `"overflow": {"default": "fade"}`.

- When the owner saves, the mirror restarts your module with the new values.

### Settings shared by every instance

The owner can add your module more than once (three Home Assistant cards). A setting that is the same for
all of them, like a server's address or an account's token, gets `"shared": true`:

```json
"url":   {"type": "string", "format": "lan-url", "title": "Home Assistant address", "shared": true, "default": ""},
"token": {"type": "string", "format": "password", "title": "Access token", "shared": true, "default": ""}
```

- **The owner types it once.** Each instance's form shows it with a note ("Shared: set in Shared settings above.") and an
  **Own value** switch: off, the instance uses the shared value and changing it changes them all; on, that
  instance keeps a value of its own.
- **Your module sees nothing new:** `self.config["url"]` is the instance's own value, else the shared one, else the
  `default`. When the shared value changes, every instance of your module restarts, as for any saved change.
- **Where it works:** on a text (any `format` but `list`, `search` and `files`), a number, a switch or a
  dropdown, at the top level of the settings. Not in a list's row or a nested object, not on a list of boxes,
  and not on the core's own settings. Elsewhere the mirror ignores it, and `mirrordash-sdk validate` warns.
- **`required` opens it:** when a shared setting is named in the schema's `required` and is still empty, the
  shared block at the top of the settings sheet opens by itself (otherwise it is one folded row), so the owner
  sees what is missing.
- **Share what belongs to an account or a server,** not what belongs to one card (which city, which entity):
  only you know which is which, so the owner can't choose.

### List and search settings

When the choices come from outside your module, mark the setting `"format": "list"` (a dropdown) or
`"format": "search"` (a box with suggestions as the owner types), with `"type": "object"`, and write one
method for it, named after the setting's key:

```json
"municipality": {"type": "object", "format": "list", "title": "Municipality"},
"school":       {"type": "object", "format": "list", "title": "School"},
"place":        {"type": "object", "format": "search", "title": "Place"}
```

```python
async def settings_list_school(self, item):
    """Every school to pick from. item: the other fields of the setting's list item (or the whole form)."""
    municipality = (item.get("municipality") or {}).get("id")
    if not municipality:
        raise ValueError("Choose a municipality first")
    data, error = await self.fetch_json(f"https://api.example.com/schools/{municipality}")
    if error:
        raise ValueError(f"Couldn't load the schools ({error})")
    return [{"id": s["id"], "name": s["name"], "detail": s["town"]} for s in data]

async def settings_search_place(self, item, query):
    """The places matching what the owner typed."""
    data, error = await self.fetch_json("https://api.example.com/places", params={"q": query})
    return [{"id": p["id"], "name": p["name"], "detail": p["region"]} for p in data or []]
```

- **Which one:** you know the choices when you write the module? An `enum`. They come from outside? A
  `list`. Too many to list (every place in a country)? A `search`.
- **The key** is lowercase letters, digits and `_` (`school_district` → `settings_list_school_district`);
  the title may say anything. `mirrordash-sdk validate` checks the key, the type and the method.
- **What it gets:** `item` is the other fields of the setting's list item, or the whole form for a setting
  outside a list, so a school list can follow the municipality picked just above it; `self.config` is the
  form as it is now, not yet saved, so an API key typed a moment ago works. A list is asked when the form
  opens and again when another field changes; a search as the owner types.
- **What it gives:** a list of `{"id", "name", "detail"}` (`detail` is optional, shown dimmed). The choice
  is saved as `{"id": "913", "name": "Fridhemsskolan"}`, `{}` for none: read `self.config["school"].get("id")`.
- **When it can't:** `raise ValueError("Enter the API key first")`: the text is shown under the field. A
  choice already saved stays. Any other error shows a general message, with yours in the log.
- **Before it's saved:** a module the owner is adding has no instance running yet, so the mirror runs your
  class in a short-lived process for the form: `self.fetch_json` goes to the network, the screen counts as
  on, and nothing reaches the screen, the GPIO pins or the event bus. It can't reach the home network until
  the module is saved.

### Fields from the module

When the boxes themselves depend on what your module finds out (the readings an entity has, the options of an
account), mark the setting `"format": "fields"`, with `"type": "object"`, and write one method for it, named
after the setting's key. It can sit at the top of the settings or in a list's row:

```json
"extras": {"type": "object", "format": "fields", "title": "Extra readings", "description": "Ticked ones are shown."}
```

```python
async def settings_fields_extras(self, item):
    """The boxes to show. item: the other fields of the setting's list item (or the whole form)."""
    if not item.get("entity_id"):
        raise ValueError("Enter the entity ID first")
    readings = await self.read_all(item["entity_id"])        # {"battery": "87 %", "humidity": "41 %"}
    if not readings:
        return {}
    keys = sorted(readings)
    return {"shown": {"type": "array", "title": "Show", "default": keys,
                      "items": {"type": "string", "enum": keys,
                                "enum_titles": [f"{k} ({readings[k]})" for k in keys]}}}
```

- **What it gets:** the same as a list setting's method: `item` is the other fields of the row (or the whole
  form outside a list; the setting itself is left out) and `self.config` is the form as it is now, not yet
  saved, with the shared settings filled in. It is asked when the form opens and again when another field of the
  same row (outside a list: of the form) changes, never when the owner changes one of the boxes it gave.
- **What it gives:** a dict of ordinary settings, written as in `config_schema.json`, each drawn as the form's own
  box (this table: a switch, a number, a slider, a dropdown, a colour, an icon, a time, a text, boxes to tick),
  with `show_if` and `group` among them. Allowed: `string`, `integer`, `number`, `boolean`, and `array` of
  `string` with an `enum` (boxes to tick). Left out: objects, lists of rows, and the `list`, `search`, `files`,
  `fields` and `lan-url` formats. A key is letters, digits, `-` and `_` and doesn't start with `__`. At most 100
  settings; every text is cut to 200 characters. A fields setting can't be `shared`.
- **What is saved:** under the setting's own key, only the settings you gave the last time:
  `{"extras": {"shown": ["battery"]}}`. Read it with `self.config["extras"].get("shown", [])`. Values have the
  type their setting says (a switch is a boolean, a number a number, boxes a list of texts). A setting you no
  longer give, an unticked box and a choice you no longer list are gone after the next save; the mirror keeps no
  memory of them. Never saved, it is `{}`.
- **Defaults:** a `default` in what you return applies only to a setting with no saved value: a new row, or a
  setting that wasn't there when the owner last saved. A box that appears later is not ticked for them.
- **When it can't:** `raise ValueError("Enter the entity ID first")`: the text is shown under the field and what
  was saved is kept as it is. Any other error shows a general message, with yours in the log; so does an answer
  that is not a dict, or one that takes more than 15 seconds.
- **Nothing to set:** return `{}`. The form says "Nothing to set for this one." and `{}` is saved.
- **The key** is lowercase letters, digits and `_` (`extra_readings` → `settings_fields_extra_readings`).
  `mirrordash-sdk validate` checks the key, the type and the method. Before the module is saved it is asked in
  the same short-lived process as a list's (see above).

**The mirror's global settings** are the same for all modules. Use them instead of asking the user again:

```python
place = config.get("globals", {})
latitude = place.get("latitude", 59.33)
```

| Key | Example | Meaning |
| :--- | :--- | :--- |
| `language` | `"sv"` | The mirror's language. |
| `timezone` | `"Europe/Stockholm"` | Its time zone. |
| `time_format` | `"24h"` or `"12h"` | How to show times. |
| `temperature_unit` | `"C"` or `"F"` | Celsius or Fahrenheit. |
| `distance_unit` | `"km"` or `"miles"` | Kilometres or miles. |
| `latitude`, `longitude` | `59.3293`, `18.0686` | Where the mirror is. |

---

## 7. Translations

Put your module's texts in `translations/en.json` (English, always needed) and, if you like, other
languages next to it (`sv.json` for Swedish, `de.json` for German):

```json
{ "title": "Outside", "fetch_failed": "Couldn't update." }
```

The mirror picks the file for its language and falls back to English for anything missing.

- **In `widget.html`:** `{{ heading or translations.get("title", "Outside") }}`
- **In Python:** `self.translate("fetch_failed", "Couldn't update.")`

The second value is used when the text is in no file at all.

---

## 8. Saving files

The mirror's system files can't be written to (it protects its SD card). Never write files next to your
code. Use the two folders the mirror gives you:

| `config` key | What it's for | Kept in backups? |
| :--- | :--- | :--- |
| `config.get("data_dir")` | Things to keep: saved state, a small database. | Yes |
| `config.get("cache_dir")` | Things you can download again: images, temporary files. | No |

```python
import os

self.data_dir = config.get("data_dir")
self.state_file = os.path.join(self.data_dir, "state.json")
```

Each copy of your module (a user can add the same module twice) gets its own folders.

**Files the owner uploads** (a `files` setting, part 6) are in `cache_dir/files/<setting key>/`. Read them;
don't change or delete them (the mirror removes them when the owner does), and never build a path from
something a caller sent you: look the name up in the folder's listing.
`self.fetch_json` already keeps its answers in `cache_dir`, so you don't need to.

---

## 9. Hardware, video, web addresses and Home Assistant

**Hardware messages.** When the user connected a button or a sensor under **Hardware → Sensors &
inputs**, the mirror sends a message for it on the *event bus*. You get the bus in `config`; subscribe in
`__init__`:

```python
class RoomModule:
    def __init__(self, config):
        event_bus = config.get("event_bus")  # not there in a test
        if event_bus:
            event_bus.subscribe("hardware.climate", self.on_climate)  # on_climate gets each message

    def on_climate(self, data):
        self.temperature = data["temperature_c"]
```

A subscriber can be a normal function or an `async def`.

| Message | Data | When |
| :--- | :--- | :--- |
| `hardware.button` | `{"press": "single" \| "double" \| "triple" \| "long", "action": "…", "button": "button" \| "button_2" \| "button_3" \| "button_4"}` | On every press. `action` is what the user chose for that press (already carried out); `button` says which of up to four buttons it was. |
| `hardware.motion` | `{"motion": true \| false, "sensor": "pir" \| "mmwave"}` | When someone comes or goes. |
| `hardware.climate` | `{"temperature_c": 21.5, "humidity": 40}` | Every 30 s. Always °C; convert with the `temperature_unit` global setting. |
| `hardware.light` | `{"lux": 250.0}` | Every 30 s. |
| `hardware.fan` | `{"level": 2, "max_level": 4, "cpu_temperature_c": 62.5}` | Every 30 s. `level` 0 is off. |

**Messages to other modules.** What your module publishes stays in your module, unless you make it
public. Then every module can subscribe to it, yours too:

```python
event_bus.publish("mirrordash_garage.door", {"open": True}, public=True)
```

- The name starts with your module's package name and a dot (`mirrordash_garage.`), so no module can
  pass for another or for the hardware. The mirror drops other names and says so in the log.
- `data` is JSON: a dict, a list, text or numbers, up to 64 kB. Every module can read it, so never put
  a key or a password in it.
- Up to 20 a second; more are dropped.

**Listening to one message from every module.** Subscribe to `*.<event>` to get the
event named `<event>` from every module, without knowing their package names: `event_bus.subscribe("*.heads_up", self.on_heads_up)`
gets `mirrordash_garage.heads_up`, `mirrordash_x.heads_up` and so on. The `*` stands for exactly one
package name, so `a.b.heads_up` does not match, and no other wildcard works (`*` alone, `a.*`).
Use it only when the message means the same from any sender. Whoever can publish it can reach your module, so
check the data as for any other message, and let the owner limit who is heard: a switch "Any module may
send" and, while it is off, boxes of the installed modules (`"enum_source": "installed_modules"` above), then
subscribe to the exact `<package>.<event>` of each ticked one.

**Readings: a shared shape for measurements.** Modules can swap measurements without knowing each
other, if they all use the same shape:

- A module that shares a measurement (a temperature, humidity, a power reading) publishes it as a
  public event with `{"value": <number>, "unit": "<unit>"}`. It may add other keys (like `name` or
  `kind`). Receivers ignore keys they don't know. Write units the way Home Assistant does: `"°C"`,
  `"°F"`, `"%"`, `"W"`, `"kWh"`, `"lx"`.
- Something that isn't a number (a switch, a door) sends `{"state": "on"}` instead, without `value`.
- Send it on every update, not only when it changes. Events aren't kept, so a module that starts
  later gets a value within one round.
- A receiver lets the owner type the event name in a setting. The setting is the allow-list. Subscribe
  to exactly that name and check the data (a real number, a unit you know, a sane range). Never trust it.
- Examples: Home Assistant sends `mirrordash_homeassistant.sensor.outdoor_temperature` for each entity
  ticked "Share with other modules". Weather's "Outdoor temperature from" setting takes such a name and
  shows that value instead of the provider's current temperature.

```python
# Sender: share the reading on every update.
event_bus.publish("mirrordash_garage.outdoor", {"value": -2.5, "unit": "°C"}, public=True)

# Receiver, in __init__: the owner typed the name in a setting.
event_bus.subscribe(config["outdoor_temperature_event"], self.on_outdoor)

def on_outdoor(self, data):  # a method of your module's class
    value = data.get("value") if isinstance(data, dict) else None
    if isinstance(value, (int, float)) and not isinstance(value, bool) and data.get("unit") == "°C" and -90 < value < 60:
        self.outdoor_c = value
```

**While a video plays.** A video beside the modules stays smooth only while the rest of the screen
stands still, because every redraw of the page costs the Raspberry Pi a video frame. So while a module
plays a video, the mirror updates once a minute, on the minute:

- Your module's new HTML (`broadcast_func`) waits for the next whole minute. You don't need to do
  anything.
- CSS animations and transitions in your module stand still, and carousels switch on the minute
  without their fade.
- Your own scripts are yours to calm: while your module's host has `data-video-is-playing`, change
  nothing on your card more often than once a minute, on the minute. The `mirrordash:video_is_playing`
  event (with `detail.playing`) says when it starts and stops. The clock module hides its seconds:

  ```html
  <style>:host([data-video-is-playing]) .seconds { display: none; }</style>
  <script>
      const playing = () => root.host.hasAttribute('data-video-is-playing');
      function tick() {
          clearTimeout(root._timer);
          draw();
          root._timer = setTimeout(tick, playing() ? 60000 - Date.now() % 60000 : 1000);
      }
      tick();
      removeEventListener('mirrordash:video_is_playing', root._onVideo);
      addEventListener('mirrordash:video_is_playing', root._onVideo = tick);
  </script>
  ```

- A module that plays a video in `self.video_window` (below) gets all this for itself, and its own
  updates still go out at once.

**Playing sound.** Your module can play sound through the 3.5 mm jack or the screen's HDMI speakers; it
can never record (a microphone is the mirror's alone, also one plugged in later). The mirror has GStreamer
with MP3, AAC, HTTP and Icecast, so a radio stream is one process:

```python
uri = urllib.parse.quote(url, safe=":/?#[]@&=+$,;%~")  # never the address as it came: see below
self.player = await asyncio.create_subprocess_exec(
    "setpriv", "--pdeathsig", "TERM", "--",              # the player stops when your module's process does
    "gst-launch-1.0", "-q", "playbin3", f"uri={uri}", "audio-sink=alsasink device=plughw:CARD=Headphones,DEV=0")
```

- **Percent-encode the address.** gst-launch reads its arguments as one pipeline description: an address
  with `\"` in it ends the `uri` and adds elements of its own (a file reader, an upload). An address from a
  station list, Home Assistant or a web call is someone else's text. Only http(s) addresses, too:
  GStreamer plays `file://` as well.
- `setpriv --pdeathsig` rather than `preexec_fn`: your module's process has threads, where `preexec_fn`
  can hang the child.

- The outputs, by name (their numbers change): `plughw:CARD=Headphones,DEV=0` (the jack) and
  `hdmi:CARD=vc4hdmi,DEV=0` (HDMI, if the screen has speakers: it plays without an error to one that has
  none, so let the owner choose). Several modules can play on the jack at once; HDMI takes one.
- HDMI has no volume control: set it in the pipeline (`playbin3 volume=0.35`), which works on both.
- Stop the process (`self.player.terminate()`) when your module stops, and when its card goes: `on_shown`
  below.

**When your card is shown.** `on_shown(shown)` on your class is called at your module's start and
whenever its card comes on the screen (`True`) or goes (`False`): the screen off, its schedule outside
its times, or privacy mode without *Show in privacy mode*. A carousel's turn doesn't count. Sync or async:

```python
    async def on_shown(self, shown):
        await (self.play() if shown and self.autoplay else self.stop())
```

**Playing a video.** The mirror plays it for you: you give it an address and a place. Put an element
with `data-video-window` on your card where the video goes, sized with CSS, and ask for the video inside
`self.video_window()`:

```html
<div data-video-window style="width: 100%; aspect-ratio: 16 / 9; background: #000"></div>
```

```python
async with self.video_window(url=self.url, output="jack", volume=0.3, hz=50) as video:
    if await video.started():                # the first picture is on the screen
        self.status = "playing"
        self.changed.set()                   # render() shows it at once
    await video.finished.wait()              # it ended, failed or was stopped by the mirror
    if video.failed:
        self.status = f"Couldn't play: {video.reason}"   # then wait and try again, as Radio does
        self.changed.set()
```

- `url`: an http or https address of a stream or file (H.264 video; HLS playlists work and are cut down
  to 720p without their subtitles, which would delay the picture by some 18 s). Nothing else plays:
  not `file:`, not an address on the mirror, and an address on your home network only when it is one the
  owner typed in a `"format": "lan-url"` setting of the module. The mirror says why with a `RuntimeError`
  when the call is refused.
- `output`: `"jack"` (the 3.5 mm jack, the default) or `"hdmi"` (the screen's speakers, if it has any; it
  plays without an error to one that has none, so let the owner choose, as Radio's `output` setting does).
  `volume`: 0 to 1, GStreamer's linear scale, so give it a curve like Radio's `cubic()`. 0 plays silently
  but keeps the sound chain, which a live stream needs.
- `fullscreen=True`: no element needed; the picture covers the screen, and no card is updated at all
  until it ends (the page is covered and stands still).
- `hz=50`: the screen runs at 50 Hz if it can (European TV is 25 or 50 frames a second and judders at 60 Hz).
- Inside the block the window lands over the element, and the other modules update once a minute. All
  of it ends with the block. One video window at a time; a second waits.
- `video` says how it goes: `await video.started()` (True when the picture shows, False if the video
  ended first), `video.playing` and `video.finished` (`asyncio.Event`s), `video.failed` (an error, not the
  end of the stream or a stop) and `video.reason` (`"end of stream"`, `"its card is hidden"`, `"the
  screen is resting"` or the error). The video ending doesn't leave the block: you do, when you have
  decided what comes next.
- The mirror ends the video by itself when your card is hidden (schedule, privacy mode), when the screen
  starts to fade out, when the stream hangs or stalls for some 15 seconds, and when your module stops.
  `on_shown(False)` tells you at the same time, so leave the block there too.
- **Why the mirror, not your module, runs the player:** your module runs without access to the video
  decoder and the screen. That is also why this is a call and not a script of your own.
- The window's place is taken when the block starts; a card that moves meanwhile leaves the video where
  it was. Tell the owner to give the video card a screen position of its own (for example bottom right,
  where other cards grow upwards). A card in a carousel doesn't work: the window ignores the slide.
- Streams with DRM can't play, and there are no subtitles.

**Your own web addresses.** A sensor, a phone shortcut or Home Assistant can call your module directly.
Give the class a `router` (FastAPI's `APIRouter`, already on the mirror) and the mirror serves it at
`http://mirrordash.local/api/modules/<instance>/...`. `config["api_path"]` is that path, so you can show
it in the module's card or README:

```python
from fastapi import APIRouter

class GarageModule:
    def __init__(self, config):
        self.router = APIRouter()
        self.router.post("/door")(self.on_door)   # POST http://mirrordash.local/api/modules/mirrordash_garage/door

    async def on_door(self, data: dict):
        self.door_open = data["open"]
        return {"ok": True}
```

`<instance>` is the module's own name for its first copy (`mirrordash_garage`), then `mirrordash_garage-2` and
so on. Anyone on the home network can call these addresses: the mirror doesn't ask them to log in. If a call
does something, check a secret yourself, for example a token from your settings in a header (not `Cookie` or
`X-Api-Key`: the mirror leaves those out of the call). Plain HTTP
only (no WebSockets), up to 1 MB in and 4 MB out, answered within 30 seconds. Your answer can't set
cookies, and a browser opens an HTML answer as a sandboxed page, with no scripts.

**GPIO pins of your own.** For a button, a motion sensor, a temperature sensor or a light sensor, use
the messages above: the mirror handles the pins. Other pins (a relay, an LED, a switch of your own) you
ask the mirror for with `self.gpio`, by their GPIO (BCM) numbers:

```python
relay = await self.gpio([27], output=True)          # initial=0 or 1, active_low=True
relay.set(27, 1)

door = await self.gpio([22], pull="up", edge="both", debounce_ms=20)
print(door.get(22))
async for event in door.events():                   # event.pin, event.rising, event.ns
    ...
```

You get exactly those lines and nothing else: your module can't open `/dev/gpiochip*`, `/dev/gpiomem`
or `/sys/class/gpio` (a whole chip would be the SD card's and the mirror's pins too), so `gpiod`,
`gpiozero` and `RPi.GPIO` don't work there. Only free header pins: GPIO 0 and 1 (the HAT EEPROM), the pins
the user picked under **Hardware**, and GPIO 2 and 3 while an I²C sensor is set up belong to the
mirror, and asking for them raises `RuntimeError` with the reason. The lines are yours until you call
`close()` (or `with` the object) or the module stops. I²C and SPI devices you open yourself
(`/dev/i2c-*`, `/dev/spidev*`).

**Home Assistant (MQTT).** A module can show values in Home Assistant, and take commands from it, through
the mirror's MQTT connection. Declare them in `config_schema.json`, next to `properties`:

```json
"exposes": {
  "now_playing": {"type": "sensor", "title": "Now playing"},
  "channel":     {"type": "select", "title": "Channel", "options": ["SVT1", "SVT2"], "control": true},
  "play_url":    {"type": "text", "title": "Play address", "format": "url", "maxLength": 255, "control": true},
  "volume":      {"type": "number", "min": 0, "max": 100, "step": 1, "control": true},
  "stop":        {"type": "button", "control": true},
  "doorbell":    {"type": "event", "event_types": ["ring"]}
}
```

Types: `sensor` (`unit`, `device_class`), `binary_sensor`, `event` (`event_types`), and the ones that take
commands with `"control": true`: `text` (`maxLength` at most 255, `"format": "url"` for http(s) addresses only),
`select` (`options`), `number` (`min`, `max`, `step`), `button` and `switch`. Names are letters, digits, `-`
and `_`; at most 32 entries. Send a value with `await self.expose(name, value)` (a string or number, `True`/`False`
for a binary_sensor or switch, one of `event_types` for an event); commands come to your class:

```python
    async def on_control(self, name, value):
        if name == "channel":
            await self.tune(value)        # one of your options, already checked
        elif name == "stop":              # a button: value is None
            await self.stop()
```

Nothing is shown until the owner turns it on for your module's instance (**Settings → MQTT**), and a
command reaches you only for what you declared with `control` and the owner allowed, with a value the
mirror already checked against your declaration. You never see the broker, its password, or who sent a
command (MQTT can't tell), so a command must never do more than its declaration says: a `play_url` plays
an address, it doesn't fetch it for anyone or run it. `mirrordash-sdk validate` warns about an entry the
mirror would leave out. A new module has all of it in its `── Home Assistant (MQTT) ──` part: the fetched value
as a sensor, the relay as a switch and an *Update now* button, with their tests.

---

## 10. Testing

Tests check your module without starting the mirror. Run them in the module's folder:

```bash
uv run pytest
```

The mirror's helpers don't exist in a test, so replace them with fakes, as the tutorial's test does:

```python
module.render_template = MagicMock(side_effect=lambda name, **context: context)  # see what the template gets
module.translate = lambda key, default=None: default
module.fetch_json = AsyncMock(return_value=({"current": {...}}, None))           # a pretend answer
```

Test `async` functions with `@pytest.mark.asyncio` and `await` (the module's `pyproject.toml` already
has `pytest-asyncio`). Test the parts that make decisions: what you pick from the answer, and what you
show when something fails.

Before you share the module, check it:

```bash
uvx mirrordash-sdk validate .   # the files, the entry point, the settings and the README
uvx mirrordash-sdk check        # the tests, validate and ruff (the linter), with one summary
```

Both say what to fix. `uvx mirrordash-sdk screenshot` saves what the card looks like as `card.png`.

---

## 11. Sharing your module

A module is shared through GitHub. Every mirror can install it from there, and finds it by itself.

1. **Name the repository `mirrordash-<name>`**, for example `mirrordash-outside`, and make it public.
   Mirrors list a repository only when its name starts with `mirrordash-` and it has the topic
   `mirrordash-module` (step 4 adds the topic).
2. **Write a short description** in the repository's **About** box on GitHub (the gear next to
   "About"). The mirror's module list shows it.
3. **Create the repository on GitHub** (empty: no README or license; the module has an MIT `LICENSE` in
   your name, which you may change: the template asks nothing back), then save your work and push it
   from the module's folder (`create-module` already made it a Git repository). The first time you use
   Git on this computer, tell it who you are:
   ```bash
   git config --global user.name "Your Name"
   git config --global user.email "you@example.com"
   ```
   Then:
   ```bash
   git add .
   git commit -m "First version"
   git remote add origin https://github.com/<you>/mirrordash-outside.git
   git push -u origin HEAD
   ```
4. **Make a release**, from the module's folder:
   ```bash
   uvx mirrordash-sdk release 1.0.0
   ```
   It checks the module, runs its tests, asks you to confirm, then tags the version `v1.0.0`, pushes it
   and makes the **GitHub Release**, then puts the topic `mirrordash-module` on the repository. Those last
   steps need the [`gh`](https://cli.github.com/) tool (log in once with `gh auth login`); without it, the
   command prints a link where you press **Publish release**, and says to add the topic yourself
   (repository page, **About**, **Topics**, `mirrordash-module`).

Now your module shows up under **Modules → Add modules** in every mirror's admin page, and anyone can install it with
one click. They can also paste its address (`git+https://github.com/<you>/mirrordash-outside.git`)
under **Modules → Add modules → Install from a Git URL or folder**.

> [!IMPORTANT]
> **Mirrors list a module by its `mirrordash-module` topic and install its newest GitHub Release**, never
> what's on your main branch: without a release it can't be installed. `release` sets up both.

**A new version:** commit your changes, then `uvx mirrordash-sdk release 1.0.1`. It sets `version` in
`pyproject.toml` to the same number as the tag, so the mirror shows the version you released. Mirrors
offer the update on the module's card. (`--dry-run` shows what it would do without changing anything.)

**The release notes** are the GitHub Release text and the module's changelog (there is no CHANGELOG.md).
The command makes them from the commit subjects since the previous tag, newest first, as a bullet list:
`fix(settings): the source is OpenWeatherMap` becomes *- The source is OpenWeatherMap*. Commits of type
`chore`, `test`, `tests`, `ci`, `build`, `refactor` and `style`, `Release vX.Y.Z` commits and merges are
left out; with nothing left the note is *- Maintenance release.* It shows them before the question to
confirm and asks whether to keep them (`g`, the default) or write your own (`w`, opens `$EDITOR`
prefilled with the generated ones; an empty text stops the release). `--notes "TEXT"` or
`--notes-file PATH` gives your own text up front, used as is. With `--dry-run` it only prints them, and a
run without a terminal (`echo y | ...`) takes the generated notes without asking. **Write commit subjects
for mirror owners**, because they become the release notes: `fix(settings): the source is OpenWeatherMap`,
not `fix typo in cfg`.

**A test version:** a version ending in `aN`, `bN` or `rcN`, such as `uvx mirrordash-sdk release 1.10.0rc1`,
becomes a GitHub **pre-release** (the version number decides; `1.10.0rc1` sorts before `1.10.0`). Mirrors
only offer it when the owner switches on **Test versions** in that module's settings, under **Applies to
the whole module**. Everyone else keeps getting the newest normal release. Without `gh`, tick **Set as a
pre-release** on the GitHub release page.

**The README** is the user's manual. It should say what the module shows, step by step how to get any
API key it needs and where to enter it, and show a `screenshot.png` (GitHub shows it on the module's
page).

---

## 12. Troubleshooting

**Where are the logs?** In the terminal where the mirror runs, and in the admin page under **Logs**.
Errors from your module start with its name, for example `mirrordash.modules.mirrordash_outside`.

| Problem | Why | What to do |
| :--- | :--- | :--- |
| The module doesn't show at all. | It isn't added to the mirror, or it's turned off. | In the module's folder run `uvx mirrordash-sdk dev-setup -e`. Check **Modules** that it's turned on. |
| The panel says "Loading …" or shows old content, and `Failed to render template` is in the log. | A mistake in `widget.html`, for example a `{% if %}` without `{% endif %}`. | The log line says which line; fix it and save. |
| The panel says "Loading …" or shows old content, and another error is in the log. | `plugin.py` crashed, for example on a key the answer doesn't have. | Read the error in the log; it names the file and line. The mirror tries again by itself. |
| A change doesn't show. | The mirror runs without watching for changes. | Start it with `uvx mirrordash-sdk start` from the module's folder. |
| An icon is missing. | The icon name doesn't exist. | Check the name at [lucide.dev/icons](https://lucide.dev/icons). |
| `fetch_json` gives `"rejected"`. | The service doesn't accept the API key. | Check the key, and which header the service wants it in. |
| `fetch_json` gives `"http 429"`. | Too many requests. | Raise `interval`, or wait as long as `answer.headers.get("Retry-After")` says. |
| The mirror shows "set an admin password". | The local mirror has no admin password. | Run `uvx mirrordash-sdk dev-setup` once; it sets `mirrordash`. |
| `uv run pytest` can't find your module. | You're not in the module's folder. | `cd` to the folder with `pyproject.toml` and run it again. |

---

## 13. Reference: what the mirror gives your module

**In `config`** (the argument to `__init__`):

| Key | What it is |
| :--- | :--- |
| your settings | Everything from `config_schema.json`, with the user's values. |
| `"globals"` | The mirror's global settings (language, time zone, units, location). See [part 6](#6-settings). |
| `"data_dir"` | A folder for things to keep. See [part 8](#8-saving-files). |
| `"cache_dir"` | A folder for things that may be thrown away. |
| `"translations"` | The module's texts in the mirror's language. Usually you use `self.translate` instead. |
| `"event_bus"` | Messages from the mirror's hardware (buttons, sensors) and other modules' public ones; `publish(name, data, public=True)` sends your own. See [part 9](#9-hardware-video-web-addresses-and-home-assistant). |
| `"preview"` | `True` when the admin page's preview draws your card (0.12). See [part 5](#5-fetching-data). |
| `"api_path"` | Where your module's `router` is served, `/api/modules/<instance>`. See [part 9](#9-hardware-video-web-addresses-and-home-assistant). |

**On `self`** (added after `__init__`, so use them from `render` or `run_loop`):

| Helper | What it does |
| :--- | :--- |
| `self.render_template("widget.html", **values)` | Fills in a template from `templates/` and gives back the HTML. The template also gets `translations`, `show_header` and `heading`. |
| `self.translate("key", "default")` | A text from `translations/`. |
| `await self.fetch_json(url, headers=…, params=…, timeout=10, max_age=…)` | Fetches JSON; gives back `(data, error)`. See [part 5](#5-fetching-data). |
| `await self.fetch(url, …)` | The same for anything that isn't JSON (RSS, ICS, XML); `data` is bytes. |
| `async with self.video_window(url=…, output="jack", volume=1.0, fullscreen=False, hz=None) as video:` | The mirror plays `url` in a window over the card's `data-video-window` element, or fullscreen; `video` says how it goes. See [part 9](#9-hardware-video-web-addresses-and-home-assistant). |
| `async with self.video_is_playing():` | For a module that shows moving pictures some other way: meanwhile the other modules update once a minute. |
| `await self.expose("now_playing", value)` | A value of something `config_schema.json`'s `"exposes"` declares, in Home Assistant if the owner shares it. Commands come to your `on_control(name, value)`. See [part 9](#9-hardware-video-web-addresses-and-home-assistant). |
| `lines = await self.gpio([27], output=True)` | Free GPIO header pins from the mirror: `lines.get(pin)`, `lines.set(pin, 1)`, `async for e in lines.events()`, `lines.close()`. Options: `output`, `initial`, `pull` (`"up"`, `"down"`, `"off"`), `edge` (`"rising"`, `"falling"`, `"both"`), `active_low`, `debounce_ms`. See [part 9](#9-hardware-video-web-addresses-and-home-assistant). |

**`await broadcast_func(self.name, html)`** puts `html` in your module's place on the screen.

**On your class:** `keep_running = True` keeps `fetch`/`fetch_json` going while the screen is off (a data
logger); without it they wait until the screen is on. See [part 5](#5-fetching-data).
A `router` (FastAPI `APIRouter`) gives your module its own web addresses. See [part 9](#9-hardware-video-web-addresses-and-home-assistant).
`async def on_control(self, name, value)` gets Home Assistant's commands for what you expose. See [part 9](#9-hardware-video-web-addresses-and-home-assistant).
`async def on_shown(self, shown)` hears when your card comes on the screen and when it goes. See [part 9](#9-hardware-video-web-addresses-and-home-assistant).

What needs which MirrorDash (an older one shows or does what is said in brackets, or nothing):

| MirrorDash | What it adds |
| :--- | :--- |
| 0.5 | `fetch_json`, the component library |
| 0.8.0 | `video_is_playing`, `video_window` (the call as written here, with `url`, from the version after 0.16) |
| 0.9.1 | `router`, `api_path`, `"format": "lan-url"`, `gpio` |
| 0.9.4 | `public=True` |
| 0.10.0 | `exposes`, `expose` and `on_control`; a module without `run_loop` (only `render()`) |
| 0.11.0 | `"format": "icon"` (a plain text field), the card preview in the admin page |
| 0.12 | `answer.headers`, `"preview"`, `"format": "files"`, the `background` and `foreground` positions (`--md-layer-size`), `on_shown`, sound (with the OS image after 0.11.0) |
| 0.13 | The rules on what is typed, `"format": "list"` and `"search"` (an empty group) |
| 0.14 | Every setting's default handed to the module, `show_if`, `group`, sliders and the other boxes in a list's rows |
| 0.19 | `"shared": true` (shown in each instance's form, as any other), `"format": "fields"` (an empty group) |
| 0.21 | `heading`, `show_header` as core settings (a module's default for them), the card size settings, `help` and `copy_value`, `required` opening the shared settings (a template then shows no custom heading text) |
| 0.21.1 | `enum_source` (no boxes) and listening to `*.<event>` (hears nothing) |

`"unit"`, `"min_label"` and the `{"not": [...]}` form of `show_if` need no minimum: an older mirror ignores them. `mirrordash-sdk dev-setup` installs the right version.

**Say which MirrorDash your module needs.** When you use something from this list, put the oldest MirrorDash
that has it at the top of `config_schema.json`, as a plain version (not `>=0.12`):

```json
{
  "title": "Outside",
  "requires_mirrordash": "0.13",
  "type": "object",
  "properties": {}
}
```

A mirror on an older MirrorDash then refuses to install or update to this release and says *Needs MirrorDash 0.13
or newer: update MirrorDash first*; the version that runs there stays as it is. Without the field there is
no check (the module installs, and breaks where a feature is missing). A value that isn't a version is refused
too. `mirrordash-sdk validate` checks it, and `mirrordash-sdk create-module` sets it to what the template needs.
The mirror reads it from the release it has just downloaded, so an update list shows *Needs MirrorDash X* only
after the first refused try.

---

## Words used in this guide

| Word | Meaning |
| :--- | :--- |
| **API** | A web address that answers with data (often JSON) instead of a web page. |
| **API key** | A password a service gives you, so it knows who is asking. |
| **async / await** | `async def` makes a function that can wait without blocking other modules; `await` is where it waits. |
| **broadcast** | Sending your module's HTML to the screen. |
| **component library** | `http://localhost:8000/design`: the mirror's building blocks for the look, with code to copy. |
| **entry point** | A line in `pyproject.toml` that tells the mirror which class is your module. `create-module` writes it. |
| **event bus** | How the mirror tells your module about its hardware (a button press, a sensor's reading), and how modules send each other messages. |
| **header** | Extra information sent with a web request, for example an API key. |
| **Jinja** | The `{{ ... }}` and `{% ... %}` in templates: they fill in values and repeat or hide parts. |
| **JSON** | A text format for data: `{"temperature": 21}`. Python reads it as a dictionary. |
| **release** | A version of your module on GitHub that mirrors can install. |
| **shadow DOM** | Your module's own little box on the page. Styles from outside don't get in, yours don't get out. |
| **template** | The HTML file (`widget.html`) that shows your data. |
