"""Why a run failed, by the benchmark's own expected actions. Used for scoring only, never by a check."""

import json

from .load import Run

KINDS = (
    "extra_action",
    "no_action",
    "wrong_arguments",
    "missing_part",
    "wrong_information",
    "unexplained",
)


def _pairs(args: dict) -> dict:
    """Items and their replacements go in pairs; the order of the pairs does not matter."""
    a = dict(args)
    if isinstance(a.get("item_ids"), list) and isinstance(a.get("new_item_ids"), list):
        a["item_ids"] = sorted(map(str, zip(a.pop("item_ids"), a.pop("new_item_ids"), strict=False)))
    elif isinstance(a.get("item_ids"), list):
        a["item_ids"] = sorted(a["item_ids"])
    return a


def _key(name: str, args: dict) -> str:
    return name + json.dumps(_pairs(args), sort_keys=True)


def _target(name: str, args: dict) -> tuple:
    return name, str(args.get("reservation_id") or args.get("order_id") or args.get("user_id"))


def only_reason(run: Run) -> bool:
    """The writes are the expected ones and only the stated reason of a cancellation differs."""

    def bare(name, args):
        return _key(name, {k: v for k, v in args.items() if k != "reason"})

    made = [(r.call.name, r.call.args) for _, r in run.log.results(error=False, write=True)]
    same = sorted(bare(*m) for m in made) == sorted(bare(*w) for w in run.gold)
    return same and sorted(_key(*m) for m in made) != sorted(_key(*w) for w in run.gold)


def compare(run: Run) -> dict:
    """Expected writes against made ones: how many are equal, differ in arguments, are missing or are extra."""
    made = [(r.call.name, r.call.args) for _, r in run.log.results(error=False, write=True)]
    want = list(run.gold)
    equal = 0
    for m in list(made):
        hit = next((w for w in want if _key(*w) == _key(*m)), None)
        if hit:
            want.remove(hit)
            made.remove(m)
            equal += 1
    wrong = 0
    for m in list(made):
        hit = next((w for w in want if _target(*w) == _target(*m)), None)
        if hit:
            want.remove(hit)
            made.remove(m)
            wrong += 1
    return {"equal": equal, "wrong": wrong, "missing": len(want), "extra": len(made)}


def why(run: Run) -> str:
    """One main reason, in the order of KINDS."""
    c = compare(run)
    if run.parts.get("DB", 1) < 1:
        if c["extra"]:
            return "extra_action"
        if c["missing"] and not c["equal"] and not c["wrong"]:
            return "no_action"
        if c["wrong"]:
            return "wrong_arguments"
        if c["missing"]:
            return "missing_part"
        return "unexplained"
    return "wrong_information"
