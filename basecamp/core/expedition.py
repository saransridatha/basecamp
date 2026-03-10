"""Expedition progress tracker — persists per-track study state."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from basecamp.config.settings import DATA_DIR

PROGRESS_FILE = DATA_DIR / "progress.json"


@dataclass
class ExpeditionState:
    track: str = "aws_saa_c03"
    studied_ids: list[str] = field(default_factory=list)
    studied_dates: list[str] = field(default_factory=list)  # ISO dates
    domains_completed: list[str] = field(default_factory=list)
    streak: int = 0
    last_study_date: str = ""


def load_expedition(track: str = "aws_saa_c03") -> ExpeditionState:
    """Load progress for a specific track from disk."""
    if not PROGRESS_FILE.exists():
        return ExpeditionState(track=track)
    try:
        with open(PROGRESS_FILE) as f:
            raw = json.load(f)
        # Per-track storage: top-level keys are track names
        if "tracks" in raw:
            t = raw["tracks"].get(track, {})
        elif "studied_ids" in raw:
            # Migrate old single-track format → treat as aws_saa_c03
            t = raw if track == "aws_saa_c03" else {}
        else:
            t = {}
        return ExpeditionState(
            track=track,
            studied_ids=t.get("studied_ids", []),
            studied_dates=t.get("studied_dates", []),
            domains_completed=t.get("domains_completed", []),
            streak=t.get("streak", 0),
            last_study_date=t.get("last_study_date", ""),
        )
    except (json.JSONDecodeError, KeyError):
        return ExpeditionState(track=track)


def save_expedition(state: ExpeditionState) -> None:
    """Persist progress for the current track to disk."""
    PROGRESS_FILE.parent.mkdir(parents=True, exist_ok=True)

    # Load existing data to preserve other tracks
    existing: dict = {}
    if PROGRESS_FILE.exists():
        try:
            with open(PROGRESS_FILE) as f:
                existing = json.load(f)
        except (json.JSONDecodeError, KeyError):
            pass

    # Migrate old format if needed
    if "studied_ids" in existing and "tracks" not in existing:
        old_data = {
            "studied_ids": existing.pop("studied_ids", []),
            "studied_dates": existing.pop("studied_dates", []),
            "domains_completed": existing.pop("domains_completed", []),
            "streak": existing.pop("streak", 0),
            "last_study_date": existing.pop("last_study_date", ""),
        }
        existing = {"tracks": {"aws_saa_c03": old_data}}

    if "tracks" not in existing:
        existing["tracks"] = {}

    existing["tracks"][state.track] = {
        "studied_ids": state.studied_ids,
        "studied_dates": state.studied_dates,
        "domains_completed": state.domains_completed,
        "streak": state.streak,
        "last_study_date": state.last_study_date,
    }

    with open(PROGRESS_FILE, "w") as f:
        json.dump(existing, f, indent=2)


def mark_studied(state: ExpeditionState, card_id: str) -> bool:
    """Mark a card as studied today. Returns True if it was newly added."""
    today = date.today().isoformat()
    if card_id in state.studied_ids:
        return False

    state.studied_ids.append(card_id)

    # Streak logic
    if state.last_study_date == "":
        state.streak = 1
    else:
        from datetime import timedelta
        last = date.fromisoformat(state.last_study_date)
        if date.today() - last == timedelta(days=1):
            state.streak += 1
        elif date.today() != last:
            state.streak = 1

    state.last_study_date = today
    if today not in state.studied_dates:
        state.studied_dates.append(today)

    save_expedition(state)
    return True


def expedition_progress(state: ExpeditionState, total_cards: int = 0) -> float:
    """Return fraction of total cards studied (0.0–1.0)."""
    total = total_cards or max(len(state.studied_ids), 1)
    return min(1.0, len(state.studied_ids) / total)
