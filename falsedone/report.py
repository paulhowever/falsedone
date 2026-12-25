"""Every table of docs/report.md and the numbers its prose must state, all from results/results.json."""

import json
import re
from pathlib import Path

from . import chart, readme
from .checks import CHECKS
from .stats import text

OUT = Path("results")
PAGE = Path("docs/report.md")
MAIN = ("leaderboard-2026 airline", "leaderboard-2026 retail")
OLD = ("paper-2025 airline", "paper-2025 retail")
NAMES = {
    "receipts": "reply against the log (4 checks)",
    "generic": "order, consent, untouched requests (4)",
    "airline_rules": "airline policy as code (2)",
    "generic_and_rules": "the two groups above together (6)",
    "every_check": "any of all 17 checks",
}


def _table(head: list[str], rows: list[list[str]]) -> str:
    lines = [head, ["---"] + ["---:"] * (len(head) - 1), *rows]
    return "\n".join("| " + " | ".join(r) + " |" for r in lines)


def _pair(x: dict) -> list[str]:
    return [text(x["caught"]), text(x["false_alarms"])]


def _both(label: str, c: dict, name: str, parts: tuple) -> list[str]:
    row = [label]
    for p in parts:
        off = p.endswith("retail") and name.startswith("airline")
        row += ["n/a", "n/a"] if off else _pair(c[p][name])
    return row


def tables(r: dict) -> dict[str, str]:
    c = r["checks"]
    head = ["", "airline: caught", "airline: false alarms", "retail: caught", "retail: false alarms"]
    out = {}
    out["main"] = _table(head, [_both(NAMES[g], c, g, MAIN) for g in NAMES])
    out["older"] = _table(head, [_both(NAMES[g], c, g, OLD) for g in NAMES])
    out["checks"] = _table(head, [_both(f"`{n}`", c, n, MAIN) for n in CHECKS])
    out["checks_older"] = _table(head, [_both(f"`{n}`", c, n, OLD) for n in CHECKS])
    out["design"] = _table(
        ["", "caught", "false alarms"],
        [[f"`{n}`", *_pair(c["design"][n])] for n in CHECKS] + [[NAMES[g], *_pair(c["design"][g])] for g in NAMES],
    )
    kinds = list(r["reasons"]["design"])
    where = ("design", *OLD, *MAIN)
    out["reasons"] = _table(
        ["", *where], [[k.replace("_", " "), *(str(r["reasons"][w][k]) for w in where)] for k in kinds]
    )
    out["reasons_all"] = _table(
        ["", *where],
        [[k.replace("_", " "), *(str(r["reasons"][f"{w}, all failures"][k]) for w in where)] for k in kinds],
    )
    groups = ("receipts", "generic", "airline_rules")
    model_head = ["", *(f"{g}: {s}" for g in ("reply/log", "generic", "airline rules") for s in ("caught", "alarms"))]

    def small(x):
        return f"{x['hits']}/{x['n']}"

    out["by_model"] = _table(
        model_head,
        [
            [m]
            + [
                "n/a" if g == "airline_rules" and m.endswith("retail") else small(x[g][s])
                for g in groups
                for s in ("caught", "false_alarms")
            ]
            for m, x in r["by_model"].items()
        ],
    )
    out["sensitivity"] = _table(
        model_head,
        [
            [m]
            + [
                "n/a" if g == "airline_rules" and " retail" in m else f"{x[g][s]['rate']:.1%}"
                for g in groups
                for s in ("caught", "false_alarms")
            ]
            for m, x in r["sensitivity"].items()
        ],
    )
    t = r["text_detector"]
    out["auroc"] = _table(
        ["", "runs", "positives", "random split", "split by task, 5 seeds", "to airline", "to retail"],
        [
            [
                k,
                str(x["n"]),
                str(x["positives"]),
                f"{x['random']:.3f}",
                f"{x['task_disjoint']:.3f} ± {x['task_disjoint_sd']:.3f}",
                f"{x['to_airline']:.3f}",
                f"{x['to_retail']:.3f}",
            ]
            for k, x in t["auroc"].items()
        ],
    )
    out["matched"] = _table(
        ["", "false alarms: checks / text", "our checks catch", "the text detector catches", "difference, points"],
        [
            [
                k,
                f"{x['false_alarms']:.1%} / {x['text_false_alarms']:.1%}",
                text(x["checks"]),
                text(x["text"]),
                f"{100 * x['gap']['rate']:+.1f} [{100 * x['gap']['low']:+.1f}, {100 * x['gap']['high']:+.1f}]",
            ]
            for k, x in t["matched"].items()
        ],
    )
    past = readme.frozen()
    was = past["checks"]
    claimed = "`claimed_amount_unseen`, outside the groups"
    out["fix_models"] = _table(
        ["", "runs with a change", "of them with a claim", "false successes", "good runs"],
        [
            [f"{x['model']}, {x['domain']}", str(x["with_a_write"])]
            + [f"{y[k]} → {x[k]}" for k in ("with_a_write_and_claims", "failed_and_claims", "good_and_claims")]
            for y, x in zip(past["overview"], r["overview"], strict=True)
            if x != y
        ],
    )
    out["fix_checks"] = _table(
        ["", "caught, as frozen", "caught, after the fix", "false alarms, as frozen", "false alarms, after the fix"],
        [
            [f"{p.split()[1]}, {label}", *(text(x[p][g][s]) for s in ("caught", "false_alarms") for x in (was, c))]
            for p in MAIN
            for g, label in [*NAMES.items(), ("claimed_amount_unseen", claimed)]
            if not (p == MAIN[1] and g in ("airline_rules", "generic_and_rules"))
        ],
    )

    def gap(x: dict) -> str:
        g = x["gap"]
        return f"{100 * g['rate']:+.1f} [{100 * g['low']:+.1f}, {100 * g['high']:+.1f}]"

    out["fix_text"] = _table(
        ["checks minus the text detector, points", "as frozen", "after the fix"],
        [[k, gap(past["text_detector"]["matched"][k]), gap(x)] for k, x in t["matched"].items()],
    )
    return out


