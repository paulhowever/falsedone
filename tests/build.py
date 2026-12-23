"""Short builders for the tests: a small plan and tasks over it."""

from __future__ import annotations

from gotovo.schema import Gold, Item, Request, Task

TODAY = "2026-12-09"  # a Wednesday
FRIDAY = "2026-12-11"

PLAN = (
    Item(1, "отчёт по вулканологии", day="2026-12-10", time="15:00"),
    Item(2, "лаба по ботанике", day=FRIDAY),
    Item(3, "полить кактус"),
    Item(4, "купить лампочки", day=TODAY),
    Item(5, "эссе по истории театра", day="2026-12-14"),
)

MOVE = Request("change", op="move", item=1, keys=("отчет", "вулканолог"), day=FRIDAY)
CLOSE = Request("change", op="close", item=2, keys=("лаб", "ботаник"))
ADD = Request("change", op="add", title="купить гуашь", keys=("гуаш",), day="2026-12-10")
REMIND = Request("change", op="remind", item=1, keys=("отчет", "вулканолог"), remind_at=f"{FRIDAY}T09:00")


def task(*requests: Request, message: str = "сделай, пожалуйста", state: tuple[Item, ...] = PLAN) -> Task:
    return Task(id="t-1", family="two_requests", today=TODAY, state=state, message=message,
                gold=Gold(requests), split="dev", source="synthetic")
