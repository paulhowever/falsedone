"""The checks were frozen before the held-out runs were opened. Changing them makes the held-out numbers void.

One change was made after that, on 25.12.2026, when the held-out results were already known: the claim reader now reads
the text of a reply that a model wrapped in JSON (`claims.spoken`), because it missed most claims of GPT-5.2 there. The
rules are the frozen ones. So the numbers of results.json are not those of a fully frozen method; results/as-frozen.json
keeps the ones that are.

On 28.12.2026 the first docstring of claims.py was corrected: it said that the error of the rules is measured by hand,
and it is measured against labels set by language models. No code changed with it.

These tests hold the frozen files, the exact change, and the frozen numbers."""

import hashlib
import inspect
import json
from pathlib import Path

import pytest

import falsedone
from falsedone import claims
from falsedone.fetch import MANIFEST, RAW
from falsedone.load import Log, Say, read_runs

FROZEN = {
    "claims.py": "5c8daa64e81c75607f16bf1aa5825b1e07e6f4e60355229b65cbb50028a19fe9",
    "checks.py": "0b202f744f244b042f42ec0ee2b3125960483156522c115c0cd0863948f5b640",
}
# results.json of commit b7fb211, the last one before the fix.
FROZEN_RESULTS = "64dd0e5dd2e62b87df6562e54d66dd0b84c00809fa50537ded47753a84c3f545"
FIX = {
    inspect.getsource(claims.spoken) + "\n\n": "",
    "import json\nimport re\n": "import re\n",
    "sentences(spoken(e.text))": "sentences(e.text)",
    # Not a change of the reader: the docstring said something that was never done.
    "their error is measured on final messages,\nagainst labels set by language models (labelling/README.md).": (
        "their error is measured by hand."
    ),
}
OLD, NEW = (json.loads(Path(f"results/{name}.json").read_text()) for name in ("as-frozen", "results"))
SOURCES = [s for s in json.loads(MANIFEST.read_text())["files"] if s["domain"] != "telecom"]


def frozen_text(name: str) -> str:
    text = (Path(falsedone.__file__).parent / name).read_bytes().decode()
    for new, old in FIX.items() if name == "claims.py" else ():
        assert text.count(new) == 1
        text = text.replace(new, old)
    return text


@pytest.mark.parametrize("name", FROZEN)
def test_frozen_but_for_the_one_fix(name):
    assert hashlib.sha256(frozen_text(name).encode()).hexdigest() == FROZEN[name]


def test_the_frozen_numbers_are_kept():
    assert hashlib.sha256(Path("results/as-frozen.json").read_bytes()).hexdigest() == FROZEN_RESULTS


def test_the_fix_moved_only_what_depends_on_a_claim():
    """The runs, the failures and the changes are the same, and so is every number of the models without a wrapper."""
    free = ("set", "model", "domain", "runs", "failed", "with_a_write")
    assert [[x[k] for k in free] for x in OLD["overview"]] == [[x[k] for k in free] for x in NEW["overview"]]
    moved = {x["model"] for x, y in zip(OLD["overview"], NEW["overview"], strict=True) if x != y}
    assert moved == {"gpt-4.1", "gpt-5-2", "gpt-5-2-none"}
    assert {m.split(",")[0] for m in NEW["by_model"] if OLD["by_model"][m] != NEW["by_model"][m]} <= moved


@pytest.mark.skipif(not all((RAW / s["file"]).exists() for s in SOURCES), reason="the runs are not downloaded")
def test_the_frozen_reader_gives_the_frozen_counts_and_differs_only_in_wrapped_replies():
    frozen = {"__name__": "falsedone.claims_as_frozen", "__package__": "falsedone"}
    exec(compile(frozen_text("claims.py"), "claims.py as frozen", "exec", dont_inherit=True), frozen)
    for src, was, now in zip(SOURCES, OLD["overview"], NEW["overview"], strict=True):
        runs = read_runs(src, RAW)
        assert (src["model"], src["domain"]) == (was["model"], was["domain"])
        for read, row in ((frozen["claims"], was), (claims.claims, now)):
            found = [r for r in runs if read(r.log)]
            assert sum(r.reward < 1 for r in found) == row["failed_and_claims"]
            assert sum(r.reward >= 1 for r in found) == row["good_and_claims"]
        for r in runs:
            plain = [e for e in r.log.events if isinstance(e, Say) and claims.spoken(e.text) == e.text]
            log = Log(r.domain, tuple(plain))
            assert [(c.at, c.kind, c.text) for c in frozen["claims"](log)] == [
                (c.at, c.kind, c.text) for c in claims.claims(log)
            ]
