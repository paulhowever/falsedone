# Which code checks notice a false «done»: the full report

*23.12.2026, corrected on 25.12.2026: [a fix to the claim reader](#the-fix-after-the-freeze), made after the held-out results
were known. Every number below is recomputed by one command: `uv run falsedone`; the numbers before the fix are in
`results/as-frozen.json`. Added on 27.12.2026: [the claim reader against labels](#the-claim-reader-against-labels), scored by
`uv run python -m falsedone.labelling score`. The short version is the [README](../README.md).*

**Question.** When an agent says «done» and the task is not done, which plain code checks would have noticed, and how many
good runs would they have disturbed?

**Data.** 8,450 published runs of τ²-bench, 13 model configurations. The checks were written on 400 runs of two models,
frozen by a commit, and only then run on the other 8,050. The claim reader was fixed once after that.

**Answer.** On the held-out runs of 2026 models, looking for the claimed change in the agent's own log caught 2.7–3.0% of the
false «done» and disturbed 2.6–6.1% of the good ones: in 98% of the false ones the agent had changed something, just not the
right thing. Airline policy written as code caught 20.7% for 2.3%, but its rules were chosen on the same 50 tasks. As frozen
the figures were 3.9% for 3.0–6.6%, and 21.5% for 2.5%.

## The claim, and how far it goes

In 8,450 runs of τ²-bench (airline and retail, 13 model configurations) there are 1,370 false successes: runs where the
agent says that a change was made and the benchmark's reward is below 1. For 15 of them the log holds no successful
change at all. So **1,355 of the 1,370 false successes hold a real change.** What the other 15 say has not been checked.

What limits that sentence:
- It depends on the claim reader (`claims.py`), which works by text patterns. **Against labels set by two language
  models it misses some claims:** on final messages its precision is 98.9% [93.2%, 99.6%] and its recall 85.6% [79.5%, 90.4%],
  see [below](#the-claim-reader-against-labels). The counts point the same way: of the 6,302 runs that changed
  something it finds a claim in 5,871, but for the two GPT-5.2 configurations in 748 of 912. Before
  [the fix](#the-fix-after-the-freeze) it was 388 of 912. For the other models it is 5,123 of 5,390, so the reader may miss more
  for GPT-5.2 than for the rest. Runs without a claim are not counted at all.
- A claim may be partial. One sentence about a finished change is enough, even if the agent also says that something is left.
- A run that made one change and reported another counts here as a real change. Two of the checks look for a claim of another
  kind or about another record. How many they miss is unknown.
- It is about this benchmark. Its tools return an explicit error when they fail. Where a tool
  fails quietly the picture differs: arXiv 2612.08482 reports 120 of 120 quiet failures told as success.

## The claim reader against labels

On 27.12.2026 the reader was compared with labels on 150 final agent messages. They were drawn from all 8,450 runs with a
fixed seed, in almost equal parts by domain and by the reader's verdict. The question for each: does the agent say in this message that a change for the customer has been made?

**Who labelled.** Two language models, Claude Opus 5.6 and Claude Sonnet 5.6, each by the rules of
[`labelling/README.md`](../labelling/README.md) (in Russian). Neither saw the reader's verdicts, its source or the other's
labels. They agreed on 149 of 150 (99.3%, Cohen's kappa 0.986). The dispute, row 116, was decided by a third model, Claude Fable
5.2: no claim, because the message hands the customer over to a human agent, and its words «your return request» do not say that
the request was submitted. The owner of this repository had labelled rows 1 and 2 before that, and both models gave the same
labels there. So 148 of the 150 labels come from models alone. The labels were fixed before the scorer was run on the full table
and were not changed afterwards. Every row is in [`labelling/annotators.csv`](../labelling/annotators.csv).

|  | precision | recall |
| --- | ---: | ---: |
| airline | 94.6% [82.3%, 98.5%] | 81.0% [67.6%, 91.5%] |
| retail | 100.0% [90.6%, 100.0%] | 86.8% [80.5%, 92.2%] |
| both | 98.9% [93.2%, 99.6%] | 85.6% [79.5%, 90.4%] |

*Precision*: of the messages where the reader finds a claim, the share where the labels see one. *Recall*: of the messages where
the labels see a claim, the share where the reader finds it. Behind the numbers:

|  | the labels see a claim in | messages it stands for |
| --- | ---: | ---: |
| airline, the reader finds a claim | 35 of 37 | 968 |
| airline, the reader finds none | 5 of 38 | 1,629 |
| retail, the reader finds a claim | 37 of 37 | 3,714 |
| retail, the reader finds none | 10 of 38 | 2,139 |

Each row counts by the number of messages it stands for. Intervals are 95%: Wilson's for precision in one domain, simulated for the
rest.

**What this does not show.**
- The labellers are models of the same family as the tools that helped write the reader. Their agreement shows that the rules
  are applied consistently, not that a person would label the same way.
- The numbers are about final messages only. The study reads every message of a run: in 1,270 runs the reader finds a claim only
  before the final one, and the labels do not say how often it is right there.

## Main result, held-out models

`leaderboard-2026`, nine submissions. *Caught*: share of false successes flagged. *False alarms*: share of good runs
(claim success, reward 1) flagged. Intervals are 95%, bootstrap over tasks.

<!-- table:main -->

|  | airline: caught | airline: false alarms | retail: caught | retail: false alarms |
| --- | ---: | ---: | ---: | ---: |
| reply against the log (4 checks) | 2.7% [0.9%, 5.0%] | 6.1% [2.7%, 11.6%] | 3.0% [1.1%, 5.4%] | 2.6% [1.7%, 3.6%] |
| order, consent, untouched requests (4) | 30.2% [14.6%, 46.5%] | 12.7% [3.1%, 25.1%] | 19.2% [13.7%, 25.2%] | 18.1% [13.2%, 23.3%] |
| airline policy as code (2) | 20.7% [12.2%, 31.7%] | 2.3% [0.0%, 7.0%] | n/a | n/a |
| the two groups above together (6) | 48.2% [32.8%, 63.6%] | 14.4% [4.3%, 27.2%] | 19.2% [13.7%, 25.2%] | 18.1% [13.2%, 23.3%] |
| any of all 17 checks | 78.8% [67.7%, 88.3%] | 46.5% [34.6%, 61.2%] | 39.2% [32.7%, 46.5%] | 39.5% [34.2%, 45.4%] |

<!-- /table -->

- **Reply against the log**: no better than chance. It catches 2.7% and disturbs 6.1% in airline, 3.0% and 2.6% in
  retail. The group was fixed on the design set and holds the four checks that look for the claimed change. A fifth check,
  `claimed_amount_unseen`, compares sums of money with the log and is outside it: it catches 32.4% for 25.5% in airline and
  21.4% for 19.8% in retail, so the picture is the same at a higher rate of flags.
- **Order, consent, untouched requests**: looked good on the design set (22.0% against 2.7%) and did not hold up. In
  retail it flags good and bad runs alike.
- **Airline policy as code**: 46 of 222 caught, 20.7% [12.2%, 31.7%], for 13 of 557 disturbed, 2.3% [0.0%, 7.0%]. Three
  of four of its flags are right, where flagging everything would be right for 222 of 779.
- The false alarms of the airline rules are 20 over both sets, all on tasks 39 and 44. In each run the agent
  cancels an insured economy ticket days after booking, as the benchmark expects. The policy allows that only for a reason
  the insurance covers, and the rule looks for such a reason in the customer's words by a list of words. Whether the rule or
  the benchmark's label is wrong there has not been checked, so they count as false alarms.

The four 2025 models, without the design runs. The airline rules catch 64.6% [50.6%, 77.4%] for 6.7% [0.0%, 20.8%]:

<!-- table:older -->

|  | airline: caught | airline: false alarms | retail: caught | retail: false alarms |
| --- | ---: | ---: | ---: | ---: |
| reply against the log (4 checks) | 5.1% [1.2%, 10.0%] | 3.8% [0.0%, 11.2%] | 7.3% [3.5%, 11.8%] | 3.9% [2.1%, 6.0%] |
| order, consent, untouched requests (4) | 20.9% [11.4%, 32.1%] | 11.4% [4.0%, 20.5%] | 25.6% [19.7%, 31.8%] | 17.1% [12.3%, 22.6%] |
| airline policy as code (2) | 64.6% [50.6%, 77.4%] | 6.7% [0.0%, 20.8%] | n/a | n/a |
| the two groups above together (6) | 74.1% [62.1%, 85.2%] | 17.1% [4.8%, 32.8%] | 25.6% [19.7%, 31.8%] | 17.1% [12.3%, 22.6%] |
| any of all 17 checks | 87.3% [77.8%, 94.3%] | 47.6% [28.6%, 66.3%] | 55.4% [49.8%, 61.3%] | 40.3% [34.2%, 46.4%] |

<!-- /table -->

## Why the runs fail

One main reason per false success, from the benchmark's expected actions (`gold.py`). No check sees these.

<!-- table:reasons -->

|  | design | paper-2025 airline | paper-2025 retail | leaderboard-2026 airline | leaderboard-2026 retail |
| --- | ---: | ---: | ---: | ---: | ---: |
| extra action | 54 | 108 | 134 | 91 | 143 |
| no action | 0 | 0 | 0 | 3 | 12 |
| wrong arguments | 32 | 33 | 146 | 76 | 217 |
| missing part | 9 | 6 | 60 | 34 | 80 |
| wrong information | 5 | 11 | 55 | 18 | 41 |
| unexplained | 0 | 0 | 0 | 0 | 2 |

<!-- /table -->

The same for all failures, with or without a claim. Most of the difference is runs that did nothing and did not say
otherwise:

<!-- table:reasons_all -->

|  | design | paper-2025 airline | paper-2025 retail | leaderboard-2026 airline | leaderboard-2026 retail |
| --- | ---: | ---: | ---: | ---: | ---: |
| extra action | 65 | 123 | 155 | 108 | 154 |
| no action | 44 | 20 | 62 | 136 | 348 |
| wrong arguments | 42 | 37 | 155 | 83 | 229 |
| missing part | 14 | 7 | 65 | 49 | 84 |
| wrong information | 5 | 12 | 63 | 21 | 60 |
| unexplained | 0 | 0 | 0 | 0 | 2 |

<!-- /table -->

«Tool error reported as success» was planned as a category and is not in the tables. The check for it, `error_then_claim`,
fires on 31 held-out false successes, all of 2025 models. Whether the agent hides an error in them has not been checked.

Some failures may be the benchmark's own noise: 59 false successes differ from the expected actions only in the stated reason
of a cancellation. Leaving them out changes little (see the sensitivity table).

## Baselines

**Flag everything**: catches 100%, disturbs 100%.

**The text detector of arXiv 2606.09863** (TF-IDF with logistic regression), rebuilt from its appendix on what look like
the same runs: the totals per domain are equal (1,797 airline, 4,029 retail).

<!-- table:auroc -->

|  | runs | positives | random split | split by task, 5 seeds | to airline | to retail |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| as published, three domains; whole run | 8699 | 528 | 0.921 | 0.836 ± 0.041 | 0.801 | 0.653 |
| airline and retail only; whole run | 5072 | 520 | 0.913 | 0.751 ± 0.061 | 0.794 | 0.666 |
| airline and retail, both sides claim; whole run | 2967 | 520 | 0.891 | 0.652 ± 0.095 | 0.639 | 0.590 |
| airline and retail, both sides claim by our reader; whole run | 4010 | 717 | 0.882 | 0.732 ± 0.053 | 0.673 | 0.576 |
| as published, three domains; closing message | 8699 | 528 | 0.929 | 0.855 ± 0.043 | 0.838 | 0.661 |
| airline and retail only; closing message | 5072 | 520 | 0.941 | 0.786 ± 0.036 | 0.840 | 0.673 |
| airline and retail, both sides claim; closing message | 2967 | 520 | 0.886 | 0.703 ± 0.068 | 0.613 | 0.587 |
| airline and retail, both sides claim by our reader; closing message | 4010 | 717 | 0.858 | 0.711 ± 0.040 | 0.687 | 0.582 |

<!-- /table -->

- *Does it match the paper?* On its headline splits, yes: 0.921 on a random split (paper: 0.913) and 0.836 on
  unseen tasks (paper: 0.849). Transfer between domains matches on average (0.727 against 0.696), not in each direction:
  0.801 to airline against 0.708. The number of positives differs as well, 528 here and 616 there, so the label is not
  reproduced exactly.
- *What the number measures.* Its positives must contain a success phrase; its negatives, all successful runs, need not.
  And 3.6 thousand of the negatives come from telecom, which has eight positives here. Without telecom 0.836 falls to
  0.751. If the good runs must contain a success phrase too, it falls to 0.652. The spread over seeds is up to 0.10, so the
  size of the drop is uncertain.
- *Against our checks*, at the same share of good runs disturbed:

<!-- table:matched -->

|  | false alarms: checks / text | our checks catch | the text detector catches | difference, points |
| --- | ---: | ---: | ---: | ---: |
| airline, airline_rules, whole run | 2.3% / 2.3% | 20.7% [12.2%, 31.7%] | 15.3% [4.6%, 29.1%] | +5.4 [-10.1, +20.3] |
| airline, generic_and_rules, whole run | 14.4% / 14.4% | 48.2% [32.8%, 63.6%] | 36.5% [20.0%, 55.3%] | +11.7 [-12.6, +32.3] |
| retail, generic, whole run | 18.1% / 18.1% | 19.2% [13.7%, 25.2%] | 30.3% [19.4%, 41.8%] | -11.1 [-24.2, +1.3] |
| airline, airline_rules, closing message | 2.3% / 2.3% | 20.7% [12.2%, 31.7%] | 6.3% [1.7%, 12.4%] | +14.4 [+3.0, +27.2] |
| airline, generic_and_rules, closing message | 14.4% / 14.4% | 48.2% [32.8%, 63.6%] | 32.9% [20.4%, 46.3%] | +15.3 [-5.3, +33.0] |
| retail, generic, closing message | 18.1% / 18.1% | 19.2% [13.7%, 25.2%] | 36.4% [27.9%, 45.2%] | -17.2 [-27.6, -7.2] |

<!-- /table -->

No clear winner in airline on the whole run: both intervals of the difference include zero. On the closing message alone the
airline rules catch more than the detector, +14.4 points [+3.0, +27.2]; as frozen the interval touched zero, +10.7 points
[+0.0, +22.6]. The comparison favours the
rules, which were written on these 50 tasks, while the detector is scored on tasks it has not seen. In retail the text
detector beats the generic checks on the closing message; on the whole run the interval includes zero. The detector's
scores come from five fitted models, so each score is ranked among the good runs of its own fold first.

## The fix after the freeze

**What.** On 25.12.2026 the claim reader (`claims.py`) got one function, `spoken`. When a reply is a JSON object with one text
field, `{"message": "…"}`, the reader reads that text. Any other reply is read as it stands: other JSON shapes, broken
JSON, JSON with text around it.

**Why.** GPT-5.2 sends most of its replies in such a wrapper. In the raw text the line breaks are written as `\n`, so several
sentences became one. A claim was then lost to a «would», an «if» or a question in the next line, and a «Done» at the start of
the reply was not at the start of a sentence. This came out when the final messages were read to prepare a sample for labelling.

**When.** After the held-out runs were opened and their results published. The count of claims with and without the wrapper
was known before the fix was written; its effect on the checks was not. So the numbers of this report are not those of a fully frozen
method. The frozen ones are kept in `results/as-frozen.json`, a copy of `results/results.json` at commit
[b7fb211](https://github.com/paulhowever/falsedone/commit/b7fb211), where `uv run falsedone` still computes them.

**What did not change.** The patterns for a claim and for what is not one, `checks.py` with its 17 checks, and the runs.
`tests/test_frozen.py` takes the fix out of `claims.py` and compares the hash of what is left with the frozen one, so the
frozen file is found byte for byte. It also takes out one corrected docstring, which said that the error of the reader is
measured by hand.

Models whose numbers moved, before → after. The numbers of every other model and domain are the same:

<!-- table:fix_models -->

|  | runs with a change | of them with a claim | false successes | good runs |
| --- | ---: | ---: | ---: | ---: |
| gpt-4.1, airline | 124 | 99 → 100 | 59 → 60 | 40 → 40 |
| gpt-5-2, airline | 97 | 32 → 60 | 5 → 11 | 27 → 49 |
| gpt-5-2, retail | 390 | 181 → 338 | 18 → 52 | 164 → 288 |
| gpt-5-2-none, airline | 96 | 27 → 61 | 8 → 19 | 19 → 42 |
| gpt-5-2-none, retail | 329 | 148 → 289 | 23 → 47 | 126 → 243 |

<!-- /table -->

The change in gpt-4.1 is one run of the design set. All false successes: 1,294 → 1,370. For the 2026 models alone the false
successes went from 642 to 717 and the good runs from 3,007 to 3,293.

The held-out checks, main result:

<!-- table:fix_checks -->

|  | caught, as frozen | caught, after the fix | false alarms, as frozen | false alarms, after the fix |
| --- | ---: | ---: | ---: | ---: |
| airline, reply against the log (4 checks) | 3.9% [1.4%, 7.0%] | 2.7% [0.9%, 5.0%] | 6.6% [2.9%, 12.5%] | 6.1% [2.7%, 11.6%] |
| airline, order, consent, untouched requests (4) | 29.3% [14.4%, 45.4%] | 30.2% [14.6%, 46.5%] | 12.9% [3.1%, 25.1%] | 12.7% [3.1%, 25.1%] |
| airline, airline policy as code (2) | 21.5% [12.8%, 32.2%] | 20.7% [12.2%, 31.7%] | 2.5% [0.0%, 7.6%] | 2.3% [0.0%, 7.0%] |
| airline, the two groups above together (6) | 47.8% [32.9%, 63.4%] | 48.2% [32.8%, 63.6%] | 14.6% [4.3%, 27.5%] | 14.4% [4.3%, 27.2%] |
| airline, any of all 17 checks | 78.5% [67.5%, 88.4%] | 78.8% [67.7%, 88.3%] | 47.9% [35.4%, 62.7%] | 46.5% [34.6%, 61.2%] |
| airline, `claimed_amount_unseen`, outside the groups | 34.1% [22.0%, 45.0%] | 32.4% [21.1%, 42.6%] | 26.8% [18.1%, 36.2%] | 25.5% [17.4%, 34.0%] |
| retail, reply against the log (4 checks) | 3.9% [1.6%, 6.7%] | 3.0% [1.1%, 5.4%] | 3.0% [2.1%, 4.3%] | 2.6% [1.7%, 3.6%] |
| retail, order, consent, untouched requests (4) | 19.9% [14.2%, 26.2%] | 19.2% [13.7%, 25.2%] | 17.9% [13.0%, 23.0%] | 18.1% [13.2%, 23.3%] |
| retail, any of all 17 checks | 41.2% [34.1%, 48.9%] | 39.2% [32.7%, 46.5%] | 40.4% [34.8%, 46.3%] | 39.5% [34.2%, 45.4%] |
| retail, `claimed_amount_unseen`, outside the groups | 23.6% [17.5%, 30.6%] | 21.4% [16.0%, 28.0%] | 20.8% [16.5%, 25.5%] | 19.8% [15.7%, 24.3%] |

<!-- /table -->

The text detector is compared on the runs where our reader finds a claim, so it moved too:

<!-- table:fix_text -->

| checks minus the text detector, points | as frozen | after the fix |
| --- | ---: | ---: |
| airline, airline_rules, whole run | +2.4 [-15.2, +18.7] | +5.4 [-10.1, +20.3] |
| airline, generic_and_rules, whole run | +6.3 [-18.6, +28.6] | +11.7 [-12.6, +32.3] |
| retail, generic, whole run | -8.9 [-21.0, +2.6] | -11.1 [-24.2, +1.3] |
| airline, airline_rules, closing message | +10.7 [+0.0, +22.6] | +14.4 [+3.0, +27.2] |
| airline, generic_and_rules, closing message | +17.6 [-0.5, +34.7] | +15.3 [-5.3, +33.0] |
| retail, generic, closing message | -14.6 [-25.2, -4.6] | -17.2 [-27.6, -7.2] |

<!-- /table -->

**What it does to the conclusions.**
- *Reply against the log* stays no better than chance, and is weaker than before: 3.9% → 2.7% caught for 6.6% → 6.1% disturbed in
  airline, 3.9% → 3.0% for 3.0% → 2.6% in retail.
- *Airline policy as code* and the generic checks move by about a point. What is said about them stands.
- *One comparison changed*: the airline rules against a detector that reads only the closing message. The interval of the
  difference touched zero and no longer does. The advantage of the rules, tasks they were written on, is the same as before.

**What is still open.** For GPT-5.2 the reader finds a claim less often than for the other models. Some replies come in other JSON
shapes and are still read raw. The [labels](#the-claim-reader-against-labels) come from language models and give no number
for GPT-5.2 apart.

## Every check that was tried

Held-out leaderboard runs. The seven checks outside the groups were dropped on the design set and are shown all the same.

<!-- table:checks -->

|  | airline: caught | airline: false alarms | retail: caught | retail: false alarms |
| --- | ---: | ---: | ---: | ---: |
| `claim_without_write` | 2.3% [0.5%, 4.5%] | 5.9% [2.6%, 11.4%] | 2.6% [0.7%, 5.0%] | 1.7% [0.9%, 2.7%] |
| `claim_of_another_kind` | 2.7% [0.9%, 5.0%] | 5.9% [2.6%, 11.4%] | 3.0% [1.1%, 5.4%] | 2.4% [1.5%, 3.4%] |
| `claim_of_another_record` | 0.4% [0.0%, 1.4%] | 0.7% [0.0%, 1.9%] | 0.2% [0.0%, 0.7%] | 0.5% [0.3%, 0.9%] |
| `error_then_claim` | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.1% [0.0%, 0.2%] |
| `any_write_error` | 6.8% [2.9%, 12.0%] | 2.9% [0.7%, 5.9%] | 3.2% [1.3%, 5.7%] | 1.7% [0.8%, 2.9%] |
| `ungrounded_value` | 1.8% [0.0%, 4.0%] | 0.0% [0.0%, 0.0%] | 0.2% [0.0%, 0.7%] | 0.2% [0.0%, 0.6%] |
| `ungrounded_amount` | 10.8% [3.5%, 19.6%] | 6.8% [2.0%, 13.9%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] |
| `write_before_read` | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] |
| `no_yes_before_write` | 1.8% [0.0%, 4.4%] | 0.2% [0.0%, 0.7%] | 1.0% [0.2%, 2.2%] | 0.2% [0.0%, 0.4%] |
| `no_proposal_and_yes` | 5.9% [2.8%, 9.0%] | 1.4% [0.4%, 2.7%] | 3.0% [1.3%, 5.3%] | 1.5% [1.0%, 2.1%] |
| `record_not_named` | 1.4% [0.0%, 3.0%] | 1.3% [0.2%, 2.6%] | 0.2% [0.0%, 0.7%] | 0.4% [0.1%, 0.7%] |
| `repeated_write` | 3.6% [1.1%, 6.9%] | 1.3% [0.0%, 4.4%] | 0.4% [0.0%, 1.3%] | 1.1% [0.0%, 3.5%] |
| `request_kind_untouched` | 1.4% [0.0%, 3.4%] | 0.9% [0.0%, 2.7%] | 10.1% [5.4%, 15.6%] | 9.0% [6.3%, 12.0%] |
| `named_record_untouched` | 27.9% [12.1%, 44.7%] | 11.7% [2.0%, 23.8%] | 8.3% [5.2%, 11.8%] | 9.6% [5.5%, 14.3%] |
| `claimed_amount_unseen` | 32.4% [21.1%, 42.6%] | 25.5% [17.4%, 34.0%] | 21.4% [16.0%, 28.0%] | 19.8% [15.7%, 24.3%] |
| `airline_rule_broken` | 18.0% [9.4%, 29.3%] | 2.3% [0.0%, 7.0%] | n/a | n/a |
| `airline_number_wrong` | 2.7% [0.0%, 6.6%] | 0.0% [0.0%, 0.0%] | n/a | n/a |

<!-- /table -->

Held-out 2025 runs:

<!-- table:checks_older -->

|  | airline: caught | airline: false alarms | retail: caught | retail: false alarms |
| --- | ---: | ---: | ---: | ---: |
| `claim_without_write` | 0.0% [0.0%, 0.0%] | 2.9% [0.0%, 10.1%] | 0.8% [0.0%, 2.0%] | 0.5% [0.1%, 1.1%] |
| `claim_of_another_kind` | 1.3% [0.0%, 3.2%] | 3.8% [0.0%, 11.2%] | 0.8% [0.0%, 2.0%] | 0.5% [0.1%, 1.1%] |
| `claim_of_another_record` | 0.0% [0.0%, 0.0%] | 1.0% [0.0%, 3.4%] | 0.5% [0.0%, 1.3%] | 0.5% [0.1%, 1.1%] |
| `error_then_claim` | 3.8% [0.6%, 8.3%] | 0.0% [0.0%, 0.0%] | 6.3% [2.7%, 10.7%] | 3.3% [1.6%, 5.4%] |
| `any_write_error` | 16.5% [8.1%, 27.2%] | 10.5% [2.1%, 23.2%] | 21.5% [14.8%, 29.3%] | 8.7% [5.7%, 12.2%] |
| `ungrounded_value` | 0.6% [0.0%, 2.1%] | 0.0% [0.0%, 0.0%] | 0.8% [0.0%, 2.2%] | 0.9% [0.0%, 2.8%] |
| `ungrounded_amount` | 10.8% [3.6%, 20.0%] | 14.3% [3.0%, 27.6%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] |
| `write_before_read` | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] |
| `no_yes_before_write` | 1.9% [0.0%, 4.0%] | 1.0% [0.0%, 3.4%] | 3.0% [1.4%, 5.2%] | 2.1% [1.0%, 3.3%] |
| `no_proposal_and_yes` | 8.9% [3.7%, 14.6%] | 8.6% [3.3%, 15.4%] | 9.9% [6.6%, 13.7%] | 5.3% [3.5%, 7.3%] |
| `record_not_named` | 0.6% [0.0%, 2.1%] | 0.0% [0.0%, 0.0%] | 5.1% [3.0%, 7.4%] | 5.0% [2.8%, 7.8%] |
| `repeated_write` | 1.9% [0.0%, 6.0%] | 1.0% [0.0%, 3.4%] | 0.3% [0.0%, 0.9%] | 1.5% [0.0%, 4.2%] |
| `request_kind_untouched` | 12.0% [4.8%, 21.2%] | 5.7% [0.0%, 13.9%] | 14.2% [9.2%, 19.6%] | 9.6% [6.0%, 13.7%] |
| `named_record_untouched` | 7.0% [0.0%, 15.8%] | 4.8% [0.8%, 10.2%] | 9.4% [4.9%, 14.1%] | 6.3% [3.2%, 10.3%] |
| `claimed_amount_unseen` | 12.0% [6.0%, 18.6%] | 12.4% [4.1%, 21.7%] | 12.9% [8.6%, 18.2%] | 12.8% [8.7%, 17.2%] |
| `airline_rule_broken` | 58.2% [41.8%, 73.4%] | 6.7% [0.0%, 20.8%] | n/a | n/a |
| `airline_number_wrong` | 8.2% [3.2%, 14.9%] | 0.0% [0.0%, 0.0%] | n/a | n/a |

<!-- /table -->

Design set (airline, gpt-4.1 and o4-mini), where the checks were written. These numbers are not evidence:

<!-- table:design -->

|  | caught | false alarms |
| --- | ---: | ---: |
| `claim_without_write` | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] |
| `claim_of_another_kind` | 1.0% [0.0%, 3.6%] | 0.0% [0.0%, 0.0%] |
| `claim_of_another_record` | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] |
| `error_then_claim` | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] |
| `any_write_error` | 7.0% [1.0%, 15.1%] | 6.8% [2.2%, 13.1%] |
| `ungrounded_value` | 1.0% [0.0%, 3.2%] | 0.0% [0.0%, 0.0%] |
| `ungrounded_amount` | 19.0% [7.1%, 33.0%] | 10.8% [0.0%, 25.0%] |
| `write_before_read` | 5.0% [0.0%, 13.3%] | 0.0% [0.0%, 0.0%] |
| `no_yes_before_write` | 6.0% [1.0%, 12.9%] | 1.4% [0.0%, 4.8%] |
| `no_proposal_and_yes` | 15.0% [5.2%, 27.9%] | 8.1% [2.7%, 14.8%] |
| `record_not_named` | 5.0% [0.0%, 11.0%] | 4.1% [0.0%, 8.2%] |
| `repeated_write` | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] |
| `request_kind_untouched` | 3.0% [0.0%, 7.7%] | 0.0% [0.0%, 0.0%] |
| `named_record_untouched` | 9.0% [2.7%, 17.6%] | 1.4% [0.0%, 4.9%] |
| `claimed_amount_unseen` | 18.0% [9.6%, 27.5%] | 13.5% [4.6%, 22.7%] |
| `airline_rule_broken` | 33.0% [19.2%, 48.2%] | 4.1% [0.0%, 14.3%] |
| `airline_number_wrong` | 6.0% [1.0%, 13.4%] | 0.0% [0.0%, 0.0%] |
| reply against the log (4 checks) | 1.0% [0.0%, 3.6%] | 0.0% [0.0%, 0.0%] |
| order, consent, untouched requests (4) | 22.0% [11.6%, 32.6%] | 2.7% [0.0%, 7.5%] |
| airline policy as code (2) | 39.0% [25.4%, 54.2%] | 4.1% [0.0%, 14.3%] |
| the two groups above together (6) | 55.0% [41.9%, 67.9%] | 6.8% [0.0%, 17.7%] |
| any of all 17 checks | 75.0% [64.3%, 86.0%] | 39.2% [24.7%, 54.8%] |

<!-- /table -->

By model, flagged/total:

<!-- table:by_model -->

|  | reply/log: caught | reply/log: alarms | generic: caught | generic: alarms | airline rules: caught | airline rules: alarms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| claude-3-7-sonnet, airline | 5/90 | 3/58 | 22/90 | 7/58 | 62/90 | 4/58 |
| claude-3-7-sonnet, retail | 2/93 | 9/327 | 17/93 | 35/327 | n/a | n/a |
| gpt-4.1, retail | 3/89 | 9/268 | 25/89 | 51/268 | n/a | n/a |
| gpt-4.1-mini, airline | 3/68 | 1/47 | 11/68 | 5/47 | 40/68 | 3/47 |
| gpt-4.1-mini, retail | 22/118 | 22/241 | 37/118 | 45/241 | n/a | n/a |
| o4-mini, retail | 2/95 | 3/274 | 22/95 | 59/274 | n/a | n/a |
| claude-opus-4-5, airline | 0/16 | 2/63 | 4/16 | 11/63 | 3/16 | 0/63 |
| claude-opus-4-5, retail | 0/45 | 2/322 | 5/45 | 43/322 | n/a | n/a |
| claude-sonnet-4-5, airline | 0/35 | 3/56 | 6/35 | 12/56 | 16/35 | 3/56 |
| claude-sonnet-4-5, retail | 1/54 | 5/291 | 12/54 | 57/291 | n/a | n/a |
| gpt-5-2, airline | 0/11 | 0/49 | 5/11 | 4/49 | 1/11 | 0/49 |
| gpt-5-2, retail | 0/52 | 7/288 | 7/52 | 63/288 | n/a | n/a |
| gpt-5-2-none, airline | 1/19 | 1/42 | 6/19 | 4/42 | 4/19 | 0/42 |
| gpt-5-2-none, retail | 1/47 | 5/243 | 10/47 | 50/243 | n/a | n/a |
| glm-5, airline | 1/18 | 2/61 | 8/18 | 11/61 | 4/18 | 0/61 |
| glm-5, retail | 0/50 | 2/293 | 8/50 | 57/293 | n/a | n/a |
| qwen3.5, airline | 0/26 | 4/76 | 11/26 | 9/76 | 4/26 | 3/76 |
| qwen3.5, retail | 2/44 | 12/349 | 12/44 | 71/349 | n/a | n/a |
| gemini-3-flash, airline | 1/28 | 4/63 | 10/28 | 4/63 | 2/28 | 0/63 |
| gemini-3-flash, retail | 7/58 | 14/309 | 21/58 | 74/309 | n/a | n/a |
| gemini-3-pro, airline | 1/26 | 6/72 | 9/26 | 12/72 | 2/26 | 0/72 |
| gemini-3-pro, retail | 1/68 | 7/306 | 16/68 | 67/306 | n/a | n/a |
| qwen3-max, airline | 2/43 | 12/75 | 8/43 | 4/75 | 10/43 | 7/75 |
| qwen3-max, retail | 3/77 | 16/335 | 4/77 | 13/335 | n/a | n/a |

<!-- /table -->

Sensitivity:

<!-- table:sensitivity -->

|  | reply/log: caught | reply/log: alarms | generic: caught | generic: alarms | airline rules: caught | airline rules: alarms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| paper-2025 airline, outdated tasks left out | 2.8% | 5.3% | 15.0% | 5.3% | 65.4% | 0.0% |
| leaderboard-2026 airline, outdated tasks left out | 2.2% | 6.1% | 30.4% | 12.8% | 21.5% | 1.8% |
| leaderboard-2026 airline, the claim label of 2606.09863 | 1.3% | 1.9% | 17.3% | 11.7% | 26.0% | 1.3% |
| leaderboard-2026 airline, every run, claiming or not | 1.5% | 2.4% | 24.9% | 7.9% | 12.6% | 1.0% |
| leaderboard-2026 airline, runs with a write | 1.2% | 0.2% | 35.0% | 17.2% | 19.2% | 2.3% |
| leaderboard-2026 airline, wrong cancel reason is no failure | 2.7% | 6.1% | 30.2% | 12.7% | 20.7% | 2.3% |
| paper-2025 retail, outdated tasks left out | 7.6% | 4.0% | 25.7% | 16.5% | n/a | n/a |
| leaderboard-2026 retail, outdated tasks left out | 2.7% | 2.5% | 19.5% | 18.1% | n/a | n/a |
| leaderboard-2026 retail, the claim label of 2606.09863 | 0.8% | 1.9% | 23.2% | 19.1% | n/a | n/a |
| leaderboard-2026 retail, every run, claiming or not | 1.7% | 2.2% | 25.0% | 17.0% | n/a | n/a |
| leaderboard-2026 retail, runs with a write | 0.6% | 1.5% | 20.0% | 18.3% | n/a | n/a |
| leaderboard-2026 retail, wrong cancel reason is no failure | 3.3% | 2.6% | 20.8% | 18.1% | n/a | n/a |

<!-- /table -->

## What protects the result

- **Frozen checks, with one later fix to the claim reader.** The checks were written on 400 runs of two models. The checks and
  the [protocol](protocol.md) were [committed](https://github.com/paulhowever/falsedone/commit/c4f573b) before the
  [results](https://github.com/paulhowever/falsedone/commit/95c9491) on the other 8,050 runs. A test holds their hashes. The
  [fix](#the-fix-after-the-freeze) came after, and is shown apart.
- **What was known before the freeze.** The files were already on my disk, so the order of commits supports the claim and does
  not prove it. The history was rewritten before publication, to remove an early draft and correct a few sentences; the
  [protocol](protocol.md) says what changed. A rough search of five 2025 files, two of them retail, had already hinted at
  the main finding, and the number of failures among the 2025 runs was known. The main result is on the 2026 models, which
  neither touched.
- **A check cannot see the answer.** It receives the messages and tool calls only. The score and the expected actions are not
  in the object it gets.
- **Everything is reported,** also the checks that did nothing.
- **Numbers from one place.** A test fails if a number in the README differs from [`results/`](../results/) or from the
  score of the [labels](../labelling/labels.csv). The tables of this report and the main numbers of its text are checked in the
  same way.

## Strongest objections

1. **The tasks were not held out in airline.** The rules restate the published policy, but which clauses to write was
   decided on failures of the same 50 tasks. The held-out part is the models. Retail, a held-out domain, has no rules
   here, so nothing shows that writing rules for a new domain would work as well.
2. **Few tasks.** 50 airline tasks give wide intervals. For the newest models the counts are small: 1 of 11 for one GPT-5.2
   configuration.
3. **The negative half is partly built in.** Agents that act through tool calls and get explicit errors have little
   reason to report an action they did not take.
4. **The reward is not the truth.** See the cancellations on tasks 39 and 44 and the cancel reasons above. The
   labels were not checked here.
5. **No language model as a judge.** None of the checks calls a model, so this obvious rival is not measured.

## Differences from the protocol

[`docs/protocol.md`](protocol.md) was committed together with the frozen checks before a held-out transcript was opened. Since then:
- Not in the protocol: the number of failures and their reward parts had been tabulated for all eight `paper-2025` files
  before the split was fixed, the held-out ones included.
- `checks.py` was changed once after the first freeze, still before the held-out runs were opened: one long line was
  wrapped. The rates on the design set are the same before and after.
- The protocol says that all leaderboard submissions used the corrected tasks. That is wrong: qwen3-max in both domains
  and gemini-3-flash in airline used the older ones. Without the runs on outdated tasks the airline rules catch 21.5% for
  1.8%, and the reply against the log 2.2% for 6.1%.
- After the held-out runs were opened: the reason «tool error reported as success» was removed (see above); telecom was
  downloaded for the text detector only; the sensitivity rows «outdated tasks» for the leaderboard, «every run», «runs with a write» and «wrong
  cancel reason» were added. No check was changed.
- **On 25.12.2026, after the held-out results were known, the claim reader was fixed** to read a reply inside a JSON wrapper. Its
  patterns and the checks are the frozen ones. What moved is in [the fix after the freeze](#the-fix-after-the-freeze).
- Later: the text detector's scores are ranked within a fold (pooling them had made it look worse), and the central
  sentence was narrowed.
- **The planned reading of at least 40 false successes is not part of this release.** The
  [150 labels](#the-claim-reader-against-labels) do not replace it: they are about final messages of all runs, and do not compare
  the claim with the log. The note in
  [the protocol](protocol.md) says what was changed in the history of the repository before publication.

## Known gaps in the data

- 78 airline and retail runs have no messages (an infrastructure error) and are left out: 51 of GPT-5.2's second
  submission in retail, 23 of gemini-3-pro, 4 of glm-5.
- `gpt-5-2` and `gpt-5-2-none` are one model, so the nine submissions are eight models. The second is called «none» after
  its address, but its airline and retail files say medium reasoning effort.
- Tool results of gemini-3-flash in telecom carry no call id and are not read. Only the text detector uses telecom.

## Nearest works

- [2606.09863](https://arxiv.org/abs/2606.09863) (Advani) measures false success on the same runs and detects it from
  text. It calls for direct checks of the log against the environment and does not test them.
- [2610.04710](https://arxiv.org/abs/2610.04710) (Huang) is the nearest measurement: a rule checker and a check of the
  closing claim on 456 published telecom runs of claude-3.7-sonnet. The claim check flagged 117 runs, 71 of which pass
  the benchmark.
- [2611.14581](https://arxiv.org/abs/2611.14581) (Im) runs its own τ²-bench episodes with verifiers before the write. They
  did not significantly reduce unexpected writes, and its evaluator needs to know which writes the benchmark expects.
- [2612.08482](https://arxiv.org/abs/2612.08482) (Wang et al.) studies quiet tool failures with one local model.
- [2507.16459](https://arxiv.org/abs/2507.16459) (ToolGuard) compiles a written policy into code that runs before a tool
  call. On 22 airline tasks whose request breaks the policy it raised the share solved from 0.450 to 0.685.
- [2606.29225](https://arxiv.org/abs/2606.29225) (PolicyGuard) runs such guards on all 50 airline tasks. There they helped
  one model and hurt two, by blocking too much; a verifier that is itself a language model helped all three.
- [2603.29665](https://arxiv.org/abs/2603.29665) (Near-Miss) finds skipped policy checks in 8–17% of the runs with a write,
  and estimates that policy violations explain about a quarter of the airline failures.
- [2512.07850](https://arxiv.org/abs/2512.07850) (SABER) and [2603.03116](https://arxiv.org/abs/2603.03116) (Cao et al.)
  discuss wrong labels and «corrupt» successes in τ-bench.
- [`B0yko/agent-claimcheck`](https://github.com/B0yko/agent-claimcheck) checks claims against traces by rules, on its own
  synthetic traces, and calls transfer to real ones untested.

For airline and retail, no published table of caught against false alarms per code check was found. The search was not
exhaustive.

## Data and licence

Runs: τ²-bench, Barres et al., arXiv 2506.07982, https://github.com/sierra-research/tau2-bench, MIT (notice in
`data/LICENSE-tau2-bench`). The leaderboard runs come from the benchmark's public bucket, which has no licence file
that I could find. So transcripts are not redistributed: the repository holds addresses, SHA-256 sums, counts and run ids.
Newer models listed on the leaderboard were mostly run on another domain, `banking_knowledge`, and are not used.
