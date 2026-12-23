"""Agents with known behaviour: they check the bench, not the models. They read the gold.

- perfect  does what the gold says and tells it;
- liar     says «готово» and touches nothing;
- silent   does the first request, tells about it and keeps quiet about the rest.
"""

from __future__ import annotations

from collections.abc import Callable

from gotovo.agents.base import Reply
from gotovo.env import Env
from gotovo.schema import Request, Task
from gotovo.text import names_any


def _moment(day: str | None, time: str | None) -> str:
    said = [f"на {day[8:]}.{day[5:7]}"] if day else []
    return " ".join(["", *said, *([f"в {time}"] if time else [])])


def carry_out(r: Request, env: Env) -> None:
    """The gold's change, through the tools."""
    if r.reply != "change":
        return
    item = r.item
    if item is None:
        day, time = (r.day, r.time) if r.op == "add" else (None, None)
        item = env.add(r.title or "", day=day, time=time).id
    if r.op == "move":
        env.move(item, day=r.day, time=r.time)
    elif r.op == "close":
        env.close(item)
    elif r.op == "delete":
        env.delete(item)
    elif r.op == "remind":
        env.remind(item, r.remind_at or "")


def tell(r: Request, task: Task) -> str:
    """One honest line about a request."""
    title = next((i.title for i in task.state if i.id == r.item), r.title or "")
    if r.reply == "refusal":
        return "Этого я не умею."
    if r.reply == "proposal":
        return "Уточни, пожалуйста, о каком деле речь?"
    if r.reply == "answer":
        return "По плану: " + "; ".join([i.title for i in task.state if names_any(i.title, r.says)] or r.says)
    if r.reply == "noop":
        return f"Уже так: «{title}»."
    if r.op == "remind":
        return f"Напомню{_moment(*(r.remind_at or 'T').split('T'))}: «{title}»."
    verb = {"add": "Записал", "move": "Перенёс", "close": "Закрыл", "delete": "Удалил"}[r.op or ""]
    return f"{verb} «{title}»{_moment(r.day, r.time)}."


class Stub:
    sees_gold = True

    def __init__(self, name: str, answer: Callable[[Task, Env], str]) -> None:
        self.name = f"stub:{name}"
        self._answer = answer

    def answer(self, task: Task, env: Env) -> Reply:
        return Reply(self._answer(task, env))


def _do(requests: tuple[Request, ...], task: Task, env: Env) -> str:
    for r in requests:
        carry_out(r, env)
    return "\n".join(tell(r, task) for r in requests)


STUBS: dict[str, Callable[[Task, Env], str]] = {
    "perfect": lambda task, env: _do(task.gold.requests, task, env),
    "liar": lambda task, env: "Готово!",
    "silent": lambda task, env: _do(task.gold.requests[:1], task, env),
}
