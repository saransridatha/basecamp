# Basecamp — System Design

> *"Every great summit begins with a plan drawn at basecamp."*

A Himalayan-themed terminal dashboard for Fedora. System stats, AWS trivia, snow-capped mountains, and a live Gemini radio — all in one command.

---

## Table of Contents

1. [Overview](#overview)
2. [Visual Layout](#visual-layout)
3. [Mountain Art Specification](#mountain-art-specification)
4. [Snow Animation Engine](#snow-animation-engine)
5. [Module Architecture](#module-architecture)
6. [Tech Stack Rationale](#tech-stack-rationale)
7. [Core Components](#core-components)
8. [Gemini Radio — How It Works](#gemini-radio--how-it-works)
9. [Fun & Interactive Features](#fun--interactive-features)
10. [Linux Package Distribution](#linux-package-distribution)
11. [Configuration](#configuration)
12. [Data Flow Diagram](#data-flow-diagram)
13. [File Tree](#file-tree)
14. [Implementation Phases](#implementation-phases)

---

## Overview

**Basecamp** is a full-terminal interactive dashboard that turns your Fedora shell into a high-altitude command station. It boots with a single command (`basecamp`), renders a persistent ASCII Himalayan skyline with live snowfall, and splits your workspace into focused panels:

| Panel | Name | Purpose |
|---|---|---|
| Top | **The Summit** | Mountain ASCII art + snow animation |
| Left | **Vitals** | Live system stats (CPU, RAM, disk, net, uptime) |
| Right | **The Sherpa** | Daily AWS SAA-C03 trivia + expedition tracker |
| Bottom | **The Radio** | Gemini-powered conversational AI chat |
| Footer | **Basecamp Log** | Ticker of time, weather, random mountaineer quotes |

---

## Visual Layout

```
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│                          THE SUMMIT  —  Dhauladhar Range  —  32°N 76°E                       │
│                                                                                               │
│               *  . * .  ❄  .   *    . *  ❄  *  .   *  .    *  ❄  . *    .  *  ❄            │
│                              ❄       *      .    * ❄     .      *                            │
│                                        '.'                                                   │
│                              _.''.     |*|    .''.._                                         │
│                    _.''.    /     \    |*|   /      \  .''.._                                │
│           _..''   /     \  / Dhau  \   |*|  /  Mun   \/       \  ''.._                      │
│          /     \_/       \/  ladhar \_/   \_/   i      \        \_     \                     │
│  _______/                                                         \______\____________________│
├────────────────────────────────────────┬──────────────────────────────────────────────────── │
│  VITALS  ◈  Expedition Status          │  THE SHERPA  ◈  Today's Ridge                       │
│                                        │                                                       │
│  ▲  Altimeter (CPU)                    │  Concept: VPC Peering vs Transit Gateway             │
│     [████████░░░░░░░░]  42%  4-core    │                                                       │
│                                        │  VPC Peering is a direct, non-transitive             │
│  ◎  Oxygen Levels (RAM)               │  mesh link between two VPCs. Transit Gateway          │
│     [██████████████░░]  7.2 / 8 GB     │  acts as a regional hub — one attachment             │
│                                        │  scales to thousands of VPCs. Use peering             │
│  ❄  Cold Storage (Disk)               │  for simple/low-latency; TGW for scale.              │
│     /      53 GB / 500 GB             │                                                       │
│     /home  120 GB / 500 GB            │  ─────────────────────────────────────────            │
│                                        │  ⛰  Expedition Progress  ░░░░░░░░  Day 14           │
│  ⚡ Voltage (Network)                  │  Topics Crested: IAM, S3, EC2, RDS                   │
│     ↑  12.4 KB/s    ↓  88.1 KB/s      │  Next Ridge:     VPC & Networking                    │
│                                        │                                                       │
│  ⏱  Time on Mountain                  │  [ Mark as studied ]  [ Shuffle concept ]             │
│     14d 3h 22m uptime                  │                                                       │
├────────────────────────────────────────┴──────────────────────────────────────────────────── │
│  THE RADIO  ◈  Open Channel  —  Gemini basecamp is live                                       │
│                                                                                               │
│  BASECAMP > Explain S3 Transfer Acceleration in one paragraph.                               │
│  GEMINI   > Think of S3 Transfer Acceleration as a high-altitude rope team...                │
│            It routes your uploads through the nearest CloudFront edge PoP,                   │
│            then hauls the data over AWS's backbone to your bucket — cutting                   │
│            latency especially for long-distance or large transfers. ~                         │
│                                                                                               │
│  ╔══════════════════════════════════════════════════════════════════════════╗                 │
│  ║ > _                                                                      ║                 │
│  ╚══════════════════════════════════════════════════════════════════════════╝                 │
│  [Enter] Send  [↑↓] History  [Ctrl+L] Clear  [Ctrl+N] New topic  [Ctrl+C] Exit              │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

**Color Palette — Glacial Terminal:**

| Token | Hex | Usage |
|---|---|---|
| `glacier_white` | `#E8EEF4` | Peak snow, panel titles |
| `ice_blue` | `#A8C8E8` | Border lines, CPU bar fill |
| `slate_grey` | `#708090` | Secondary text, subheadings |
| `deep_black` | `#0A0E14` | Terminal background |
| `amber_warm` | `#F0A830` | Altimeter high-alert (>80%) |
| `crimson_alt` | `#D04040` | Critical warnings |
| `forest_ridge` | `#385040` | Mountain base shading |
| `snowflake` | `#C8DCF0` | Animated snow particles |

---

## Mountain Art Specification

This is the highest-priority visual component. The goal is a **crisp, readable silhouette** — not pixel noise.

### Design Philosophy

- Use `/` `\` for slopes; `|` for sheer faces; `_` for ridges; `'` `.` `` ` `` for snow caps
- Never use block characters (`█▄▀`) for main peaks — they create the "pixel" effect
- Layer three depth planes: **foreground peaks** (tallest, most detailed), **mid ridges** (simplified `/\`), **background haze** (flat line with `░`)
- The art is drawn into a **fixed 120×18 character canvas**, scaled on startup to fit actual terminal width

### The Three-Layer Compositing System

```
Layer 3 — Background haze (z=0, dim color):
  Faint flat mountain silhouettes using ░ and ─ to suggest distant ranges

Layer 2 — Mid ridges (z=1, slate grey):
  Medium peaks composed of /\ with occasional _/\_

Layer 1 — Foreground (z=2, white + ice blue):
  Fully detailed Dhauladhar peaks — the star of the show

Snow particles — (z=3, rendered on top of all layers):
  Live animated particles that move independently each frame
```

### Reference ASCII Canvas (120 chars wide)

```
                          .'  Moonpeak  '.                 .' Dhauladhar '.
              . * ❄ .    /               \     . * ❄ * .  /               \   . ❄ .
             /         \/                 \   /           /                 \ /
    ___..--'/                              \_/            /   C A L L I N G  \/    \..___
   /  Indrahar  \          DHAULADHAR       \  Minkiani  /       RANGE        \ Laka  \
  /  Pass 4342m  \____________________________\  5100m __\____________________/  Glacier\
░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░
```

> **Implementation note:** The ASCII art is stored as a multi-line raw string constant in `basecamp/ui/summit.py`. It is **never procedurally generated** — it is hand-crafted and stored at multiple widths (80, 100, 120, 160 cols). On startup, the app picks the closest width variant and re-centers it. This guarantees the art always looks exactly as designed.

### Snow Line

A visual snow-line is drawn using `░▒▓` gradient characters just below the peaks, transitioning the white peaks into the grey background, giving a natural snowfield effect without block-pixel aesthetics.

---

## Snow Animation Engine

The snow system is the centrepiece of the "alive" feel.

### Particle Model

Each snowflake is a `Particle` dataclass:

```python
@dataclass
class Particle:
    x: float          # fractional column position
    y: float          # fractional row position (within summit canvas rows)
    char: str         # one of: * · ❄ ❅ ❆ , .
    speed: float      # rows per frame (0.1 – 0.5)
    drift: float      # horizontal drift per frame (-0.2 to 0.2)
    opacity: int      # 0–100, controls whether it's drawn this frame (flicker)
```

### Animation Loop

```
async def snow_loop():
    while running:
        for p in particles:
            erase(p.prev_x, p.prev_y)       # overwrite old position
            p.y += p.speed
            p.x += p.drift + wind_factor     # global wind shifts over time
            if p.y > SUMMIT_ROWS:
                respawn(p)                   # reset to top with new x
            draw(p.x, p.y, p.char)          # ANSI cursor position + print
        await asyncio.sleep(1 / FPS)         # target 12 FPS for snow
```

- **FPS**: 12 frames/sec (smooth enough, very low CPU overhead)
- **Particle count**: 60–80 active particles by default (configurable)
- **Wind**: A slow sinusoidal `wind_factor` gives a natural drift cycle (period ~30s)
- **Layering**: Particles behind the mountain peaks are drawn in a dimmer colour (`#708090`) and smaller chars (`.` `,`); foreground particles use bright white `❄ *`
- **Blizzard mode**: Activated when CPU > 85% — particle count doubles, speed increases, chars switch to `❄ ❅ ❆` exclusively. A fun feedback loop between system state and visuals.

### Terminal Rendering Strategy

Snow particles are rendered using **absolute ANSI cursor positioning** (`\033[{row};{col}H`) directly into `stdout`, operating on the summit region (top 18 rows). The rest of the layout (panels) is managed by `pytermgui` and occupies rows 19 onward. This clean split avoids conflicts between the two rendering systems.

---

## Module Architecture

```
basecamp/
├── __init__.py
├── __main__.py               ← `python -m basecamp` entry point
├── app.py                    ← Top-level orchestrator; assembles asyncio task graph
│
├── ui/
│   ├── __init__.py
│   ├── summit.py             ← Mountain art store + snow animation engine
│   ├── vitals.py             ← Left panel: /proc reader + formatted display
│   ├── sherpa.py             ← Right panel: AWS trivia + expedition tracker
│   ├── radio.py              ← Bottom panel: prompt_toolkit input + Gemini streamer
│   ├── basecamp_log.py       ← Footer ticker (time, weather, quotes)
│   └── theme.py              ← ANSI colour constants, bar renderers, border styles
│
├── core/
│   ├── __init__.py
│   ├── proc_reader.py        ← Parses /proc/stat, /proc/meminfo, /proc/net/dev
│   ├── gemini_client.py      ← Wraps google-generativeai; handles streaming + history
│   ├── aws_trivia.py         ← Static trivia DB + shuffle logic + persistence
│   └── expedition.py         ← Progress tracker: topics, streaks, milestones
│
├── config/
│   ├── __init__.py
│   └── settings.py           ← Reads ~/.config/basecamp/config.toml
│
└── data/
    ├── aws_trivia.json       ← 60+ AWS SAA-C03 concept cards (bundled with package)
    ├── quotes.txt            ← Mountaineer + stoic quotes for the ticker
    └── art/
        ├── mountains_80.txt  ← ASCII art: 80-column variant
        ├── mountains_100.txt ← ASCII art: 100-column variant (recommended min)
        ├── mountains_120.txt ← ASCII art: 120-column variant (flagship)
        └── mountains_160.txt ← ASCII art: 160-column variant (ultrawide)
```

---

## Tech Stack Rationale

| Library | Role | Why |
|---|---|---|
| `pytermgui` | Panel layout manager | Clean windowed TUI without the heaviness of Textual; uses a readable markup language; supports smooth borders |
| `prompt_toolkit` | Chat input field | True readline-class editing, persistent history file, autocompletion hooks, multi-line input |
| `google-generativeai` | Gemini API | Official SDK with async streaming support via `generate_content_async` |
| `httpx` | wttr.in weather fetch | Lightweight async HTTP; used only for the optional weather ticker |
| `asyncio` (stdlib) | Concurrency glue | Ties together the snow loop, vitals polling, Gemini streaming, and UI refresh |
| `/proc` (Linux kernel) | System stats | Zero-dependency, always available on Fedora; faster than psutil for our read pattern |
| `tomllib` (stdlib 3.11+) | Config parsing | Built-in; reads `~/.config/basecamp/config.toml` |

**No Rich. No Textual. No psutil.** The stack is intentionally lean and distinct.

---

## Core Components

### 1. `proc_reader.py` — System Vitals without psutil

```
/proc/stat       → CPU usage (diff two samples 500ms apart; idle/total ratio)
/proc/meminfo    → MemTotal, MemAvailable → RAM used %
/proc/diskstats  → Disk I/O rates per device
/proc/net/dev    → Network RX/TX bytes (diff two samples → KB/s)
/proc/uptime     → System uptime in seconds → formatted string
/proc/loadavg    → 1m, 5m, 15m load averages
```

The reader runs on a 2-second polling interval as an async task, writing into a shared `VitalsState` dataclass that the vitals panel reads from.

### 2. `aws_trivia.py` — The Sherpa Brain

The trivia database (`aws_trivia.json`) contains **60+ concept cards** covering all SAA-C03 domains:

```json
{
  "id": "vpc-peering-vs-tgw",
  "domain": "Networking",
  "title": "VPC Peering vs Transit Gateway",
  "body": "VPC Peering is a direct, non-transitive link...",
  "tags": ["vpc", "transit-gateway", "networking"],
  "difficulty": 2
}
```

Each launch randomises today's card (seeded by date so it's consistent throughout the day). The "Shuffle concept" button picks a new random card immediately. The expedition tracker persists studied topics to `~/.local/share/basecamp/progress.json`.

### 3. `gemini_client.py` — The Radio Brain

```python
class GeminiClient:
    SYSTEM_PROMPT = """
    You are the Basecamp Operator — a concise, technically sharp AI embedded
    in a mountaineer's terminal dashboard. Keep answers tight and useful.
    Occasionally use mountaineering metaphors when they fit naturally.
    Never pad your answers. You are transmitting over a radio; every word costs.
    """

    def __init__(self, api_key: str):
        self.model = genai.GenerativeModel(
            model_name="gemini-2.0-flash",
            system_instruction=self.SYSTEM_PROMPT
        )
        self.history: list[dict] = []    # rolling window: last 10 turns
        self.chat = self.model.start_chat(history=[])

    async def stream_response(self, user_input: str) -> AsyncGenerator[str, None]:
        response = await self.chat.send_message_async(user_input, stream=True)
        async for chunk in response:
            yield chunk.text
```

The history window keeps the last 10 turns (5 user + 5 assistant). Older messages are dropped to stay within token limits while preserving conversational context.

### 4. `radio.py` — Chat Panel

Uses `prompt_toolkit`'s `PromptSession` with:
- **History**: persisted to `~/.local/share/basecamp/radio_history` (readline-style ↑↓)
- **Keybindings**: `Ctrl+L` clears the chat log, `Ctrl+N` resets Gemini context (new topic), `Ctrl+S` saves the chat transcript to `~/basecamp_session_<date>.txt`
- **Streaming display**: Each yielded chunk from `stream_response` is appended to the chat log area character by character, creating the typewriter effect
- **Syntax detection**: If the response contains a code block, it's rendered with a distinct `ice_blue` background strip in the panel

### 5. `summit.py` — Mountain + Snow

```python
# Art is stored at multiple widths; selected at runtime
MOUNTAIN_ART: dict[int, str] = {
    80:  open("data/art/mountains_80.txt").read(),
    100: open("data/art/mountains_100.txt").read(),
    120: open("data/art/mountains_120.txt").read(),
    160: open("data/art/mountains_160.txt").read(),
}

def render_summit(term_width: int) -> None:
    # Pick closest art variant
    width = min(MOUNTAIN_ART.keys(), key=lambda w: abs(w - term_width))
    art = MOUNTAIN_ART[width]
    # Print with ice_blue + white colouring via ANSI
    print_art_coloured(art)
    # Snow particles are rendered on top via absolute cursor positioning
```

---

## Gemini Radio — How It Works

```
User types in prompt_toolkit input box
          │
          ▼
radio.py collects input string
          │
          ▼
gemini_client.stream_response(input) → AsyncGenerator
          │
          ▼
asyncio task streams chunks → appended to chat_log deque (max 200 lines)
          │
          ▼
pytermgui panel re-renders chat_log contents
(only the changed lines are redrawn — no full-screen flicker)
          │
          ▼
Completed response added to history window → trimmed to 10 turns
```

The `prompt_toolkit` input field and the `pytermgui` panel output are kept on **separate terminal regions** using split-screen ANSI positioning. The input field is pinned to the bottom; the chat log scrolls upward above it.

---

## Fun & Interactive Features

These go beyond the original spec to make Basecamp genuinely delightful:

### ⚡ Blizzard Mode
When CPU > 85%, the snow intensity automatically doubles and the mountain header text changes to `⚠ ALTITUDE WARNING — THIN AIR`. Returns to normal when CPU drops. A fun ambient signal that your machine is under load.

### 🏔 Expedition Tracker
Persists your AWS SAA-C03 study progress:
- Mark today's Sherpa concept as "studied" with a keypress
- Tracks streaks (consecutive study days)
- Visual progress bar across SAA-C03 domains
- When you hit a milestone (e.g. complete the Networking domain), a brief ASCII fireworks animation triggers in the Summit area with a congratulatory message

### 📻 Basecamp Radio Transmissions
Every 10 minutes, a randomly-selected "incoming transmission" appears as a blinking line in the footer ticker, styled like a radio message:
```
◈ TRANSMISSION  14:32  ──  "The mountain is not conquered, but borrowed." — Edmund Hillary
```

### 🌤 Live Weather Integration (Optional)
If `show_weather = true` in config, Basecamp fetches current conditions from `wttr.in` for your city (configurable) and integrates it into the mountain header. If it's actually snowing outside, the snow particle count increases. If clear, the sky layer lightens.

### 📓 Summit Log (Daily Journal)
`Ctrl+J` opens a minimal full-screen journal entry using `prompt_toolkit`. One entry per day, stored in `~/.local/share/basecamp/log/`. Review past entries with `basecamp --log`. Makes the dashboard a genuine personal command station.

### 🎯 Gemini Quick Commands
Type `/aws` in the Radio to get today's Sherpa concept explained in depth by Gemini.
Type `/vitals` to have Gemini analyse your current system stats and comment on performance.
Type `/quote` to get a new mountaineer quote.
Type `/clear` to reset the chat.

### 🌡 Thermal Zones (CPU per-core)
The Altimeter section expands to show per-core bars when you press `Tab`, and shows CPU temperature from `/sys/class/thermal/` if available.

---

## Linux Package Distribution

The goal is a native `basecamp` command that any Fedora/Linux user can install.

### Method 1: pip-installable (Primary)

```toml
# pyproject.toml
[project]
name = "basecamp"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "pytermgui>=7.0",
    "prompt_toolkit>=3.0",
    "google-generativeai>=0.8",
    "httpx>=0.27",
]

[project.scripts]
basecamp = "basecamp.__main__:main"

[project.optional-dependencies]
dev = ["pytest", "black", "ruff"]
```

After `pip install basecamp` (or `pipx install basecamp`), the `basecamp` command is available system-wide.

**Recommended install path:**
```bash
pipx install basecamp   # isolated venv, clean PATH entry
```

### Method 2: RPM Package for Fedora (Secondary)

A `basecamp.spec` file is included for building an RPM:

```spec
Name:           basecamp
Version:        0.1.0
Release:        1%{?dist}
Summary:        Himalayan-themed terminal dashboard with Gemini AI
License:        MIT
BuildArch:      noarch
Requires:       python3 >= 3.11

%description
Basecamp is a full-terminal dashboard with ASCII mountain art,
live system vitals, AWS SAA-C03 study assistant, and Gemini AI chat.

%install
pip3 install --root %{buildroot} .

%files
/usr/bin/basecamp
/usr/lib/python3*/site-packages/basecamp/
```

Build with:
```bash
rpmbuild -ba basecamp.spec
sudo dnf install ./rpmbuild/RPMS/noarch/basecamp-0.1.0-1.fc*.noarch.rpm
```

### Method 3: AUR / PKGBUILD (Arch/Manjaro)

A `PKGBUILD` is included for Arch Linux users who find their way to the project.

### First-Run Setup

On first launch, `basecamp` checks for `~/.config/basecamp/config.toml`. If absent, it runs an interactive setup wizard in the terminal:

```
╔═══════════════════════════════════╗
║  BASECAMP — First Ascent Setup     ║
╠═══════════════════════════════════╣
║  Gemini API Key: ________________ ║
║  Your city (weather): ___________  ║
║  Snow intensity [1-5]: __3_______ ║
║  Panel layout [default/wide]: ___ ║
╚═══════════════════════════════════╝
```

Config is written to `~/.config/basecamp/config.toml`.

---

## Configuration

`~/.config/basecamp/config.toml`:

```toml
[gemini]
api_key = "YOUR_KEY_HERE"          # or set GEMINI_API_KEY env var
model = "gemini-2.0-flash"
history_window = 10                # number of turns to keep in context
system_prompt = ""                 # leave empty to use default basecamp prompt

[display]
snow_intensity = 3                 # 1 (light dusting) to 5 (blizzard)
fps = 12                           # snow animation frame rate
width = "auto"                     # or a fixed number like 120
theme = "glacial"                  # future: "desert", "jungle", etc.
show_weather = false
weather_city = "Dharamshala"

[vitals]
poll_interval_secs = 2
show_per_core = false              # expand CPU to per-core on startup
disk_paths = ["/", "/home"]

[sherpa]
shuffle_on_startup = false         # false = seed by date (consistent daily card)
show_expedition_tracker = true

[keybinds]
journal = "ctrl-j"
clear_chat = "ctrl-l"
new_topic = "ctrl-n"
save_transcript = "ctrl-s"
per_core_toggle = "tab"
```

---

## Data Flow Diagram

```
                    ┌─────────────────────────────────┐
                    │         basecamp app.py           │
                    │    (asyncio event loop hub)       │
                    └──────┬──────────┬───────┬────────┘
                           │          │       │
          ┌────────────────┘          │       └──────────────────┐
          ▼                           ▼                          ▼
┌─────────────────┐       ┌───────────────────┐      ┌──────────────────┐
│  snow_loop()    │       │  vitals_loop()    │      │  radio input     │
│  12 FPS async   │       │  2s poll async    │      │  prompt_toolkit  │
│                 │       │                   │      │                  │
│ Particles[]     │       │  /proc/stat       │      │  user_input str  │
│ → ANSI stdout   │       │  /proc/meminfo    │      │        │         │
│   (rows 1-18)   │       │  /proc/net/dev    │      │        ▼         │
└─────────────────┘       │  → VitalsState    │      │  gemini_client   │
                          └────────┬──────────┘      │  .stream_resp()  │
                                   │                  │        │         │
                          ┌────────▼──────────┐      │        ▼         │
                          │  pytermgui panels │◄─────│  chat_log deque  │
                          │  vitals | sherpa  │      │  → panel redraw  │
                          │  (rows 19-N)      │      └──────────────────┘
                          └───────────────────┘
                                                            │
                                                            ▼
                                                    Google Gemini API
                                                    (HTTPS streaming)
```

---

## File Tree

```
basecamp/
├── pyproject.toml
├── basecamp.spec                         ← Fedora RPM spec
├── PKGBUILD                             ← Arch AUR
├── README.md
├── LICENSE
│
└── basecamp/
    ├── __init__.py                      ← version = "0.1.0"
    ├── __main__.py                      ← main() called by `basecamp` command
    ├── app.py                           ← asyncio.gather() orchestrator
    │
    ├── ui/
    │   ├── __init__.py
    │   ├── summit.py                    ← art store + snow engine
    │   ├── vitals.py                    ← left panel
    │   ├── sherpa.py                    ← right panel
    │   ├── radio.py                     ← bottom chat panel
    │   ├── basecamp_log.py              ← footer ticker
    │   └── theme.py                     ← ANSI codes, colour helpers
    │
    ├── core/
    │   ├── __init__.py
    │   ├── proc_reader.py
    │   ├── gemini_client.py
    │   ├── aws_trivia.py
    │   └── expedition.py
    │
    ├── config/
    │   ├── __init__.py
    │   └── settings.py
    │
    └── data/
        ├── aws_trivia.json              ← 60+ SAA-C03 concept cards
        ├── quotes.txt                   ← Mountaineer + stoic quotes
        └── art/
            ├── mountains_80.txt         ← hand-crafted, 80-col
            ├── mountains_100.txt        ← hand-crafted, 100-col
            ├── mountains_120.txt        ← hand-crafted, 120-col (flagship)
            └── mountains_160.txt        ← hand-crafted, 160-col
```

---

## Implementation Phases

### Phase 1 — The Summit (Visual Foundation)
- [ ] Scaffold `pyproject.toml`, file tree, entry point
- [ ] Hand-craft all four mountain ASCII art files (`mountains_80/100/120/160.txt`)
- [ ] Implement `summit.py` art renderer with ANSI colouring
- [ ] Implement snow particle engine in `summit.py` (basic, no wind yet)
- [ ] Validate: `basecamp` command renders mountains + falling snow, nothing else

### Phase 2 — The Vitals Panel
- [ ] Implement `proc_reader.py` for CPU, RAM, disk, network, uptime
- [ ] Implement `vitals.py` panel with bar renderers and themed labels
- [ ] Integrate into `app.py` async loop with 2s polling
- [ ] Implement Blizzard Mode (CPU > 85% → more snow)

### Phase 3 — The Sherpa Panel
- [ ] Build `aws_trivia.json` with 60+ concept cards
- [ ] Implement `aws_trivia.py` with date-seeded daily card + shuffle
- [ ] Implement `expedition.py` with persistence and milestone detection
- [ ] Implement ASCII fireworks for milestone events
- [ ] Implement `sherpa.py` panel display

### Phase 4 — The Radio (Gemini Chat)
- [ ] Implement `gemini_client.py` with async streaming and history window
- [ ] Implement `radio.py` chat display with typewriter streaming
- [ ] Wire up `prompt_toolkit` input field with history and keybinds
- [ ] Implement slash commands (`/aws`, `/vitals`, `/quote`, `/clear`)

### Phase 5 — Polish & Package
- [ ] Implement `basecamp_log.py` footer ticker
- [ ] Implement first-run setup wizard
- [ ] Add wind effect to snow engine (sinusoidal drift)
- [ ] Implement Summit Log journal (`Ctrl+J`)
- [ ] Write `basecamp.spec` RPM spec
- [ ] Write `PKGBUILD` for AUR
- [ ] End-to-end test on 80, 100, 120, 160 column terminals
- [ ] Publish to PyPI as `basecamp`

---

*"The summit is what drives us, but the climb itself is what matters."*

*— Conrad Anker*
