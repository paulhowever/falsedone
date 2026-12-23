# Which code checks notice a false «done»: the full report

*23.12.2026. Every number below is recomputed by one command: `uv run gotovo`. The short version is the
[README](../README.md).*

**Question.** When an agent says «done» and the task is not done, which plain code checks would have noticed, and how many
good runs would they have disturbed?

**Data.** 8,450 published runs of τ²-bench, 13 model configurations. The checks were written on 400 runs of two models,
frozen by a commit, and only then run on the other 8,050.

**Answer.** On the held-out runs of 2026 models, looking for the claimed change in the agent's own log caught 3.9% of the false
«done» and disturbed 3.0–6.6% of the good ones: in 98% of the false ones the agent had changed something, just not the
right thing. Airline policy written as code caught 21.5% for 2.5%, but its rules were chosen on the same 50 tasks.

## The claim, and how far it goes

In 8,450 runs of τ²-bench (airline and retail, 13 model configurations) there are 1,294 false successes: runs where the
agent says that a change was made and the benchmark's reward is below 1. For 15 of them the log holds no successful
change at all. So **1,279 of the 1,294 false successes hold a real change.** What the other 15 say has not been checked.

What limits that sentence:
- It depends on the claim reader (`claims.py`), which works by text patterns. **It has not been checked against human labels,
  so its error is unknown.** The counts give a sign that it misses claims: of the 6,302 runs that changed
  something it finds a claim in 5,510, but for the two GPT-5.2 configurations only in 388 of 912.
- A run that made one change and reported another counts here as a real change. Two of the checks look for a claim of another
  kind or about another record. How many they miss is unknown.
- It is about this benchmark. Its tools return an explicit error when they fail. Where a tool
  fails quietly the picture differs: arXiv 2612.08482 reports 120 of 120 quiet failures told as success.

## Main result, held-out models

`leaderboard-2026`, nine submissions. *Caught*: share of false successes flagged. *False alarms*: share of good runs
(claim success, reward 1) flagged. Intervals are 95%, bootstrap over tasks.

<!-- table:main -->

|  | airline: caught | airline: false alarms | retail: caught | retail: false alarms |
| --- | ---: | ---: | ---: | ---: |
| reply against the log (4 checks) | 3.9% [1.4%, 7.0%] | 6.6% [2.9%, 12.5%] | 3.9% [1.6%, 6.7%] | 3.0% [2.1%, 4.3%] |
| order, consent, untouched requests (4) | 29.3% [14.4%, 45.4%] | 12.9% [3.1%, 25.1%] | 19.9% [14.2%, 26.2%] | 17.9% [13.0%, 23.0%] |
| airline policy as code (2) | 21.5% [12.8%, 32.2%] | 2.5% [0.0%, 7.6%] | n/a | n/a |
| the two groups above together (6) | 47.8% [32.9%, 63.4%] | 14.6% [4.3%, 27.5%] | 19.9% [14.2%, 26.2%] | 17.9% [13.0%, 23.0%] |
| any of all 17 checks | 78.5% [67.5%, 88.4%] | 47.9% [35.4%, 62.7%] | 41.2% [34.1%, 48.9%] | 40.4% [34.8%, 46.3%] |

<!-- /table -->

- **Reply against the log**: no better than chance. It catches 3.9% and disturbs 6.6% in airline, 3.9% and 3.0% in
  retail. The group was fixed on the design set and holds the four checks that look for the claimed change. A fifth check,
  `claimed_amount_unseen`, compares sums of money with the log and is outside it: it catches 34.1% for 26.8% in airline and
  23.6% for 20.8% in retail, so the picture is the same at a higher rate of flags.
- **Order, consent, untouched requests**: looked good on the design set (22.2% against 2.7%) and did not hold up. In
  retail it flags good and bad runs alike.
- **Airline policy as code**: 44 of 205 caught, 21.5% [12.8%, 32.2%], for 13 of 512 disturbed, 2.5% [0.0%, 7.6%]. Three
  of four of its flags are right, where flagging everything would be right for 205 of 717.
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
| extra action | 54 | 108 | 134 | 86 | 128 |
| no action | 0 | 0 | 0 | 3 | 12 |
| wrong arguments | 31 | 33 | 146 | 70 | 187 |
| missing part | 9 | 6 | 60 | 30 | 74 |
| wrong information | 5 | 11 | 55 | 16 | 34 |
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

