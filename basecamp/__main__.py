"""Entry point for `python -m basecamp` and the `basecamp` console command."""

from __future__ import annotations

import asyncio
import sys

from basecamp.config.settings import CONFIG_FILE, CONFIG_DIR, load_settings


def _first_run_setup() -> None:
    """Interactive first-run wizard if no config exists."""
    from basecamp.core.trivia import AVAILABLE_TRACKS

    print("\033[38;2;168;200;232m")
    print("  ╔═══════════════════════════════════╗")
    print("  ║  BASECAMP — First Ascent Setup    ║")
    print("  ╠═══════════════════════════════════╣")
    print("  ║                                   ║")

    gemini_key = input("  ║  Gemini API Key: ").strip()
    groq_key = input("  ║  Groq API Key (fallback, optional): ").strip()
    model = input("  ║  Gemini model [gemini-2.0-flash]: ").strip() or "gemini-2.0-flash"
    system_prompt = input("  ║  Custom system prompt (optional): ").strip()
    disk_input = input("  ║  Disk paths to monitor [/, /home]: ").strip()
    disk_paths = [p.strip() for p in disk_input.split(",") if p.strip()] if disk_input else ["/", "/home"]
    disk_toml = ", ".join(f'"{p}"' for p in disk_paths)

    # Study track selection
    print("  ║                                   ║")
    print("  ║  Pick a study track:              ║")
    track_keys = list(AVAILABLE_TRACKS.keys())
    for i, key in enumerate(track_keys, 1):
        label = AVAILABLE_TRACKS[key]
        print(f"  ║    {i}. {label:<30}║")
    track_choice = input("  ║  Track [1]: ").strip() or "1"
    try:
        track_idx = max(1, min(len(track_keys), int(track_choice))) - 1
    except ValueError:
        track_idx = 0
    study_track = track_keys[track_idx]

    print("  ║                                   ║")
    print("  ╚═══════════════════════════════════╝")
    print("\033[0m")

    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    config_text = f"""[gemini]
api_key = "{gemini_key}"
model = "{model}"
history_window = 10
system_prompt = "{system_prompt}"

[groq]
api_key = "{groq_key}"
model = "llama-3.1-8b-instant"

[display]
snow_intensity = 3
fps = 12
width = "auto"
theme = "glacial"
show_weather = false
weather_city = ""

[vitals]
poll_interval_secs = 2
show_per_core = false
disk_paths = [{disk_toml}]

[sherpa]
study_track = "{study_track}"
shuffle_on_startup = false
show_expedition_tracker = true

[keybinds]
journal = "ctrl-j"
clear_chat = "ctrl-l"
new_topic = "ctrl-n"
save_transcript = "ctrl-s"
per_core_toggle = "tab"
"""
    CONFIG_FILE.write_text(config_text)
    print(f"  Config written to {CONFIG_FILE}")
    print()


def main() -> None:
    """Main entry point."""
    # Handle --help
    if "--help" in sys.argv or "-h" in sys.argv:
        print("basecamp — Himalayan-themed terminal dashboard")
        print()
        print("Usage: basecamp [--setup]")
        print()
        print("Options:")
        print("  --setup    Re-run the first ascent setup wizard")
        print("  --help     Show this help message")
        return

    # Handle --setup
    if "--setup" in sys.argv or not CONFIG_FILE.exists():
        import os
        # Only run interactive setup if we have a terminal
        if os.isatty(sys.stdin.fileno()):
            _first_run_setup()
        elif not CONFIG_FILE.exists():
            print("No config file found. Run `basecamp --setup` interactively.")
            return

    from basecamp.app import run_app
    asyncio.run(run_app())


if __name__ == "__main__":
    main()
