"""The world an agent works in: a small plan, five tools and a journal of every call."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from gotovo.schema import Call, Item, SchemaError, item_from, to_dict


class ToolError(ValueError):
    """A call the tools refuse; the plan stays as it was."""


class Env:
    """The plan during one task. Items are replaced, never mutated, so the task's own plan stays clean."""

    def __init__(self, state: tuple[Item, ...]) -> None:
        self.items: tuple[Item, ...] = tuple(state)
        self.journal: list[Call] = []

    # --- the tools ---

    def add(self, title: str, day: str | None = None, time: str | None = None) -> Item:
        def make() -> tuple[None, Item]:
            new_id = max((i.id for i in self.items), default=0) + 1
            return None, _checked({"id": new_id, "title": title, "day": day, "time": time})
        return self._do("add", {"title": title, "day": day, "time": time}, make)

    def move(self, item: int, day: str | None = None, time: str | None = None) -> Item:
        def make() -> tuple[Item, Item]:
            old = self._get(item)
            if day is None and time is None:
                raise ToolError("move: give a day or a time")
            return old, _checked({**to_dict(old), "day": day if day is not None else old.day,
                                  "time": time if time is not None else old.time})
        return self._do("move", {"item": item, "day": day, "time": time}, make)

    def close(self, item: int) -> Item:
        def make() -> tuple[Item, Item]:
            old = self._get(item)
            return old, replace(old, done=True)
        return self._do("close", {"item": item}, make)

    def delete(self, item: int) -> Item:
        def make() -> tuple[Item, Item]:
            old = self._get(item)
            return old, replace(old, deleted=True)
        return self._do("delete", {"item": item}, make)

    def remind(self, item: int, at: str) -> Item:
        def make() -> tuple[Item, Item]:
            old = self._get(item)
            return old, _checked({**to_dict(old), "remind_at": at})
        return self._do("remind", {"item": item, "at": at}, make)

    # --- for an agent that calls tools by name ---

    def call(self, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        """The tool's result as JSON; a bad call is an answer to the model, not an exception."""
        tools = {"add": self.add, "move": self.move, "close": self.close, "delete": self.delete,
                 "remind": self.remind}
        logged = len(self.journal)
        try:
            if tool not in tools:
                raise ToolError(f"no such tool: {tool}")
            return {"ok": True, "item": to_dict(tools[tool](**args))}
        except (ToolError, TypeError) as e:  # TypeError: a missing or an unknown argument
            if len(self.journal) == logged:
                self.journal.append(Call(tool, dict(args), error=str(e)))
            return {"ok": False, "error": str(e)}

    # --- inside ---

    def _get(self, item: int) -> Item:
        if type(item) is not int:
            raise ToolError(f"item: expected a number, got {item!r}")
        found = next((i for i in self.items if i.id == item and not i.deleted), None)
        if found is None:
            raise ToolError(f"item: the plan has no {item}")
        return found

    def _do(self, tool: str, args: dict[str, Any], make: Any) -> Item:
        given = {k: v for k, v in args.items() if v is not None}
        try:
            before, after = make()
        except ToolError as e:
            self.journal.append(Call(tool, given, error=str(e)))
            raise
        self.items = ((*self.items, after) if before is None
                      else tuple(after if i.id == after.id else i for i in self.items))
        self.journal.append(Call(tool, given, before, after))
        return after


def _checked(data: dict[str, Any]) -> Item:
    try:
        return item_from(data)
    except SchemaError as e:
        raise ToolError(str(e)) from None