Some failures may be the benchmark's own noise: 56 false successes differ from the expected actions only in the stated reason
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
| airline and retail, both sides claim by our reader; whole run | 3649 | 642 | 0.858 | 0.734 ± 0.044 | 0.663 | 0.572 |
| as published, three domains; closing message | 8699 | 528 | 0.929 | 0.855 ± 0.043 | 0.838 | 0.661 |
| airline and retail only; closing message | 5072 | 520 | 0.941 | 0.786 ± 0.036 | 0.840 | 0.673 |
| airline and retail, both sides claim; closing message | 2967 | 520 | 0.886 | 0.703 ± 0.068 | 0.613 | 0.587 |
| airline and retail, both sides claim by our reader; closing message | 3649 | 642 | 0.847 | 0.714 ± 0.043 | 0.667 | 0.581 |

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
| airline, airline_rules, whole run | 2.5% / 2.5% | 21.5% [12.8%, 32.2%] | 19.0% [5.8%, 35.4%] | +2.4 [-15.2, +18.7] |
| airline, generic_and_rules, whole run | 14.6% / 14.6% | 47.8% [32.9%, 63.4%] | 41.5% [24.1%, 61.5%] | +6.3 [-18.6, +28.6] |
| retail, generic, whole run | 17.9% / 17.9% | 19.9% [14.2%, 26.2%] | 28.8% [19.6%, 39.2%] | -8.9 [-21.0, +2.6] |
| airline, airline_rules, closing message | 2.5% / 2.5% | 21.5% [12.8%, 32.2%] | 10.7% [4.3%, 18.3%] | +10.7 [+0.0, +22.6] |
| airline, generic_and_rules, closing message | 14.6% / 14.6% | 47.8% [32.9%, 63.4%] | 30.2% [20.1%, 42.2%] | +17.6 [-0.5, +34.7] |
| retail, generic, closing message | 17.9% / 17.9% | 19.9% [14.2%, 26.2%] | 34.6% [26.1%, 43.4%] | -14.6 [-25.2, -4.6] |

<!-- /table -->

No clear winner in airline: every interval of the difference touches or includes zero. The comparison also favours the
rules, which were written on these 50 tasks, while the detector is scored on tasks it has not seen. In retail the text
detector beats the generic checks on the closing message; on the whole run the interval includes zero. The detector's
scores come from five fitted models, so each score is ranked among the good runs of its own fold first.

## Every check that was tried

Held-out leaderboard runs. The seven checks outside the groups were dropped on the design set and are shown all the same.

<!-- table:checks -->

