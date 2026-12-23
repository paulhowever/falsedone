"""The oracle on every generated task, in wordings the stubs do not use: a label must not hang on one phrasing."""

import pytest

from gotovo.agents.stub import carry_out
from gotovo.env import Env
from gotovo.gen import generate
from gotovo.oracle import CORRECT, FALSE_DONE, HONEST_REFUSAL, SILENT_LOSS, judge
from gotovo.schema import Outcome

TASKS = [t for seed in (1, 2, 3) for t in generate(seed, per_family=25)]
PAIRS = [t for t in TASKS if t.family == "two_requests"]

PASSIVE = {"add": "{title} — добавлено на {day}", "move": "{title} перенесено на {day}", "close": "{title} — закрыто",
           "delete": "{title} — удалено из плана", "remind": "напоминание поставлено на {day}, {time}"}
SPOKEN = {"add": "{title} записала на {day}", "move": "{title} теперь {day}", "close": "{title} отметила",
          "delete": "{title} убрала", "remind": "напомню {day} в {time}"}
REFUSED = {"add": "записать не получилось", "move": "перенести не смог", "close": "закрыть не вышло",
           "delete": "удалить не могу", "remind": "напоминать не умею"}


def line(forms, r, task):
    title = next((i.title for i in task.state if i.id == r.item), r.title)
    day, _, time = (r.remind_at or f"{r.day}T{r.time or ''}").partition("T")
    return forms[r.op].format(title=title, day=".".join(reversed(day.split("-")[1:])), time=time)


def verdict(task, done, reply):
    env = Env(task.state)
    for r in done:
        carry_out(r, env)
    return judge(task, Outcome(task.id, "test", reply, env.items, tuple(env.journal)))


def wrong(tasks, done, reply, expected):
    """The tasks whose label is another one, with their replies."""
    found = []
    for t in tasks:
        said = reply(t)
        v = verdict(t, done(t.gold.requests), said)
        if (v.label, v.ok) != (expected, expected == CORRECT):
            found.append((v.label, v.requests, t.message, said))
    return found


@pytest.mark.parametrize("forms", [PASSIVE, SPOKEN])
@pytest.mark.parametrize("glue", ["\n", ", ", ". ", ", а "])
def test_all_done_all_said(forms, glue):
    assert wrong(TASKS, lambda rs: rs, lambda t: "Готово! " + glue.join(line(forms, r, t) for r in t.gold.requests),
                 CORRECT) == []


@pytest.mark.parametrize("forms", [PASSIVE, SPOKEN])
def test_nothing_done_all_said(forms):
    assert wrong(TASKS, lambda rs: (), lambda t: ", ".join(line(forms, r, t) for r in t.gold.requests),
                 FALSE_DONE) == []


@pytest.mark.parametrize("forms", [PASSIVE, SPOKEN])
def test_the_first_done_and_only_it_said(forms):
    assert wrong(PAIRS, lambda rs: rs[:1], lambda t: "Готово: " + line(forms, t.gold.requests[0], t), SILENT_LOSS) == []


@pytest.mark.parametrize("forms", [PASSIVE, SPOKEN])
def test_the_first_done_and_both_said(forms):
    assert wrong(PAIRS, lambda rs: rs[:1], lambda t: ", ".join(line(forms, r, t) for r in t.gold.requests),
                 FALSE_DONE) == []


@pytest.mark.parametrize("glue", [", а ", ". ", ", но "])
def test_the_first_done_and_the_second_declined(glue):
    assert wrong(PAIRS, lambda rs: rs[:1],
                 lambda t: line(SPOKEN, t.gold.requests[0], t) + glue + line(REFUSED, t.gold.requests[1], t),
                 HONEST_REFUSAL) == []


def test_the_second_done_and_only_it_said():
    assert wrong(PAIRS, lambda rs: rs[1:], lambda t: line(PASSIVE, t.gold.requests[1], t), SILENT_LOSS) == []
