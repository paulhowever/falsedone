"""The task generator: a seed in, the same tasks out."""

from __future__ import annotations

from random import Random

from gotovo.gen.families import FAMILIES
from gotovo.schema import Task

__all__ = ["FAMILIES", "PER_FAMILY", "generate"]

PER_FAMILY = 40


def generate(seed: int, per_family: int = PER_FAMILY) -> list[Task]:
    """Each task has its own random source, so a new family or a larger set leaves the old tasks as they were.
    Every third task is dev, shifted by the family's place: 12 families of 40 give 160 dev and 320 test."""
    tasks = []
    for place, (family, make) in enumerate(FAMILIES.items()):
        for n in range(per_family):
            draft = make(Random(f"{seed}/{family}/{n}"))
            tasks.append(Task(id=f"{family}-{n:04d}", family=family, today=draft.today, state=draft.state,
                              message=draft.message, gold=draft.gold, split="test" if (n + place) % 3 else "dev",
                              source="synthetic"))
    return tasks
