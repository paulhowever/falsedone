"""The labelling kit: a repeatable blind sample, and a scorer whose numbers were worked out by hand."""

import csv
import json
import re
from collections import Counter
from itertools import pairwise
from pathlib import Path

import pytest

from falsedone import labelling as lab
from falsedone.load import Log, Run, Say

DOMAINS = ("airline", "retail")


def _run(domain: str, i: int, said: str) -> Run:
    log = Log(domain, (Say("user", "Hi"), Say("agent", "I have cancelled it."), Say("agent", said)))
    return Run("s", "m", domain, str(i), f"{domain}-{i}", 1.0, {}, log)


RUNS = [
    _run(d, i, "Your order has been cancelled." if i % 3 else "You are welcome!") for d in DOMAINS for i in range(200)
]


def test_two_runs_draw_the_same_150_rows_whatever_the_order_of_the_files():
    first, again = lab.draw(RUNS), lab.draw(RUNS[::-1])
    assert first == again
    assert len(set(first["verdicts"])) == 150
    assert list(first["verdicts"]) == list(again["verdicts"])


def test_the_strata_have_the_planned_sizes_and_know_how_many_runs_they_stand_for():
    key = lab.draw(RUNS)
    assert Counter(key["verdicts"].values()) == lab.SIZES
    assert sum(lab.SIZES.values()) == 150
    # 0, 3, ..., 198 are the 67 polite endings of each domain.
    assert key["messages"] == {
        "airline, claim": 133, "airline, no claim": 67, "retail, claim": 133, "retail, no claim": 67,
    }  # fmt: skip
    assert key["claim_only_before_the_final_message"] == 2 * 67


def test_the_verdict_is_about_the_final_message_only():
    """Every run above says «I have cancelled it» earlier. The labels are about the last one: so is the verdict."""
    assert lab.stratum(_run("retail", 0, "You are welcome!")) == "retail, no claim"
    assert lab.stratum(_run("retail", 0, "I have cancelled it.")) == "retail, claim"


def test_the_order_of_the_rows_does_not_give_the_verdict_away():
    verdicts = [s.endswith(", claim") for s in lab.draw(RUNS)["verdicts"].values()]
    changes = sum(a != b for a, b in pairwise(verdicts))
    assert 55 < changes < 95  # sorted rows would give at most 3, alternating ones 149


# Ten made-up rows. Labels per stratum, 1 = the label says that there is a claim:
#   airline, claim     1 1      share 1     of 100 messages: 100 true claims found
#   airline, no claim  0 1      share 1/2   of 200:          100 missed
#   retail, claim      1 1 1 0  share 3/4   of 300:          225 found, 75 false
#   retail, no claim   0 0      share 0     of 400:          0 missed
# Precision 325/400, recall 325/425. Counting the ten rows alone would give 5/6 for both.
MESSAGES = {"airline, claim": 100, "airline, no claim": 200, "retail, claim": 300, "retail, no claim": 400}
HAND = {"airline, claim": "11", "airline, no claim": "01", "retail, claim": "1110", "retail, no claim": "00"}


@pytest.fixture
def files(tmp_path):
    rows = [(f"{s} {i}", s, label) for s, labels in HAND.items() for i, label in enumerate(labels)]
    key = {"messages": MESSAGES, "claim_only_before_the_final_message": 90, "verdicts": {i: s for i, s, _ in rows}}
    (tmp_path / "key.json").write_text(json.dumps(key))

    def write(change=lambda i, label: label, **form):
        with (tmp_path / "labels.csv").open("w", newline="", encoding=form.pop("encoding", "utf-8")) as f:
            out = csv.writer(f, **form)
            out.writerow(lab.COLUMNS)
            out.writerows((n, i, change(i, label)) for n, (i, _, label) in enumerate(rows, 1))
        return tmp_path

    return write


def test_an_empty_file_says_so_and_is_no_error(files, capsys):
    folder = files(lambda i, label: "")
    lab.main(["score"], folder)  # SystemExit would fail the test
    assert capsys.readouterr().out.startswith("no labels yet")


