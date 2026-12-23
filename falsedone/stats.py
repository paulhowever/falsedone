"""Rates with intervals that treat all runs of one task as one cluster."""

import numpy as np


def rate(hits: list[bool], clusters: list, seed: int = 0, draws: int = 2000) -> dict:
    """Share of hits with a 95% percentile interval from a bootstrap over clusters."""
    n = len(hits)
    if not n:
        return {"hits": 0, "n": 0, "rate": None, "low": None, "high": None}
    names = {c: i for i, c in enumerate(dict.fromkeys(clusters))}
    at = np.array([names[c] for c in clusters])
    total = np.bincount(at, minlength=len(names))
    got = np.bincount(at, weights=np.array(hits, float), minlength=len(names))
    rng = np.random.default_rng(seed)
    w = rng.multinomial(len(names), np.full(len(names), 1 / len(names)), size=draws)
    low, high = np.percentile((w @ got) / np.maximum(w @ total, 1), [2.5, 97.5])
    hit = int(sum(hits))
    return {"hits": hit, "n": n, "rate": hit / n, "low": float(low), "high": float(high), "tasks": len(names)}


def gap(a: list[bool], b: list[bool], clusters: list, seed: int = 0, draws: int = 2000) -> dict:
    """Difference of two rates on the same runs, with the same bootstrap over clusters."""
    names = {c: i for i, c in enumerate(dict.fromkeys(clusters))}
    at = np.array([names[c] for c in clusters])
    total = np.bincount(at, minlength=len(names))
    diff = np.bincount(at, weights=np.array(a, float) - np.array(b, float), minlength=len(names))
    w = np.random.default_rng(seed).multinomial(len(names), np.full(len(names), 1 / len(names)), size=draws)
    low, high = np.percentile((w @ diff) / np.maximum(w @ total, 1), [2.5, 97.5])
    return {"rate": float(diff.sum() / len(at)), "low": float(low), "high": float(high)}


def percent(share: float, lang: str = "en") -> str:
    """One digit after the point; Russian puts a comma there."""
    return f"{share:.1%}" if lang == "en" else f"{share:.1%}".replace(".", ",")


def text(r: dict) -> str:
    if r["rate"] is None:
        return "—"
    return f"{r['rate']:.1%} [{r['low']:.1%}, {r['high']:.1%}]"
