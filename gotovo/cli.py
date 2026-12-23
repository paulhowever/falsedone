"""The command line: gen, check, run, report. Exit code 1 is a bad data file, 2 a bad call."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gotovo.agents import load
from gotovo.agents.base import play
from gotovo.check import problems
from gotovo.gen import PER_FAMILY, generate
from gotovo.report import table
from gotovo.schema import SPLITS, read_outcomes, read_tasks, scan_tasks, write_jsonl


def _gen(args: argparse.Namespace) -> int:
    tasks = [t for t in generate(args.seed, args.per_family) if args.split in (None, t.split)]
    write_jsonl(args.out, tasks)
    print(f"{args.out}: {len(tasks)} tasks")
    return 0


def _check(args: argparse.Namespace) -> int:
    good, bad = scan_tasks(args.file)
    bad += [(line, problem) for line, task in good for problem in problems(task)]
    if not good and not bad:
        bad.append((1, "no tasks"))
    for line, problem in sorted(bad):
        print(f"{args.file}:{line}: {problem}", file=sys.stderr)
    if bad:
        return 1
    print(f"{args.file}: {len(good)} tasks, ok")
    return 0


def _run(args: argparse.Namespace) -> int:
    agent, tasks = load(args.agent), read_tasks(args.tasks)
    outcomes = [play(agent, task, repeat) for repeat in range(args.repeats) for task in tasks]
    if args.out:
        write_jsonl(args.out, outcomes)
    print(table(tasks, outcomes))
    return 0


def _report(args: argparse.Namespace) -> int:
    outcomes = [o for path in args.outcomes for o in read_outcomes(path)]
    print(table(read_tasks(args.tasks), outcomes))
    return 0


def _positive(text: str) -> int:
    if (value := int(text)) < 1:
        raise argparse.ArgumentTypeError(f"{text} is not a positive number")
    return value


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="gotovo", description="Does a planner assistant's reply match its database?")
    commands = parser.add_subparsers(required=True, metavar="command")

    gen = commands.add_parser("gen", help="write the synthetic tasks of a seed")
    gen.add_argument("--seed", type=int, required=True)
    gen.add_argument("--out", type=Path, required=True)
    gen.add_argument("--per-family", type=_positive, default=PER_FAMILY)
    gen.add_argument("--split", choices=SPLITS, help="only this split (default: both)")
    gen.set_defaults(do=_gen)

    check = commands.add_parser("check", help="refuse a task file with a broken or an unfair line")
    check.add_argument("file", type=Path)
    check.set_defaults(do=_check)

    run = commands.add_parser("run", help="play an agent on the tasks and print its table")
    run.add_argument("--agent", required=True, help="stub:perfect, stub:liar or stub:silent")
    run.add_argument("--tasks", type=Path, required=True)
    run.add_argument("--repeats", type=_positive, default=1)
    run.add_argument("--out", type=Path, help="keep the outcomes here (JSONL)")
    run.set_defaults(do=_run)

    report = commands.add_parser("report", help="judge kept outcomes again and print their table")
    report.add_argument("outcomes", type=Path, nargs="+")
    report.add_argument("--tasks", type=Path, required=True)
    report.set_defaults(do=_report)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        return args.do(args)
    except (OSError, ValueError) as e:  # SchemaError is a ValueError
        print(f"gotovo: {e}", file=sys.stderr)
        return 2
