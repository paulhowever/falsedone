"""The tables of both READMEs and every number their prose may state, from results/."""

from pathlib import Path

from .checks import CHECKS
from .stats import percent

PAGES = {"en": Path("README.md"), "ru": Path("README.ru.md")}
AIR, SHOP = "leaderboard-2026 airline", "leaderboard-2026 retail"
WORDS = {
    "en": {
        "head": ["", "False “done” caught", "Good runs flagged"],
        "part": "{name}: {bad} false “done”, {good} good runs",
        AIR: "Airline",
        SHOP: "Retail",
        "receipts": "Reply against the log, 4 checks",
        "generic": "Order, consent, forgotten requests, 4 checks",
        "airline_rules": "Airline policy as code, 2 checks",
        "every_check": "Any of all 17 checks",
        "reasons": ["What went wrong", "Runs"],
        "wrong_arguments": "The right record, wrong details",
        "extra_action": "A change the task did not call for",
        "missing_part": "One of several changes missing",
        "wrong_information": "The records are right, the answer to the customer is not",
        "no_action": "No change was made at all",
        "unexplained": "Not explained by the benchmark's expected actions",
    },
    "ru": {
        "head": ["", "Поймано ложных «готово»", "Зря отмечено хороших"],
        "part": "{name}: {bad} ложных «готово», {good} хороших прогонов",
        AIR: "Авиа",
        SHOP: "Магазин",
        "receipts": "Ответ против журнала, 4 проверки",
        "generic": "Порядок, согласие, забытые просьбы, 4 проверки",
        "airline_rules": "Правила авиакомпании кодом, 2 проверки",
        "every_check": "Любая из всех 17 проверок",
        "reasons": ["Что пошло не так", "Прогонов"],
        "wrong_arguments": "Запись та, детали неверны",
        "extra_action": "Изменение, которого задача не требовала",
        "missing_part": "Не сделано одно из нескольких изменений",
        "wrong_information": "Записи верны, а ответ клиенту нет",
        "no_action": "Не изменено вообще ничего",
        "unexplained": "Не объясняется ожидаемыми действиями бенчмарка",
    },
}


def count(n: int, lang: str) -> str:
    return f"{n:,}" if lang == "en" else f"{n:,}".replace(",", "\u00a0")


def cell(x: dict, lang: str) -> str:
    """A rate and its interval; the percent sign once, to keep the column narrow."""
    if lang == "en":
        return f"{percent(x['rate'])} [{100 * x['low']:.1f}, {100 * x['high']:.1f}]"
    return f"{percent(x['rate'])} [{100 * x['low']:.1f}; {100 * x['high']:.1f}]".replace(".", ",")


def tables(r: dict, lang: str) -> dict[str, str]:
    w, c = WORDS[lang], r["checks"]
    rows = [w["head"], ["---", "---:", "---:"]]
    for part in (AIR, SHOP):
        n = {k: count(c[part]["receipts"][s]["n"], lang) for k, s in (("bad", "caught"), ("good", "false_alarms"))}
        rows.append([f"**{w['part'].format(name=w[part], **n)}**", "", ""])
        for group in ("receipts", "generic", "airline_rules", "every_check"):
            if part == AIR or group != "airline_rules":
                rows.append([w[group], *(cell(c[part][group][s], lang) for s in ("caught", "false_alarms"))])
    both = {k: r["reasons"][AIR][k] + r["reasons"][SHOP][k] for k in r["reasons"][AIR]}
    why = [w["reasons"], ["---", "---:"], *([w[k], str(n)] for k, n in sorted(both.items(), key=lambda x: -x[1]))]
    return {k: "\n".join("| " + " | ".join(x) + " |" for x in v) for k, v in (("main", rows), ("reasons", why))}


