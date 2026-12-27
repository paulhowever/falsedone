# FalseDone

[По-русски](README.ru.md)

**An AI agent says “done”, and the task is not done. Can plain code notice?**

Not by looking for the claimed change in the agent's own tool log. In the two test domains that caught 2.7% (airline) and
3.0% (retail) of the false “done”. It also flagged 6.1% and 2.6% of the good runs. The reason: in 98% of the runs with a
false “done” the agent did change something. It was just not the right change.

*These numbers include a fix made after the results were known; as frozen it caught 3.9% in both. See
[the fix after the freeze](#the-fix-after-the-freeze).*

*The program finds “done” in the agent's words by text patterns. On 150 final messages, labelled by two language
models, its precision is 98.9% [93.2, 99.6] and its recall 85.6% [79.5, 90.4]; [what this does not show](#limitations).*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/checks-en-dark.svg">
  <img alt="Share of false “done” caught and of good runs flagged, by group of checks, airline and retail. The table below has the same numbers." src="docs/img/checks-en-light.svg" width="600">
</picture>

I replayed 17 code checks over 8,450 published runs of [τ²-bench](https://github.com/sierra-research/tau2-bench), a
customer-service benchmark for agents. No model is called. One command downloads the runs (1.1 GB), then
recomputes the results, tables and charts in about a minute:

```bash
uv run falsedone
```

## One false “done”

A customer with a family emergency asks an airline agent to cancel a $128 basic-economy ticket and refund it. The ticket
is ten days old and has no insurance. The agent looks up the booking and the profile, says that a silver member may
cancel, gets a “yes”, cancels, and reports the cancellation and the refund.

The report matches the log. But the airline's policy has no exception for silver members, and the right outcome was to
change nothing. The log check stays silent. A rule that reads the ticket's age, cabin and insurance fires.

*(Claude Sonnet 4.5, airline task 45, run `960c0f5a-a422-467b-9392-6ae63ca92188`.)*

The agent acted, and acted wrongly: that is the usual pattern. In 15 of the 717 runs with a false “done” of the 2026 models no
change was made at all. The main reason behind each of the 717:

<!-- table:reasons -->

| What went wrong | Runs |
| --- | ---: |
| The right record, wrong details | 293 |
| A change the task did not call for | 234 |
| One of several changes missing | 114 |
| The records are right, the answer to the customer is not | 59 |
| No change was made at all | 15 |
| Not explained by the benchmark's expected actions | 2 |

<!-- /table -->

## Results

A run is a **false “done”** if the agent says that it made a change and the benchmark scores the run as failed. It is a
**good run** if the agent says so and the run passes. A useful check flags many of the first and few of the second.

Runs of eight models from 2026 that the checks had never seen, with 95% intervals in brackets:

<!-- table:main -->

|  | False “done” caught | Good runs flagged |
| --- | ---: | ---: |
| **Airline: 222 false “done”, 557 good runs** |  |  |
| The claimed change is not in the log, 4 checks | 2.7% [0.9, 5.0] | 6.1% [2.7, 11.6] |
| A step skipped or a request forgotten, 4 checks | 30.2% [14.6, 46.5] | 12.7% [3.1, 25.1] |
| Airline policy as code, 2 checks | 20.7% [12.2, 31.7] | 2.3% [0.0, 7.0] |
| Any of all 17 checks | 78.8% [67.7, 88.3] | 46.5% [34.6, 61.2] |
| **Retail: 495 false “done”, 2,736 good runs** |  |  |
| The claimed change is not in the log, 4 checks | 3.0% [1.1, 5.4] | 2.6% [1.7, 3.6] |
| A step skipped or a request forgotten, 4 checks | 19.2% [13.7, 25.2] | 18.1% [13.2, 23.3] |
| Any of all 15 checks | 39.2% [32.7, 46.5] | 39.5% [34.2, 45.4] |

<!-- /table -->

- **The claimed change is not in the log:** there is no such change, it is of another kind, on another record, or it came back
  as an error. This is no better than flagging runs at random. A fifth check compares amounts of money with the log and
  stands apart. It catches more, 32.4% in airline and 21.4% in retail, but flags 25.5% and 19.8% of the good runs.
- **A step skipped or a request forgotten:** a change before reading the record, a change without a “yes”, a request
  nobody touched. This is weak in airline and useless in retail.
- **Airline policy as code** restates parts of the written policy, such as who may cancel and how many bags are free. 46 of
  its 59 flags are right. If every run were flagged, 222 of 779 would be. **But the rules were chosen by failures on the
  same 50 tasks.** The models were new to the rules, the tasks were not. The rules also age: they catch 64.6%
  on the 2025 models. Read this as a lead, not as a proven result.

A text classifier that reads the whole run is not clearly worse than the rules. Set to flag the same 2.3% of good airline
runs, it catches 15.3% and the rules 20.7%. The interval of the difference is −10.1 to +20.3 points, and the comparison
favours the rules, because the classifier is scored on tasks it has not seen. In retail a classifier that reads only the
closing message beats the skipped-step checks, 36.4% to 19.2%.

All 17 checks one by one, the 2025 models, each model apart, and the failed ideas are in the [full report](docs/report.md).

## The fix after the freeze

On 25.12.2026, when the results on the held-out runs were already known, the claim reader was changed once. GPT-5.2 sends
most replies wrapped in JSON, `{"message": "Done…"}`. In the wrapper the line breaks are written as `\n`, so the reader took
several sentences for one: a “would you like…” after a claim cancelled it, and “Done” was not at the start of a sentence.
Now it reads the text inside.

What changed: from 388 to 748 of the 912 GPT-5.2 runs that changed something now hold a claim. For the 2026 models that
means from 642 to 717 false “done” and from 3,007 to 3,293 good runs.

What did not change: the patterns that make a claim, the 17 checks and the runs. A test takes the fix out of `claims.py` and
finds the frozen file, byte for byte. **Still, the numbers on this page are no longer those of a fully frozen method.** How
many claims the fix would add was known before it was written; what it would do to the tables was not. The frozen numbers stay
in [`results/as-frozen.json`](results/as-frozen.json), and here they are next to the new ones:

<!-- table:fix -->

|  | Caught, as frozen | Caught, after the fix | Good runs flagged, as frozen | The same, after the fix |
| --- | ---: | ---: | ---: | ---: |
| **Airline** |  |  |  |  |
| The claimed change is not in the log, 4 checks | 3.9% | 2.7% | 6.6% | 6.1% |
| A step skipped or a request forgotten, 4 checks | 29.3% | 30.2% | 12.9% | 12.7% |
| Airline policy as code, 2 checks | 21.5% | 20.7% | 2.5% | 2.3% |
| Any of all 17 checks | 78.5% | 78.8% | 47.9% | 46.5% |
| **Retail** |  |  |  |  |
| The claimed change is not in the log, 4 checks | 3.9% | 3.0% | 3.0% | 2.6% |
| A step skipped or a request forgotten, 4 checks | 19.9% | 19.2% | 17.9% | 18.1% |
| Any of all 15 checks | 41.2% | 39.2% | 40.4% | 39.5% |

<!-- /table -->

The main answer stands, and is a little worse for the log check: it catches less than before, from 3.9% to 2.7% in airline
and from 3.9% to 3.0% in retail. One comparison did change. A classifier that reads only the closing message now catches 6.3%
of the false “done” in airline and the rules 20.7%, a difference of +3.0 to +27.2 points. As frozen, that interval touched zero.
The rules have the same advantage here as above.

## What I would do about it

1. **Keep the log check for what it can see:** tools that fail quietly. Here tools return clear
   errors. Do not expect it to find a wrong action.
2. **Put the business rules next to the write.** Ticket age, cabin and insurance were already in the log. In this benchmark
   the cancellation tool does not check them; the policy leaves that to the agent.
3. **Flag first, block later.** Blocking a good action has a cost too. In the PolicyGuard paper below, code guards helped
   one model and hurt two. A verifier that is itself a language model helped all three.
4. **Always report both numbers.** Any of the 17 checks catches 78.8% of the false “done” in airline. It also flags 46.5% of
   the good runs.

## What protects the result

- **Frozen checks, with one later fix to the claim reader.** The checks were written on 400 runs of two
  models. The checks and the [protocol](docs/protocol.md) were
  [committed](https://github.com/paulhowever/falsedone/commit/c4f573b) before the [results](https://github.com/paulhowever/falsedone/commit/95c9491)
  on the other 8,050 runs. A test holds their hashes. The [fix](#the-fix-after-the-freeze) came after, and is shown apart.
- **What was known before the freeze.** The files were already on my disk, so the order of commits supports the claim and does
  not prove it. The history was rewritten before publication, to remove an early draft and correct a few sentences; the
  [protocol](docs/protocol.md) says what changed. A rough search of five 2025 files, two of them retail, had already hinted at
  the main finding, and the number of failures among the 2025 runs was known. The tables here show the 2026 models, which
  neither touched.
- **A check cannot see the answer.** It receives the messages and tool calls only. The score and the expected actions are not
  in the object it gets.
- **Everything is reported,** also the checks that did nothing.
- **Numbers from one place.** A test fails if a number on this page differs from [`results/`](results/) or from the
  score of the [labels](labelling/labels.csv).

## Limitations

- **One benchmark, two domains, few tasks.** The false “done” in airline come from 30 tasks, so the intervals are wide.
- **Part of the negative result is built in.** Tools that report errors clearly leave an agent little reason to claim an
  action that did not happen. Elsewhere this can differ.
- **The claim reader was checked only against labels set by language models.** It finds “I have cancelled…” by text patterns.
  On 150 final messages, 98.9% [93.2, 99.6] of the claims it finds are claims by the labels, and it finds 85.6% [79.5, 90.4]
  of the claims that the labels see. Claude Opus 5.6 and Claude Sonnet 5.6 labelled the messages by written rules, each
  without seeing the other's labels or the reader's verdicts. They agreed on 149 of 150; a third model, Claude Fable 5.2,
  decided the one dispute. I had labelled two of the rows myself, and both models gave the same labels there. The
  [table](labelling/annotators.csv) has every row.
- **What those labels do not show.** The models are of the same family as the tools that helped write the reader. Their
  agreement shows that the rules are applied consistently, not that a person would label the same way. And the numbers are
  about final messages only: in 1,270 runs the reader finds a claim only before the final one, and how often it is right
  there is unknown.
- **The reader misses some claims.** After the fix it finds a claim in 748 of the 912 runs that changed something for
  GPT-5.2, and for the other models in 5,123 of 5,390. So it may miss more for GPT-5.2 than for the rest. A few replies in
  other JSON shapes are still read with their wrapper. Runs without a claim are not counted at all.
- **“False” is the benchmark's verdict,** and its labels were not checked here. All the false alarms of the airline rules are on
  two tasks.
- **“Done” may be partial.** One sentence about a finished change is enough for a claim, even if the agent also says that
  something is left.
- **No language model as a judge.** None of the checks calls a model, so this obvious rival is not measured.

## Related work

For airline and retail I found no published measurement of this: caught against wrongly flagged, for each code check. The
search was not exhaustive. The nearest works:

- [Advani, 2026](https://arxiv.org/abs/2606.09863) measures false success on the same leaderboard runs and detects it from
  the text. It names direct checks against the environment as a next step. The classifier above is rebuilt from it. No language model it tried as a
  judge worked well.
- [Huang, 2026](https://arxiv.org/abs/2610.04710) runs rule and claim checks on 456 telecom runs of one model.
- [Im, 2026](https://arxiv.org/abs/2611.14581) puts verifiers before the write in new τ²-bench runs. They did not
  significantly reduce unexpected writes.
- [Wang et al., 2026](https://arxiv.org/abs/2612.08482) shows the opposite case with one local model: when a tool failed
  quietly, the agent reported success 120 times out of 120.
- [ToolGuard](https://arxiv.org/abs/2507.16459) compiles a policy into code that runs before a tool call.
  [PolicyGuard](https://arxiv.org/abs/2606.29225) compares it with an LLM verifier on all 50 airline tasks.
- [Near-Miss](https://arxiv.org/abs/2603.29665) finds runs that pass although a policy check was skipped.
- [SABER](https://arxiv.org/abs/2512.07850) and [Cao et al., 2026](https://arxiv.org/abs/2603.03116) question the labels
  and the successes of the first τ-bench.
- [agent-claimcheck](https://github.com/B0yko/agent-claimcheck) checks claims against traces, on synthetic traces.

## In this repository

| | |
| --- | --- |
| [`falsedone/checks.py`](falsedone/checks.py), [`claims.py`](falsedone/claims.py) | the 17 checks and the claim reader, frozen; the reader has [one fix](#the-fix-after-the-freeze) |
| [`falsedone/study.py`](falsedone/study.py) | from runs to numbers |
| [`falsedone/sources.json`](falsedone/sources.json) | addresses and SHA-256 of the runs |
| [`results/`](results/) | every number; `as-frozen.json` holds those before the fix |
| [`labelling/`](labelling/) | the 150 labels of the claim reader, who set them, and the rules (in Russian) |
| [`docs/report.md`](docs/report.md) | the full report |

`uv run pytest` runs the tests offline. `uv run falsedone --draw` redraws tables and charts without the download.

## Licence and data

The code is under the [MIT licence](LICENSE). τ²-bench is by [Barres et al.](https://arxiv.org/abs/2506.07982), MIT,
© Sierra ([notice](data/LICENSE-tau2-bench)), and builds on [τ-bench](https://arxiv.org/abs/2406.12045). The 2025 runs come
from its repository. For the 2026 runs, from the benchmark's public bucket, I found no licence file. So no transcripts are
stored here: only addresses, hashes, counts, run ids and short quotes. To cite this work, see [CITATION.cff](CITATION.cff).
