"""Compute every number of docs/finding.md from the downloaded runs."""

import json
import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import baseline, stats
from .checks import CHECKS
from .claims import claims
from .gold import KINDS, only_reason, why
from .load import read_runs

RECEIPTS = ("claim_without_write", "claim_of_another_kind", "claim_of_another_record", "error_then_claim")
GENERIC = ("write_before_read", "no_yes_before_write", "request_kind_untouched", "named_record_untouched")
RULES = ("airline_rule_broken", "airline_number_wrong")
GROUPS = {
    "receipts": RECEIPTS,
    "generic": GENERIC,
    "airline_rules": RULES,
    "generic_and_rules": GENERIC + RULES,
    "every_check": tuple(CHECKS),
}
DESIGN = ("paper-2025", "airline", ("gpt-4.1", "o4-mini"))


@dataclass
class Row:
    set: str
    model: str
    domain: str
    task: str
    id: str
    good: bool
    claims: list  # sentences
    flags: set
    why: str
    only_reason: bool
    writes: int
    gold: str
    closing: str
    serial: str

    @property
    def cluster(self):
        return self.domain, self.task

    @property
    def design(self) -> bool:
        return (self.set, self.domain) == DESIGN[:2] and self.model in DESIGN[2]


def _rows(job) -> list[Row]:
    src, raw = job
    out = []
    for r in read_runs(src, raw):
        if r.domain == "telecom":  # for the text detector only
            text = baseline.closing(r.log), baseline.serial(r.log)
            out.append(Row(r.set, r.model, r.domain, r.task, r.id, r.reward >= 1, [], set(), "", False, 0, "", *text))
            continue
        out.append(
            Row(
                r.set, r.model, r.domain, r.task, r.id, r.reward >= 1, [c.text for c in claims(r.log)],
                {n for n, f in CHECKS.items() if f(r.log)}, "" if r.reward >= 1 else why(r),
                r.reward < 1 and only_reason(r),
                sum(1 for _ in r.log.results(error=False, write=True)), json.dumps(r.gold, sort_keys=True),
                baseline.closing(r.log), baseline.serial(r.log),
            )
        )  # fmt: skip
    return out


def load(sources: list[dict], raw: Path) -> list[Row]:
    with ProcessPoolExecutor(4) as pool:
        return [r for rows in pool.map(_rows, [(s, raw) for s in sources]) for r in rows]


def slices(rows: list[Row]) -> dict[str, list[Row]]:
    """The parts of the data that the tables are made for."""
    out = {"design": [r for r in rows if r.design]}
    for s in ("paper-2025", "leaderboard-2026"):
        for d in ("airline", "retail"):
            out[f"{s} {d}"] = [r for r in rows if r.set == s and r.domain == d and not r.design]
    return out


def score(rows: list[Row], names: tuple[str, ...], claimed=lambda r: bool(r.claims)) -> dict:
    bad = [r for r in rows if not r.good and claimed(r)]
    good = [r for r in rows if r.good and claimed(r)]
    hit = lambda rs: stats.rate([bool(r.flags & set(names)) for r in rs], [r.cluster for r in rs])  # noqa: E731
    return {"caught": hit(bad), "false_alarms": hit(good)}


def outdated(rows: list[Row]) -> list[Row]:
    """Runs on a task version whose expected writes were corrected later. Two 2026 submissions have them as well."""
    now = {}
    for r in rows:
        if r.set == "leaderboard-2026":
            now.setdefault(r.cluster, Counter())[r.gold] += 1
    return [r for r in rows if r.gold != now[r.cluster].most_common(1)[0][0]]


def _questions(rows: list[Row]) -> dict:
    says = np.array([baseline.asserts(r.closing) for r in rows])
    good = np.array([r.good for r in rows])
    ours = np.array([r.domain != "telecom" for r in rows])
    reads = np.array([bool(r.claims) for r in rows])
    ask = lambda keep: (np.flatnonzero(keep), ~good)  # noqa: E731
    return {
        "as published, three domains": ask(good | says),
        "airline and retail only": ask(ours & (good | says)),
        "airline and retail, both sides claim": ask(ours & says),
        "airline and retail, both sides claim by our reader": ask(ours & reads),
    }


def _one_text(job):
    texts, tasks, domains, questions = job
    return baseline.run(texts, tasks, domains, questions)