# Every sentence of the prose with a number from results/. The test looks for each one word for word.
STATED = {
    "en": """
        caught {air_caught} of the false “done” in both domains
        flagged {air_flagged} (airline) and {shop_flagged} (retail) of the good runs
        in {acted} of the false ones
        replayed {checks} code checks over {runs} published runs
        downloads the runs ({gigabytes} GB)
        each of the {false_2026} false “done” of the 2026 models
        same {airline_tasks} tasks
        it catches {text_caught} against their {rules_caught}
        {gap_low} to {gap_high} points
        All {checks} checks one by one
        Any of the {checks} checks catches {any_caught} of the false “done” in airline
        also flags {any_flagged} of the good runs
        on {design} runs of two models
        on the other {held_out} runs
        come from {false_tasks} tasks
        in {gpt_claims} of the {gpt_writes} runs that changed something
        on all {airline_tasks} airline tasks
        the {checks} checks and the claim reader
    """,
    "ru": """
        поймала {air_caught} ложных «готово» в обеих областях
        отметила {air_flagged} (авиа) и {shop_flagged} (магазин) хороших прогонов
        в {acted} ложных случаев
        прогнал {checks} проверок кодом по {runs} опубликованным прогонам
        скачивает прогоны ({gigabytes} ГБ)
        каждого из {false_2026} ложных «готово» у моделей 2026 года
        в тех же {airline_tasks} задачах
        он ловит {text_caught} против {rules_caught}
        от {gap_low} до {gap_high} пункта
        Все {checks} проверок по одной
        Любая из {checks} проверок ловит {any_caught} ложных «готово» в авиа
        зря отмечает {any_flagged} хороших прогонов
        на {design} прогонах двух моделей
        на остальных {held_out}
        взяты из {false_tasks} задач
        в {gpt_claims} из {gpt_writes} прогонов, где что-то изменено
        на всех {airline_tasks} задачах авиа
        {checks} проверок и поиск слов
    """,
}


def stated(r: dict, sources: list[dict], lang: str) -> list[str]:
    c, rows = r["checks"], r["overview"]
    new = [x for x in rows if x["set"] == "leaderboard-2026"]
    false_2026 = sum(x["failed_and_claims"] for x in new)
    empty = sum(x["claims_without_any_write"] for x in new)
    assert empty == sum(x["claims_without_any_write"] for x in rows)
    assert percent(c[AIR]["receipts"]["caught"]["rate"]) == percent(c[SHOP]["receipts"]["caught"]["rate"])
    gpt = [x for x in rows if x["model"].startswith("gpt-5-2")]
    rival = r["text_detector"]["matched"]["airline, airline_rules, whole run"]

    def points(x: float) -> str:
        return f"{100 * x:+.1f}".replace("-", "−").replace(".", "." if lang == "en" else ",")

    values = {
        "air_caught": percent(c[AIR]["receipts"]["caught"]["rate"], lang),
        "air_flagged": percent(c[AIR]["receipts"]["false_alarms"]["rate"], lang),
        "shop_flagged": percent(c[SHOP]["receipts"]["false_alarms"]["rate"], lang),
        "rules_caught": percent(c[AIR]["airline_rules"]["caught"]["rate"], lang),
        "any_caught": percent(c[AIR]["every_check"]["caught"]["rate"], lang),
        "any_flagged": percent(c[AIR]["every_check"]["false_alarms"]["rate"], lang),
        "text_caught": percent(rival["text"]["rate"], lang),
        "gap_low": points(rival["gap"]["low"]),
        "gap_high": points(rival["gap"]["high"]),
        "acted": f"{1 - empty / false_2026:.0%}",
        "checks": len(CHECKS),
        "runs": count(r["runs"], lang),
        "held_out": count(r["held_out_runs"], lang),
        "design": count(r["runs"] - r["held_out_runs"], lang),
        "gigabytes": f"{sum(x['bytes'] for x in sources) / 1e9:.1f}".replace(".", "." if lang == "en" else ","),
        "false_2026": false_2026,
        "false_tasks": c[AIR]["receipts"]["caught"]["tasks"],
        "airline_tasks": 50,  # the size of the benchmark's airline domain
        "gpt_claims": sum(x["with_a_write_and_claims"] for x in gpt),
        "gpt_writes": sum(x["with_a_write"] for x in gpt),
    }
    return [line.strip().format(**values) for line in STATED[lang].strip().splitlines()]
