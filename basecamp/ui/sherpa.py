"""Right panel — study track trivia + expedition tracker + OPS display."""

from __future__ import annotations

from basecamp.core.trivia import TriviaCard
from basecamp.core.devops import DockerInfo, GitInfo
from basecamp.core.expedition import ExpeditionState, expedition_progress
from basecamp.ui.theme import (
    FG_WHITE, FG_ICE, FG_SLATE, FG_AMBER, FG_FOREST, BOLD, RESET,
    render_bar,
)


def render_sherpa(
    card: TriviaCard | None,
    expedition: ExpeditionState,
    total_cards: int = 0,
    track_name: str = "",
    width: int = 42,
    docker: DockerInfo | None = None,
    git: GitInfo | None = None,
) -> list[str]:
    """Return formatted lines for the Sherpa panel."""
    lines: list[str] = []

    header = f"THE SHERPA  >  {track_name}" if track_name else "THE SHERPA  >  Today's Ridge"
    lines.append(f"{FG_WHITE}{BOLD}  {header}{RESET}")
    lines.append("")

    if card:
        lines.append(f"  {FG_ICE}Concept:{RESET} {card.title}")
        lines.append("")
        # Word-wrap body text
        words = card.body.split()
        line = "  "
        for w in words:
            if len(line) + len(w) + 1 > width - 2:
                lines.append(f"{FG_SLATE}{line}{RESET}")
                line = "  " + w
            else:
                line += " " + w if len(line) > 2 else w
        if line.strip():
            lines.append(f"{FG_SLATE}{line}{RESET}")
    else:
        lines.append(f"  {FG_SLATE}No trivia cards loaded.{RESET}")

    lines.append("")
    lines.append(f"  {FG_ICE}{'-' * (width - 4)}{RESET}")

    # Expedition progress
    progress = expedition_progress(expedition, total_cards=total_cards)
    studied = len(expedition.studied_ids)
    total = total_cards or studied or 1
    bar = render_bar(progress, 16)
    lines.append("")
    lines.append(f"  {FG_ICE}Expedition Progress{RESET}  {bar}  {studied}/{total}")
    lines.append(f"  {FG_SLATE}Streak: {expedition.streak} day{'s' if expedition.streak != 1 else ''}{RESET}")

    if expedition.domains_completed:
        lines.append(f"  {FG_SLATE}Domains crested: {', '.join(expedition.domains_completed)}{RESET}")

    lines.append("")
    lines.append(f"  {FG_AMBER}[ m ] Mark studied   [ s ] Shuffle{RESET}")

    # -- OPS Section --
    lines.append("")
    lines.append(f"  {FG_ICE}{'-' * (width - 4)}{RESET}")
    lines.append(f"  {FG_WHITE}{BOLD}OPS{RESET}")

    # Containers
    if docker is not None:
        if docker.available:
            dcolor = FG_FOREST if docker.running > 0 else FG_SLATE
            lines.append(f"  {FG_ICE}C{RESET}  Containers: {dcolor}{docker.running} up{RESET} / {docker.stopped} stopped")
        elif docker.error:
            lines.append(f"  {FG_ICE}C{RESET}  Containers: {FG_SLATE}{docker.error}{RESET}")

    # Git
    if git is not None and git.available:
        gparts = [f"{git.repo_name}@{git.branch}"]
        if git.dirty:
            gparts.append(f"{FG_AMBER}{git.dirty}M{RESET}")
        if git.untracked:
            gparts.append(f"{FG_SLATE}{git.untracked}?{RESET}")
        if git.ahead:
            gparts.append(f"{FG_FOREST}+{git.ahead}{RESET}")
        if git.behind:
            gparts.append(f"{FG_AMBER}-{git.behind}{RESET}")
        lines.append(f"  {FG_ICE}G{RESET}  {' '.join(gparts)}")

    return lines
