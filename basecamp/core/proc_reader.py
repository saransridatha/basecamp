"""Reads Linux /proc filesystem for system vitals — zero external dependencies."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class VitalsState:
    """Shared mutable state written by the reader, read by the panel."""
    cpu_percent: float = 0.0
    cpu_per_core: list[float] = field(default_factory=list)
    ram_total_gb: float = 0.0
    ram_used_gb: float = 0.0
    ram_percent: float = 0.0
    disk_usage: dict[str, tuple[float, float]] = field(default_factory=dict)  # path → (used_gb, total_gb)
    net_rx_kbps: float = 0.0
    net_tx_kbps: float = 0.0
    uptime_secs: float = 0.0
    load_avg: tuple[float, float, float] = (0.0, 0.0, 0.0)
    cpu_temp: float | None = None


def _read_cpu_times() -> tuple[list[int], list[list[int]]]:
    """Return (total_times, per_core_times) from /proc/stat."""
    lines = Path("/proc/stat").read_text().splitlines()
    total = list(map(int, lines[0].split()[1:]))
    cores = []
    for line in lines[1:]:
        if line.startswith("cpu"):
            cores.append(list(map(int, line.split()[1:])))
        else:
            break
    return total, cores


def _calc_cpu_percent(prev: list[int], cur: list[int]) -> float:
    prev_idle = prev[3] + (prev[4] if len(prev) > 4 else 0)
    cur_idle = cur[3] + (cur[4] if len(cur) > 4 else 0)
    prev_total = sum(prev)
    cur_total = sum(cur)
    total_d = cur_total - prev_total
    idle_d = cur_idle - prev_idle
    if total_d == 0:
        return 0.0
    return ((total_d - idle_d) / total_d) * 100.0


def _read_meminfo() -> tuple[float, float]:
    """Return (total_gb, available_gb)."""
    info: dict[str, int] = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        parts = line.split()
        if parts[0].rstrip(":") in ("MemTotal", "MemAvailable"):
            info[parts[0].rstrip(":")] = int(parts[1])  # in kB
    total = info.get("MemTotal", 0) / (1024 * 1024)
    avail = info.get("MemAvailable", 0) / (1024 * 1024)
    return total, avail


def _read_net_bytes() -> tuple[int, int]:
    """Return total (rx_bytes, tx_bytes) across all non-lo interfaces."""
    rx, tx = 0, 0
    for line in Path("/proc/net/dev").read_text().splitlines()[2:]:
        parts = line.split()
        iface = parts[0].rstrip(":")
        if iface == "lo":
            continue
        rx += int(parts[1])
        tx += int(parts[9])
    return rx, tx


def _read_disk_usage(paths: list[str]) -> dict[str, tuple[float, float]]:
    """Return {path: (used_gb, total_gb)} using os.statvfs."""
    import os
    result = {}
    for p in paths:
        try:
            st = os.statvfs(p)
            total = (st.f_blocks * st.f_frsize) / (1024**3)
            free = (st.f_bavail * st.f_frsize) / (1024**3)
            result[p] = (total - free, total)
        except OSError:
            pass
    return result


def _read_uptime() -> float:
    return float(Path("/proc/uptime").read_text().split()[0])


def _read_loadavg() -> tuple[float, float, float]:
    parts = Path("/proc/loadavg").read_text().split()
    return float(parts[0]), float(parts[1]), float(parts[2])


def _read_cpu_temp() -> float | None:
    """Try to read CPU temp from thermal zones."""
    thermal = Path("/sys/class/thermal")
    if not thermal.exists():
        return None
    for zone in sorted(thermal.iterdir()):
        type_file = zone / "type"
        temp_file = zone / "temp"
        if type_file.exists() and temp_file.exists():
            try:
                ztype = type_file.read_text().strip()
                if "cpu" in ztype.lower() or "x86" in ztype.lower() or ztype.startswith("thermal"):
                    return int(temp_file.read_text().strip()) / 1000.0
            except (ValueError, OSError):
                continue
    return None


async def vitals_loop(state: VitalsState, poll_interval: float = 2.0, disk_paths: list[str] | None = None):
    """Async loop that continuously updates VitalsState."""
    if disk_paths is None:
        disk_paths = ["/", "/home"]

    prev_total, prev_cores = _read_cpu_times()
    prev_rx, prev_tx = _read_net_bytes()

    while True:
        await asyncio.sleep(poll_interval)

        # CPU
        cur_total, cur_cores = _read_cpu_times()
        state.cpu_percent = _calc_cpu_percent(prev_total, cur_total)
        state.cpu_per_core = [
            _calc_cpu_percent(pc, cc)
            for pc, cc in zip(prev_cores, cur_cores)
        ]
        prev_total, prev_cores = cur_total, cur_cores

        # RAM
        total, avail = _read_meminfo()
        state.ram_total_gb = total
        state.ram_used_gb = total - avail
        state.ram_percent = ((total - avail) / total * 100) if total > 0 else 0

        # Disk
        state.disk_usage = _read_disk_usage(disk_paths)

        # Network
        cur_rx, cur_tx = _read_net_bytes()
        state.net_rx_kbps = (cur_rx - prev_rx) / poll_interval / 1024
        state.net_tx_kbps = (cur_tx - prev_tx) / poll_interval / 1024
        prev_rx, prev_tx = cur_rx, cur_tx

        # Uptime & load
        state.uptime_secs = _read_uptime()
        state.load_avg = _read_loadavg()

        # Temperature
        state.cpu_temp = _read_cpu_temp()
