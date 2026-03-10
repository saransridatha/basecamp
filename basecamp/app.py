"""Top-level orchestrator - assembles the asyncio task graph and manages the TUI."""

from __future__ import annotations

import asyncio
import os
import signal
import sys
import termios
import tty

from basecamp.config.settings import Settings, load_settings, update_config_value
from basecamp.core.trivia import daily_card, load_trivia, shuffle_card, AVAILABLE_TRACKS
from basecamp.core.devops import (
    DockerInfo, GitInfo, read_docker, read_git,
    read_top_processes, read_listening_ports, read_services,
    docker_summary, procs_summary, ports_summary, services_summary, git_summary,
)
from basecamp.core.expedition import load_expedition, mark_studied
from basecamp.core.gemini_client import GeminiClient
from basecamp.core.proc_reader import VitalsState, vitals_loop
from basecamp.ui.basecamp_log import BasecampLog
from basecamp.ui.radio import RadioPanel
from basecamp.ui.sherpa import render_sherpa
from basecamp.ui.summit import (
    Peak, load_peaks, pick_peak, center_art, colorize_art, peak_header,
)
from basecamp.ui.theme import (
    FG_ICE, FG_SLATE, FG_WHITE, FG_AMBER, BOLD, RESET,
    hline, pad_line,
)
from basecamp.ui.vitals import render_vitals


def _term_size() -> tuple[int, int]:
    try:
        cols, rows = os.get_terminal_size()
    except OSError:
        cols, rows = 120, 40
    return cols, rows


