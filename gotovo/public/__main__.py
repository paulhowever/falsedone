"""`uv run --extra public python -m gotovo.public`: fetch the runs, compute every number, write tables and chart."""

from .fetch import RAW, fetch
from .report import write
from .study import load, study


def _short(x):
    if isinstance(x, dict):
        return {k: _short(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_short(v) for v in x]
    return round(x, 5) if isinstance(x, float) else x


if __name__ == "__main__":
    result = _short(study(load(fetch(RAW), RAW)))
    write(result)
    print(
        f"{result['runs']} runs; results/public/results.json, docs/finding.md and docs/public-checks.png are up to date"
    )