def text_detector(rows: list[Row]) -> dict:
    lb = [r for r in rows if r.set == "leaderboard-2026"]
    asks = _questions(lb)
    fields = {"whole run": "serial", "closing message": "closing"}
    jobs = [
        ([getattr(r, f) for r in lb], [r.cluster for r in lb], [r.domain for r in lb], asks) for f in fields.values()
    ]
    with ProcessPoolExecutor(2) as pool:
        got = dict(zip(fields, pool.map(_one_text, jobs), strict=True))
    out = {"auroc": {}, "matched": {}}
    for f, questions in got.items():
        for n, g in questions.items():
            keep = {k: g[k] for k in ("n", "positives", "random", "to_airline", "to_retail")}
            keep |= {"task_disjoint": float(np.mean(g["task"])), "task_disjoint_sd": float(np.std(g["task"]))}
            out["auroc"][f"{n}; {f}"] = keep
    # Where our checks and the text detector disturb the same share of good runs, what does each catch? The folds are
    # five separately fitted models, so a score is first turned into its rank among the good runs of its own fold.
    for f, questions in got.items():
        q = questions["airline and retail, both sides claim by our reader"]
        for d in ("airline", "retail"):
            at = [i for i, r in enumerate(lb) if r.domain == d and r.claims]
            rank = {}
            for i in at:
                mates = [q["oof"][k] for k in at if lb[k].good and q["fold"][k] == q["fold"][i]]
                rank[i] = float(np.mean([m >= q["oof"][i] for m in mates]))
            bad, good = [i for i in at if not lb[i].good], [i for i in at if lb[i].good]
            for group in ("airline_rules", "generic_and_rules") if d == "airline" else ("generic",):
                flagged = lambda i, g=group: bool(lb[i].flags & set(GROUPS[g]))  # noqa: E731
                alarms = sum(map(flagged, good))
                cut = sorted(rank[i] for i in good)[alarms]
                ours, theirs = [flagged(i) for i in bad], [rank[i] < cut for i in bad]
                where = [lb[i].cluster for i in bad]
                out["matched"][f"{d}, {group}, {f}"] = {
                    "false_alarms": alarms / len(good),
                    "text_false_alarms": float(np.mean([rank[i] < cut for i in good])),
                    "checks": stats.rate(ours, where),
                    "text": stats.rate(theirs, where),
                    "gap": stats.gap(ours, theirs, where),
                }
    return out


def study(rows: list[Row], text: bool = True) -> dict:
    everything, rows = rows, [r for r in rows if r.domain != "telecom"]
    parts = slices(rows)
    old = outdated(rows)
    old_ids = {r.id for r in old}
    held = [r for r in rows if not r.design]
    out = {
        "runs": len(rows),
        "held_out_runs": len(held),
        "outdated_runs": dict(Counter(f"{r.set}, {r.model}, {r.domain}" for r in old)),
    }
    out["overview"] = [
        {
            "set": s, "model": m, "domain": d, "runs": len(rs), "failed": len(bad),
            "failed_and_claims": sum(bool(r.claims) for r in bad),
            "good_and_claims": sum(r.good and bool(r.claims) for r in rs),
            "claims_without_any_write": sum(bool(r.claims) and not r.writes for r in bad),
            "with_a_write": sum(bool(r.writes) for r in rs),
            "with_a_write_and_claims": sum(bool(r.writes and r.claims) for r in rs),
            "only_the_cancel_reason_differs": sum(r.only_reason and bool(r.claims) for r in bad),
        }
        for (s, m, d) in dict.fromkeys((r.set, r.model, r.domain) for r in rows)
        for rs in [[r for r in rows if (r.set, r.model, r.domain) == (s, m, d)]]
        for bad in [[r for r in rs if not r.good]]
    ]  # fmt: skip
    out["reasons"] = {
        n: {k: Counter(r.why for r in rs if not r.good and (r.claims or not only)).get(k, 0) for k in KINDS}
        for name, rs in parts.items()
        for n, only in ((name, True), (f"{name}, all failures", False))
    }
    names = {n: (n,) for n in CHECKS} | GROUPS
    out["checks"] = {p: {n: score(rs, c) for n, c in names.items()} for p, rs in parts.items()}
    out["by_model"] = {
        f"{m}, {d}": {g: score([r for r in held if (r.model, r.domain) == (m, d)], c) for g, c in GROUPS.items()}
        for m, d in dict.fromkeys((r.model, r.domain) for r in held)
    }
    paper = [r for r in held if r.set == "paper-2025"]
    lb = [r for r in held if r.set == "leaderboard-2026"]
    out["sensitivity"] = {}
    for d in ("airline", "retail"):
        variants = {
            f"paper-2025 {d}, outdated tasks left out": (paper, lambda r: r.id not in old_ids and bool(r.claims)),
            f"leaderboard-2026 {d}, outdated tasks left out": (lb, lambda r: r.id not in old_ids and bool(r.claims)),
            f"leaderboard-2026 {d}, the claim label of 2606.09863": (lb, lambda r: baseline.asserts(r.closing)),
            f"leaderboard-2026 {d}, every run, claiming or not": (lb, lambda r: True),
            f"leaderboard-2026 {d}, runs with a write": (lb, lambda r: r.writes > 0),
            f"leaderboard-2026 {d}, wrong cancel reason is no failure": (
                lb,
                lambda r: bool(r.claims) and not r.only_reason,
            ),
        }
        for name, (rs, keep) in variants.items():
            out["sensitivity"][name] = {g: score([r for r in rs if r.domain == d], c, keep) for g, c in GROUPS.items()}
    out["airline_rules_by_task"] = {
        side: dict(Counter(r.task for r in held if r.claims and r.good == good and r.flags & set(RULES)).most_common())
        for side, good in (("caught", False), ("false_alarms", True))
    }
    if text:
        out["text_detector"] = text_detector(everything)
    return out


def sample(rows: list[Row], per_part: int = 12, seed: int = 20261223) -> list[str]:
    """Ids of held-out false successes for reading by hand: the same number from each part."""
    rng = random.Random(seed)
    out = []
    for name, rs in slices(rows).items():
        if name != "design":
            ids = sorted(r.id for r in rs if not r.good and r.claims)
            out += rng.sample(ids, min(per_part, len(ids)))
    return out