class BasecampApp:
    """Main application class."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.running = False
        self._lock = asyncio.Lock()

        # State
        self.vitals = VitalsState()
        self.study_track = settings.sherpa.study_track
        self.expedition = load_expedition(self.study_track)

        # Trivia
        self.trivia_cards = load_trivia(self.study_track)
        self.current_card = daily_card(self.trivia_cards)

        # Gemini + Groq fallback
        self.gemini = GeminiClient(
            api_key=settings.gemini.api_key,
            model=settings.gemini.model,
            history_window=settings.gemini.history_window,
            system_prompt=settings.gemini.system_prompt,
            groq_api_key=settings.groq.api_key,
            groq_model=settings.groq.model,
        )
        self.radio = RadioPanel(self.gemini)

        # Footer
        self.basecamp = BasecampLog()

        # Terminal + peaks
        self.cols, self.rows = _term_size()
        self.peaks = load_peaks()
        self.current_peak: Peak | None = None
        self.art_colored: list[str] = []
        self.art_height = 0

        # DevOps state (refreshed periodically)
        self.docker_info = DockerInfo()
        self.git_info = GitInfo()

        # Input state - we manage the buffer and echoing ourselves
        self._input_buf = ""
        self._orig_termios = None

    def _setup(self):
        self.cols, self.rows = _term_size()
        self.current_peak = pick_peak(self.peaks)
        if self.current_peak:
            raw = center_art(self.current_peak, self.cols)
            self.art_colored = colorize_art(raw)
            # Prepend the peak header line
            header = peak_header(self.current_peak, self.cols)
            self.art_colored.insert(0, header)
            self.art_height = len(self.art_colored)
        else:
            self.art_colored = []
            self.art_height = 0

    def _enter_raw_mode(self):
        """Switch stdin to raw mode so we control all echoing."""
        fd = sys.stdin.fileno()
        self._orig_termios = termios.tcgetattr(fd)
        tty.setcbreak(fd)  # cbreak: no echo, no line buffering, signals still work

    def _restore_terminal(self):
        """Restore the original terminal settings."""
        if self._orig_termios is not None:
            fd = sys.stdin.fileno()
            termios.tcsetattr(fd, termios.TCSADRAIN, self._orig_termios)
            self._orig_termios = None

    def _build_frame(self) -> str:
        """Build the entire screen as a single string buffer."""
        buf: list[str] = []
        cols = self.cols
        rows = self.rows
        half = cols // 2

        # Hide cursor during frame write
        buf.append("\033[?25l")

        # -- Summit art --
        for i, line in enumerate(self.art_colored):
            buf.append(f"\033[{i+1};1H\033[2K{pad_line(line, cols)}")

        # -- Top divider --
        div_row = self.art_height + 1
        buf.append(f"\033[{div_row};1H\033[2K{FG_ICE}{hline(cols)}{RESET}")

        # -- Panels: Vitals | Sherpa --
        vitals_w = half - 1
        sherpa_w = cols - half - 1

        vitals_lines = render_vitals(
            self.vitals, width=vitals_w,
            show_per_core=self.settings.vitals.show_per_core,
        )
        sherpa_lines = render_sherpa(
            self.current_card, self.expedition,
            total_cards=len(self.trivia_cards),
            track_name=AVAILABLE_TRACKS.get(self.study_track, self.study_track),
            width=sherpa_w,
            docker=self.docker_info, git=self.git_info,
        )

        max_h = max(len(vitals_lines), len(sherpa_lines))
        while len(vitals_lines) < max_h:
            vitals_lines.append(" " * vitals_w)
        while len(sherpa_lines) < max_h:
            sherpa_lines.append(" " * sherpa_w)

        sep = f"{FG_ICE}|{RESET}"
        for i in range(max_h):
            r = div_row + 1 + i
            vl = pad_line(vitals_lines[i], vitals_w)
            sl = pad_line(sherpa_lines[i], sherpa_w)
            buf.append(f"\033[{r};1H\033[2K{vl}{sep}{sl}")

        # -- Mid divider --
        mid_div = div_row + 1 + max_h
        buf.append(f"\033[{mid_div};1H\033[2K{FG_ICE}{hline(cols)}{RESET}")

        # -- Radio panel --
        footer_row = rows - 2
        radio_start = mid_div + 1
        radio_avail = footer_row - radio_start
        chat_lines = max(2, radio_avail - 4)

        radio_lines = self.radio.render(width=cols, max_lines=chat_lines)

        for i, line in enumerate(radio_lines):
            r = radio_start + i
            if r >= footer_row:
                break
            buf.append(f"\033[{r};1H\033[2K{pad_line(line, cols)}")

        # Clear unused lines between radio and footer
        for r in range(radio_start + len(radio_lines), footer_row):
            buf.append(f"\033[{r};1H\033[2K")

        # -- Footer --
        footer_text = self.basecamp.render(width=cols)
        footer_div = f"  {FG_SLATE}{'-' * (cols - 4)}{RESET}"
        buf.append(f"\033[{rows-2};1H\033[2K{pad_line(footer_div, cols)}")
        buf.append(f"\033[{rows-1};1H\033[2K{pad_line(footer_text, cols)}")

        # -- Input prompt --
        prompt = f"  {FG_ICE}BASECAMP >{RESET} {self._input_buf}"
        buf.append(f"\033[{rows};1H\033[2K{prompt}")

        # Position cursor right after the typed text and show it
        cursor_col = 15 + len(self._input_buf)  # "  BASECAMP > " = 14, +1 for next pos
        buf.append(f"\033[{rows};{cursor_col}H")
        buf.append("\033[?25h")

        return "".join(buf)

    async def _redraw(self):
        """Build full frame buffer and write it atomically."""
        frame = self._build_frame()
        async with self._lock:
            sys.stdout.write(frame)
            sys.stdout.flush()

    async def _panel_loop(self):
        """Periodically redraw the screen."""
        while self.running:
            try:
                await self._redraw()
            except Exception:
                pass
            await asyncio.sleep(1.0)

    async def _input_loop(self):
        """Read input char-by-char in raw mode. We handle echoing via the frame buffer."""
        loop = asyncio.get_event_loop()
        fd = sys.stdin.fileno()

        while self.running:
            try:
                # Wait for a byte from stdin without blocking the event loop
                data = await loop.run_in_executor(None, self._read_one_byte, fd)
                if data is None:
                    continue

                b = data[0] if isinstance(data, (bytes, bytearray)) else ord(data)

                if b == 3:  # Ctrl+C
                    self.running = False
                    break
                elif b == 13 or b == 10:  # Enter
                    text = self._input_buf.strip()
                    self._input_buf = ""
                    if text:
                        await self._handle_command(text)
                    await self._redraw()
                elif b == 127 or b == 8:  # Backspace / Delete
                    if self._input_buf:
                        self._input_buf = self._input_buf[:-1]
                        await self._redraw()
                elif b == 27:  # Escape sequence (arrow keys, etc.)
                    try:
                        b2_raw = await asyncio.wait_for(
                            loop.run_in_executor(None, self._read_one_byte, fd),
                            timeout=0.05
                        )
                        b3_raw = await asyncio.wait_for(
                            loop.run_in_executor(None, self._read_one_byte, fd),
                            timeout=0.05
                        )
                        if b2_raw and b3_raw:
                            b2 = b2_raw[0] if isinstance(b2_raw, (bytes, bytearray)) else ord(b2_raw)
                            b3 = b3_raw[0] if isinstance(b3_raw, (bytes, bytearray)) else ord(b3_raw)
                            if b2 == 91:  # CSI sequence: ESC [ <code>
                                if b3 == 65:  # Up arrow
                                    self.radio.scroll_up(3)
                                    await self._redraw()
                                elif b3 == 66:  # Down arrow
                                    self.radio.scroll_down(3)
                                    await self._redraw()
                    except asyncio.TimeoutError:
                        pass
                elif b == 12:  # Ctrl+L - force full redraw
                    sys.stdout.write("\033[2J")
                    sys.stdout.flush()
                    await self._redraw()
                elif 32 <= b < 127:  # Printable ASCII
                    self._input_buf += chr(b)
                    # Quick update: just redraw the input line + cursor position
                    async with self._lock:
                        prompt = f"  {FG_ICE}BASECAMP >{RESET} {self._input_buf}"
                        cursor_col = 15 + len(self._input_buf)
                        sys.stdout.write(
                            f"\033[?25l"
                            f"\033[{self.rows};1H\033[2K{prompt}"
                            f"\033[{self.rows};{cursor_col}H"
                            f"\033[?25h"
                        )
                        sys.stdout.flush()

            except (EOFError, OSError):
                break
            except Exception:
                pass

    @staticmethod
    def _read_one_byte(fd: int) -> bytes | None:
        """Blocking read of one byte from fd. Called via run_in_executor."""
        try:
            return os.read(fd, 1)
        except OSError:
            return None

    async def _handle_command(self, text: str):
        """Process a submitted command."""
        cmd = text.lower().strip()
        if cmd in ("exit", "quit"):
            self.running = False
            return
        elif cmd == "m":
            if self.current_card:
                mark_studied(self.expedition, self.current_card.id)
        elif cmd == "s":
            exclude = self.current_card.id if self.current_card else ""
            self.current_card = shuffle_card(self.trivia_cards, exclude)
        elif cmd.startswith("/explain") and self.current_card:
            await self.radio.send_message(
                f"Explain this concept in depth: "
                f"{self.current_card.title}. {self.current_card.body}"
            )
        elif cmd.startswith("/vitals"):
            summary = (
                f"CPU: {self.vitals.cpu_percent:.0f}%, "
                f"RAM: {self.vitals.ram_used_gb:.1f}/{self.vitals.ram_total_gb:.1f}GB, "
                f"Load: {self.vitals.load_avg[0]:.1f}"
            )
            await self.radio.send_message(
                f"Analyse these system stats and flag concerns: {summary}"
            )
        elif cmd.startswith("/docker"):
            info = read_docker()
            await self.radio.send_message(
                f"Analyse this Docker status and suggest actions: {docker_summary(info)}"
            )
        elif cmd.startswith("/procs"):
            procs = read_top_processes(8)
            await self.radio.send_message(
                f"Analyse these top processes, flag anything suspicious:\n{procs_summary(procs)}"
            )
        elif cmd.startswith("/ports"):
            ports = read_listening_ports()
            await self.radio.send_message(
                f"Analyse these open ports, flag security concerns:\n{ports_summary(ports)}"
            )
        elif cmd.startswith("/services"):
            svcs = read_services()
            await self.radio.send_message(
                f"Analyse these service statuses, flag failures:\n{services_summary(svcs)}"
            )
        elif cmd.startswith("/git"):
            git = read_git()
            await self.radio.send_message(
                f"Summarise this git status: {git_summary(git)}"
            )
        elif cmd.startswith("/track"):
            await self._handle_track_switch(cmd)
        elif cmd == "/help":
            self.radio.scroll_offset = 0
            self.radio.chat_log.append(
                f"{FG_AMBER}COMMANDS:{RESET} /docker /procs /ports /services /git /vitals /explain /track /joke /help /clear"
            )
            self.radio.chat_log.append(
                f"{FG_SLATE}  m=mark studied  s=shuffle trivia  exit=quit{RESET}"
            )
        else:
            await self.radio.send_message(text)

    async def _handle_track_switch(self, cmd: str):
        """Handle /track command — list tracks or switch to a new one."""
        self.radio.scroll_offset = 0
        parts = cmd.split(maxsplit=1)
        track_keys = list(AVAILABLE_TRACKS.keys())

        if len(parts) == 1:
            # Show available tracks
            self.radio.chat_log.append(f"{FG_AMBER}STUDY TRACKS:{RESET}")
            for i, key in enumerate(track_keys, 1):
                marker = " *" if key == self.study_track else ""
                self.radio.chat_log.append(
                    f"  {FG_ICE}{i}.{RESET} {AVAILABLE_TRACKS[key]}{FG_AMBER}{marker}{RESET}"
                )
            self.radio.chat_log.append(f"{FG_SLATE}  /track <number> to switch{RESET}")
            return

        # Switch to the given track
        choice = parts[1].strip()
        try:
            idx = int(choice) - 1
            if not (0 <= idx < len(track_keys)):
                raise ValueError
        except ValueError:
            # Try matching by name/key
            match = None
            for key in track_keys:
                if choice in key or choice.lower() in AVAILABLE_TRACKS[key].lower():
                    match = key
                    break
            if not match:
                self.radio.chat_log.append(f"{FG_SLATE}Unknown track. Type /track to list.{RESET}")
                return
            idx = track_keys.index(match)

        new_track = track_keys[idx]
        if new_track == self.study_track:
            self.radio.chat_log.append(f"{FG_SLATE}Already on {AVAILABLE_TRACKS[new_track]}.{RESET}")
            return

        # Hot-swap track
        self.study_track = new_track
        self.settings.sherpa.study_track = new_track
        self.trivia_cards = load_trivia(new_track)
        self.expedition = load_expedition(new_track)
        self.current_card = daily_card(self.trivia_cards)

        # Persist to config file
        update_config_value("sherpa", "study_track", new_track)

        self.radio.chat_log.append(
            f"{FG_AMBER}Switched to:{RESET} {AVAILABLE_TRACKS[new_track]} "
            f"{FG_SLATE}({len(self.trivia_cards)} cards){RESET}"
        )

    async def _weather_loop(self):
        """Periodically fetch weather."""
        while self.running:
            if self.settings.display.show_weather and self.settings.display.weather_city:
                try:
                    import httpx
                    async with httpx.AsyncClient(timeout=5.0) as client:
                        resp = await client.get(
                            f"https://wttr.in/{self.settings.display.weather_city}",
                            params={"format": "%C+%t"},
                            headers={"User-Agent": "basecamp"},
                        )
                        if resp.status_code == 200:
                            self.basecamp.set_weather(resp.text.strip())
                except Exception:
                    pass
            await asyncio.sleep(600)

    async def _devops_loop(self):
        """Periodically refresh Docker and Git status for the vitals panel."""
        loop = asyncio.get_event_loop()
        while self.running:
            try:
                self.docker_info = await loop.run_in_executor(None, read_docker)
                self.git_info = await loop.run_in_executor(None, read_git)
            except Exception:
                pass
            await asyncio.sleep(10)

    async def run(self):
        self.running = True
        self._setup()

        # Enter raw terminal mode so we control all echoing
        self._enter_raw_mode()

        # Clear screen, hide cursor
        sys.stdout.write("\033[2J\033[H\033[?25l")
        sys.stdout.flush()

        loop = asyncio.get_event_loop()

        def _cleanup(*_):
            self.running = False

        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, _cleanup)

        try:
            tasks = [
                asyncio.create_task(
                    vitals_loop(
                        self.vitals,
                        poll_interval=self.settings.vitals.poll_interval_secs,
                        disk_paths=self.settings.vitals.disk_paths,
                    )
                ),
                asyncio.create_task(self._panel_loop()),
                asyncio.create_task(self._input_loop()),
                asyncio.create_task(self._weather_loop()),
                asyncio.create_task(self._devops_loop()),
            ]

            while self.running:
                await asyncio.sleep(0.5)

            for t in tasks:
                t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

        finally:
            self._restore_terminal()
            sys.stdout.write("\033[?25h\033[2J\033[H")
            sys.stdout.flush()
            print(f"\n  {FG_ICE}Basecamp signing off. Safe descent.{RESET}\n")


async def run_app():
    settings = load_settings()
    app = BasecampApp(settings)
    await app.run()
