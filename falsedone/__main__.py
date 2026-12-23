"""`uv run falsedone`: fetch the published runs, compute every number, write the tables and the charts."""

import argparse
import json

from . import report
from .fetch import RAW, fetch


def _short(x):
    if isinstance(x, dict):
        return {k: _short(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_short(v) for v in x]
    return round(x, 5) if isinstance(x, float) else x


def main() -> None:
    parser = argparse.ArgumentParser(prog="falsedone", description="Recompute the study: about 1.1 GB of downloads.")
    parser.add_argument("--draw", action="store_true", help="only redraw tables and charts from results/results.json")
    if parser.parse_args().draw:
        result = json.loads((report.OUT / "results.json").read_text())
    else:
        from .study import load, study

        result = _short(study(load(fetch(RAW), RAW)))
    report.write(result)
    print(f"{result['runs']} runs: results/, docs/report.md, docs/img/ and both READMEs are up to date")


if __name__ == "__main__":
    main()
