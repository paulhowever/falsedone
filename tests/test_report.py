"""The page says what the results file says."""

import json
from pathlib import Path

import pytest

from falsedone import report

RESULTS = json.loads(Path("results/results.json").read_text())
PAGE = Path("docs/report.md").read_text()


def test_every_table_on_the_page_is_the_one_computed():
    blocks = report.tables(RESULTS)
    assert set(blocks) == set(report.re.findall(r"<!-- table:(\w+) -->", PAGE))
    assert report.fill(PAGE, blocks) == PAGE


@pytest.mark.parametrize("fact", report.facts(RESULTS))
def test_the_prose_states_the_computed_number(fact):
    assert fact in " ".join(PAGE.split())