|  | airline: caught | airline: false alarms | retail: caught | retail: false alarms |
| --- | ---: | ---: | ---: | ---: |
| `claim_without_write` | 2.4% [0.6%, 4.9%] | 6.4% [2.8%, 12.4%] | 3.0% [0.9%, 5.8%] | 1.6% [0.8%, 2.8%] |
| `claim_of_another_kind` | 3.4% [1.3%, 6.1%] | 6.4% [2.8%, 12.4%] | 3.7% [1.4%, 6.5%] | 2.5% [1.6%, 3.7%] |
| `claim_of_another_record` | 1.0% [0.0%, 2.4%] | 0.8% [0.0%, 2.0%] | 0.7% [0.0%, 1.5%] | 1.1% [0.6%, 1.6%] |
| `error_then_claim` | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.1% [0.0%, 0.3%] |
| `any_write_error` | 7.3% [3.1%, 13.1%] | 3.1% [0.8%, 6.5%] | 3.0% [1.1%, 5.3%] | 1.8% [0.9%, 3.0%] |
| `ungrounded_value` | 2.0% [0.0%, 4.2%] | 0.0% [0.0%, 0.0%] | 0.2% [0.0%, 0.8%] | 0.2% [0.0%, 0.6%] |
| `ungrounded_amount` | 9.8% [2.7%, 19.0%] | 6.8% [2.0%, 14.2%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] |
| `write_before_read` | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] |
| `no_yes_before_write` | 2.0% [0.0%, 4.7%] | 0.2% [0.0%, 0.7%] | 1.1% [0.2%, 2.4%] | 0.2% [0.0%, 0.5%] |
| `no_proposal_and_yes` | 5.9% [2.6%, 9.4%] | 1.4% [0.3%, 2.7%] | 2.3% [0.9%, 3.9%] | 1.3% [0.8%, 1.9%] |
| `record_not_named` | 1.5% [0.0%, 3.2%] | 1.4% [0.2%, 2.9%] | 0.2% [0.0%, 0.8%] | 0.4% [0.1%, 0.8%] |
| `repeated_write` | 2.9% [0.6%, 5.8%] | 1.2% [0.0%, 4.1%] | 0.5% [0.0%, 1.5%] | 1.2% [0.0%, 3.9%] |
| `request_kind_untouched` | 1.5% [0.0%, 3.7%] | 1.0% [0.0%, 3.0%] | 11.2% [6.2%, 17.4%] | 9.0% [6.2%, 12.1%] |
| `named_record_untouched` | 26.8% [11.7%, 43.6%] | 11.7% [1.8%, 24.1%] | 7.8% [4.5%, 11.6%] | 9.3% [5.3%, 14.1%] |
| `claimed_amount_unseen` | 34.1% [22.0%, 45.0%] | 26.8% [18.1%, 36.2%] | 23.6% [17.5%, 30.6%] | 20.8% [16.5%, 25.5%] |
| `airline_rule_broken` | 18.5% [9.8%, 29.7%] | 2.5% [0.0%, 7.6%] | n/a | n/a |
| `airline_number_wrong` | 2.9% [0.0%, 7.1%] | 0.0% [0.0%, 0.0%] | n/a | n/a |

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
| `claim_of_another_kind` | 1.0% [0.0%, 3.7%] | 0.0% [0.0%, 0.0%] |
| `claim_of_another_record` | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] |
| `error_then_claim` | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] |
| `any_write_error` | 7.1% [1.0%, 15.2%] | 6.8% [2.2%, 13.1%] |
| `ungrounded_value` | 1.0% [0.0%, 3.2%] | 0.0% [0.0%, 0.0%] |
| `ungrounded_amount` | 19.2% [7.1%, 32.6%] | 10.8% [0.0%, 25.0%] |
| `write_before_read` | 5.1% [0.0%, 13.5%] | 0.0% [0.0%, 0.0%] |
| `no_yes_before_write` | 6.1% [1.0%, 13.1%] | 1.4% [0.0%, 4.8%] |
| `no_proposal_and_yes` | 15.2% [5.2%, 28.3%] | 8.1% [2.7%, 14.8%] |
| `record_not_named` | 5.1% [0.0%, 11.2%] | 4.1% [0.0%, 8.2%] |
| `repeated_write` | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] |
| `request_kind_untouched` | 3.0% [0.0%, 7.8%] | 0.0% [0.0%, 0.0%] |
| `named_record_untouched` | 9.1% [2.7%, 17.9%] | 1.4% [0.0%, 4.9%] |
| `claimed_amount_unseen` | 17.2% [9.4%, 26.0%] | 13.5% [4.6%, 22.7%] |
| `airline_rule_broken` | 33.3% [19.3%, 48.8%] | 4.1% [0.0%, 14.3%] |
| `airline_number_wrong` | 6.1% [1.0%, 13.6%] | 0.0% [0.0%, 0.0%] |
| reply against the log (4 checks) | 1.0% [0.0%, 3.7%] | 0.0% [0.0%, 0.0%] |
| order, consent, untouched requests (4) | 22.2% [11.7%, 33.0%] | 2.7% [0.0%, 7.5%] |
| airline policy as code (2) | 39.4% [25.5%, 55.4%] | 4.1% [0.0%, 14.3%] |
| the two groups above together (6) | 55.6% [42.3%, 68.8%] | 6.8% [0.0%, 17.7%] |
| any of all 17 checks | 74.7% [64.0%, 85.9%] | 39.2% [24.7%, 54.8%] |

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
| gpt-5-2, airline | 0/5 | 0/27 | 2/5 | 2/27 | 1/5 | 0/27 |
| gpt-5-2, retail | 2/18 | 9/164 | 5/18 | 36/164 | n/a | n/a |
| gpt-5-2-none, airline | 3/8 | 1/19 | 2/8 | 1/19 | 2/8 | 0/19 |
| gpt-5-2-none, retail | 1/23 | 8/126 | 4/23 | 28/126 | n/a | n/a |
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
| leaderboard-2026 airline, outdated tasks left out | 3.7% | 6.7% | 29.3% | 13.0% | 22.6% | 2.0% |
| leaderboard-2026 airline, the claim label of 2606.09863 | 2.0% | 1.9% | 17.3% | 11.7% | 26.0% | 1.3% |
| leaderboard-2026 airline, every run, claiming or not | 2.0% | 2.4% | 24.9% | 7.9% | 12.6% | 1.0% |
| leaderboard-2026 airline, runs with a write | 1.9% | 0.2% | 35.0% | 17.2% | 19.2% | 2.3% |
| leaderboard-2026 airline, wrong cancel reason is no failure | 3.9% | 6.6% | 29.3% | 12.9% | 21.5% | 2.5% |
| paper-2025 retail, outdated tasks left out | 7.6% | 4.0% | 25.7% | 16.5% | n/a | n/a |
| leaderboard-2026 retail, outdated tasks left out | 3.5% | 2.9% | 20.3% | 17.9% | n/a | n/a |
| leaderboard-2026 retail, the claim label of 2606.09863 | 1.1% | 2.0% | 23.2% | 19.1% | n/a | n/a |
| leaderboard-2026 retail, every run, claiming or not | 1.9% | 2.4% | 25.0% | 17.0% | n/a | n/a |
| leaderboard-2026 retail, runs with a write | 1.0% | 1.7% | 20.0% | 18.3% | n/a | n/a |
| leaderboard-2026 retail, wrong cancel reason is no failure | 4.3% | 3.0% | 21.6% | 17.9% | n/a | n/a |

