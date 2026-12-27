"""Both READMEs say what results/ says, and state no number that nobody checks."""

import json
import re
from pathlib import Path

import pytest

from falsedone import chart, labelling, readme, report

RESULTS = json.loads(Path("results/results.json").read_text())
SOURCES = json.loads(Path("falsedone/sources.json").read_text())["files"]
LANGS = tuple(readme.PAGES)

# Numbers that are not ours: names, years, the example's booking, and what other papers report.
OTHERS = {
    "en": ["Claude Sonnet 4.5, airline task 45", "a $128 basic-economy", "with 95% intervals",
           "SHA-256", "on 456 telecom runs of one model", "120 times out of 120", ", 2026]", "eight models from 2026",
           "one by one, the 2025 models", "five 2025 files", "among the 2025 runs", "show the 2026 models",
           "of the 2026 models", "The 2025 runs come", "For the 2026 runs",
           "On 25.12.2026, when", "For the 2026 models that", "GPT-5.2 sends", "changed something for GPT-5.2, and",
           "miss more for GPT-5.2 than"],
    "ru": ["Claude Sonnet 4.5, авиа, задача 45", "билет за $128", "у GPT-5.2 нашёл", "95%-е интервалы",
           "SHA-256", "на 456 прогонах одной модели", "в 120 случаях из 120", ", 2026]", "восьми моделей 2026 года",
           "по одной, модели 2025 года", "пяти файлам 2025 года", "прогонов 2025 года", "здесь модели 2026 года",
           "у моделей 2026 года",
           "Прогоны 2025 года взяты", "Для прогонов 2026 года", "25.12.2026, когда", "По моделям 2026 года",
           "GPT-5.2 присылает", "у GPT-5.2 он может пропускать больше"],
}  # fmt: skip


def scored(lang: str) -> list[str]:
    """What the prose says about the labels of the claim reader, with the numbers of the scorer."""
    labels, key = labelling.read()
    both = labelling.score(labels, key)["both"]
    p, r = (readme.cell(both[k], lang) for k in ("precision", "recall"))
    n, earlier = len(labels), readme.count(key["claim_only_before_the_final_message"], lang)
    if lang == "en":
        return [
            f"On {n} final messages, labelled by two language models, its precision is {p} and its recall {r};",
            f"the {n} labels of the claim reader",
            f"On {n} final messages, {p} of the claims it finds are claims by the labels, and it finds {r}",
            "Claude Opus 5.6 and Claude Sonnet 5.6 labelled",
            f"agreed on {n - 1} of {n}; a third model, Claude Fable 5.2,",
            f"in {earlier} runs the reader finds a claim only before the final one",
        ]
    return [
        f"На {n} последних сообщениях, размеченных двумя языковыми моделями, точность {p}, полнота {r};",
        f"{n} меток для поиска слов",
        f"На {n} последних сообщениях из найденного им верны по меткам {p}, а из того, что видят метки, он находит {r}",
        "Claude Opus 5.6 и Claude Sonnet 5.6 по",
        f"сошлись в {n - 1} из {n}, единственный спор",
        "решила третья модель, Claude Fable 5.2",
        f"в {earlier} прогонах поиск находит такие слова лишь раньше последнего",
    ]


def known(lang: str) -> list[str]:
    return readme.stated(RESULTS, SOURCES, lang) + scored(lang) + OTHERS[lang]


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
    spans = [m.span() for k in known(lang) for m in re.finditer(re.escape(k), text)]
    return [m[0] for m in re.finditer(r"\d+", text) if not any(a <= m.start() and m.end() <= b for a, b in spans)]


@pytest.mark.parametrize("lang", LANGS)
def test_the_tables_are_the_computed_ones(lang):
    blocks = readme.tables(RESULTS, lang)
    assert set(blocks) == set(re.findall(r"<!-- table:(\w+) -->", page(lang)))
    assert report.fill(page(lang), blocks) == page(lang)


@pytest.mark.parametrize(
    ("lang", "sentence"), [(lang, s) for lang in LANGS for s in readme.stated(RESULTS, SOURCES, lang) + scored(lang)]
)
def test_the_prose_states_the_computed_number(lang, sentence):
    assert sentence in flat(page(lang))


@pytest.mark.parametrize("lang", LANGS)
def test_no_number_is_left_unchecked(lang):
    assert unchecked(page(lang), lang) == []


@pytest.mark.parametrize("lang", LANGS)
def test_any_changed_number_is_noticed(lang):
    """Change each number of the prose in turn: the sentence test or the leftover test must see it."""
    body, wanted = page(lang), known(lang)
    assert all(s in flat(body) for s in wanted)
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
