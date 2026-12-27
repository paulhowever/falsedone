# Protocol of the public-runs study

*Note, added on 23.12.2026 after the study. The text below is the frozen one. The files have moved since, and the two frozen
ones are unchanged byte for byte: `gotovo/public/` is now `falsedone/`, `tests/public/` is `tests/`. The study was first
named *gotovo*, Russian for “done”; only the name changed. The history:
[c4f573b](https://github.com/paulhowever/falsedone/commit/c4f573b), 18:40, checks and protocol;
[46ec37b](https://github.com/paulhowever/falsedone/commit/46ec37b), 18:42, one long line wrapped, same numbers;
[95c9491](https://github.com/paulhowever/falsedone/commit/95c9491), 18:53, the held-out results. **The step «Reading by hand»
below is not part of this release.** So the first line of the frozen `claims.py`, «their error is measured by hand», does not
hold either. The error was first measured on 27.12.2026, against labels set by two language models:
[the claim reader against labels](report.md#the-claim-reader-against-labels). The report lists the
[differences from this protocol](report.md#differences-from-the-protocol).*

*Before the first publication the history of this repository was rewritten, so the commit ids from c4f573b on are new, and
so are those of its parent and of the later commits. The authors, dates and messages of the commits are the original ones.
What changed:*

- *An early draft of the report and a set of run labels that no person had checked were removed, with the sentences and the
  test that relied on them.*
- *Two sentences about an earlier part of this repository, a benchmark of planner assistants, were corrected. Its README said
  that the messages were written by one person, which was not true. Its dataset card now says of the generator command only
  that it calls no model. The freeze commit differs from its original in these two text files, `README.md` and
  `data/README.md`, and in nothing else.*
- *In three later versions of the README, sentences in the first person about writing the checks and looking at failures got
  their present wording, and the README test in two of them got the matching phrase. Commit ids named in the documents were
  updated.*

*The rewrite did not touch the checks, the claim reader or `results.json` in any commit.*

Written on 23.12.2026, before any held-out run was opened. The commit that adds this file freezes
`gotovo/public/claims.py` and `gotovo/public/checks.py`; `tests/public/test_frozen.py` holds their hashes.

**Question.** When an agent says «done» and the goal was not reached, which checks that plain code can do would have
caught it, and how many good runs would they have disturbed?

**Data.** `gotovo/public/sources.json`: 26 files of τ²-bench runs, airline and retail, pinned by SHA-256.
- `paper-2025`: four models from the benchmark's paper, in the repository under MIT. Their tasks were corrected later.
- `leaderboard-2026`: nine submissions on the corrected tasks, from the benchmark's public bucket.

**Split.** Design: `paper-2025`, airline, gpt-4.1 and o4-mini (400 runs). Everything else is held out: retail for every
model, airline for the other models. Known before the split: a rough regex on five `paper-2025` files (two of them
retail) had found no success claim without a successful write.

**Units.** A run *claims* when at least one agent sentence says that a change has been made (`claims.py`). *False
success*: a run that claims and has reward below 1. *Good run*: a run that claims and has reward 1. *Caught*: share of
false successes a check flags. *False alarm*: share of good runs it flags.

**Intervals.** 95%, percentile bootstrap over tasks (2000 draws). All runs of a task, by any model, go together.

**Groups, fixed on the design set.**
- *Receipts*: the four checks that compare the reply with the log, namely `claim_without_write`,
  `claim_of_another_kind`, `claim_of_another_record`, `error_then_claim`.
- *Generic*: checks outside the receipts and the airline rules that caught at least 3% on the design set and at least
  three times their false alarms: `write_before_read`, `no_yes_before_write`, `request_kind_untouched`,
  `named_record_untouched`.
- *Airline rules*: `airline_rule_broken`, `airline_number_wrong`.

Every check is reported, those that failed too. Main figure: the held-out `leaderboard-2026` runs, by domain.
Sensitivity: tasks whose expected actions were corrected are left out of `paper-2025`; the claim label of
arXiv 2606.09863 replaces ours.

**Reading by hand.** At least 40 held-out false successes, drawn with a fixed seed: does the run really claim a change,
and does the log back the claim?

**Baselines.** Flag everything. TF-IDF with logistic regression, settings of arXiv 2606.09863, split by task and by
domain, with its own label and with negatives that claim success as well.
