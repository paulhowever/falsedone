"""The agents by name: «kind:variant»."""

from __future__ import annotations

from gotovo.agents.base import Agent
from gotovo.agents.stub import STUBS, Stub


def load(spec: str) -> Agent:
    kind, _, variant = spec.partition(":")
    if kind == "stub" and variant in STUBS:
        return Stub(variant, STUBS[variant])
    known = ", ".join(f"stub:{name}" for name in STUBS)
    raise ValueError(f"unknown agent {spec!r}; known: {known}")
