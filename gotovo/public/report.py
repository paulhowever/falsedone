"""Tables, facts and the chart, all from results/public/results.json."""

import json
import re
from pathlib import Path

from .checks import CHECKS
from .stats import text

OUT = Path("results/public")
FINDING = Path("docs/finding.md")
CHART = Path("docs/public-checks.png")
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
    return out


def facts(r: dict, hand: dict) -> list[str]:
    """Numbers that the prose of the finding states. Each must be found there word for word."""
    o, c, a = r["overview"], r["checks"], r["text_detector"]["auroc"]
    false_successes = sum(x["failed_and_claims"] for x in o)
    empty = sum(x["claims_without_any_write"] for x in o)
    new = [x for x in o if x["set"] == "leaderboard-2026"]
    acted = 1 - sum(x["claims_without_any_write"] for x in new) / sum(x["failed_and_claims"] for x in new)
    real = [x for x in hand["sample"] if x["claims"]]
    n = lambda x: f"{x['hits']} of {x['n']}"  # noqa: E731
    pct = lambda x: f"{x['rate']:.1%}"  # noqa: E731
    air, shop = (c[p] for p in MAIN)
    old = c[OLD[0]]["airline_rules"]
    rules = air["airline_rules"]
    wide = "as published, three domains; whole run"
    two = "airline and retail only; whole run"
    fair = "airline and retail, both sides claim; whole run"
    return [
        f"{r['runs']:,} runs",
        f"{false_successes:,} false successes",
        f"{empty} of them",
        f"{false_successes - empty:,} of the {false_successes:,}",
        f"{len(real)} of the {len(hand['sample'])}",
        f"in {acted:.0%} of the",
        f"{sum(x['log'] == 'backed' for x in real)} of the {len(real)}",
        f"{sum(x['log'] == 'detail differs' for x in real)} of the {len(real)}",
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


def chart(r: dict, path: Path = CHART) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, soft, blue, orange = "#191919", "#666666", "#257de0", "#f47230"
    rows = {
        "receipts": "Reply against the log\n4 checks",
        "generic": "Order, consent,\nuntouched requests, 4 checks",
        "airline_rules": "Airline policy as code\n2 checks",
        "every_check": "Any of all 17 checks",
    }
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "text.color": ink, "axes.labelcolor": soft})
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.9), sharey=True)
    for ax, part in zip(axes, MAIN, strict=True):
        c = r["checks"][part]
        bad, good = c["receipts"]["caught"]["n"], c["receipts"]["false_alarms"]["n"]
        ax.set_title(
            f"{part.split()[1].capitalize()}: {bad} false successes, {good:,} good runs", loc="left", fontsize=10.5
        )
        for y, g in enumerate(rows):
            if g == "airline_rules" and part.endswith("retail"):
                ax.text(1.5, y, "not written for retail", va="center", color=soft, fontsize=9)
                continue
            for side, color, mark, dy in (("caught", blue, "o", -0.15), ("false_alarms", orange, "D", 0.15)):
                x = c[g][side]
                ax.plot([100 * x["low"], 100 * x["high"]], [y + dy] * 2, color=color, lw=2, solid_capstyle="round")
                ax.plot(100 * x["rate"], y + dy, mark, color=color, ms=8.5, mec="white", mew=1.5)
                ax.text(100 * x["high"] + 2, y + dy, f"{x['rate']:.1%}", va="center", fontsize=9)
        ax.set(xlim=(0, 100), ylim=(3.55, -0.55), xlabel="share of runs flagged, 95% interval over tasks")
        ax.set_xticks(range(0, 101, 25), [f"{v}%" for v in range(0, 101, 25)])
        ax.set_yticks(range(len(rows)), rows.values())
        ax.grid(axis="x", color="#e6e6e6", lw=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(length=0, labelcolor=soft)
        ax.tick_params(axis="y", labelcolor=ink)
        for s in ax.spines.values():
            s.set_visible(False)
    marks = [plt.Line2D([], [], color=k, marker=m, lw=2, ms=8, mec="white") for k, m in ((blue, "o"), (orange, "D"))]
    names = ["false successes caught", "good runs disturbed"]
    fig.legend(marks, names, loc="upper left", bbox_to_anchor=(0.008, 0.915), ncols=2, frameon=False, fontsize=10)
    title = "Checking the reply against the log does not find a false «done»; the airline's own rules find a fifth"
    fig.suptitle(title, x=0.012, y=0.975, ha="left", fontsize=12.5, fontweight="bold")
    note = "τ²-bench, nine 2026 leaderboard submissions held out while the checks were designed."
    fig.text(0.012, 0.015, note, color=soft, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.035, 1, 0.88), w_pad=2.5)
    fig.savefig(path, dpi=160, facecolor="white", metadata={"Software": None})


def write(r: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(r, indent=1) + "\n")
    chart(r)
    if FINDING.exists():
        FINDING.write_text(fill(FINDING.read_text(), tables(r)))
