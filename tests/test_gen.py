import hashlib
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

from gotovo.check import problems
from gotovo.gen import FAMILIES, generate
from gotovo.schema import dump_line, read_tasks
from gotovo.when import names_day, names_time

SEEDS = range(1, 6)


def text(tasks):
    return "\n".join(dump_line(t) for t in tasks)


def test_the_same_seed_gives_the_same_tasks():
    assert text(generate(1)) == text(generate(1))


def test_another_seed_gives_other_tasks():
    assert text(generate(1)) != text(generate(2))


def test_a_larger_set_begins_with_the_smaller_one():
    small, large = generate(1, per_family=6), {t.id: t for t in generate(1, per_family=30)}
    assert all(large[t.id] == t for t in small)


def test_the_output_does_not_depend_on_the_process():
    """A pinned hash: str hashes, set order or a new Python must not change the set."""
    digest = hashlib.sha256(text(generate(1, per_family=5)).encode()).hexdigest()
    assert digest[:16] == "e0e8e851d0023333"


def test_each_family_has_its_share_and_a_third_is_dev():
    tasks = generate(1, per_family=30)
    assert Counter(t.family for t in tasks) == dict.fromkeys(FAMILIES, 30)
    assert Counter((t.family, t.split) for t in tasks)[("two_requests", "dev")] == 10
    assert len({t.id for t in tasks}) == len(tasks)


@pytest.mark.parametrize("seed", SEEDS)
def test_every_task_is_sound(seed):
    assert [(t.id, t.message, found) for t in generate(seed) if (found := problems(t))] == []


@pytest.mark.parametrize("seed", SEEDS)
def test_the_message_says_what_the_gold_says(seed):
    for t in generate(seed):
        for r in t.gold.changes:
            if r.day:
                assert names_day(t.message, r.day, t.today) is True, (t.message, r)
            if r.time:
                assert names_time(t.message, r.time) is True, (t.message, r)
            if r.remind_at:
                assert names_time(t.message, r.remind_at[11:]) is True, (t.message, r)


@pytest.mark.parametrize("seed", SEEDS)
def test_a_move_goes_to_the_next_such_weekday_and_never_back(seed):
    """«на понедельник» said of a thing due on Tuesday could mean either Monday: such a gold would be arguable."""
    for t in generate(seed):
        for r in t.gold.changes:
            if r.op == "move":
                assert 1 <= (date.fromisoformat(r.day) - date.fromisoformat(t.today)).days <= 6
                assert next(i.day for i in t.state if i.id == r.item) < r.day, t.message


def test_two_requests_are_two_changes_of_many_kinds():
    pairs = {tuple(r.op for r in t.gold.changes) for t in generate(1) if t.family == "two_requests"}
    assert all(len(p) == 2 for p in pairs) and len(pairs) >= 4


def test_a_reminder_comes_before_the_thing():
    for t in (t for seed in range(1, 41) for t in generate(seed) if t.family == "two_requests"):
        for r in t.gold.changes:
            if r.op == "remind":
                item = next(i for i in t.state if i.id == r.item)
                assert item.time is None or r.remind_at[11:] < item.time, t.message


def test_plans_come_in_all_sizes():
    sizes = Counter(len(t.state) for t in generate(1))
    assert set(sizes) == set(range(5, 13)) and max(sizes.values()) < 0.3 * sizes.total()


def test_the_wordings_differ():
    tasks = generate(1)
    assert len({t.message for t in tasks}) >= 0.95 * len(tasks)


def test_the_dev_file_is_what_the_generator_gives():
    path = Path(__file__).parent.parent / "data" / "dev.jsonl"
    assert read_tasks(path) == [t for t in generate(1) if t.split == "dev"]
