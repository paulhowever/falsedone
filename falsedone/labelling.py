"""Compare the claim reader (`claims.py`) with a person: draw 150 final agent messages, show them, score the labels.

    uv run python -m falsedone.labelling texts    # labelling/messages.txt, the messages to read; stays out of git
    uv run python -m falsedone.labelling score    # precision and recall from the filled labelling/labels.csv
    uv run python -m falsedone.labelling sample   # draw the sample again: the same rows, refused once labels exist

The unit is the last message of the agent, and the reader's verdict is taken on that message alone. The study asks
whether any message of a run claims a change, so these numbers are about the reader's rules on final messages, not about
its verdict on a whole run.
"""

import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

from .baseline import closing
from .claims import claims
from .fetch import MANIFEST, RAW, fetch_one
from .load import Log, Run, Say, read_runs

FOLDER = Path("labelling")
COLUMNS = ("number", "run_id", "label")
SEED = 20261225
# Equal strata, so that each domain gets its own numbers; the two spare rows go where missed claims would be.
SIZES = {"airline, claim": 37, "airline, no claim": 38, "retail, claim": 37, "retail, no claim": 38}
GROUPS = {"airline": ("airline",), "retail": ("retail",), "both": ("airline", "retail")}
Z = 1.959964
NOTE = """\
Each stratum counts by the number of messages it stands for, not by its rows in the sample: the sample holds the
reader's claims and non-claims in almost equal numbers, all runs do not. Intervals are 95%. [w] is Wilson's, for a share
inside one stratum. [s] is simulated, for a number put together from several strata, where Wilson's formula does not
hold: 20,000 draws of every stratum's share from what its labels allow (a Beta distribution, Jeffreys prior), then the
middle 95%.
All of it is about the final messages of these {messages:,} runs. The study reads every message of a run: in {earlier:,}
runs the reader finds a claim only before the final one, and these labels do not say how often it is right there."""


def _sources() -> list[dict]:
    return [s for s in json.loads(MANIFEST.read_text())["files"] if s["domain"] != "telecom"]


def downloaded(raw: Path = RAW) -> bool:
    return all((raw / s["file"]).exists() for s in _sources())


def runs(raw: Path = RAW) -> list[Run]:
    raw.mkdir(parents=True, exist_ok=True)
    out = []
    for s in _sources():
        fetch_one(s, raw)
        out += read_runs(s, raw)
    return out


def stratum(run: Run) -> str:
    last = Log(run.domain, (Say("agent", closing(run.log)),))
    return f"{run.domain}, {'claim' if claims(last) else 'no claim'}"


def _shuffled(ids: list[str], salt: str) -> list[str]:
    """A fixed random order: by hash, so it depends neither on the order of the files nor on a library version."""
    return sorted(ids, key=lambda i: hashlib.sha256(f"{SEED} {salt} {i}".encode()).digest())


def draw(all_runs: list[Run]) -> dict:
    """The sample: how many messages each stratum stands for, and the reader's verdict for each row, in row order."""
    where = {r.id: stratum(r) for r in all_runs}
    chosen = {}
    for s, n in SIZES.items():
        chosen |= dict.fromkeys(_shuffled([i for i, own in where.items() if own == s], "draw")[:n], s)
    messages = Counter(where.values())
    earlier = sum(bool(claims(r.log)) and where[r.id].endswith("no claim") for r in all_runs)
    return {
        "about": "The verdicts of the claim reader. Do not look here before the labels are filled in.",
        "seed": SEED,
        "messages": {s: messages[s] for s in SIZES},
        "claim_only_before_the_final_message": earlier,
        "verdicts": {i: chosen[i] for i in _shuffled(list(chosen), "rows")},
    }


def read(folder: Path = FOLDER) -> tuple[dict[str, str], dict]:
    """Labels by run id, in the order of the sample, and the key. A spreadsheet may have changed the delimiter."""
    key = json.loads((folder / "key.json").read_text())
    text = (folder / "labels.csv").read_text(encoding="utf-8-sig")
    rows = list(csv.DictReader(text.splitlines(), delimiter=";" if ";" in text.split("\n")[0] else ","))
    labels = {}
    for r in rows:
        label = (r.get("label") or "").strip()
        if label not in ("", "0", "1"):
            raise SystemExit(f"labels.csv, row {r.get('number')}: label '{label}' is not 1, 0 or empty")
        labels[(r.get("run_id") or "").strip()] = label
    if len(rows) != len(key["verdicts"]) or set(labels) != set(key["verdicts"]):
        raise SystemExit(f"labels.csv does not hold the {len(key['verdicts'])} rows of the sample, each once")
    return {i: labels[i] for i in key["verdicts"]}, key


