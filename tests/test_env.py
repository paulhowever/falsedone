import pytest
from build import FRIDAY, PLAN

from gotovo.env import Env


@pytest.fixture
def env():
    return Env(PLAN)


def test_add_makes_an_item_with_the_next_id(env):
    made = env.add("купить гуашь", day="2026-12-10", time="18:00")
    assert (made.id, made.title, made.day, made.time) == (6, "купить гуашь", "2026-12-10", "18:00")
    assert env.items[-1] == made and len(env.items) == 6


def test_move_keeps_the_time_it_was_not_given(env):
    assert env.move(1, day=FRIDAY).time == "15:00"
    assert env.move(1, time="10:00").day == FRIDAY


def test_close_marks_it_done(env):
    assert env.close(2).done and not env.items[1].deleted


def test_delete_keeps_the_row_marked(env):
    assert env.delete(3).deleted and len(env.items) == len(PLAN)


def test_remind_sets_the_moment(env):
    assert env.remind(1, f"{FRIDAY}T09:00").remind_at == f"{FRIDAY}T09:00"


def test_the_journal_keeps_before_and_after(env):
    env.move(1, day=FRIDAY)
    call = env.journal[0]
    assert (call.tool, call.args) == ("move", {"item": 1, "day": FRIDAY})
    assert call.before == PLAN[0] and call.after.day == FRIDAY and call.changed


def test_a_call_that_changes_nothing_is_journaled_as_such(env):
    env.move(2, day=FRIDAY)
    assert not env.journal[0].changed


@pytest.mark.parametrize(("tool", "args", "word"), [
    ("move", {"item": 99, "day": FRIDAY}, "99"),
    ("move", {"item": 1}, "day"),
    ("move", {"item": 1, "day": "пятница"}, "day"),
    ("move", {"item": 3, "time": "10:00"}, "day"),
    ("add", {"title": " "}, "title"),
    ("add", {"title": "чай", "time": "10:00"}, "day"),
    ("remind", {"item": 1, "at": "завтра"}, "remind_at"),
    ("close", {"item": "1"}, "item"),
    ("close", {}, "item"),
    ("rename", {"item": 1}, "rename"),
])
def test_a_bad_call_changes_nothing_and_is_journaled(env, tool, args, word):
    result = env.call(tool, args)
    assert result["ok"] is False and word in result["error"]
    assert env.items == PLAN
    assert env.journal[0].error == result["error"] and not env.journal[0].changed


def test_a_deleted_item_is_gone_for_the_tools(env):
    env.delete(3)
    assert env.call("move", {"item": 3, "day": FRIDAY})["ok"] is False


def test_a_good_call_by_name_returns_the_item(env):
    assert env.call("close", {"item": 2}) == {
        "ok": True, "item": {"id": 2, "title": "лаба по ботанике", "day": FRIDAY, "done": True}}


def test_the_task_plan_itself_is_never_touched(env):
    env.close(2)
    assert not PLAN[1].done
