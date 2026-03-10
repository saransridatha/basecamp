# BASECAMP 🏔️

**A Himalayan-themed terminal dashboard for Linux nerds who want their system monitor to have some soul.**

Basecamp is a full-screen TUI that drops you into basecamp every time you open a terminal. It monitors your system vitals, quizzes you on configurable study tracks (AWS, Linux, Docker, Python, Networking), lets you chat with an AI over a "radio link," and greets you with a randomly chosen ASCII art of a legendary Himalayan peak — one of 35 handcrafted summits, from Everest to Kailash to the Shark's Fin of Meru.

Built for Fedora/Linux. Pure Python. No electron. No browser. Just your terminal being cool for once.

```
                                  .          *             .
                *                /\                  *
                     .         /   \        .
                             /  /\  \
                  .        /  /    \  \           *
        *               /  /   ||   \  \
                      /  /    /  \    \  \     .
           .        /  / ___/    \___ \   \
                  /  / /              \ \  \          .
      .         /  /_/    South Col    \_\  \
              /  /   \_      __      _/   \  \     *
   *        /  /      \_   /  \   _/      \   \
          / _/   __    _\_/    \_/_    __   \_ \
        / / \   /  \__/    LHOTSE  \__/  \   / \ \       .
  .   /_/   \_/                          \_/   \_\
  ,--~  \     \__      __    __      __/     /  ~--,
  :::::::::::::::::::::::::::::::::::::::::::::::::::
  ===.===.===.===.===.===.===.===.===.===.===.===.==
```

---

## What's in the box

| Panel | What it does |
|-------|-------------|
| **Summit** | Random ASCII art of a Himalayan peak on every launch. 35 peaks including all 8000ers, Kailash, Nanda Devi, Changabang, Meru, and more. Color-graded with a 5-zone altitude gradient. |
| **Vitals** | Live system stats pulled straight from `/proc` — CPU, RAM, disk, network throughput, uptime, load average, thermals. Per-core CPU toggle with `Tab`. |
| **Sherpa** | Study trivia card of the day from your chosen track. Expedition tracker that persists your study streak per track. |
| **Radio** | Chat panel powered by Gemini AI (with automatic Groq fallback if you hit quota). Streaming responses. Scrollable with arrow keys. |
| **Basecamp Log** | Footer ticker with clock, rotating mountaineering quotes, and a Linux joke of the day. |
| **OPS** | DevOps quick-glance — container status (Podman/Docker auto-detected), git repo info. Right panel, below Sherpa. |

## Study tracks

Basecamp ships with 5 study tracks, selectable during setup or switchable at runtime with `/track`:

| Track | Cards | Description |
|-------|-------|-------------|
| AWS Solutions Architect (SAA-C03) | 61 | Cloud architecture, services, best practices |
| Linux & Sysadmin | 20 | Filesystem, processes, permissions, networking |
| Docker & Kubernetes | 20 | Containers, orchestration, volumes, networking |
| Python | 20 | Language features, stdlib, best practices |
| Networking | 20 | TCP/IP, DNS, routing, protocols, security |

Progress is tracked independently per track.

## Slash commands

Type these in the input prompt:

| Command | Action |
|---------|--------|
| `/docker` | Container status (podman/docker) |
| `/procs` | Top processes by CPU |
| `/ports` | Listening ports |
| `/services` | Systemd service status |
| `/git` | Git repo info |
| `/vitals` | Dump current system vitals |
| `/explain` | Show/explain current trivia card |
| `/track` | List study tracks (current marked with `*`) |
| `/track <n>` | Switch to track by number |
| `/joke` | Show today's Linux joke |
| `/help` | List all commands |
| `/clear` | Clear chat history |
| `m` | Mark today's trivia as studied |
| `s` | Shuffle to a new trivia card |

**Keyboard shortcuts:**

| Key | Action |
|-----|--------|
| `↑` / `↓` | Scroll the radio panel |
| `Tab` | Toggle per-core CPU view |
| `Ctrl+L` | Full screen redraw |
| `Ctrl+C` | Exit |

---

## Install

