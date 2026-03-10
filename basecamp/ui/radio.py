"""Bottom chat panel — Gemini Radio with prompt_toolkit input."""

from __future__ import annotations

import asyncio
import re
from collections import deque

from basecamp.core.gemini_client import GeminiClient
from basecamp.ui.theme import (
    FG_WHITE, FG_ICE, FG_SLATE, FG_AMBER, BOLD, DIM, RESET,
)

_ANSI_RE = re.compile(r"\033\[[^m]*m")


def _wrap_line(text: str, width: int) -> list[str]:
    """Word-wrap a string respecting ANSI codes, returning multiple lines."""
    if width < 10:
        width = 10
    stripped = _ANSI_RE.sub("", text)
    if len(stripped) <= width:
        return [text]

    # Extract leading ANSI codes to re-apply on continuation lines
    prefix_codes = ""
    m = re.match(r"^(\033\[[^m]*m)+", text)
    if m:
        prefix_codes = m.group(0)

    # Split on words, preserving ANSI codes attached to words
    lines: list[str] = []
    cur = ""
    cur_vis = 0
    for word in text.split():
        word_vis = len(_ANSI_RE.sub("", word))
        if cur_vis + word_vis + (1 if cur else 0) > width and cur:
            lines.append(cur)
            cur = prefix_codes + "  " + word
            cur_vis = 2 + word_vis
        else:
            if cur:
                cur += " " + word
                cur_vis += 1 + word_vis
            else:
                cur = word
                cur_vis = word_vis
    if cur:
        lines.append(cur)
    return lines if lines else [text]


class RadioPanel:
    """Manages the chat log and interaction with Gemini."""

    def __init__(self, client: GeminiClient, max_log: int = 200):
        self.client = client
        self.chat_log: deque[str] = deque(maxlen=max_log)
        self.is_streaming = False
        self._current_response = ""
        self.scroll_offset = 0  # 0 = bottom (most recent)

    async def send_message(self, user_input: str) -> None:
        """Send a message and stream the response into the chat log."""
        user_input = user_input.strip()
        if not user_input:
            return

        # Handle slash commands
        if user_input.startswith("/"):
            handled = self._handle_slash(user_input)
            if handled:
                return

        self.chat_log.append(f"{FG_AMBER}BASECAMP >{RESET} {user_input}")
        self.scroll_offset = 0  # snap to bottom on new message

        if not self.client._api_key:
            self.chat_log.append(
                f"{FG_SLATE}GEMINI   > [No API key configured. Set GEMINI_API_KEY or update config.toml]{RESET}"
            )
            return

        self.is_streaming = True
        self._current_response = ""

        # Determine provider label
        provider = "GROQ" if self.client._using_fallback else "GEMINI"
        self.chat_log.append(f"{FG_ICE}{provider}   >{RESET} ")
        was_fallback_before = self.client._using_fallback

        try:
            async for chunk in self.client.stream_response(user_input):
                # Update label if fallback kicked in mid-stream
                if not was_fallback_before and self.client.switched_to_fallback:
                    was_fallback_before = True
                    provider = "GROQ"
                self._current_response += chunk
                # Update the last line in the log
                self.chat_log[-1] = f"{FG_ICE}{provider}   >{RESET} {self._current_response}"
        except Exception as e:
            self.chat_log[-1] = f"{FG_ICE}{provider}   >{RESET} {FG_SLATE}[Error: {e}]{RESET}"
        finally:
            self.is_streaming = False
            self.chat_log.append("")

    def _handle_slash(self, cmd: str) -> bool:
        cmd_lower = cmd.lower().strip()
        if cmd_lower == "/clear":
            self.chat_log.clear()
            self.client.reset()
            self.chat_log.append(f"{FG_SLATE}-- Chat cleared --{RESET}")
            return True
        elif cmd_lower == "/quote":
            self.chat_log.append(f"{FG_SLATE}-- Use the footer ticker for quotes --{RESET}")
            return True
        elif cmd_lower == "/joke":
            from basecamp.ui.basecamp_log import BasecampLog
            bl = BasecampLog()
            joke = bl.joke_of_the_day()
            if joke:
                self.chat_log.append(f"{FG_AMBER}JOKE OF THE DAY:{RESET} {joke}")
            else:
                self.chat_log.append(f"{FG_SLATE}No jokes loaded.{RESET}")
            self.scroll_offset = 0
            return True
        return False

    def scroll_up(self, amount: int = 3) -> None:
        self.scroll_offset += amount

    def scroll_down(self, amount: int = 3) -> None:
        self.scroll_offset = max(0, self.scroll_offset - amount)

    def render(self, width: int = 80, max_lines: int = 10) -> list[str]:
        """Return the most recent chat log lines formatted for display."""
        lines: list[str] = []

        # Word-wrap all log entries
        wrapped: list[str] = []
        for entry in self.chat_log:
            for wl in _wrap_line(f"  {entry}", width - 2):
                wrapped.append(wl)

        # Clamp scroll offset
        max_scroll = max(0, len(wrapped) - max_lines)
        self.scroll_offset = max(0, min(self.scroll_offset, max_scroll))

        # Slice the visible window
        if self.scroll_offset == 0:
            visible = wrapped[-max_lines:]
        else:
            end = len(wrapped) - self.scroll_offset
            start = max(0, end - max_lines)
            visible = wrapped[start:end]

        # Header — show scroll indicator if not at bottom
        if self.scroll_offset > 0:
            lines.append(
                f"{FG_WHITE}{BOLD}  THE RADIO  >  Open Channel{RESET}  "
                f"{FG_SLATE}[{DIM}↑↓ scroll | {self.scroll_offset} lines above ↓{RESET}{FG_SLATE}]{RESET}"
            )
        else:
            lines.append(f"{FG_WHITE}{BOLD}  THE RADIO  >  Open Channel{RESET}")
        lines.append("")

        for entry in visible:
            lines.append(entry)

        lines.append("")
        lines.append(
            f"  {FG_SLATE}/help cmds  [↑↓] Scroll  [Ctrl+L] Redraw  [Ctrl+C] Exit{RESET}"
        )
        return lines