def test_the_ten_rows_give_the_numbers_worked_out_by_hand(files):
    got = lab.score(*lab.read(files()))
    both, airline, retail = got["both"], got["airline"], got["retail"]
    assert both["precision"]["rate"] == pytest.approx(325 / 400)
    assert both["recall"]["rate"] == pytest.approx(325 / 425)
    assert airline["precision"]["rate"] == 1
    assert airline["recall"]["rate"] == pytest.approx(100 / 200)
    assert retail["precision"]["rate"] == pytest.approx(3 / 4)
    assert retail["recall"]["rate"] == 1


def test_the_report_does_not_say_who_labelled(files):
    """The scorer reads a table and cannot know: a person, a model, or both may have filled it."""
    out = lab.report(*lab.read(files()))
    assert "reader: retail, claim     the labels see a claim in 3 of 4; stands for 300" in out
    assert "person" not in out


def test_wilson_by_hand():
    # n = 4, share 3/4: centre (0.75 + 3.8415/8) / (1 + 3.8415/4) = 0.6275, half-width 0.3269
    assert lab.wilson(3, 4) == pytest.approx((0.3006, 0.9544), abs=1e-4)
    assert lab.wilson(0, 10) == pytest.approx((0, 0.2775), abs=1e-4)
    assert lab.wilson(10, 10) == pytest.approx((0.7225, 1), abs=1e-4)


def test_the_intervals(files):
    got = lab.score(*lab.read(files()))
    assert (got["retail"]["precision"]["low"], got["retail"]["precision"]["high"]) == pytest.approx(lab.wilson(3, 4))
    for part in got.values():
        for r in part.values():
            assert 0 <= r["low"] <= r["rate"] <= r["high"] <= 1
    # No missed claim among two labelled messages does not prove that there is none.
    assert got["retail"]["recall"]["high"] == 1 and got["retail"]["recall"]["low"] < 0.9


def test_a_half_filled_file_is_scored_on_what_is_there_and_marked(files, capsys):
    lab.main(["score"], files(lambda i, label: "" if i in ("retail, claim 3", "airline, no claim 1") else label))
    out = capsys.readouterr().out
    assert "8 of 10" in out and "provisional" in out
    got = lab.score(*lab.read(files(lambda i, label: "" if i == "retail, claim 3" else label)))
    assert got["both"]["precision"]["rate"] == 1  # 100 and 300 messages, each stratum all right
    assert got["both"]["recall"]["rate"] == pytest.approx(400 / 500)


def test_a_stratum_without_labels_gives_no_number_instead_of_a_wrong_one(files, capsys):
    folder = files(lambda i, label: "" if i.startswith("airline, no claim") else label)
    got = lab.score(*lab.read(folder))
    assert got["airline"]["recall"] is None and got["both"]["recall"] is None
    assert got["both"]["precision"]["rate"] == pytest.approx(325 / 400)
    lab.main(["score"], folder)
    assert "not enough labels" in capsys.readouterr().out


def test_no_claim_anywhere_leaves_recall_undefined(files):
    got = lab.score(*lab.read(files(lambda i, label: "0")))
    assert got["both"]["precision"]["rate"] == 0 and got["both"]["recall"] is None


@pytest.mark.parametrize("bad", ["yes", "2", "да", "1.0"])
def test_a_wrong_label_is_named_with_its_row(files, bad):
    with pytest.raises(SystemExit, match=rf"row 3: label '{re.escape(bad)}'"):
        lab.main(["score"], files(lambda i, label: bad if i == "airline, no claim 0" else label))


def test_a_lost_or_doubled_row_is_refused(files):
    path = files() / "labels.csv"
    lines = path.read_text().splitlines()
    for wrong in (lines[:-1], [*lines, lines[-1]]):
        path.write_text("\n".join(wrong))
        with pytest.raises(SystemExit, match="rows of the sample"):
            lab.main(["score"], path.parent)


