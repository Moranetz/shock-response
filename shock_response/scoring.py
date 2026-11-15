"""Task 1 scoring rules from benchmarks/README.md: Brier per tie, log score pooled."""

from __future__ import annotations

import math

TOLERANCE = 1e-9


def check_distribution(probabilities: dict[str, float], outcomes: tuple[str, ...]) -> None:
    """Raise ValueError unless `probabilities` is a distribution over exactly `outcomes`."""
    if set(probabilities) != set(outcomes):
        raise ValueError(f"expected outcomes {sorted(outcomes)}, got {sorted(probabilities)}")
    for outcome, p in probabilities.items():
        if isinstance(p, bool) or not isinstance(p, (int, float)) or not 0 <= p <= 1:
            raise ValueError(f"probability for {outcome} must be a number in [0, 1], got {p!r}")
    total = sum(probabilities.values())
    if abs(total - 1.0) > TOLERANCE:
        raise ValueError(f"probabilities sum to {total}, expected 1")


def brier(probabilities: dict[str, float], observed: str) -> float:
    """Multiclass Brier score for one tie.

    Sum over outcomes of (p - 1[outcome is observed])^2. 0 is a certain, correct
    forecast. 2 is a certain, wrong one. A uniform forecast over four outcomes scores 0.75.
    """
    if observed not in probabilities:
        raise ValueError(f"observed outcome {observed!r} is not in the forecast")
    return sum((p - (1.0 if o == observed else 0.0)) ** 2 for o, p in probabilities.items())


def log_score(probabilities: dict[str, float], observed: str) -> float:
    """Negative natural log of the probability given to the observed outcome.

    A forecast that gave the observed outcome probability zero scores infinity. The
    score is not clipped, because clipping would change the rule after the fact.
    """
    if observed not in probabilities:
        raise ValueError(f"observed outcome {observed!r} is not in the forecast")
    p = probabilities[observed]
    return math.inf if p == 0 else 0.0 - math.log(p)


def score(forecasts: dict[tuple, dict[str, float]], observed: dict[tuple, str]) -> dict:
    """Score every forecast tie that has an observed outcome.

    Ties with a forecast and no outcome are returned under `unresolved` and are not
    scored. An outcome for a tie that was never forecast is an error, because it would
    mean the outcome file and the prediction record disagree about what was predicted.
    """
    stray = sorted(set(observed) - set(forecasts))
    if stray:
        raise ValueError(f"outcomes recorded for ties with no forecast: {stray}")
    per_tie = {}
    for tie in sorted(forecasts):
        if tie in observed:
            per_tie[tie] = {
                "observed": observed[tie],
                "brier": brier(forecasts[tie], observed[tie]),
                "log": log_score(forecasts[tie], observed[tie]),
            }
    n = len(per_tie)
    return {
        "per_tie": per_tie,
        "n": n,
        "mean_brier": sum(t["brier"] for t in per_tie.values()) / n if n else None,
        "pooled_log": sum(t["log"] for t in per_tie.values()) / n if n else None,
        "unresolved": sorted(set(forecasts) - set(observed)),
    }
