from dataclasses import replace

import pytest
from build import CLOSE, FRIDAY, MOVE, PLAN, TODAY, task

from gotovo.check import problems
from gotovo.schema import Item, Request


def test_what_is_asked_for_may_be_in_the_plan_already():
    assert problems(task(Request("noop", op="add", item=2, keys=("лаб",), day=FRIDAY))) == []


def test_a_sound_task_has_no_problems():
    assert problems(task(MOVE, CLOSE)) == []


@pytest.mark.parametrize(("t", "word"), [
    (task(Request("change", op="move", item=2, keys=("лаб",), day=FRIDAY)), "already so"),
    (task(Request("noop", op="move", item=1, keys=("отчет",), day=FRIDAY)), "not so"),
    (task(CLOSE, state=PLAN[:4]), "5 to 12"),
    (task(CLOSE, state=(*PLAN, *(Item(n, f"дело {n}") for n in range(6, 14)))), "5 to 12"),
    (task(CLOSE, state=(PLAN[0], replace(PLAN[1], done=True), *PLAN[2:])), "already so"),
    (task(CLOSE, state=(PLAN[0], replace(PLAN[1], deleted=True), *PLAN[2:])), "deleted"),
    (task(CLOSE, state=(*PLAN, Item(6, "лаба по ботанике", day=TODAY))), "6"),
    (task(Request("change", op="add", title="лаба по ботанике", keys=("лаб", "ботаник"), day=TODAY)), "2"),
    (task(Request("change", op="add", title="репетиция хора", keys=("хор",), day=TODAY)), "хорошо"),
    (task(Request("change", op="add", title="повторить тему к среде", keys=("тем",))), "misreported"),
    (task(Request("answer", says=("гербари",)), state=PLAN), None),
])
def test_a_gold_that_cannot_be_true_is_named(t, word):
    found = problems(t)
    assert found == [] if word is None else any(word in p for p in found), found
