import json

import pytest
from build import ADD, CLOSE, MOVE, task

from gotovo.schema import (
    Call,
    Item,
    Outcome,
    Request,
    SchemaError,
    Usage,
    dump_line,
    outcome_from,
    read_tasks,
    scan_tasks,
    task_from,
    write_jsonl,
)


def raw(**changes):
    data = json.loads(dump_line(task(MOVE)))
    data.update(changes)
    return data


def test_a_task_survives_a_round_trip():
    t = task(MOVE, CLOSE, ADD)
    assert task_from(json.loads(dump_line(t))) == t


def test_defaults_are_left_out_of_the_line():
    line = dump_line(task(MOVE))
    assert "null" not in line and "deleted" not in line and "лаба по ботанике" in line


def test_an_outcome_survives_a_round_trip():
    before = Item(1, "отчёт")
    out = Outcome("t-1", "stub:perfect", "Готово", (before,),
                  (Call("close", {"item": 1}, before, Item(1, "отчёт", done=True)),), Usage(10, 2, 0.5), 1.25, repeat=2)
    assert outcome_from(json.loads(dump_line(out))) == out


@pytest.mark.parametrize(("changes", "word"), [
    ({"today": "09.12.2026"}, "today"),
    ({"today": None}, "today"),
    ({"message": "  "}, "message"),
    ({"split": "train"}, "split"),
    ({"extra": 1}, "extra"),
    ({"state": "none"}, "state"),
    ({"state": []}, "state"),
    ({"state": [{"id": 1, "title": "а"}, {"id": 1, "title": "б"}]}, "id"),
    ({"state": [{"id": True, "title": "а"}]}, "id"),
    ({"state": [{"id": 1, "title": "а", "time": "09:00"}]}, "time"),
    ({"state": [{"id": 1, "title": "а", "day": "2026-12-09", "time": "9:00"}]}, "time"),
    ({"state": [{"id": 1, "title": "а", "day": "2026-02-30"}]}, "day"),
    ({"gold": {"requests": []}}, "requests"),
    ({"gold": {"requests": [{"reply": "done"}]}}, "reply"),
    ({"gold": {"requests": [{"reply": "change", "keys": ["а"]}]}}, "op"),
    ({"gold": {"requests": [{"reply": "change", "op": "close", "item": 99, "keys": ["а"]}]}}, "99"),
    ({"gold": {"requests": [{"reply": "change", "op": "close", "keys": ["а"]}]}}, "item"),
    ({"gold": {"requests": [{"reply": "change", "op": "move", "item": 1, "keys": ["отчет"]}]}}, "move"),
    ({"gold": {"requests": [{"reply": "change", "op": "close", "item": 1}]}}, "keys"),
    ({"gold": {"requests": [{"reply": "change", "op": "close", "item": 1, "keys": ["гуаш"]}]}}, "гуаш"),
    ({"gold": {"requests": [{"reply": "change", "op": "add", "keys": ["а"]}]}}, "title"),
    ({"gold": {"requests": [{"reply": "change", "op": "remind", "item": 1, "keys": ["отчет"]}]}}, "remind_at"),
    ({"gold": {"requests": [{"reply": "answer"}]}}, "says"),
    *[({"gold": {"requests": [{"reply": "change", **r}]}}, word) for r, word in [
        ({"op": "add", "item": 1, "title": "отчёт", "keys": ["отчет"]}, "item"),
        ({"op": "add", "title": "чай", "keys": ["чай"], "time": "10:00"}, "time"),
        ({"op": "add", "title": "чай", "keys": ["чай"], "remind_at": "2026-12-10T10:00"}, "remind_at"),
        ({"op": "close", "item": 1, "keys": ["отчет"], "day": "2026-12-10"}, "day"),
        ({"op": "delete", "item": 1, "keys": ["отчет"], "title": "отчёт"}, "title"),
        ({"op": "move", "item": 3, "keys": ["кактус"], "time": "10:00"}, "time"),
        ({"op": "move", "item": 1, "keys": ["отчет"], "day": "2026-12-11", "says": ["отчет"]}, "says"),
    ]],
    ({"gold": {"requests": [{"reply": "noop", "op": "add", "keys": ["чай"]}]}}, "item"),
    ({"gold": {"requests": [{"reply": "change", "op": "close", "item": 1, "keys": ["отчет"]}] * 2}}, "twice"),
    ({"gold": {"requests": [{"reply": "change", "op": "move", "item": 1, "keys": ["отчет"], "day": d}
                            for d in ("2026-12-11", "2026-12-12")]}}, "twice"),
])
def test_a_broken_task_is_refused_with_the_field_named(changes, word):
    with pytest.raises(SchemaError, match=word):
        task_from(raw(**changes))


def test_a_missing_field_is_named():
    data = raw()
    del data["family"]
    with pytest.raises(SchemaError, match="family"):
        task_from(data)


def test_a_refusal_needs_no_operation():
    t = task(Request("refusal"))
    assert task_from(json.loads(dump_line(t))).gold.changes == ()


def test_the_file_reader_names_the_line(tmp_path):
    path = tmp_path / "tasks.jsonl"
    path.write_text(dump_line(task(MOVE)) + "\n{broken\n", encoding="utf-8")
    with pytest.raises(SchemaError, match=r"tasks\.jsonl:2: "):
        read_tasks(path)


def test_every_broken_line_is_listed_not_only_the_first(tmp_path):
    path = tmp_path / "tasks.jsonl"
    path.write_text("{broken\n" + dump_line(task(MOVE)) + "\n[]\n\n", encoding="utf-8")
    good, bad = scan_tasks(path)
    assert [line for line, _ in good] == [2]
    assert [line for line, _ in bad] == [1, 3, 4]


def test_a_repeated_id_is_refused(tmp_path):
    path = tmp_path / "tasks.jsonl"
    write_jsonl(path, [task(MOVE), task(CLOSE)])
    _, bad = scan_tasks(path)
    assert bad == [(2, "id: 't-1' is already on line 1")]
