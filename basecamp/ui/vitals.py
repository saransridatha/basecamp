"""Left panel - live system vitals display."""

from __future__ import annotations

from basecamp.core.proc_reader import VitalsState
from basecamp.ui.theme import (
    FG_WHITE, FG_ICE, FG_SLATE, FG_AMBER, BOLD, RESET,
    colored_bar, pad_line,
)


def _format_uptime(secs: float) -> str:
    days = int(secs // 86400)
    hours = int((secs % 86400) // 3600)
    mins = int((secs % 3600) // 60)
    parts = []
    if days:
        parts.append(f"{days}d")
    parts.append(f"{hours}h")
    parts.append(f"{mins}m")
    return " ".join(parts)


def render_vitals(
    state: VitalsState,
    width: int = 38,
    show_per_core: bool = False,
) -> list[str]:
    """Return a list of formatted lines for the vitals panel, each padded to `width`."""
    lines: list[str] = []

    lines.append(f"  {FG_WHITE}{BOLD}VITALS{RESET}  {FG_ICE}>{RESET}  {FG_SLATE}Expedition Status{RESET}")
    lines.append("")

    # CPU
    cpu_frac = state.cpu_percent / 100.0
    cores = len(state.cpu_per_core) if state.cpu_per_core else "?"
    lines.append(f"  {FG_ICE}^{RESET}  Altimeter (CPU)")
    lines.append(f"    {colored_bar(cpu_frac, 16)}  {state.cpu_percent:4.0f}%  {cores}-core")

    if show_per_core and state.cpu_per_core:
        for i, pct in enumerate(state.cpu_per_core):
            lines.append(f"    C{i}: {colored_bar(pct / 100.0, 10)} {pct:4.0f}%")
    lines.append("")

    # RAM
    ram_frac = state.ram_percent / 100.0
    lines.append(f"  {FG_ICE}o{RESET}  Oxygen (RAM)")
    lines.append(
        f"    {colored_bar(ram_frac, 16)}  "
        f"{state.ram_used_gb:.1f} / {state.ram_total_gb:.1f} GB"
    )
    lines.append("")

    # Disk
    lines.append(f"  {FG_ICE}*{RESET}  Storage (Disk)")
    for path, (used, total) in state.disk_usage.items():
        frac = used / total if total > 0 else 0
        lines.append(f"    {path:<6} {colored_bar(frac, 10)} {used:.0f}/{total:.0f} GB")
    lines.append("")

    # Network
    lines.append(f"  {FG_ICE}~{RESET}  Network")
    lines.append(f"    UP {state.net_tx_kbps:7.1f} KB/s  DN {state.net_rx_kbps:7.1f} KB/s")
    lines.append("")

    # Uptime
    lines.append(f"  {FG_ICE}>{RESET}  Uptime: {_format_uptime(state.uptime_secs)}")

    # Temperature
    if state.cpu_temp is not None:
        temp_color = FG_AMBER if state.cpu_temp > 70 else FG_SLATE
        lines.append(f"  {FG_ICE}T{RESET}  Temp: {temp_color}{state.cpu_temp:.0f}C{RESET}")

    # Load
    lines.append(f"  {FG_SLATE}Load: {state.load_avg[0]:.2f}  {state.load_avg[1]:.2f}  {state.load_avg[2]:.2f}{RESET}")

    # Pad every line to width
    return [pad_line(l, width) for l in lines]
