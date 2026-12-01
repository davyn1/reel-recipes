"""Read Muse's quantities, servings and times as numbers, without guessing.

Each parser takes text and returns (min, max), or None when the text isn't a form it knows.
A single value gives min == max. On None the caller keeps the original text and leaves the
numbers empty; nothing here invents a value.

Numbers: 2, 1.5, .5, 1/2, 1 1/2, 1-1/2 (US mixed number), 1½, ½.
Ranges: two numbers joined by -, –, — or "to", smallest first ("2-3", "2 to 3").
"""

import re

_VULGAR = {
    "½": 1 / 2, "⅓": 1 / 3, "⅔": 2 / 3, "¼": 1 / 4, "¾": 3 / 4, "⅕": 1 / 5, "⅖": 2 / 5, "⅗": 3 / 5,
    "⅘": 4 / 5, "⅙": 1 / 6, "⅚": 5 / 6, "⅛": 1 / 8, "⅜": 3 / 8, "⅝": 5 / 8, "⅞": 7 / 8,
}
_V = "".join(_VULGAR)

# Mixed numbers come first so "1 1/2" is one number, not "1" followed by junk.
_NUMBER = rf"(?:\d+\s*[{_V}]|\d+(?:\s+|-)\d+/\d+|\d+/\d+|\d*\.\d+|\d+|[{_V}])"
_SEP = r"\s*(?:-|–|—|\bto\b)\s*"
_HOURS = r"(?:h|hr|hrs|hour|hours)"
_MINUTES = r"(?:m|min|mins|minute|minutes)"


def _value(token: str) -> float | None:
    token = token.strip()
    if m := re.fullmatch(rf"(\d+)?\s*([{_V}])", token):
        return int(m[1] or 0) + _VULGAR[m[2]]
    if m := re.fullmatch(r"(\d+)(?:\s+|-)(\d+)/(\d+)", token):
        return int(m[1]) + int(m[2]) / int(m[3]) if int(m[3]) else None
    if m := re.fullmatch(r"(\d+)/(\d+)", token):
        return int(m[1]) / int(m[2]) if int(m[2]) else None
    return float(token)


def _tidy(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def number_range(text: str) -> tuple[float, float] | None:
    """A number or a range of two numbers, and nothing else."""
    t = _tidy(text)
    if re.fullmatch(_NUMBER, t):
        v = _value(t)
        return None if v is None else (v, v)
    if m := re.fullmatch(rf"({_NUMBER}){_SEP}({_NUMBER})", t):
        low, high = _value(m[1]), _value(m[2])
        if low is None or high is None or low > high:
            return None
        return low, high
    return None


def servings_range(text: str) -> tuple[float, float] | None:
    """ "4", "4-6", "serves 4", "makes 4 servings", "4 people". Other words ("12 cookies") aren't read."""
    t = _tidy(text)
    t = re.sub(r"^(?:serves|makes|servings?:?|yield:?)\s*", "", t)
    t = re.sub(r"\s*(?:servings?|people|persons|portions)$", "", t)
    return number_range(t)


def minutes_range(text: str) -> tuple[float, float] | None:
    """Minutes from "30", "30 min", "1 hr", "1h 30m", "1 hour and 30 minutes", "1.5 hours", "10-15 min".

    A bare number is minutes, since the fields are prep_minutes and cook_minutes.
    Words like "about" or "overnight" aren't read.
    """
    t = re.sub(r"\band\b|,", " ", _tidy(text))
    t = _tidy(t)
    if (r := number_range(t)) is not None:
        return r
    if m := re.fullmatch(rf"({_NUMBER}){_SEP}({_NUMBER})\s*({_HOURS}|{_MINUTES})\.?", t):
        factor = 60 if re.fullmatch(_HOURS, m[3]) else 1
        low, high = _value(m[1]), _value(m[2])
        if low is None or high is None or low > high:
            return None
        return low * factor, high * factor
    if m := re.fullmatch(rf"(?:({_NUMBER})\s*{_HOURS}\.?)?\s*(?:({_NUMBER})\s*{_MINUTES}\.?)?", t):
        if not (m[1] or m[2]):
            return None
        hours = _value(m[1]) if m[1] else 0
        minutes = _value(m[2]) if m[2] else 0
        if hours is None or minutes is None:
            return None
        total = hours * 60 + minutes
        return total, total
    return None
