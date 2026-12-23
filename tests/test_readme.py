"""Both READMEs say what results/ says, and state no number that nobody checks."""

import json
import re
from pathlib import Path

import pytest

from gotovo import chart, readme, report

RESULTS = json.loads(Path("results/results.json").read_text())
SOURCES = json.loads(Path("gotovo/sources.json").read_text())["files"]
LANGS = tuple(readme.PAGES)

# Numbers that are not ours: names, years, the example's booking, and what other papers report.
OTHERS = {
    "en": ["Claude Sonnet 4.5, airline task 45", "a $128 basic-economy", "GPT-5.2", "95% intervals", "SHA-256",
           "on 456 telecom runs of one model", "120 times out of 120", "The 2025 runs", "the 2026 runs",
           "the 2025 models", "from 2026", ", 2026]"],
    "ru": ["Claude Sonnet 4.5, авиа, задача 45", "билет за $128", "GPT-5.2", "95%-е интервалы", "SHA-256",
           "на 456 прогонах одной модели", "в 120 случаях из 120", "Прогоны 2025 года", "прогонов 2026 года",
           "модели 2025 года", "моделей 2026 года", ", 2026]"],
}  # fmt: skip


def page(lang: str) -> str:
    return readme.PAGES[lang].read_text()


def flat(text: str) -> str:
    return re.sub(r"[ \n]+", " ", text)


def unchecked(text: str, lang: str) -> list[str]:
    """Every number left once the tables, the links, the code and the known sentences are taken out."""
    text = re.sub(r"<!-- table:\w+ -->.*?<!-- /table -->", " ", text, flags=re.S)
    text = re.sub(r"```.*?```|<picture>.*?</picture>|`[^`\n]*`|\]\([^)]*\)", "]", text, flags=re.S)
    text = re.sub(r"^\d\. ", "", text, flags=re.M)
    text = flat(text)
    for known in sorted(readme.stated(RESULTS, SOURCES, lang) + OTHERS[lang], key=len, reverse=True):
        text = text.replace(known, " ")
    return re.findall(r"\S*\d\S*", text)


@pytest.mark.parametrize("lang", LANGS)
def test_the_tables_are_the_computed_ones(lang):
    blocks = readme.tables(RESULTS, lang)
    assert set(blocks) == set(re.findall(r"<!-- table:(\w+) -->", page(lang)))
    assert report.fill(page(lang), blocks) == page(lang)


@pytest.mark.parametrize(
    ("lang", "sentence"), [(lang, s) for lang in LANGS for s in readme.stated(RESULTS, SOURCES, lang)]
)
def test_the_prose_states_the_computed_number(lang, sentence):
    assert sentence in flat(page(lang))


@pytest.mark.parametrize("lang", LANGS)
def test_no_number_is_left_unchecked(lang):
    assert unchecked(page(lang), lang) == []


@pytest.mark.parametrize("lang", LANGS)
def test_any_changed_number_is_noticed(lang):
    """Change each number of the prose in turn: the sentence test or the leftover test must see it."""
    body, wanted = page(lang), readme.stated(RESULTS, SOURCES, lang)
    prose = re.sub(r"```.*?```|<picture>.*?</picture>|`[^`\n]*`|\]\([^)]*\)|<!-- table.*?/table -->|^\d\. ",
                   lambda m: "x" * len(m[0]), body, flags=re.S | re.M)  # fmt: skip
    spots = [m.start() for m in re.finditer(r"\d", prose)]
    assert len(spots) > 100
    for at in spots:
        other = body[:at] + str((int(body[at]) + 1) % 10) + body[at + 1 :]
        assert unchecked(other, lang) or not all(s in flat(other) for s in wanted), body[at - 30 : at + 10]


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("theme", chart.THEMES)
def test_the_chart_is_the_drawn_one(lang, theme):
    assert (chart.OUT / f"checks-{lang}-{theme}.svg").read_text() == chart.svg(RESULTS, lang, theme)


@pytest.mark.parametrize("name", ["README.md", "README.ru.md", "docs/report.md", "docs/protocol.md"])
def test_every_local_link_leads_somewhere(name):
    path = Path(name)
    links = re.findall(r'\]\(([^)#\s]+)|(?:src|srcset)="([^"]+)"', path.read_text())
    for link in (a or b for a, b in links):
        assert link.startswith("https://") or (path.parent / link).exists(), link
