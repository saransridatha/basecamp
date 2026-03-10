"""Configuration loader — reads ~/.config/basecamp/config.toml."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "basecamp"
CONFIG_FILE = CONFIG_DIR / "config.toml"
DATA_DIR = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "basecamp"


@dataclass
class GeminiConfig:
    api_key: str = ""
    model: str = "gemini-2.0-flash"
    history_window: int = 10
    system_prompt: str = ""


@dataclass
class GroqConfig:
    api_key: str = ""
    model: str = "llama-3.1-8b-instant"


@dataclass
class DisplayConfig:
    snow_intensity: int = 3
    fps: int = 12
    width: str = "auto"
    theme: str = "glacial"
    show_weather: bool = False
    weather_city: str = "Dharamshala"


@dataclass
class VitalsConfig:
    poll_interval_secs: int = 2
    show_per_core: bool = False
    disk_paths: list[str] = field(default_factory=lambda: ["/", "/home"])


@dataclass
class SherpaConfig:
    study_track: str = "aws_saa_c03"
    shuffle_on_startup: bool = False
    show_expedition_tracker: bool = True


@dataclass
class KeybindsConfig:
    journal: str = "ctrl-j"
    clear_chat: str = "ctrl-l"
    new_topic: str = "ctrl-n"
    save_transcript: str = "ctrl-s"
    per_core_toggle: str = "tab"


@dataclass
class Settings:
    gemini: GeminiConfig = field(default_factory=GeminiConfig)
    groq: GroqConfig = field(default_factory=GroqConfig)
    display: DisplayConfig = field(default_factory=DisplayConfig)
    vitals: VitalsConfig = field(default_factory=VitalsConfig)
    sherpa: SherpaConfig = field(default_factory=SherpaConfig)
    keybinds: KeybindsConfig = field(default_factory=KeybindsConfig)


def load_settings() -> Settings:
    """Load settings from config.toml, falling back to defaults."""
    settings = Settings()

    # Check env vars for API keys first
    env_key = os.environ.get("GEMINI_API_KEY", "")
    if env_key:
        settings.gemini.api_key = env_key
    groq_env = os.environ.get("GROQ_API_KEY", "")
    if groq_env:
        settings.groq.api_key = groq_env

    if not CONFIG_FILE.exists():
        return settings

    with open(CONFIG_FILE, "rb") as f:
        raw = tomllib.load(f)

    # Gemini section
    if "gemini" in raw:
        g = raw["gemini"]
        if not settings.gemini.api_key:
            settings.gemini.api_key = g.get("api_key", "")
        settings.gemini.model = g.get("model", settings.gemini.model)
        settings.gemini.history_window = g.get("history_window", settings.gemini.history_window)
        settings.gemini.system_prompt = g.get("system_prompt", settings.gemini.system_prompt)

    # Groq section
    if "groq" in raw:
        gr = raw["groq"]
        if not settings.groq.api_key:
            settings.groq.api_key = gr.get("api_key", "")
        settings.groq.model = gr.get("model", settings.groq.model)

    # Display section
    if "display" in raw:
        d = raw["display"]
        settings.display.snow_intensity = d.get("snow_intensity", settings.display.snow_intensity)
        settings.display.fps = d.get("fps", settings.display.fps)
        settings.display.width = str(d.get("width", settings.display.width))
        settings.display.theme = d.get("theme", settings.display.theme)
        settings.display.show_weather = d.get("show_weather", settings.display.show_weather)
        settings.display.weather_city = d.get("weather_city", settings.display.weather_city)

    # Vitals section
    if "vitals" in raw:
        v = raw["vitals"]
        settings.vitals.poll_interval_secs = v.get("poll_interval_secs", settings.vitals.poll_interval_secs)
        settings.vitals.show_per_core = v.get("show_per_core", settings.vitals.show_per_core)
        settings.vitals.disk_paths = v.get("disk_paths", settings.vitals.disk_paths)

    # Sherpa section
    if "sherpa" in raw:
        s = raw["sherpa"]
        settings.sherpa.study_track = s.get("study_track", settings.sherpa.study_track)
        settings.sherpa.shuffle_on_startup = s.get("shuffle_on_startup", settings.sherpa.shuffle_on_startup)
        settings.sherpa.show_expedition_tracker = s.get("show_expedition_tracker", settings.sherpa.show_expedition_tracker)

    # Keybinds section
    if "keybinds" in raw:
        k = raw["keybinds"]
        for attr in ("journal", "clear_chat", "new_topic", "save_transcript", "per_core_toggle"):
            if attr in k:
                setattr(settings.keybinds, attr, k[attr])

    # Ensure data directory exists
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    return settings


def update_config_value(section: str, key: str, value: str) -> None:
    """Update a single key in config.toml, preserving the rest of the file.

    If the key doesn't exist in the section, it is inserted.
    """
    if not CONFIG_FILE.exists():
        return
    lines = CONFIG_FILE.read_text().splitlines()
    in_section = False
    last_key_in_section = -1
    found = False
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if in_section and not found:
                # Key wasn't in the section — insert after last key
                insert_at = last_key_in_section + 1 if last_key_in_section >= 0 else i
                lines.insert(insert_at, f'{key} = "{value}"')
                found = True
                break
            in_section = stripped == f"[{section}]"
            if in_section:
                last_key_in_section = i
        elif in_section and (stripped.startswith(f"{key} ") or stripped.startswith(f"{key}=")):
            lines[i] = f'{key} = "{value}"'
            found = True
            break
        elif in_section and stripped and not stripped.startswith("#"):
            last_key_in_section = i

    if not found and in_section:
        insert_at = last_key_in_section + 1 if last_key_in_section >= 0 else len(lines)
        lines.insert(insert_at, f'{key} = "{value}"')

    CONFIG_FILE.write_text("\n".join(lines) + "\n")
