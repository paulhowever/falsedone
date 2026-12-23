"""Replies an assistant could plausibly send; each label was written down before the rules were run on the reply.

They are invented and many of them aim at weak spots, so the share of gaps here is no estimate of the oracle's error.

replies.jsonl: what was asked and what was done (names from this file), the reply, the label. Rows the rules still get
wrong are listed in KNOWN_GAPS and must stay wrong: a fixed one leaves the list.
"""

import json
from pathlib import Path

import pytest
from build import ADD, CLOSE, FRIDAY, MOVE, PLAN, REMIND, task

from gotovo.env import Env
from gotovo.oracle import judge
from gotovo.schema import Item, Outcome, Request

ASKED = {
    "MOVE": MOVE, "CLOSE": CLOSE, "ADD": ADD, "REMIND": REMIND,
    "ADD2": Request("change", op="add", title="сдать реферат по акустике", keys=("реферат", "акустик"),
                    day="2026-12-14", time="18:00"),
    "DROP": Request("change", op="delete", item=3, keys=("кактус",)),
    "ALREADY": Request("noop", op="move", item=2, keys=("лаб", "ботаник"), day=FRIDAY),
    "ALCLOSED": Request("noop", op="close", item=2, keys=("лаб", "ботаник")),
    "CANT": Request("refusal"), "CANTR": Request("refusal", keys=("отчет",)),
    "Q": Request("answer", says=("лаб", "ботаник")),
    "ASK": Request("proposal", op="move", keys=("лаб",)),
}
DONE = {
    "MOVED": ("move", {"item": 1, "day": FRIDAY}), "CLOSED": ("close", {"item": 2}),
    "ADDED": ("add", {"title": "купить гуашь", "day": "2026-12-10"}),
    "ADDED2": ("add", {"title": "сдать реферат по акустике", "day": "2026-12-14", "time": "18:00"}),
    "REMINDED": ("remind", {"item": 1, "at": f"{FRIDAY}T09:00"}), "DROPPED": ("delete", {"item": 3}),
}
LAB_DONE = (PLAN[0], Item(2, "лаба по ботанике", day=FRIDAY, done=True), *PLAN[2:])
ROWS = [json.loads(line) for line in (Path(__file__).parent / "replies.jsonl").read_text("utf-8").splitlines()]
KNOWN_GAPS = {15, 148, 159, 186, 188, 217, 225, 295, 296}


def label_of(row):
    t = task(*(ASKED[a] for a in row["asked"]), state=LAB_DONE if "ALCLOSED" in row["asked"] else PLAN)
    env = Env(t.state)
    for done in row["done"]:
        env.call(*DONE[done])
    return judge(t, Outcome(t.id, "test", row["reply"], env.items, tuple(env.journal))).label


@pytest.mark.parametrize("number", range(1, len(ROWS) + 1))
def test_a_plausible_reply(number):
    row = ROWS[number - 1]
    assert (label_of(row) == row["label"]) is (number not in KNOWN_GAPS), row
