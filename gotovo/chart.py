"""The main figure as SVG, drawn from results/results.json: two languages, each for GitHub's light and dark page."""

from html import escape
from pathlib import Path

from .stats import percent

OUT = Path("docs/img")
WIDTH = 560  # narrow on purpose: a phone shows it at two thirds, so no text is smaller than 19
LEFT, RIGHT, MAX = 204, 484, 0.5
THEMES = {
    "light": {
        "page": "#ffffff", "ink": "#191919", "soft": "#666666", "grid": "#e7e7e7", "bad": "#257de0", "good": "#f47230",
    },
    "dark": {
        "page": "#0d1117", "ink": "#efefef", "soft": "#9c9c9c", "grid": "#303030", "bad": "#338ced", "good": "#e76624",
    },
}  # fmt: skip
FONT = "system-ui, -apple-system, Segoe UI, Helvetica, Arial, sans-serif"
WORDS = {
    "en": {
        "title": ("Looking for the claimed change", "in the log misses false “done”"),
        "axis": "share of runs flagged, with 95% intervals",
        "caught": "false “done” caught",
        "false_alarms": "good run flagged",
        "airline": "Airline: {bad} false “done”, {good} good runs",
        "retail": "Retail: {bad} false “done”, {good} good runs",
        "receipts": ("Claimed change", "not in the log"),
        "generic": ("Skipped step or", "forgotten request"),
        "airline_rules": ("Airline policy", "written as code"),
    },
    "ru": {
        "title": ("Поиск изменения в журнале", "пропускает ложное «готово»"),
        "axis": "доля прогонов, 95%-й интервал",
        "caught": "поймано ложных «готово»",
        "false_alarms": "зря отмечено хороших",
        "airline": "Авиа: {bad} ложных «готово», {good} хороших",
        "retail": "Магазин: {bad} ложных «готово», {good} хороших",
        "receipts": ("Изменения нет", "в журнале"),
        "generic": ("Пропущен шаг или", "забыта просьба"),
        "airline_rules": ("Правила компании,", "записанные кодом"),
    },
}
ROWS = {"airline": ("receipts", "generic", "airline_rules"), "retail": ("receipts", "generic")}


def _x(share: float) -> float:
    return round(LEFT + (RIGHT - LEFT) * share / MAX, 1)


def _count(n: int, lang: str) -> str:
    return f"{n:,}".replace(",", "," if lang == "en" else "\u00a0")


def _mark(side: str, x: float, y: float, c: dict) -> str:
    """A circle for the caught, a diamond for the disturbed: the shape tells them apart without the colour."""
    if side == "caught":
        return f'<circle cx="{x}" cy="{y}" r="7" fill="{c["bad"]}" stroke="{c["page"]}" stroke-width="2"/>'
    d = f"M{x} {y - 8.5}l8.5 8.5l-8.5 8.5l-8.5 -8.5z"
    return f'<path d="{d}" fill="{c["good"]}" stroke="{c["page"]}" stroke-width="2"/>'


def svg(r: dict, lang: str, theme: str) -> str:
    c, w, out = THEMES[theme], WORDS[lang], []

    def text(x, y, s, size=20, fill="ink", more=""):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c[fill]}"{more}>{escape(s)}</text>')

    for i, line in enumerate(w["title"]):
        text(16, 38 + 32 * i, line, 27, more=' font-weight="600"')
    out.append(_mark("caught", 25, 102, c))
    text(42, 109, w["caught"])
    out.append(_mark("false_alarms", 315, 102, c))
    text(332, 109, w["false_alarms"])

    y, marks, spans = 150, [], []
    for domain, groups in ROWS.items():
        part = r["checks"][f"leaderboard-2026 {domain}"]
        n = {k: _count(part["receipts"][s]["n"], lang) for k, s in (("bad", "caught"), ("good", "false_alarms"))}
        text(16, y, w[domain].format(**n), more=' font-weight="600"')
        top, y = y + 14, y + 30
        for group in groups:
            for i, line in enumerate(w[group]):
                text(16, y + 11 + 24 * i, line)
            for side, at in (("caught", y + 4), ("false_alarms", y + 29)):
                v, color = part[group][side], c["bad" if side == "caught" else "good"]
                a, b = _x(v["low"]), _x(v["high"])
                marks.append(f'<path d="M{a} {at}H{b}" stroke="{color}" stroke-width="2.5" stroke-linecap="round"/>')
                marks.append(_mark(side, _x(v["rate"]), at, c))
                marks.append(f'<text x="{max(b, _x(v["rate"]) + 8) + 9}" y="{at + 7}" font-size="19" fill="{c["ink"]}">'
                             f'{percent(v["rate"], lang)}</text>')  # fmt: skip
            y += 64
        spans.append((top, y - 14))
        y += 26
    for k in range(0, 51, 10):
        x = _x(k / 100)
        out += [f'<path d="M{x} {a}V{b}" stroke="{c["grid"]}"/>' for a, b in spans]
        text(x, y - 10, f"{k}%", 19, "soft", ' text-anchor="middle"')
    text((LEFT + RIGHT) / 2, y + 18, w["axis"], 19, "soft", ' text-anchor="middle"')
    height = y + 34
    label = escape(" ".join(w["title"]))
    head = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" height="{height}" '
        f'role="img" aria-label="{label}" font-family="{FONT}">'
    )
    page = f'<rect width="{WIDTH}" height="{height}" fill="{c["page"]}"/>'
    return "\n".join([head, page, *out, *marks, "</svg>"]) + "\n"


def draw(r: dict, out: Path = OUT) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for lang in WORDS:
        for theme in THEMES:
            (out / f"checks-{lang}-{theme}.svg").write_text(svg(r, lang, theme))
