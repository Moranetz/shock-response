"""Check the sentences listed in claims.toml against the mechanism matrix."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

from .matrix import OFF_VOCABULARY, ROOT, UNSTATED, Matrix, quote_present

CLAIMS_PATH = ROOT / "claims.toml"


@dataclass(frozen=True)
class Verdict:
    source: str
    quote: str
    kind: str
    holds: bool
    reason: str


def load_claims(path: Path = CLAIMS_PATH) -> list[dict]:
    return tomllib.loads(path.read_text(encoding="utf-8"))["claim"]


def _decide(claim: dict, m: Matrix) -> tuple[bool, str]:
    kind = claim["kind"]
    if kind == "separates":
        cls = claim["class"]
        failed = [f"{a} vs {b}" for a, b in claim["pairs"] if not m.separated(a, b, cls)]
        if failed:
            return False, f"not separated under {cls}: {', '.join(failed)}"
        return True, f"separated under {cls}"
    if kind == "outcome":
        actual = m.outcome(claim["mechanism"], claim["class"])
        return actual == claim["outcome"], f"matrix says {actual}"
    if kind == "only":
        others = sorted(
            {c.mechanism for c in m.cells.values() if c.outcome == claim["outcome"]}
            - {claim["mechanism"]}
        )
        owns = any(
            c.mechanism == claim["mechanism"] and c.outcome == claim["outcome"]
            for c in m.cells.values()
        )
        if not owns:
            return False, f"{claim['mechanism']} never states {claim['outcome']}"
        if others:
            return False, f"also stated by {', '.join(others)}"
        return True, "stated by no other mechanism"
    if kind == "off-vocab":
        actual = m.outcome(claim["mechanism"], claim["class"])
        return actual == OFF_VOCABULARY, f"matrix says {actual}"
    if kind == "unseparated":
        a, b = claim["pair"]
        classes = m.separating_classes(a, b)
        if classes:
            return False, f"now separated under {', '.join(classes)}. Update the prose"
        return True, "no class separates them"
    if kind == "unpredicted":
        missing = claim["outcome"] in m.unpredicted_outcomes()
        return missing, "stated by no mechanism" if missing else "now stated. Update the prose"
    if kind == "unstated":
        stated = [x for x in claim["mechanisms"] if m.outcome(x, claim["class"]) != UNSTATED]
        if stated:
            return False, f"now stated by {', '.join(stated)}. Update the prose"
        return True, "no cell in the matrix"
    if kind == "census":
        total = len(m.mechanisms)
        nulls = sum(1 for spec in m.mechanisms.values() if spec.get("null"))
        ok = total == claim["mechanisms"] and nulls == claim["nulls"]
        return ok, f"{total} mechanisms, {nulls} null"
    raise ValueError(f"unknown claim kind: {kind}")


def check(m: Matrix, claims: list[dict] | None = None, root: Path = ROOT) -> list[Verdict]:
    verdicts = []
    for claim in load_claims() if claims is None else claims:
        if not quote_present(claim["quote"], claim["source"], root):
            holds, reason = False, "quote not found in source"
        else:
            holds, reason = _decide(claim, m)
        verdicts.append(Verdict(claim["source"], claim["quote"], claim["kind"], holds, reason))
    return verdicts