### Prerequisites

- Python 3.11+ (tested on 3.14)
- Linux with `/proc` filesystem (Fedora, Ubuntu, Arch, etc.)
- A terminal that supports 24-bit color (most modern ones do)

### Setup

```bash
git clone https://github.com/YOUR_USERNAME/basecamp.git
cd basecamp
python3 -m venv venv
source venv/bin/activate
pip install -e .
```

On first launch, Basecamp runs a setup wizard that writes your config to `~/.config/basecamp/config.toml`:

```bash
basecamp
```

It'll ask for:
- **Gemini API key** — grab one free from [Google AI Studio](https://aistudio.google.com/apikey)
- **Groq API key** (optional) — fallback LLM, free at [console.groq.com](https://console.groq.com)
- **Gemini model** — defaults to `gemini-2.0-flash`
- **Custom system prompt** (optional) — override the AI personality
- **Disk paths to monitor** — defaults to `/` and `/home`
- **Study track** — pick from the 5 available tracks

### Optional: Groq fallback

If Gemini hits rate limits (429s), Basecamp automatically falls back to Groq. To enable it:

```bash
pip install basecamp[groq]
```

Then add your key to the config:

```toml
[groq]
api_key = "gsk_..."
model = "llama-3.1-8b-instant"
```

Or just export `GROQ_API_KEY` in your shell.

---

## Config

Lives at `~/.config/basecamp/config.toml`. Sensible defaults ship out of the box.

```toml
[gemini]
api_key = "your-key"
model = "gemini-2.0-flash"
history_window = 10
system_prompt = ""

[groq]
api_key = "your-key"
model = "llama-3.1-8b-instant"

[display]
snow_intensity = 1
fps = 12
width = "auto"
theme = "glacial"
show_weather = false
weather_city = "Dharamshala"

[vitals]
poll_interval_secs = 2
show_per_core = false
disk_paths = ["/", "/home"]

[sherpa]
study_track = "aws_saa_c03"
shuffle_on_startup = false
show_expedition_tracker = true

[keybinds]
journal = "ctrl-j"
clear_chat = "ctrl-l"
new_topic = "ctrl-n"
save_transcript = "ctrl-s"
per_core_toggle = "tab"
```

Environment variables `GEMINI_API_KEY` and `GROQ_API_KEY` override config file values.

---

## Architecture

```
basecamp/
├── __main__.py          # Entry point + first-run setup wizard
├── app.py               # Asyncio orchestrator, raw terminal TUI, frame renderer
├── config/
│   └── settings.py      # TOML config loader, dataclass settings, config writer
├── core/
│   ├── proc_reader.py   # /proc filesystem reader (zero deps)
│   ├── trivia.py        # Multi-track trivia card loader
│   ├── expedition.py    # Per-track study progress persistence + streak tracking
│   ├── gemini_client.py # Dual AI client (Gemini primary + Groq fallback)
│   └── devops.py        # Container, process, port, service, git readers
├── ui/
│   ├── summit.py        # Peak art loader, random picker, color gradient
│   ├── vitals.py        # System vitals panel renderer
│   ├── sherpa.py        # Trivia + expedition + OPS panel renderer
│   ├── radio.py         # Scrollable AI chat panel with ANSI-aware word wrap
│   ├── basecamp_log.py  # Footer ticker (clock, quotes, joke of the day)
│   └── theme.py         # 24-bit ANSI colors, bar renderers, box drawing
└── data/
    ├── quotes.txt       # Mountaineering quotes
    ├── linux_jokes.txt  # Linux jokes (one per day in footer)
    ├── tracks/          # Study track trivia cards
    │   ├── aws_saa_c03.json   # 61 AWS SAA-C03 cards
    │   ├── linux.json         # 20 Linux & Sysadmin cards
    │   ├── docker_k8s.json    # 20 Docker & Kubernetes cards
    │   ├── python.json        # 20 Python cards
    │   └── networking.json    # 20 Networking cards
    └── art/peaks/       # 35 hand-crafted ASCII peak arts
```

### How the TUI works

No curses. No ncurses. No TUI framework doing the heavy lifting.

The renderer builds the **entire screen as a single string** in `_build_frame()` — peak art, vitals, sherpa, radio, footer, input prompt — then writes it atomically to stdout under an `asyncio.Lock`. This prevents the glitchy flickering you get when multiple coroutines fight over stdout.

Input is handled in raw terminal mode (`tty.setcbreak`) reading one character at a time via `os.read(fd, 1)` in a thread executor. Arrow keys scroll the radio panel, regular keys build the input buffer, and escape sequences are parsed for navigation.

Five async tasks run concurrently:
- `vitals_loop` — polls `/proc` every 2s
- `_panel_loop` — redraws the frame at ~4 FPS
- `_input_loop` — character-by-character input handling
- `_weather_loop` — periodic weather fetch
- `_devops_loop` — periodic container/git status refresh

### The peaks

Each peak is a `.txt` file with a pipe-delimited header and ~20 lines of ASCII art:

```
EVEREST | 8849m | Nepal/Tibet | Goddess of the Sky
                              .          *             .
                *            /\                  *
                   .       /   \        .
                         /  /\  \
                ...
```

`summit.py` loads all `*.txt` files from `data/art/peaks/`, parses the header into a `Peak` dataclass, and `pick_peak()` randomly selects one per launch. The art gets a 5-zone color gradient — snow white at the summit, ice blue mid-slope, slate in the valleys, forest green at the base, amber for labels.

### Current peak roster (35)

**8000m+ club:** Everest, K2, Kangchenjunga, Lhotse, Makalu, Cho Oyu, Dhaulagiri, Manaslu, Nanga Parbat, Annapurna, Gasherbrum I & II, Broad Peak, Shishapangma

**Indian Himalaya:** Nanda Devi, Kamet, Trisul, Chaukhamba, Kedarnath, Changabang, Dronagiri, Meru, Panch Chuli, Hathi Ghoda, Bandarpunch, Saser Kangri, Nun Kun, Stok Kangri

**India (PoK):** Masherbrum, Rakaposhi, Saltoro Kangri, Tirich Mir

**Sacred & Tibetan:** Kailash, Namcha Barwa, Ama Dablam

---

## Tech stack

| Component | Why |
|-----------|-----|
| **Python 3.11+** | asyncio, tomllib (3.11+), type unions (3.10+) |
| **`/proc` filesystem** | Zero-dependency system monitoring. No psutil needed. |
| **google-generativeai** | Gemini API with streaming |
| **groq** (optional) | Fallback LLM when Gemini 429s |
| **httpx** | Async HTTP for weather |
| **pytermgui** | Terminal capability detection |
| **prompt_toolkit** | Input handling primitives |
| **Raw ANSI** | All rendering is hand-rolled ANSI escape sequences. 24-bit color. |

---

## Dev

```bash
pip install -e ".[dev]"

# lint
ruff check basecamp/

# format
black basecamp/

# run
basecamp
# or
python -m basecamp
```

---

## FAQ

**Q: Does it work on macOS/WSL?**
A: The vitals panel reads `/proc`, so it needs Linux. macOS won't work. WSL should be fine since it has a real `/proc`.

**Q: Do I need a Gemini API key?**
A: The Radio panel (AI chat) needs one. Everything else works without it. The free tier is generous.

**Q: Can I add my own peaks?**
A: Yep. Drop a `.txt` file in `basecamp/data/art/peaks/`. First line is `NAME | elevation | region | subtitle`, rest is ASCII art. It auto-loads on next launch.

**Q: Can I add my own study track?**
A: Drop a JSON file in `basecamp/data/tracks/` following the existing format, and add the track key to `AVAILABLE_TRACKS` in `basecamp/core/trivia.py`.

**Q: Why not curses/blessed/textual?**
A: Started with raw ANSI for full control over the single-buffer rendering approach. It's simpler than it sounds and avoids framework overhead for what's essentially a fancy `print()` loop.

**Q: Container support?**
A: Auto-detects Podman first, falls back to Docker. If neither is installed, the OPS section just says so.

---

## License

MIT
