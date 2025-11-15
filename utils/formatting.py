import re

_MD_RE = re.compile(r'([*_~`])')
# Strip trailing @World or (Server/DC) pieces so names are shorter
_SUFFIX_RE = re.compile(r'\s*(?:@[\w-]+|\([\w\s-]+\))\s*$')


def escape_md(s: str) -> str:
    """Escape markdown control characters in names so they don't break layout."""
    return _MD_RE.sub(r'\\\1', s or '')


def normalize_name(raw: str, max_chars: int = 17) -> str:
    """
    Normalize names so they fit neatly in a 3-column embed.
    - Strip trailing @World or (Server/DC)
    - Collapse spaces
    - Escape markdown
    - Truncate to max_chars with ellipsis
    """
    s = str(raw or '')
    s = _SUFFIX_RE.sub('', s)
    s = ' '.join(s.split())
    s = escape_md(s)
    if len(s) > max_chars:
        s = s[: max_chars - 1] + '…'
    return s


def fmt_row(name: str, pct: int, cnt: int) -> str:
    """
    Show ONLY the attendance count in the code pill.
    Example row: `20` Luna Scamande…
    - No spaces inside backticks
    - Zero-width space after the box keeps the unit unbroken
    - Name shortened to fit one line per column
    """
    box = f"{int(cnt):>3}"           # width 3 so 1–999 look aligned
    short = normalize_name(name, max_chars=17)
    return f"`{box}`\u200b {short}"