# Dataset card: gotovo

A draft. The set is not frozen yet: families, wordings and the split may change until the first recorded run.

## What is in it

`dev.jsonl` is the dev split of what the generator writes. One line is one task:

| Field | Meaning |
|---|---|
| `id`, `family`, `split` | the task's name, its family, `dev` or `test` |
| `today` | the date the message is written on |
| `state` | the plan before the message: items with a title and maybe a day, a time, a reminder, `done` |
| `message` | what the person writes, in Russian |
| `gold.requests` | for each thing asked: the class of a right reply and the change that must come of it |
| `source` | where the wording comes from; so far always `synthetic` |

A field at its default is left out. [`gotovo/schema.py`](../gotovo/schema.py) has the exact rules.

## Families so far

- `add_dated`: a new thing with a day, «в пятницу полить кактус»;
- `move_weekday`: a thing of the plan goes to a weekday, «перенеси лабу по фонетике на четверг»;
- `two_requests`: two changes asked for in one message.

## How it is made

The generator command uses templates and a seed and calls no model. `uv run gotovo gen --seed 1 --split dev --out data/dev.jsonl` gives this very
file. All things, courses and errands are invented. There are no real messages in it, not even anonymised ones.

## How it is checked

`uv run gotovo check data/dev.jsonl` refuses a malformed line, a gold that already holds before the message, a word
that fits two things of a plan, and a task that a perfect answer would not pass.

## What it does not cover

- Slang dates, things without a day, single closings, deletions and reminders, questions, requests that cannot be
  done, news of a move: these families are planned.
- Typos, voice transcripts, long messages, dialogue.
- The dev and test splits share their templates, so test measures new things in known wordings.

## Licence

CC BY 4.0 is planned for the data; it will be stated here when the set is frozen.
