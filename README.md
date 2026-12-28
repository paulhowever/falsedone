# FalseDone

[По-русски](README.ru.md)

**An AI agent says “done”, and the task is not done. Can plain code notice?**

Not by looking for the claimed change in the agent's own tool log. In the two test domains that caught 2.7% (airline) and
3.0% (retail) of the false “done”. It also flagged 6.1% and 2.6% of the good runs. The reason: in 98% of the runs with a
false “done” the agent did change something. It was just not the right change.

*These numbers include [a fix made after the results were known](#the-fix-after-the-freeze); as frozen it caught 3.9% in both.*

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

The checks were written on 400 runs of two models and frozen with a [protocol](docs/protocol.md) before the results on the other
8,050 runs; on 25.12.2026, when those results were already known, the claim reader was changed once, to read the replies that
GPT-5.2 wraps in JSON. The share of false “done” that the log check catches went from 3.9% to 2.7% in airline and from 3.9% to
3.0% in retail: the main answer stands, but the numbers on this page are not those of a fully frozen method. The
[full account](docs/report.md#the-fix-after-the-freeze), with every group of checks before and after the fix, is in the report.

## What I would do about it

1. **Keep the log check for what it can see:** tools that fail quietly. Here tools return clear
   errors. Do not expect it to find a wrong action.
2. **Put the business rules next to the write.** Ticket age, cabin and insurance were already in the log. In this benchmark
   the cancellation tool does not check them; the policy leaves that to the agent.
3. **Flag first, block later.** Blocking a good action has a cost too. In the PolicyGuard paper below, code guards helped
   one model and hurt two. A verifier that is itself a language model helped all three.
4. **Always report both numbers.** Any of the 17 checks catches 78.8% of the false “done” in airline. It also flags 46.5% of
   the good runs.

## Limitations

- **One benchmark, two domains, few airline tasks.** The false “done” in airline come from 30 tasks, so the intervals are wide.
- **The airline rules were chosen on the same 50 tasks** that they are scored on. Only the models were new to them, so nothing
  here shows that they would work on new tasks.
- **Part of the negative result is built in.** Tools that report errors clearly leave an agent little reason to claim an
  action that did not happen. Elsewhere this can differ.
- **The claim reader was checked only against labels set by language models,** and only on final messages. That does not show
  that a person would label the same way.

The report has [how the labels were made](docs/report.md#the-claim-reader-against-labels),
[what protects the result](docs/report.md#what-protects-the-result) and
[more objections](docs/report.md#strongest-objections).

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