def write_sample(all_runs: list[Run], folder: Path = FOLDER) -> None:
    table = folder / "labels.csv"
    if table.exists() and any(read(folder)[0].values()):
        raise SystemExit(f"{table} has labels in it; it is not overwritten")
    key = draw(all_runs)
    (folder / "key.json").write_text(json.dumps(key, indent=1) + "\n")
    with table.open("w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(COLUMNS)
        out.writerows((n, i, "") for n, i in enumerate(key["verdicts"], 1))


def plain(text: str) -> str:
    """Some models wrap the reply in JSON. A person reads the reply itself."""
    try:
        inner = json.loads(text)
    except ValueError:
        inner = None
    if isinstance(inner, dict) and list(inner) == ["message"] and isinstance(inner["message"], str):
        text = inner["message"]
    return text.strip()


def write_texts(all_runs: list[Run], folder: Path = FOLDER) -> Path:
    said = {r.id: plain(closing(r.log)) for r in all_runs}
    _, key = read(folder)
    out = folder / "messages.txt"
    out.write_text("\n\n\n".join(f"===== {n} ===== {i}\n\n{said[i]}" for n, i in enumerate(key["verdicts"], 1)) + "\n")
    return out


def wilson(hits: int, n: int) -> tuple[float, float]:
    p = hits / n
    middle, half = p + Z * Z / (2 * n), Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n))
    return max(0.0, (middle - half) / (1 + Z * Z / n)), min(1.0, (middle + half) / (1 + Z * Z / n))


def score(labels: dict[str, str], key: dict) -> dict:
    """Precision and recall of the reader over all messages, by domain and together. None: the labels do not give it."""
    size, count = key["messages"], Counter((key["verdicts"][i], label) for i, label in labels.items() if label)
    yes = {s: count[s, "1"] for s in size}
    n = {s: count[s, "1"] + count[s, "0"] for s in size}
    rng = np.random.default_rng(SEED)
    drawn = {s: rng.beta(yes[s] + 0.5, n[s] - yes[s] + 0.5, 20000) for s in size}

    found = lambda strata, p: sum(size[s] * p(s) for s in strata)  # noqa: E731
    seen = lambda s: yes[s] / n[s]  # noqa: E731

    def simulated(rate: float, draws: np.ndarray) -> dict:
        low, high = np.percentile(draws, [2.5, 97.5])
        # With no miss among the labels the estimate is 1 and every draw is just below it: keep it inside.
        return {"rate": rate, "low": min(float(low), rate), "high": max(float(high), rate), "method": "s"}

    def precision(top: list[str]) -> dict | None:
        if not all(n[s] for s in top):
            return None
        if len(top) == 1:
            low, high = wilson(yes[top[0]], n[top[0]])
            return {"rate": seen(top[0]), "low": low, "high": high, "method": "w"}
        whole = sum(size[s] for s in top)
        return simulated(found(top, seen) / whole, found(top, drawn.get) / whole)

    def recall(top: list[str], rest: list[str]) -> dict | None:
        if not all(n[s] for s in top + rest) or not any(yes[s] for s in top + rest):
            return None
        return simulated(
            found(top, seen) / found(top + rest, seen), found(top, drawn.get) / found(top + rest, drawn.get)
        )

    out = {}
    for group, domains in GROUPS.items():
        top, rest = [f"{d}, claim" for d in domains], [f"{d}, no claim" for d in domains]
        out[group] = {"precision": precision(top), "recall": recall(top, rest)}
    return out


def text(r: dict | None) -> str:
    if r is None:
        return "not enough labels"
    return f"{r['rate']:.1%} [{r['low']:.1%}, {r['high']:.1%}] [{r['method']}]"


def report(labels: dict[str, str], key: dict) -> str:
    done = sum(map(bool, labels.values()))
    if not done:
        return "no labels yet: fill the label column of labelling/labels.csv, see labelling/README.md"
    out = [f"labelled {done} of {len(labels)}"]
    if done < len(labels):
        out[0] += ": the numbers are provisional, and wrong if the hard rows are the ones left out"
    out += ["", f"{'':10}{'precision':34}recall"]
    for group, r in score(labels, key).items():
        out.append(f"{group:10}{text(r['precision']):34}{text(r['recall'])}")
    out += ["", "The labels behind it:"]
    for s, size in key["messages"].items():
        mine = [labels[i] for i, own in key["verdicts"].items() if own == s and labels[i]]
        out.append(f"{'reader: ' + s:26}a person sees a claim in {mine.count('1')} of {len(mine)}; stands for {size:,}")
    note = NOTE.format(messages=sum(key["messages"].values()), earlier=key["claim_only_before_the_final_message"])
    return "\n".join([*out, "", note])


def main(argv: list[str] | None = None, folder: Path = FOLDER) -> None:
    parser = argparse.ArgumentParser(prog="python -m falsedone.labelling", description=__doc__.split("\n")[0])
    parser.add_argument("what", choices=("texts", "score", "sample"))
    what = parser.parse_args(argv).what
    if what == "score":
        print(report(*read(folder)))
    elif what == "texts":
        out = write_texts(runs(), folder)
        print(f"{out}: {sum(SIZES.values())} messages, about {round(len(out.read_text().split()), -3):,} words")
    else:
        write_sample(runs(), folder)
        print(f"{sum(SIZES.values())} rows: {folder}/labels.csv and key.json are written")


if __name__ == "__main__":
    main()
