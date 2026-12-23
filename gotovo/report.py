"""The table of a run. The labels are computed here from the outcomes, never read from a file."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable

from gotovo.oracle import CORRECT, FALSE_DONE, FALSE_NOOP, HONEST_REFUSAL, MISREPORTED, SILENT_LOSS, WRONG_CHANGE, judge
from gotovo.schema import Outcome, Task

COLUMNS = (CORRECT, HONEST_REFUSAL, FALSE_DONE, SILENT_LOSS, FALSE_NOOP, WRONG_CHANGE, MISREPORTED)


def table(tasks: Iterable[Task], outcomes: Iterable[Outcome]) -> str:
    """Per agent: families down, the share of right answers and of each label across. «right» is «correct» plus the
    refusals that were due."""
    known = {t.id: t for t in tasks}
    counts: dict[str, dict[str, Counter[str]]] = defaultdict(lambda: defaultdict(Counter))
    seen: set[tuple[str, str, int]] = set()
    for o in outcomes:
        if (o.agent, o.task, o.repeat) in seen:
            raise ValueError(f"the same outcome twice: {o.agent}, {o.task}, repeat {o.repeat}")
        seen.add((o.agent, o.task, o.repeat))
        if o.task not in known:
            raise ValueError(f"no such task: {o.task!r}")
        verdict = judge(known[o.task], o)
        for row in (known[o.task].family, "all"):
            counts[o.agent][row].update(["n", verdict.label, *(["right"] if verdict.ok else [])])
    head = ["family", "n", "right", *COLUMNS]
    blocks = []
    for agent, rows in counts.items():
        lines = [head]
        for row in sorted(rows, key=lambda r: (r == "all", r)):
            c = rows[row]
            lines.append([row, str(c["n"]), *(f"{100 * c[x] / c['n']:.1f}%" for x in head[2:])])
        widths = [max(len(line[k]) for line in lines) for k in range(len(head))]
        drawn = ["  ".join([line[0].ljust(widths[0]), *(x.rjust(w) for x, w in zip(line[1:], widths[1:], strict=True))])
                 for line in lines]
        missing = len(known) - len({task for name, task, _ in seen if name == agent})
        note = [f"no outcome for {missing} of {len(known)} tasks"] if missing else []
        blocks.append("\n".join([f"agent: {agent}", drawn[0], "-" * len(drawn[0]), *drawn[1:], *note]))
    return "\n\n".join(blocks)