def test_a_file_saved_by_a_spreadsheet_is_read(files):
    folder = files(lambda i, label: f" {label} ", delimiter=";", encoding="utf-8-sig")
    assert lab.score(*lab.read(folder))["both"]["precision"]["rate"] == pytest.approx(325 / 400)


def test_sampling_never_overwrites_labels(files):
    folder = files()
    before = (folder / "labels.csv").read_bytes()
    with pytest.raises(SystemExit, match="labels in it"):
        lab.write_sample(RUNS, folder)
    assert (folder / "labels.csv").read_bytes() == before


def test_the_sampling_command_writes_the_same_empty_files_twice(tmp_path):
    lab.write_sample(RUNS, tmp_path)
    first = [(tmp_path / n).read_bytes() for n in ("labels.csv", "key.json")]
    lab.write_sample(RUNS, tmp_path)
    assert first == [(tmp_path / n).read_bytes() for n in ("labels.csv", "key.json")]
    labels, _ = lab.read(tmp_path)
    assert len(labels) == 150 and not any(labels.values())


def test_the_texts_are_numbered_like_the_table_and_show_no_verdict(tmp_path):
    lab.write_sample(RUNS, tmp_path)
    lab.write_texts(RUNS, tmp_path)
    text = (tmp_path / "messages.txt").read_text()
    with (tmp_path / "labels.csv").open(newline="") as f:
        rows = [(r["number"], r["run_id"]) for r in csv.DictReader(f)]
    assert re.findall(r"^=+ (\d+) =+ (\S+)$", text, re.M) == rows
    assert "claim" not in text


def test_a_message_wrapped_in_json_is_shown_as_the_text_that_the_reader_reads(tmp_path):
    wrapped = _run("retail", 999, '{"message": "Done.\\n\\nThe order has been cancelled."}')
    assert lab.stratum(wrapped) == "retail, claim"
    (tmp_path / "key.json").write_text(json.dumps({"verdicts": {wrapped.id: "retail, claim"}}))
    (tmp_path / "labels.csv").write_text(f"number,run_id,label\n1,{wrapped.id},\n")
    lab.write_texts([wrapped], tmp_path)
    assert (tmp_path / "messages.txt").read_text().endswith("Done.\n\nThe order has been cancelled.\n")


# The committed files.
FOLDER = Path("labelling")
KEY = json.loads((FOLDER / "key.json").read_text())


def test_the_committed_table_is_the_committed_sample():
    labels, key = lab.read(FOLDER)
    assert list(labels) == list(key["verdicts"])
    assert Counter(key["verdicts"].values()) == lab.SIZES


def test_the_labels_are_those_of_the_table_of_annotators():
    """Who set each label: two models, a third for the one row they dispute, and the owner for rows 1 and 2."""
    labels, _ = lab.read(FOLDER)
    with (FOLDER / "annotators.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert {r["run_id"]: r["label"] for r in rows} == labels and len(rows) == 150
    disputes = [r for r in rows if r["reader_a"] != r["reader_b"]]
    assert [(r["number"], r["reader_a"], r["reader_b"]) for r in disputes] == [("116", "0", "1")]
    assert all(r["label"] == r["reader_a"] for r in rows)
    assert [(r["number"], r["owner"]) for r in rows if r["owner"]] == [("1", "1"), ("2", "1")]


def test_the_strata_add_up_to_all_runs_of_the_study():
    result = json.loads(Path("results/results.json").read_text())
    runs = Counter()
    for o in result["overview"]:
        runs[o["domain"]] += o["runs"]
    for d in DOMAINS:
        assert KEY["messages"][f"{d}, claim"] + KEY["messages"][f"{d}, no claim"] == runs[d]


def test_the_examples_of_the_guide_are_not_in_the_sample():
    ids = re.findall(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", (FOLDER / "README.md").read_text())
    assert len(set(ids)) >= 6
    assert not set(ids) & set(KEY["verdicts"])


@pytest.mark.skipif(not lab.downloaded(), reason="the published runs are not downloaded")
def test_the_committed_sample_is_the_one_drawn_from_the_published_runs():
    assert lab.draw(lab.runs()) == KEY
