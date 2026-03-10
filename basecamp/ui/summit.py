"""Mountain art store — loads 15 legendary Himalayan peak arts.

Each peak has a distinct ASCII silhouette stored in data/art/peaks/.
One peak is randomly selected per launch.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path

from basecamp.ui.theme import (
    FG_WHITE, FG_ICE, FG_SLATE, FG_FOREST, FG_SNOW, FG_AMBER, DIM, BOLD, RESET,
)

# ── Data Structures ──────────────────────────────────────────────────────────

@dataclass
class Peak:
    name: str
    elevation: str
    region: str
    subtitle: str
    art_lines: list[str]


# ── Art Loading ──────────────────────────────────────────────────────────────

def _peaks_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "art" / "peaks"


def load_peaks() -> list[Peak]:
    """Load all peak art files from data/art/peaks/."""
    peaks: list[Peak] = []
    d = _peaks_dir()
    if not d.exists():
        return peaks
    for f in sorted(d.glob("*.txt")):
        lines = f.read_text().splitlines()
        if not lines:
            continue
        # First line: NAME | elevation | region | subtitle
        header = lines[0]
        art = lines[1:]
        parts = [p.strip() for p in header.split("|")]
        name = parts[0] if len(parts) > 0 else f.stem
        elev = parts[1] if len(parts) > 1 else ""
        region = parts[2] if len(parts) > 2 else ""
        subtitle = parts[3] if len(parts) > 3 else ""
        peaks.append(Peak(name=name, elevation=elev, region=region, subtitle=subtitle, art_lines=art))
    return peaks


def pick_peak(peaks: list[Peak]) -> Peak | None:
    """Select a random peak."""
    if not peaks:
        return None
    return random.choice(peaks)


# ── Art Centering ────────────────────────────────────────────────────────────

def center_art(peak: Peak, term_width: int) -> list[str]:
    """Center the art lines within the terminal width."""
    max_art_w = max((len(line) for line in peak.art_lines), default=0)
    pad = max(0, (term_width - max_art_w) // 2)
    return [" " * pad + line for line in peak.art_lines]


# ── Colorize Mountain Art ────────────────────────────────────────────────────

def colorize_art(lines: list[str]) -> list[str]:
    """Apply layered colour scheme to the mountain lines."""
    colored = []
    total = len(lines)
    for i, line in enumerate(lines):
        frac = i / max(total - 1, 1)
        if frac < 0.15:
            colored.append(f"{FG_SNOW}{DIM}{line}{RESET}")
        elif frac < 0.45:
            colored.append(f"{FG_WHITE}{line}{RESET}")
        elif frac < 0.70:
            colored.append(f"{FG_ICE}{line}{RESET}")
        elif frac < 0.85:
            colored.append(f"{FG_SLATE}{line}{RESET}")
        else:
            colored.append(f"{FG_FOREST}{line}{RESET}")
    return colored


def peak_header(peak: Peak, term_width: int) -> str:
    """Return a centered peak name + elevation header line."""
    label = f"{peak.name}  {peak.elevation}  {peak.region}"
    if peak.subtitle:
        label += f"  -- {peak.subtitle}"
    pad = max(0, (term_width - len(label)) // 2)
    return f"{' ' * pad}{FG_AMBER}{BOLD}{label}{RESET}"
