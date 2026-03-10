"""Study track trivia database and daily card logic."""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from datetime import date
from pathlib import Path

TRACKS_DIR = Path(__file__).resolve().parent.parent / "data" / "tracks"

AVAILABLE_TRACKS: dict[str, str] = {
    "aws_saa_c03": "AWS Solutions Architect (SAA-C03)",
    "linux": "Linux & Sysadmin",
    "docker_k8s": "Docker & Kubernetes",
    "python": "Python",
    "networking": "Networking",
}


@dataclass
class TriviaCard:
    id: str
    domain: str
    title: str
    body: str
    tags: list[str]
    difficulty: int


def _track_path(track: str) -> Path:
    return TRACKS_DIR / f"{track}.json"


def load_trivia(track: str = "aws_saa_c03") -> list[TriviaCard]:
    """Load all trivia cards for a given study track."""
    p = _track_path(track)
    if not p.exists():
        return []
    with open(p) as f:
        raw = json.load(f)
    return [
        TriviaCard(
            id=c["id"],
            domain=c["domain"],
            title=c["title"],
            body=c["body"],
            tags=c.get("tags", []),
            difficulty=c.get("difficulty", 1),
        )
        for c in raw
    ]


def daily_card(cards: list[TriviaCard]) -> TriviaCard | None:
    """Return a consistent card for today (seeded by date)."""
    if not cards:
        return None
    seed = date.today().toordinal()
    rng = random.Random(seed)
    return rng.choice(cards)


def shuffle_card(cards: list[TriviaCard], exclude_id: str = "") -> TriviaCard | None:
    """Pick a random card, avoiding the current one if possible."""
    if not cards:
        return None
    pool = [c for c in cards if c.id != exclude_id] or cards
    return random.choice(pool)