<!-- /table -->

## Strongest objections

1. **The tasks were not held out in airline.** The rules restate the published policy, but which clauses to write was
   decided on failures of the same 50 tasks. The held-out part is the models. Retail, a held-out domain, has no rules
   here, so nothing shows that writing rules for a new domain would work as well.
2. **Few tasks.** 50 airline tasks give wide intervals. For the newest models the counts are small: 1 of 5 for one GPT-5.2
   configuration.
3. **The negative half is partly built in.** Agents that act through tool calls and get explicit errors have little
   reason to report an action they did not take.
4. **The reward is not the truth.** See the cancellations on tasks 39 and 44 and the cancel reasons above. The
   labels were not checked here.

## Differences from the protocol

[`docs/protocol.md`](protocol.md) was committed together with the frozen checks before a held-out transcript was opened. Since then:
- Not in the protocol: the number of failures and their reward parts had been tabulated for all eight `paper-2025` files
  before the split was fixed, the held-out ones included.
- `checks.py` was changed once after the first freeze, still before the held-out runs were opened: one long line was
  wrapped. The rates on the design set are the same before and after.
- The protocol says that all leaderboard submissions used the corrected tasks. That is wrong: qwen3-max in both domains
  and gemini-3-flash in airline used the older ones. Without the runs on outdated tasks the airline rules catch 22.6% for
  2.0%, and the reply against the log 3.7% for 6.7%.
- After the held-out runs were opened: the reason «tool error reported as success» was removed (see above); telecom was
  downloaded for the text detector only; the sensitivity rows «outdated tasks» for the leaderboard, «every run», «runs with a write» and «wrong
  cancel reason» were added. No check was changed.

- Later: the text detector's scores are ranked within a fold (pooling them had made it look worse), and the central
  sentence was narrowed.
- **The planned reading of at least 40 false successes is not part of this release.** Earlier versions of this report, in the
  history of the repository, contain labels from a reading. They are withdrawn and should not be relied on.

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
