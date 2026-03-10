"""DevOps utilities — Docker, processes, ports, services, git status.

All readers use /proc, subprocess, or standard OS tools. No external deps.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path


# ── Docker ───────────────────────────────────────────────────────────────────

@dataclass
class ContainerInfo:
    running: int = 0
    stopped: int = 0
    containers: list[dict[str, str]] = field(default_factory=list)
    available: bool = False
    error: str = ""


# Keep alias for backward compat
DockerInfo = ContainerInfo


def _find_container_engine() -> str | None:
    """Return 'podman' or 'docker', preferring podman."""
    for cmd in ("podman", "docker"):
        try:
            subprocess.run([cmd, "--version"], capture_output=True, timeout=3)
            return cmd
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
    return None


def read_docker() -> ContainerInfo:
    """Read container status via podman/docker."""
    info = ContainerInfo()
    engine = _find_container_engine()
    if engine is None:
        info.error = "no container engine"
        return info
    try:
        result = subprocess.run(
            [engine, "ps", "-a", "--format", "{{.Names}}\t{{.Status}}\t{{.Image}}\t{{.Ports}}"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode != 0:
            info.error = result.stderr.strip()[:80]
            return info
        info.available = True
        for line in result.stdout.strip().splitlines():
            parts = line.split("\t")
            if len(parts) >= 3:
                name, status, image = parts[0], parts[1], parts[2]
                ports = parts[3] if len(parts) > 3 else ""
                is_up = status.lower().startswith("up")
                if is_up:
                    info.running += 1
                else:
                    info.stopped += 1
                info.containers.append({
                    "name": name, "status": status,
                    "image": image, "ports": ports,
                })
    except FileNotFoundError:
        info.error = f"{engine} not found"
    except subprocess.TimeoutExpired:
        info.error = f"{engine} timeout"
    except Exception as e:
        info.error = str(e)[:80]
    return info


# ── Top Processes ────────────────────────────────────────────────────────────

@dataclass
class ProcessInfo:
    pid: int
    user: str
    cpu: float
    mem: float
    command: str


def read_top_processes(n: int = 5) -> list[ProcessInfo]:
    """Read top N processes by CPU usage from /proc."""
    procs: list[ProcessInfo] = []
    try:
        result = subprocess.run(
            ["ps", "aux", "--sort=-pcpu"],
            capture_output=True, text=True, timeout=5,
        )
        for line in result.stdout.strip().splitlines()[1:n + 1]:
            parts = line.split(None, 10)
            if len(parts) >= 11:
                procs.append(ProcessInfo(
                    pid=int(parts[1]),
                    user=parts[0][:12],
                    cpu=float(parts[2]),
                    mem=float(parts[3]),
                    command=parts[10][:50],
                ))
    except Exception:
        pass
    return procs


# ── Listening Ports ──────────────────────────────────────────────────────────

@dataclass
class PortInfo:
    proto: str
    port: int
    pid: str
    process: str


def read_listening_ports() -> list[PortInfo]:
    """Read listening ports via ss command."""
    ports: list[PortInfo] = []
    try:
        result = subprocess.run(
            ["ss", "-tlnp"],
            capture_output=True, text=True, timeout=5,
        )
        for line in result.stdout.strip().splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 5:
                local = parts[3]
                port_str = local.rsplit(":", 1)[-1] if ":" in local else "0"
                try:
                    port = int(port_str)
                except ValueError:
                    continue
                proc_info = parts[5] if len(parts) > 5 else ""
                pid = ""
                pname = ""
                if "pid=" in proc_info:
                    pid = proc_info.split("pid=")[1].split(",")[0].split(")")[0]
                if '"' in proc_info:
                    pname = proc_info.split('"')[1] if '"' in proc_info else ""
                ports.append(PortInfo(proto="tcp", port=port, pid=pid, process=pname[:30]))
    except Exception:
        pass
    return ports


# ── Systemd Services ─────────────────────────────────────────────────────────

@dataclass
class ServiceInfo:
    name: str
    status: str  # "active", "inactive", "failed"
    sub_state: str  # "running", "dead", "exited"


WATCH_SERVICES = [
    "podman", "sshd", "nginx", "httpd", "postgresql", "redis",
    "kubelet", "containerd", "firewalld", "NetworkManager",
    "crond", "chronyd",
]


def read_services() -> list[ServiceInfo]:
    """Check status of common DevOps services."""
    services: list[ServiceInfo] = []
    for svc in WATCH_SERVICES:
        try:
            result = subprocess.run(
                ["systemctl", "is-active", svc],
                capture_output=True, text=True, timeout=3,
            )
            status = result.stdout.strip()
            if status in ("active", "inactive", "failed", "activating"):
                sub = ""
                try:
                    r2 = subprocess.run(
                        ["systemctl", "show", svc, "--property=SubState", "--value"],
                        capture_output=True, text=True, timeout=3,
                    )
                    sub = r2.stdout.strip()
                except Exception:
                    pass
                services.append(ServiceInfo(name=svc, status=status, sub_state=sub))
        except Exception:
            continue
    return services


# ── Git Info ─────────────────────────────────────────────────────────────────

@dataclass
class GitInfo:
    branch: str = ""
    dirty: int = 0
    staged: int = 0
    untracked: int = 0
    ahead: int = 0
    behind: int = 0
    repo_name: str = ""
    available: bool = False


def read_git(path: str = ".") -> GitInfo:
    """Read git status for the given directory."""
    info = GitInfo()
    try:
        def _git(*args: str) -> str:
            r = subprocess.run(
                ["git", "-C", path] + list(args),
                capture_output=True, text=True, timeout=5,
            )
            return r.stdout.strip() if r.returncode == 0 else ""

        branch = _git("rev-parse", "--abbrev-ref", "HEAD")
        if not branch:
            return info
        info.available = True
        info.branch = branch

        # Repo name from remote or folder
        remote = _git("remote", "get-url", "origin")
        if remote:
            info.repo_name = remote.rsplit("/", 1)[-1].replace(".git", "")
        else:
            info.repo_name = Path(os.path.abspath(path)).name

        # Status counts
        status = _git("status", "--porcelain")
        for line in status.splitlines():
            if not line:
                continue
            idx, wt = line[0], line[1]
            if idx == "?" and wt == "?":
                info.untracked += 1
            elif idx != " " and idx != "?":
                info.staged += 1
            if wt != " " and wt != "?":
                info.dirty += 1

        # Ahead/behind
        ab = _git("rev-list", "--left-right", "--count", f"{branch}...@{{u}}")
        if ab and "\t" in ab:
            parts = ab.split("\t")
            info.ahead = int(parts[0])
            info.behind = int(parts[1])
    except Exception:
        pass
    return info


# ── Formatted Summaries ─────────────────────────────────────────────────────

def docker_summary(info: ContainerInfo) -> str:
    if not info.available:
        return f"Containers: {info.error or 'not available'}"
    return f"Containers: {info.running} running, {info.stopped} stopped"


def procs_summary(procs: list[ProcessInfo]) -> str:
    lines = ["Top processes by CPU:"]
    for p in procs[:5]:
        lines.append(f"  {p.pid:>6}  {p.cpu:5.1f}%  {p.mem:5.1f}%  {p.user:<10} {p.command}")
    return "\n".join(lines)


def ports_summary(ports: list[PortInfo]) -> str:
    if not ports:
        return "No listening TCP ports detected"
    lines = [f"Listening ports ({len(ports)} total):"]
    for p in ports[:10]:
        lines.append(f"  :{p.port:<6}  {p.process:<20} pid={p.pid}")
    return "\n".join(lines)


def services_summary(svcs: list[ServiceInfo]) -> str:
    if not svcs:
        return "No monitored services found"
    lines = ["Service status:"]
    for s in svcs:
        icon = "+" if s.status == "active" else "-" if s.status == "inactive" else "!"
        lines.append(f"  [{icon}] {s.name:<18} {s.status} ({s.sub_state})")
    return "\n".join(lines)


def git_summary(info: GitInfo) -> str:
    if not info.available:
        return "Git: not a repository"
    parts = [f"Git: {info.repo_name} @ {info.branch}"]
    if info.dirty:
        parts.append(f"{info.dirty} modified")
    if info.staged:
        parts.append(f"{info.staged} staged")
    if info.untracked:
        parts.append(f"{info.untracked} untracked")
    if info.ahead:
        parts.append(f"ahead {info.ahead}")
    if info.behind:
        parts.append(f"behind {info.behind}")
    return " | ".join(parts)
