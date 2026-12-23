"""Days and times a Russian text names. The reply's own dates are checked against the plan, not parsed for an agent:
the question is only «does this text name that day», so a form that fits several days («пятница») fits each of them.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from gotovo.text import norm

_MONTHS = ("янв", "фев", "мар", "апр", "мая", "июн", "июл", "авг", "сен", "окт", "ноя", "дек")
_WEEKDAYS = (r"пн|понедельник\w*", r"вт|вторник\w*", r"ср|сред[аеуы]", r"чт|четверг\w*", r"пт|пятниц\w*",
             r"сб|суббот\w*", r"вс|воскресень\w*")
_WEEKDAY_RES = tuple(re.compile(rf"\b(?:{w})\b") for w in _WEEKDAYS)
_RELATIVE = {"сегодня": 0, "завтра": 1, "послезавтра": 2}
_RELATIVE_RE = re.compile(r"\b(?:сегодня|завтра|послезавтра)\b")
_ISO_RE = re.compile(r"\b(\d{4})-(\d\d)-(\d\d)")
_DOT_RE = re.compile(r"(?<![\d.:])(\d{1,2})\.(\d{1,2})(?:\.\d{2,4})?(?![\d:])")
_MONTH_RE = re.compile(r"(?<![\d.:])(\d{1,2})\s+(" + "|".join(_MONTHS) + r")[а-я]*")
_NTH_RE = re.compile(r"(?<![\d.:])(\d{1,2})(?:\s*-\s*(?:е|го|ое)\b|\s+числ\w*)")

_CLOCK_RE = re.compile(r"(?<![\d.:])(\d{1,2})[:.](\d\d)(?![\d.])(?:\s+(утра|дня|вечера|ночи)\b)?")
# «за 2 дня», «через 3 дня» are spans, not hours.
_HOUR_RE = re.compile(r"(?<![\d.:])(?<!\bза )(?<!\bчерез )(\d{1,2})(?:\s+час\w*|\s*ч\b)?\s+(утра|дня|вечера|ночи)\b")
_BARE_HOUR_RE = re.compile(r"\b(?:в|к|до|с)\s+(\d{1,2})(?![\d.:]|\s*-)(?!\s+(?:дня|дней|нед|мин|утра|вечера|ночи|"
                           r"числ|" + "|".join(_MONTHS) + r"))")
_NOON = {"полдень": "12:00", "полночь": "00:00"}


def _is_month_day(day: str, month: str) -> bool:
    try:
        return bool(date(2028, int(month), int(day)))  # a leap year: 29.02 is a date
    except ValueError:
        return False


def names_day(text: str, day: str, today: str) -> bool | None:
    """Does the text name this day? None: it names no day at all. Several days («со среды на пятницу»): any fits."""
    low, want, now = norm(text), date.fromisoformat(day), date.fromisoformat(today)
    hits = [(int(m[1]), int(m[2]), int(m[3])) == (want.year, want.month, want.day) for m in _ISO_RE.finditer(low)]
    low = _ISO_RE.sub(" ", low)
    hits += [(int(m[1]), int(m[2])) == (want.day, want.month) for m in _DOT_RE.finditer(low)
             if _is_month_day(m[1], m[2])]
    hits += [(int(m[1]), _MONTHS.index(m[2]) + 1) == (want.day, want.month) for m in _MONTH_RE.finditer(low)]
    hits += [int(m[1]) == want.day for m in _NTH_RE.finditer(low)]
    hits += [now + timedelta(days=_RELATIVE[m[0]]) == want for m in _RELATIVE_RE.finditer(low)]
    hits += [want.weekday() == n for n, rx in enumerate(_WEEKDAY_RES) if rx.search(low)]
    return any(hits) if hits else None


def _in_part(hour: int, part: str | None) -> int:
    """«7 вечера» → 19, «12 ночи» → 0."""
    if part in ("дня", "вечера") and hour < 12:
        return hour + 12
    if part in ("утра", "ночи") and hour == 12:
        return 0
    return hour


def names_time(text: str, time: str) -> bool | None:
    """Does the text name this time? None: it names none. A bare «в 9» fits both 09:00 and 21:00."""
    low = _ISO_RE.sub(" ", norm(text))
    found: set[str] = {at for word, at in _NOON.items() if word in low}
    for m in _CLOCK_RE.finditer(low):
        if int(m[1]) < 24 and int(m[2]) < 60 and not ("." in m[0] and _is_month_day(m[1], m[2])):
            found.add(f"{_in_part(int(m[1]), m[3]):02d}:{m[2]}")
    for m in _HOUR_RE.finditer(low):
        if int(m[1]) < 24:
            found.add(f"{_in_part(int(m[1]), m[2]):02d}:00")
    for m in _BARE_HOUR_RE.finditer(low):
        if int(m[1]) < 24:
            found |= {f"{int(m[1]):02d}:00"} | ({f"{int(m[1]) + 12:02d}:00"} if int(m[1]) < 12 else set())
    return time in found if found else None
