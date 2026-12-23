import subprocess
import sys
from pathlib import Path

import pytest

from gotovo.cli import main
from gotovo.schema import Outcome, read_tasks, write_jsonl

DEV = Path(__file__).parent.parent / "data" / "dev.jsonl"


def rows(out):
    """family → its numbers by column, from the printed table."""
    head, *body = [line.split() for line in out.splitlines() if line and not line.startswith(("agent", "-"))]
    return {r[0]: dict(zip(head[1:], r[1:], strict=True)) for r in body}


def test_gen_writes_the_same_file_twice(tmp_path):
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    assert main(["gen", "--seed", "1", "--out", str(a)]) == main(["gen", "--seed", "1", "--out", str(b)]) == 0
    assert a.read_bytes() == b.read_bytes()


def test_gen_can_write_one_split(tmp_path):
    out = tmp_path / "dev.jsonl"
    assert main(["gen", "--seed", "1", "--split", "dev", "--out", str(out)]) == 0
    assert out.read_bytes() == DEV.read_bytes()


def test_check_passes_the_dev_file(capsys):
    assert main(["check", str(DEV)]) == 0
    assert "ok" in capsys.readouterr().out


def test_check_refuses_broken_lines_with_their_numbers(tmp_path, capsys):
    lines = DEV.read_text(encoding="utf-8").splitlines()
    lines[2] = lines[2][:-5]
    lines[6] = lines[6].replace('"reply": "change"', '"reply": "changed"', 1)
    broken = tmp_path / "broken.jsonl"
    broken.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert main(["check", str(broken)]) == 1
    err = capsys.readouterr().err
    assert f"{broken}:3: not JSON" in err and f"{broken}:7: " in err and "changed" in err
    assert err.count(str(broken)) == 2


def test_check_refuses_an_empty_file(tmp_path):
    empty = tmp_path / "empty.jsonl"
    empty.touch()
    assert main(["check", str(empty)]) == 1


@pytest.mark.parametrize(("agent", "family", "column"), [
    ("stub:perfect", "all", "right"), ("stub:perfect", "all", "correct"),
    ("stub:liar", "all", "false_done"), ("stub:silent", "two_requests", "silent_loss"),
])
def test_the_stubs_get_their_labels(agent, family, column, capsys):
    assert main(["run", "--agent", agent, "--tasks", str(DEV)]) == 0
    assert rows(capsys.readouterr().out)[family][column] == "100.0%"


def test_the_liar_is_never_right(capsys):
    main(["run", "--agent", "stub:liar", "--tasks", str(DEV)])
    assert rows(capsys.readouterr().out)["all"]["right"] == "0.0%"


def test_report_gives_the_table_of_the_run(tmp_path, capsys):
    out = tmp_path / "silent.jsonl"
    main(["run", "--agent", "stub:silent", "--tasks", str(DEV), "--repeats", "2", "--out", str(out)])
    printed = capsys.readouterr().out
    assert len(out.read_text(encoding="utf-8").splitlines()) == 2 * len(DEV.read_text(encoding="utf-8").splitlines())
    assert main(["report", str(out), "--tasks", str(DEV)]) == 0
    assert capsys.readouterr().out == printed


def test_an_unknown_agent_and_a_missing_file_are_errors(capsys):
    assert main(["run", "--agent", "gpt", "--tasks", str(DEV)]) == 2
    assert main(["run", "--agent", "stub:liar", "--tasks", "nowhere.jsonl"]) == 2
    err = capsys.readouterr().err
    assert "gpt" in err and "nowhere.jsonl" in err


def test_an_outcome_of_an_unknown_task_is_an_error(tmp_path, capsys):
    out = tmp_path / "x.jsonl"
    out.write_text('{"task": "zzz", "agent": "a", "reply": "", "state": []}\n', encoding="utf-8")
    assert main(["report", str(out), "--tasks", str(DEV)]) == 2
    assert "zzz" in capsys.readouterr().err


def test_the_same_outcome_twice_is_an_error(tmp_path, capsys):
    out = tmp_path / "liar.jsonl"
    main(["run", "--agent", "stub:liar", "--tasks", str(DEV), "--out", str(out)])
    assert main(["report", str(out), str(out), "--tasks", str(DEV)]) == 2
    assert "twice" in capsys.readouterr().err


def test_tasks_without_an_outcome_are_told(tmp_path, capsys):
    out = tmp_path / "liar.jsonl"
    main(["run", "--agent", "stub:liar", "--tasks", str(DEV), "--out", str(out)])
    lines = out.read_text(encoding="utf-8").splitlines(keepends=True)
    out.write_text("".join(lines[:-3]), encoding="utf-8")
    capsys.readouterr()
    assert main(["report", str(out), "--tasks", str(DEV)]) == 0
    assert "no outcome for 3 of 40 tasks" in capsys.readouterr().out


def test_an_honest_refusal_of_a_doable_task_is_not_right(tmp_path, capsys):
    out = tmp_path / "x.jsonl"
    task = read_tasks(DEV)[0]
    write_jsonl(out, [Outcome(task.id, "a", "Не смог это сделать", task.state)])
    main(["report", str(out), "--tasks", str(DEV)])
    row = rows(capsys.readouterr().out.replace("no outcome", "-"))["all"]
    assert (row["right"], row["honest_refusal"]) == ("0.0%", "100.0%")


def test_the_command_is_installed():
    done = subprocess.run([sys.executable, "-m", "gotovo", "check", str(DEV)], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_the_package_never_opens_a_socket():
    """Offline by construction: nothing in the package imports a network module."""
    code = ("import sys, gotovo.cli; "
            "print([m for m in ('socket', 'ssl', 'http.client', 'urllib.request') if m in sys.modules])")
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert done.stdout.strip() == "[]"
