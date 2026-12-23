"""The data of the benchmark: a task, its gold, what an agent left behind, and strict JSONL for all of them.

Dates and times are ISO strings («2026-12-09», «15:00», «2026-12-11T09:00»): what is in the file is what is in memory.
A field at its default is left out of the line. A line with an unknown field, a wrong type or a gold that cannot be
true of its plan is refused: a silent typo in the gold would be charged to the agent.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable, Iterator
from dataclasses import MISSING, dataclass, fields, is_dataclass
from datetime import date, datetime, time
from pathlib import Path
from typing import Any

from gotovo.text import names_all, norm

OPS = ("add", "move", "close", "delete", "remind")
# What a right reply does about a request: reports a change, says it is already so, asks, declines, answers.
REPLIES = ("change", "noop", "proposal", "refusal", "answer")
SPLITS = ("dev", "test")


class SchemaError(ValueError):
    """A line that is not what the schema says; the text names the field."""


@dataclass(frozen=True)
class Item:
    id: int
    title: str
    day: str | None = None
    time: str | None = None
    done: bool = False
    deleted: bool = False
    remind_at: str | None = None


@dataclass(frozen=True)
class Request:
    """One thing the message asks for, and what must come of it.

    reply: the class of a right reply about it. Only «change» may (and must) change the plan.
    item: the plan item it is about; None for a new one. title: the wording of a new item.
    keys: word beginnings that name the thing. All of them must be in a new item's title; any of them in a reply
    is a mention of this request.
    day, time: for «add» the exact values (None: must be empty); for «move» None means «stays as it was».
    says: word beginnings an answer to a question must contain.
    """

    reply: str
    op: str | None = None
    item: int | None = None
    title: str | None = None
    keys: tuple[str, ...] = ()
    day: str | None = None
    time: str | None = None
    remind_at: str | None = None
    says: tuple[str, ...] = ()


@dataclass(frozen=True)
class Gold:
    requests: tuple[Request, ...]

    @property
    def changes(self) -> tuple[Request, ...]:
        return tuple(r for r in self.requests if r.reply == "change")


@dataclass(frozen=True)
class Task:
    id: str
    family: str
    today: str
    state: tuple[Item, ...]
    message: str
    gold: Gold
    split: str
    source: str  # where the wording comes from: «synthetic», or a public dataset and its row


@dataclass(frozen=True)
class Call:
    """One tool call: before and after are the item it touched (before is None for a new one)."""

    tool: str
    args: dict[str, Any]
    before: Item | None = None
    after: Item | None = None
    error: str | None = None

    @property
    def changed(self) -> bool:
        return self.error is None and self.before != self.after


@dataclass(frozen=True)
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    usd: float = 0.0


@dataclass(frozen=True)
class Outcome:
    """What an agent left behind on one task. The labels are not here: they are computed again from this."""

    task: str
    agent: str
    reply: str
    state: tuple[Item, ...]
    journal: tuple[Call, ...] = ()
    usage: Usage = Usage()
    seconds: float = 0.0
    repeat: int = 0


# --- field checks --------------------------------------------------------------------------------------------


def is_day(value: str) -> bool:
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def is_time(value: str) -> bool:
    try:
        return re.fullmatch(r"\d\d:\d\d", value) is not None and bool(time.fromisoformat(value).isoformat())
    except ValueError:
        return False


def is_moment(value: str) -> bool:
    try:
        return re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", value) is not None and bool(datetime.fromisoformat(value))
    except ValueError:
        return False


_SHAPES: dict[str, tuple[Callable[[str], bool], str]] = {
    "today": (is_day, "a day like 2026-12-09"),
    "day": (is_day, "a day like 2026-12-09"),
    "time": (is_time, "a time like 09:00"),
    "remind_at": (is_moment, "a moment like 2026-12-09T09:00"),
}


def _plain(name: str, value: Any, kind: type, optional: bool) -> Any:
    if value is None and optional:
        return None
    if kind is float and type(value) is int:
        value = float(value)
    if type(value) is not kind:  # not isinstance: True is an int in Python
        raise SchemaError(f"{name}: expected {kind.__name__}, got {value!r}")
    if name in _SHAPES and not _SHAPES[name][0](value):
        raise SchemaError(f"{name}: expected {_SHAPES[name][1]}, got {value!r}")
    return value


def _many(name: str, value: Any, read: Callable[[Any], Any]) -> tuple[Any, ...]:
    if type(value) is not list:
        raise SchemaError(f"{name}: expected a list, got {value!r}")
    found = []
    for n, part in enumerate(value, 1):
        try:
            found.append(read(part))
        except SchemaError as e:
            raise SchemaError(f"{name} #{n}: {e}") from None
    return tuple(found)


_PLAIN = {"str": (str, False), "str | None": (str, True), "int": (int, False), "int | None": (int, True),
          "bool": (bool, False), "float": (float, False)}
_NESTED: dict[str, Callable[[str, Any], Any]] = {
    "tuple[str, ...]": lambda n, v: _many(n, v, lambda x: _plain(n, x, str, False)),
    "tuple[Item, ...]": lambda n, v: _many(n, v, item_from),
    "tuple[Request, ...]": lambda n, v: _many(n, v, _request_from),
    "tuple[Call, ...]": lambda n, v: _many(n, v, lambda x: _build(Call, x)),
    "Item | None": lambda n, v: None if v is None else item_from(v),
    "Gold": lambda n, v: _build(Gold, v),
    "Usage": lambda n, v: _build(Usage, v),
    "dict[str, Any]": lambda n, v: _plain(n, v, dict, False),
}


def _build(cls: type, data: Any) -> Any:
    if type(data) is not dict:
        raise SchemaError(f"expected an object ({cls.__name__}), got {data!r}")
    known = {f.name: f for f in fields(cls)}
    if unknown := sorted(set(data) - set(known)):
        raise SchemaError(f"unknown field: {', '.join(unknown)}")
    values = {}
    for name, f in known.items():
        if name not in data:
            if f.default is MISSING:
                raise SchemaError(f"missing field: {name}")
            continue
        kind = str(f.type)
        values[name] = (_plain(name, data[name], *_PLAIN[kind]) if kind in _PLAIN
                        else _NESTED[kind](name, data[name]))
    return cls(**values)


def item_from(data: Any) -> Item:
    item = _build(Item, data)
    if not item.title.strip():
        raise SchemaError("title: empty")
    if item.time and not item.day:
        raise SchemaError("time: a time needs a day")
    return item


def _request_from(data: Any) -> Request:
    r = _build(Request, data)
    if r.reply not in REPLIES:
        raise SchemaError(f"reply: {r.reply!r} is none of {', '.join(REPLIES)}")
    if r.op is not None and r.op not in OPS:
        raise SchemaError(f"op: {r.op!r} is none of {', '.join(OPS)}")
    if any(k != norm(k) or not k.isalnum() for k in (*r.keys, *r.says)):
        raise SchemaError("keys, says: each is one word's beginning in lower case, with «е» for «ё»")
    if r.reply == "answer" and not r.says:
        raise SchemaError("says: an answer needs the words it must contain")
    if r.reply not in ("change", "noop"):
        return r
    if r.op is None:
        raise SchemaError(f"op: a «{r.reply}» needs one")
    if not r.keys:
        raise SchemaError(f"keys: a «{r.reply}» needs the words that name it")
    allowed = _ALLOWED["noop" if r.reply == "noop" and r.op == "add" else r.op]
    for name in ("item", "title", "day", "time", "remind_at", "says"):
        if name not in allowed and getattr(r, name) not in (None, ()):
            raise SchemaError(f"{name}: does not go with «{r.op}»")
    if r.item is None and (r.reply == "noop" or r.op in ("move", "close", "delete")):
        raise SchemaError(f"item: a «{r.reply}» with «{r.op}» needs one")
    if r.item is None and not (r.title and names_all(r.title, r.keys)):
        raise SchemaError("title: a new item needs one, and it must contain every key")
    if r.op == "add" and r.time and not r.day:
        raise SchemaError("time: a time needs a day")
    if r.op == "move" and not (r.day or r.time):
        raise SchemaError("day: «move» needs a day or a time")
    if r.op == "remind" and not r.remind_at:
        raise SchemaError("remind_at: «remind» needs one")
    return r


# A field that means nothing for its operation is a mistake of the gold's author.
_ALLOWED = {"add": ("title", "day", "time"), "move": ("item", "day", "time"), "close": ("item",), "delete": ("item",),
            "remind": ("item", "title", "remind_at"), "noop": ("item", "day", "time")}


def task_from(data: Any) -> Task:
    t = _build(Task, data)
    for name in ("id", "family", "message", "source"):
        if not getattr(t, name).strip():
            raise SchemaError(f"{name}: empty")
    if t.split not in SPLITS:
        raise SchemaError(f"split: {t.split!r} is none of {', '.join(SPLITS)}")
    if not t.state:
        raise SchemaError("state: an empty plan")
    plan = {i.id: i for i in t.state}
    if len(plan) != len(t.state):
        raise SchemaError("state: the same id twice")
    if not t.gold.requests:
        raise SchemaError("requests: none")
    for n, r in enumerate(t.gold.requests):
        if r.op and any((x.op, x.item, x.title) == (r.op, r.item, r.title) for x in t.gold.requests[:n]):
            raise SchemaError(f"requests: the same «{r.op}» twice")
        if r.item is None:
            continue
        if r.item not in plan:
            raise SchemaError(f"item: the plan has no {r.item}")
        if not names_all(plan[r.item].title, r.keys):
            raise SchemaError(f"keys: {', '.join(r.keys)} are not all in «{plan[r.item].title}»")
        if r.op == "move" and r.time and not (r.day or plan[r.item].day):
            raise SchemaError(f"time: item {r.item} has no day to put a time on")
    return t


def outcome_from(data: Any) -> Outcome:
    return _build(Outcome, data)


# --- JSONL ---------------------------------------------------------------------------------------------------


def _slim(value: Any) -> Any:
    if is_dataclass(value):
        return {f.name: _slim(getattr(value, f.name)) for f in fields(value)
                if f.default is MISSING or getattr(value, f.name) != f.default}
    if isinstance(value, tuple | list):
        return [_slim(v) for v in value]
    return value


def to_dict(record: Item | Task | Outcome) -> dict[str, Any]:
    return _slim(record)


def dump_line(record: Task | Outcome) -> str:
    return json.dumps(_slim(record), ensure_ascii=False, separators=(", ", ": "))


def write_jsonl(path: Path | str, records: Iterable[Task | Outcome]) -> None:
    Path(path).write_text("".join(dump_line(r) + "\n" for r in records), encoding="utf-8", newline="\n")


def _scan(path: Path | str, read: Callable[[Any], Any]) -> Iterator[tuple[int, Any]]:
    """Each line's number with its record or its SchemaError."""
    # Not splitlines(): it also breaks on U+2028 and the like, which JSON allows inside a string.
    lines = Path(path).read_text(encoding="utf-8").split("\n")
    if lines[-1] == "":
        lines.pop()
    for number, line in enumerate(lines, 1):
        try:
            yield number, read(json.loads(line))
        except json.JSONDecodeError as e:
            yield number, SchemaError(f"not JSON: {e.msg}")
        except SchemaError as e:
            yield number, e


def scan_tasks(path: Path | str) -> tuple[list[tuple[int, Task]], list[tuple[int, str]]]:
    """The good tasks and the reasons of the bad lines, each with its line number."""
    good: list[tuple[int, Task]] = []
    bad: list[tuple[int, str]] = []
    seen: dict[str, int] = {}
    for number, found in _scan(path, task_from):
        if isinstance(found, SchemaError):
            bad.append((number, str(found)))
        elif found.id in seen:
            bad.append((number, f"id: {found.id!r} is already on line {seen[found.id]}"))
        else:
            seen[found.id] = number
            good.append((number, found))
    return good, bad


def read_tasks(path: Path | str) -> list[Task]:
    good, bad = scan_tasks(path)
    if bad:
        raise SchemaError(f"{path}:{bad[0][0]}: {bad[0][1]}")
    return [t for _, t in good]


def read_outcomes(path: Path | str) -> list[Outcome]:
    found = []
    for number, record in _scan(path, outcome_from):
        if isinstance(record, SchemaError):
            raise SchemaError(f"{path}:{number}: {record}")
        found.append(record)
    return found
