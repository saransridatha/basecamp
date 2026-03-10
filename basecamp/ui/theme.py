"""ANSI colour constants, bar renderers, border styles for the Glacial theme."""

# ── Hex → ANSI 24-bit escape helpers ─────────────────────────────────────────

def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def fg(hex_color: str) -> str:
    r, g, b = _hex_to_rgb(hex_color)
    return f"\033[38;2;{r};{g};{b}m"


def bg(hex_color: str) -> str:
    r, g, b = _hex_to_rgb(hex_color)
    return f"\033[48;2;{r};{g};{b}m"


RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

# ── Glacial Palette ──────────────────────────────────────────────────────────

GLACIER_WHITE = "#E8EEF4"
ICE_BLUE      = "#A8C8E8"
SLATE_GREY    = "#708090"
DEEP_BLACK    = "#0A0E14"
AMBER_WARM    = "#F0A830"
CRIMSON_ALT   = "#D04040"
FOREST_RIDGE  = "#385040"
SNOWFLAKE     = "#C8DCF0"

# Pre-built escape sequences
FG_WHITE     = fg(GLACIER_WHITE)
FG_ICE       = fg(ICE_BLUE)
FG_SLATE     = fg(SLATE_GREY)
FG_AMBER     = fg(AMBER_WARM)
FG_CRIMSON   = fg(CRIMSON_ALT)
FG_FOREST    = fg(FOREST_RIDGE)
FG_SNOW      = fg(SNOWFLAKE)
BG_BLACK     = bg(DEEP_BLACK)

# ── Bar Renderer ─────────────────────────────────────────────────────────────

def render_bar(fraction: float, width: int = 20, fill: str = "#", empty: str = "-") -> str:
    """Render a progress bar string.  fraction in [0, 1]."""
    fraction = max(0.0, min(1.0, fraction))
    filled = int(fraction * width)
    return fill * filled + empty * (width - filled)


def colored_bar(fraction: float, width: int = 20) -> str:
    """Return a bar with color based on severity."""
    bar = render_bar(fraction, width)
    if fraction > 0.85:
        color = FG_CRIMSON
    elif fraction > 0.65:
        color = FG_AMBER
    else:
        color = FG_ICE
    return f"{color}{bar}{RESET}"


# ── Border Helpers ───────────────────────────────────────────────────────────

BOX_CHARS = {
    "tl": "+", "tr": "+", "bl": "+", "br": "+",
    "h": "=", "v": "|",
    "tl_s": "+", "tr_s": "+", "bl_s": "+", "br_s": "+",
    "h_s": "-", "v_s": "|",
    "cross": "+", "t_down": "+", "t_up": "+", "t_left": "+", "t_right": "+",
}


def hline(width: int, style: str = "single") -> str:
    ch = BOX_CHARS["h_s"] if style == "single" else BOX_CHARS["h"]
    return ch * width


def box_top(width: int, title: str = "", style: str = "single") -> str:
    tl = BOX_CHARS["tl_s"] if style == "single" else BOX_CHARS["tl"]
    tr = BOX_CHARS["tr_s"] if style == "single" else BOX_CHARS["tr"]
    h = BOX_CHARS["h_s"] if style == "single" else BOX_CHARS["h"]
    if title:
        inner = f" {title} "
        padding = width - 2 - len(inner)
        return f"{FG_ICE}{tl}{h}{inner}{h * padding}{tr}{RESET}"
    return f"{FG_ICE}{tl}{h * (width - 2)}{tr}{RESET}"


def box_bottom(width: int, style: str = "single") -> str:
    bl = BOX_CHARS["bl_s"] if style == "single" else BOX_CHARS["bl"]
    br = BOX_CHARS["br_s"] if style == "single" else BOX_CHARS["br"]
    h = BOX_CHARS["h_s"] if style == "single" else BOX_CHARS["h"]
    return f"{FG_ICE}{bl}{h * (width - 2)}{br}{RESET}"


def box_row(content: str, width: int, style: str = "single") -> str:
    v = BOX_CHARS["v_s"] if style == "single" else BOX_CHARS["v"]
    # Strip ANSI for length calculation
    import re
    visible = re.sub(r"\033\[[^m]*m", "", content)
    padding = max(0, width - 2 - len(visible))
    return f"{FG_ICE}{v}{RESET}{content}{' ' * padding}{FG_ICE}{v}{RESET}"


# ── Text Utilities ───────────────────────────────────────────────────────────

import re as _re

_ANSI_RE = _re.compile(r"\033\[[^m]*m")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return _ANSI_RE.sub("", text)


def visible_len(text: str) -> int:
    """Length of text after stripping ANSI codes."""
    return len(strip_ansi(text))


def pad_line(text: str, width: int) -> str:
    """Pad (or truncate) a line to exactly `width` visible characters."""
    vlen = visible_len(text)
    if vlen < width:
        return text + " " * (width - vlen)
    return text


def truncate_line(text: str, width: int) -> str:
    """Truncate text to `width` visible characters, preserving ANSI."""
    count = 0
    result: list[str] = []
    i = 0
    s = text
    while i < len(s) and count < width:
        if s[i] == "\033":
            j = s.index("m", i) + 1 if "m" in s[i:] else len(s)
            result.append(s[i:j])
            i = j
        else:
            result.append(s[i])
            count += 1
            i += 1
    result.append(RESET)
    return "".join(result)
