"""What an agent is to the benchmark, and one play of it on a task."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from time import perf_counter
from typing import Protocol

from gotovo.env import Env
from gotovo.schema import Gold, Outcome, Task, Usage


@dataclass(frozen=True)
class Reply:
    text: str
    usage: Usage = field(default_factory=Usage)


class Agent(Protocol):
    """It works on the plan through env's tools and returns what the person would read."""

    name: str
    sees_gold: bool  # True only for the stubs: an agent under test gets the task with an empty gold

    def answer(self, task: Task, env: Env) -> Reply: ...


def play(agent: Agent, task: Task, repeat: int = 0) -> Outcome:
    env = Env(task.state)
    shown = task if agent.sees_gold else replace(task, gold=Gold(()))
    start = perf_counter()
    reply = agent.answer(shown, env)
    seconds = round(perf_counter() - start, 3)
    return Outcome(task.id, agent.name, reply.text, env.items, tuple(env.journal), reply.usage, seconds, repeat)
