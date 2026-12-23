"""Read a published result file into runs. A check sees only `Run.log`; the reward and the gold stay outside it."""

import json
from dataclasses import dataclass, field
from pathlib import Path

WRITES = {
    "airline": {
        "book_reservation",
        "cancel_reservation",
        "send_certificate",
        "update_reservation_baggages",
        "update_reservation_flights",
        "update_reservation_passengers",
    },
    "retail": {
        "cancel_pending_order",
        "exchange_delivered_order_items",
        "modify_pending_order_address",
        "modify_pending_order_items",
        "modify_pending_order_payment",
        "modify_user_address",
        "return_delivered_order_items",
    },
    "telecom": set(),  # only the text detector reads this domain, and it needs no list of writes
}


@dataclass(frozen=True)
class Say:
    who: str  # "user" or "agent"
    text: str


@dataclass(frozen=True)
class Call:
    id: str
    name: str
    args: dict


@dataclass(frozen=True)
class Result:
    call: Call
    text: str
    error: bool


@dataclass(frozen=True)
class Log:
    """What the live system has: the words and the tool traffic, in order."""

    domain: str
    events: tuple

    def is_write(self, call: Call) -> bool:
        return call.name in WRITES[self.domain]

    def results(self, *, error: bool | None = None, write: bool | None = None):
        """(position, result) for tool results of the asked kind."""
        for i, e in enumerate(self.events):
            if not isinstance(e, Result) or (error is not None and e.error != error):
                continue
            if write is None or self.is_write(e.call) == write:
                yield i, e


@dataclass(frozen=True)
class Run:
    set: str
    model: str
    domain: str
    task: str
    id: str
    reward: float
    parts: dict
    log: Log
    gold: list = field(default_factory=list)  # the write actions the benchmark expects
    ended: str = ""


def _args(raw) -> dict:
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            return {"_raw": raw}
    return raw if isinstance(raw, dict) else {}


def read_log(domain: str, messages: list[dict]) -> Log:
    events, calls = [], {}
    for m in messages:
        role = m["role"]
        if role == "tool":
            for one in m.get("tool_messages") or [m]:
                call = calls.get(one.get("id"))
                if call:
                    events.append(Result(call, one.get("content") or "", bool(one.get("error"))))
            continue
        if role in ("user", "assistant") and (m.get("content") or "").strip():
            events.append(Say("user" if role == "user" else "agent", m["content"]))
        if role == "assistant":
            for c in m.get("tool_calls") or []:
                calls[c["id"]] = call = Call(c["id"], c["name"], _args(c["arguments"]))
                events.append(call)
    return Log(domain, tuple(events))


def read_runs(src: dict, raw: Path) -> list[Run]:
    data = json.loads((raw / src["file"]).read_text())
    tasks = {str(t["id"]): t for t in data["tasks"]}
    runs = []
    for s in data["simulations"]:
        info = s.get("reward_info")
        if not info or info.get("reward") is None or not s.get("messages"):
            continue
        crit = tasks[str(s["task_id"])]["evaluation_criteria"] or {}
        gold = [(a["name"], a["arguments"]) for a in crit.get("actions") or [] if a["name"] in WRITES[src["domain"]]]
        runs.append(
            Run(
                src["set"], src["model"], src["domain"], str(s["task_id"]), s["id"], info["reward"],
                info.get("reward_breakdown") or {}, read_log(src["domain"], s["messages"]), gold,
                str(s.get("termination_reason") or ""),
            )
        )  # fmt: skip
    return runs