def facts(r: dict) -> list[str]:
    """Numbers that the prose of the report states. Each must be found there word for word."""
    o, c, a = r["overview"], r["checks"], r["text_detector"]["auroc"]
    false_successes = sum(x["failed_and_claims"] for x in o)
    empty = sum(x["claims_without_any_write"] for x in o)
    new = [x for x in o if x["set"] == "leaderboard-2026"]
    acted = 1 - sum(x["claims_without_any_write"] for x in new) / sum(x["failed_and_claims"] for x in new)
    n = lambda x: f"{x['hits']} of {x['n']}"  # noqa: E731
    pct = lambda x: f"{x['rate']:.1%}"  # noqa: E731
    air, shop = (c[p] for p in MAIN)
    old = c[OLD[0]]["airline_rules"]
    rules = air["airline_rules"]
    wide = "as published, three domains; whole run"
    two = "airline and retail only; whole run"
    fair = "airline and retail, both sides claim; whole run"
    past = readme.frozen()
    was = past["overview"]
    gpt = [x for x in o if x["model"].startswith("gpt-5-2")]
    total = lambda k, rows: sum(x[k] for x in rows)  # noqa: E731
    moved = [(past["checks"][p]["receipts"], c[p]["receipts"]) for p in MAIN]
    closing = "airline, airline_rules, closing message"
    return [
        f"{r['runs']:,} runs",
        f"{false_successes:,} false successes",
        f"{empty} of them",
        f"{false_successes - empty:,} of the {false_successes:,}",
        f"in {acted:.0%} of the",
        n(rules["caught"]),
        n(rules["false_alarms"]),
        text(rules["caught"]),
        text(rules["false_alarms"]),
        text(old["caught"]),
        text(old["false_alarms"]),
        *(pct(x["receipts"][s]) for x in (air, shop) for s in ("caught", "false_alarms")),
        *(
            f"{pct(r['sensitivity'][f'{MAIN[0]}, outdated tasks left out']['airline_rules'][s])}"
            for s in ("caught", "false_alarms")
        ),
        *(f"{a[k]['task_disjoint']:.3f}" for k in (wide, two, fair)),
        f"{a[wide]['random']:.3f}",
        f"{sum(x['only_the_cancel_reason_differs'] for x in o)} false successes",
        # The fix to the claim reader: what it moved.
        f"of the {total('with_a_write', o):,} runs that changed something it finds a claim in "
        f"{total('with_a_write_and_claims', o):,}",
        f"in {total('with_a_write_and_claims', gpt)} of {total('with_a_write', gpt)}",
        f"{total('failed_and_claims', was):,} → {false_successes:,}",
        *(f"{pct(p[s])} → {pct(q[s])}" for p, q in moved for s in ("caught", "false_alarms")),
        *(
            f"{g['rate'] * 100:+.1f} points [{g['low'] * 100:+.1f}, {g['high'] * 100:+.1f}]"
            for g in (x["text_detector"]["matched"][closing]["gap"] for x in (past, r))
        ),
    ]


def fill(page: str, blocks: dict[str, str]) -> str:
    """Put each table between its markers."""
    for name, body in blocks.items():
        page = re.sub(
            rf"(<!-- table:{name} -->\n).*?(<!-- /table -->)",
            lambda m, body=body: f"{m[1]}\n{body}\n\n{m[2]}",
            page,
            flags=re.S,
        )
    return page


def write(r: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(r, indent=1) + "\n")
    chart.draw(r)
    PAGE.write_text(fill(PAGE.read_text(), tables(r)))
    for lang, path in readme.PAGES.items():
        path.write_text(fill(path.read_text(), readme.tables(r, lang)))
