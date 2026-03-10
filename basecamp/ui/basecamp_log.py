"""Footer ticker - time, weather, quotes, and joke of the day."""

from __future__ import annotations

import random
from datetime import datetime, date
from pathlib import Path

from basecamp.ui.theme import FG_ICE, FG_SLATE, FG_AMBER, FG_WHITE, BOLD, DIM, RESET

_DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _quotes_path() -> Path:
    return _DATA_DIR / "quotes.txt"


def _jokes_path() -> Path:
    return _DATA_DIR / "linux_jokes.txt"


def _load_lines(path: Path, fallback: str = "") -> list[str]:
    if not path.exists():
        return [fallback] if fallback else []
    return [line.strip() for line in path.read_text().splitlines() if line.strip()]


def _load_quotes() -> list[str]:
    return _load_lines(_quotes_path(), "The summit is what drives us, but the climb itself is what matters.")


def _load_jokes() -> list[str]:
    return _load_lines(_jokes_path())


class BasecampLog:
    """Manages the footer ticker with time, quotes, and joke of the day."""

    def __init__(self):
        self.quotes = _load_quotes()
        self.jokes = _load_jokes()
        self._quote_idx = random.randrange(len(self.quotes)) if self.quotes else 0
        self._last_minute = -1
        self._weather_text = ""
        self._joke_date: str = ""
        self._joke_idx: int = 0
        self._update_daily_joke()

    def set_weather(self, text: str) -> None:
        self._weather_text = text

    def _update_daily_joke(self) -> None:
        """Pick one joke per day, deterministic by date."""
        if not self.jokes:
            return
        today = date.today().isoformat()
        if today != self._joke_date:
            self._joke_date = today
            # Use date as seed for consistent daily pick
            day_seed = date.today().toordinal()
            self._joke_idx = day_seed % len(self.jokes)

    def joke_of_the_day(self) -> str:
        """Return today's Linux joke."""
        self._update_daily_joke()
        if not self.jokes:
            return ""
        return self.jokes[self._joke_idx]

    def _current_quote(self) -> str:
        if not self.quotes:
            return ""
        now = datetime.now()
        minute = now.minute
        if self._last_minute == -1:
            self._last_minute = minute
        elif (minute // 10) != (self._last_minute // 10):
            self._quote_idx = (self._quote_idx + 1) % len(self.quotes)
            self._last_minute = minute
        return self.quotes[self._quote_idx]

    def _ticker_text(self) -> tuple[str, str]:
        """Return (label, text) — alternates between quote and joke every 5 min."""
        now = datetime.now()
        # Even 5-min blocks show joke, odd show quote
        block = now.minute // 5
        if self.jokes and block % 2 == 0:
            return ("JOKE", self.joke_of_the_day())
        return ("", self._current_quote())

    def render(self, width: int = 80) -> str:
        """Return a single-line footer ticker string."""
        now = datetime.now()
        clock = now.strftime("%H:%M:%S")
        date_str = now.strftime("%a %d %b")

        label, text = self._ticker_text()

        parts = [f"{FG_ICE}> {FG_WHITE}{BOLD}{clock}{RESET}  {FG_SLATE}{date_str}{RESET}"]

        if self._weather_text:
            parts.append(f"{FG_SLATE}{self._weather_text}{RESET}")

        if text:
            # Truncate if needed to fit in width
            max_q = width - 40
            if len(text) > max_q > 10:
                text = text[:max_q - 3] + "..."
            if label:
                parts.append(f"{FG_AMBER}{label}:{RESET} {DIM}{FG_SLATE}{text}{RESET}")
            else:
                parts.append(f"{DIM}{FG_SLATE}\"{text}\"{RESET}")

        return "    ".join(parts)
