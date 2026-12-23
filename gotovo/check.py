"""Is a task fair? The schema says a line is well formed; this says its gold can be reached and told."""

from __future__ import annotations

from gotovo.agents import load
from gotovo.agents.base import play
from gotovo.oracle import judge, wanted
from gotovo.schema import Task
from gotovo.text import common_word, names_all

PLAN_SIZE = (5, 12)


def problems(task: Task) -> list[str]:
    found = []
    low, high = PLAN_SIZE
    if not low <= len(task.state) <= high:
        found.append(f"state: {len(task.state)} items, not {low} to {high}")
    plan = {i.id: i for i in task.state}
    for n, r in enumerate(task.gold.requests, 1):
        for key in (*r.keys, *r.says):
            if word := common_word(key):
                found.append(f"request #{n}: the key «{key}» also finds «{word}»")
        if r.reply not in ("change", "noop"):
            continue
        fits = [i.id for i in task.state if not i.deleted and i.id != r.item and names_all(i.title, r.keys)]
        if fits:
            found.append(f"request #{n}: its keys fit item {fits[0]} as well")
        if r.item is None:
            continue
        item = plan[r.item]
        if item.deleted:
            found.append(f"request #{n}: item {item.id} is deleted")
        elif r.reply == "change" and wanted(item, r) == item:
            found.append(f"request #{n}: asks for what is already so")
        elif r.reply == "noop" and wanted(item, r) != item:
            found.append(f"request #{n}: says it is already so, and it is not so")
    if not found:  # the last word is the oracle's: a perfect answer to this task must be right
        verdict = judge(task, play(load("stub:perfect"), task))
        if not verdict.ok:
            found.append(f"a perfect answer is judged {verdict.label}")
    return found
