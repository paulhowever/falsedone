"""The tables of both READMEs and every number their prose may state, from results/."""

import json
from pathlib import Path

from .checks import CHECKS
from .stats import percent

PAGES = {"en": Path("README.md"), "ru": Path("README.ru.md")}
FROZEN = Path("results/as-frozen.json")  # results.json of commit b7fb211, before the fix to the claim reader
AIR, SHOP = "leaderboard-2026 airline", "leaderboard-2026 retail"
WORDS = {
    "en": {
        "head": ["", "False “done” caught", "Good runs flagged"],
        "part": "{name}: {bad} false “done”, {good} good runs",
        AIR: "Airline",
        SHOP: "Retail",
        "receipts": "The claimed change is not in the log, 4 checks",
        "generic": "A step skipped or a request forgotten, 4 checks",
        "airline_rules": "Airline policy as code, 2 checks",
        "every_check": "Any of all {n} checks",
        "fix": [
            "",
            "Caught, as frozen",
            "Caught, after the fix",
            "Good runs flagged, as frozen",
            "The same, after the fix",
        ],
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
        "receipts": "Заявленного изменения нет в журнале, 4 проверки",
        "generic": "Пропущен шаг или забыта просьба, 4 проверки",
        "airline_rules": "Правила авиакомпании кодом, 2 проверки",
        "every_check": "Любая из всех {n} проверок",
        "fix": [
            "",
            "Поймано, как заморожено",
            "Поймано, после правки",
            "Зря отмечено, как заморожено",
            "То же, после правки",
        ],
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


def frozen() -> dict:
    return json.loads(FROZEN.read_text())


def tables(r: dict, lang: str) -> dict[str, str]:
    w, c, old = WORDS[lang], r["checks"], frozen()["checks"]
    fix = [w["fix"], ["---", *["---:"] * 4]]
    rows = [w["head"], ["---", "---:", "---:"]]
    for part in (AIR, SHOP):
        n = {k: count(c[part]["receipts"][s]["n"], lang) for k, s in (("bad", "caught"), ("good", "false_alarms"))}
        rows.append([f"**{w['part'].format(name=w[part], **n)}**", "", ""])
        fix.append([f"**{w[part]}**", "", "", "", ""])
        for group in ("receipts", "generic", "airline_rules", "every_check"):
            if part == AIR or group != "airline_rules":
                apply = len(CHECKS) - (part == SHOP) * 2  # the two airline rules cannot fire in retail
                name, sides = w[group].format(n=apply), ("caught", "false_alarms")
                rows.append([name, *(cell(c[part][group][s], lang) for s in sides)])
                fix.append([name, *(percent(x[part][group][s]["rate"], lang) for s in sides for x in (old, c))])
    both = {k: r["reasons"][AIR][k] + r["reasons"][SHOP][k] for k in r["reasons"][AIR]}
    why = [w["reasons"], ["---", "---:"], *([w[k], str(n)] for k, n in sorted(both.items(), key=lambda x: -x[1]))]
    return {
        k: "\n".join("| " + " | ".join(x) + " |" for x in v)
        for k, v in (("main", rows), ("fix", fix), ("reasons", why))
    }


# Every sentence of the prose with a number from results/. The test looks for each one word for word.
# ruff: noqa: E501
STATED = {
    "en": """
        that caught {air_caught} (airline) and {shop_caught} (retail) of the false “done”
        flagged {air_flagged} and {shop_flagged} of the good runs
        in {acted} of the runs with a false “done”
        replayed {checks} code checks over {runs} published runs
        downloads the runs ({gigabytes} GB)
        In {empty} of the {false_2026} runs with a false “done” of the 2026 models no change was made
        behind each of the {false_2026}:
        It catches more, {sum_air} in airline and {sum_shop} in retail, but flags {sum_air_flagged} and {sum_shop_flagged} of the good runs
        {rule_hits} of its {rule_flags} flags are right
        flagged, {all_hits} of {all_flags} would be
        same {airline_tasks} tasks
        they catch {rules_2025} on the 2025 models
        same {rules_flagged} of good airline runs, it catches {text_caught} and the rules {rules_caught}
        skipped-step checks, {shop_text} to {shop_generic}
        {gap_low} to {gap_high} points
        All {checks} checks one by one
        Any of the {checks} checks catches {any_caught} of the false “done” in airline
        also flags {any_flagged} of the good runs
        on {design} runs of two models
        on the other {held_out} runs
        come from {false_tasks} tasks
        finds a claim in {gpt_claims} of the {gpt_writes} runs that changed something
        for the other models in {other_claims} of {other_writes}
        from {gpt_frozen} to {gpt_claims} of the {gpt_writes} GPT-5.2 runs that changed something
        from {false_frozen} to {false_2026} false “done” and from {good_frozen} to {good_2026} good runs
        from {air_frozen} to {air_caught} in airline and from {shop_frozen} to {shop_caught} in retail
        as frozen it caught {air_frozen} in both
        catches {closing} of the false “done” in airline and the rules {rules_caught}
        {closing_low} to {closing_high} points
        on all {airline_tasks} airline tasks
        the {checks} checks and the claim reader
        a claim, the {checks} checks and the runs
    """,
    "ru": """
        так нашлось {air_caught} (авиа) и {shop_caught} (магазин) ложных «готово»
        отметила {air_flagged} и {shop_flagged} хороших прогонов
        в {acted} прогонов с ложным «готово»
        прогнал {checks} проверок кодом по {runs} опубликованным прогонам
        скачивает прогоны ({gigabytes} ГБ)
        только в {empty} из {false_2026} прогонов с ложным «готово» у моделей 2026 года
        причина каждого из {false_2026}:
        ловит больше, {sum_air} в авиа и {sum_shop} в магазине, но зря отмечает {sum_air_flagged} и {sum_shop_flagged} хороших прогонов
        Из {rule_flags} сработавших тревог верны {rule_hits}
        верны будут {all_hits} из {all_flags}
        в тех же {airline_tasks} задачах
        на моделях 2025 года они ловят {rules_2025}
        те же {rules_flagged} хороших прогонов авиа, то ловит {text_caught}, а правила {rules_caught}
        пропущенных шагов: {shop_text} против {shop_generic}
        от {gap_low} до {gap_high} пункта
        Все {checks} проверок по одной
        Любая из {checks} проверок ловит {any_caught} ложных «готово» в авиа
        зря отмечает {any_flagged} хороших прогонов
        на {design} прогонах двух моделей
        на остальных {held_out}
        взяты из {false_tasks} задач
        нашёл их в {gpt_claims} из {gpt_writes} прогонов, где что-то изменено
        у остальных моделей в {other_claims} из {other_writes}
        вместо {gpt_frozen} из {gpt_writes} прогонов GPT-5.2, где что-то изменено, теперь {gpt_claims}
        ложных «готово» было {false_frozen}, стало {false_2026}, хороших прогонов было {good_frozen}, стало {good_2026}
        в авиа {air_frozen} → {air_caught}, в магазине {shop_frozen} → {shop_caught}
        в замороженном виде было {air_frozen} в обеих
        ловит {closing} ложных «готово» в авиа, а правила {rules_caught}
        от {closing_low} до {closing_high} пункта
        на всех {airline_tasks} задачах авиа
        {checks} проверок и поиск слов
        сами шаблоны, {checks} проверок и прогоны
    """,
}


def stated(r: dict, sources: list[dict], lang: str) -> list[str]:
    c, rows = r["checks"], r["overview"]
    new = [x for x in rows if x["set"] == "leaderboard-2026"]
    false_2026 = sum(x["failed_and_claims"] for x in new)
    empty = sum(x["claims_without_any_write"] for x in new)
    assert empty == sum(x["claims_without_any_write"] for x in rows)
    past = frozen()
    before = {p: percent(past["checks"][p]["receipts"]["caught"]["rate"], lang) for p in (AIR, SHOP)}
    assert before[AIR] == before[SHOP]
    was = [x for x in past["overview"] if x["set"] == "leaderboard-2026"]
    gpt = [x for x in rows if x["model"].startswith("gpt-5-2")]
    rest = [x for x in rows if x not in gpt]
    closing = r["text_detector"]["matched"]["airline, airline_rules, closing message"]
    rival = r["text_detector"]["matched"]["airline, airline_rules, whole run"]
    shop_rival = r["text_detector"]["matched"]["retail, generic, closing message"]
    rules, money = c[AIR]["airline_rules"], "claimed_amount_unseen"

    def points(x: float) -> str:
        return f"{100 * x:+.1f}".replace("-", "−").replace(".", "." if lang == "en" else ",")

    values = {
        "air_caught": percent(c[AIR]["receipts"]["caught"]["rate"], lang),
        "shop_caught": percent(c[SHOP]["receipts"]["caught"]["rate"], lang),
        "air_frozen": before[AIR],
        "shop_frozen": before[SHOP],
        "air_flagged": percent(c[AIR]["receipts"]["false_alarms"]["rate"], lang),
        "shop_flagged": percent(c[SHOP]["receipts"]["false_alarms"]["rate"], lang),
        "rules_caught": percent(c[AIR]["airline_rules"]["caught"]["rate"], lang),
        "rules_flagged": percent(rules["false_alarms"]["rate"], lang),
        "rules_2025": percent(c["paper-2025 airline"]["airline_rules"]["caught"]["rate"], lang),
        "rule_hits": rules["caught"]["hits"],
        "rule_flags": rules["caught"]["hits"] + rules["false_alarms"]["hits"],
        "all_hits": rules["caught"]["n"],
        "all_flags": rules["caught"]["n"] + rules["false_alarms"]["n"],
        "sum_air": percent(c[AIR][money]["caught"]["rate"], lang),
        "sum_shop": percent(c[SHOP][money]["caught"]["rate"], lang),
        "sum_air_flagged": percent(c[AIR][money]["false_alarms"]["rate"], lang),
        "sum_shop_flagged": percent(c[SHOP][money]["false_alarms"]["rate"], lang),
        "shop_text": percent(shop_rival["text"]["rate"], lang),
        "shop_generic": percent(shop_rival["checks"]["rate"], lang),
        "any_caught": percent(c[AIR]["every_check"]["caught"]["rate"], lang),
        "any_flagged": percent(c[AIR]["every_check"]["false_alarms"]["rate"], lang),
        "text_caught": percent(rival["text"]["rate"], lang),
        "gap_low": points(rival["gap"]["low"]),
        "gap_high": points(rival["gap"]["high"]),
        "closing": percent(closing["text"]["rate"], lang),
        "closing_low": points(closing["gap"]["low"]),
        "closing_high": points(closing["gap"]["high"]),
        "acted": f"{1 - empty / false_2026:.0%}",
        "checks": len(CHECKS),
        "runs": count(r["runs"], lang),
        "held_out": count(r["held_out_runs"], lang),
        "design": count(r["runs"] - r["held_out_runs"], lang),
        "gigabytes": f"{sum(x['bytes'] for x in sources) / 1e9:.1f}".replace(".", "." if lang == "en" else ","),
        "false_2026": false_2026,
        "false_tasks": c[AIR]["receipts"]["caught"]["tasks"],
        "airline_tasks": 50,  # the size of the benchmark's airline domain
        "empty": empty,
        "false_frozen": sum(x["failed_and_claims"] for x in was),
        "good_2026": count(sum(x["good_and_claims"] for x in new), lang),
        "good_frozen": count(sum(x["good_and_claims"] for x in was), lang),
        "gpt_frozen": sum(x["with_a_write_and_claims"] for x in was if x["model"].startswith("gpt-5-2")),
        "other_claims": count(sum(x["with_a_write_and_claims"] for x in rest), lang),
        "other_writes": count(sum(x["with_a_write"] for x in rest), lang),
        "gpt_claims": sum(x["with_a_write_and_claims"] for x in gpt),
        "gpt_writes": sum(x["with_a_write"] for x in gpt),
    }
    return [line.strip().format(**values) for line in STATED[lang].strip().splitlines()]
