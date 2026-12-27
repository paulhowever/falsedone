"""The page says what the results file says."""

import json
from pathlib import Path

import pytest

from falsedone import labelling, report

RESULTS = json.loads(Path("results/results.json").read_text())
PAGE = Path("docs/report.md").read_text()


def test_every_table_on_the_page_is_the_one_computed():
    blocks = report.tables(RESULTS)
    assert set(blocks) == set(report.re.findall(r"<!-- table:(\w+) -->", PAGE))
    assert report.fill(PAGE, blocks) == PAGE


@pytest.mark.parametrize("fact", report.facts(RESULTS))
def test_the_prose_states_the_computed_number(fact):
    assert fact in " ".join(PAGE.split())


def test_the_numbers_of_the_claim_reader_are_those_of_the_scorer():
    labels, key = labelling.read()
    score = labelling.score(labels, key)
    for group, r in score.items():
        assert f"| {group} | {report.text(r['precision'])} | {report.text(r['recall'])} |" in PAGE
    for s, size in key["messages"].items():
        mine = [labels[i] for i, own in key["verdicts"].items() if own == s]
        name = s.replace(", claim", ", the reader finds a claim").replace(", no claim", ", the reader finds none")
        assert f"| {name} | {mine.count('1')} of {len(mine)} | {size:,} |" in PAGE
    prose, both = " ".join(PAGE.split()), score["both"]
    assert f"its precision is {report.text(both['precision'])} and its recall {report.text(both['recall'])}" in prose
    assert f"in {key['claim_only_before_the_final_message']:,} runs the reader finds a claim only before" in prose
