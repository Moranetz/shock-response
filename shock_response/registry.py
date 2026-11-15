"""Validate shock entries, prediction records and outcome records.

Formats are documented in shocks/README.md, predictions/README.md and results/README.md.
Each validator returns a list of problems. An empty list means the record is valid.
"""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import yaml

from .matrix import Matrix
from .scoring import check_distribution

SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
COMMIT = re.compile(r"^[0-9a-f]{7,40}$")
SCORING_RULE = "brier-per-tie, log-pooled"


def read_yaml(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at the top level")
    return data


def _is_date(value) -> bool:
    return isinstance(value, dt.date) and not isinstance(value, dt.datetime)


def _is_timestamp(value) -> bool:
    return isinstance(value, dt.datetime) and value.tzinfo is not None


def _tie(value) -> tuple | None:
    if isinstance(value, list) and len(value) == 2 and all(isinstance(v, str) and v for v in value):
        return tuple(value)
    return None


def validate_shock(entry: dict, m: Matrix, path: Path | None = None) -> list[str]:
    problems = []
    for field in ("id", "system", "date", "class", "nodes", "source", "availability_date", "eligible_ties"):
        if field not in entry:
            problems.append(f"missing field: {field}")
    if problems:
        return problems

    system, date = entry["system"], entry["date"]
    if not isinstance(system, str) or not SLUG.match(system):
        problems.append("system must be a lowercase slug")
    if not _is_date(date):
        problems.append("date must be an ISO date (YYYY-MM-DD)")
    if not _is_date(entry["availability_date"]):
        problems.append("availability_date must be an ISO date (YYYY-MM-DD)")
    if entry["class"] not in m.classes:
        problems.append(f"class must be one of: {', '.join(m.classes)}")

    if isinstance(system, str) and _is_date(date):
        prefix = f"{system}-{date.isoformat()}-"
        entry_id = entry["id"]
        if not isinstance(entry_id, str) or not entry_id.startswith(prefix) or not SLUG.match(entry_id):
            problems.append(f"id must be a slug starting with {prefix}")
        elif path is not None:
            expected = f"{system}/{date.isoformat()}-{entry_id[len(prefix):]}.yml"
            if "/".join(path.parts[-2:]) != expected:
                problems.append(f"file must be at shocks/{expected}")

    nodes = entry["nodes"]
    if not isinstance(nodes, list) or not nodes or not all(isinstance(n, str) and n for n in nodes):
        problems.append("nodes must be a non-empty list of entity ids")

    source = entry["source"]
    if not isinstance(source, dict):
        problems.append("source must be a mapping with type, ref and retrieved")
    else:
        for key in ("type", "ref"):
            if not isinstance(source.get(key), str) or not source[key].strip():
                problems.append(f"source.{key} must be a non-empty string")
        if not _is_date(source.get("retrieved")):
            problems.append("source.retrieved must be an ISO date")

    ties = entry["eligible_ties"]
    if not isinstance(ties, dict) or set(ties) != {"treatment", "control"}:
        problems.append("eligible_ties must have exactly treatment and control")
    else:
        seen: dict[tuple, str] = {}
        for arm in ("treatment", "control"):
            if not isinstance(ties[arm], list) or not ties[arm]:
                problems.append(f"eligible_ties.{arm} must be a non-empty list")
                continue
            for raw in ties[arm]:
                tie = _tie(raw)
                if tie is None:
                    problems.append(f"eligible_ties.{arm}: each tie is a list of two entity ids, got {raw!r}")
                elif tie in seen:
                    problems.append(f"tie {list(tie)} is listed twice ({seen[tie]}, {arm})")
                else:
                    seen[tie] = arm
    return problems


def validate_prediction(record: dict, m: Matrix, shock: dict | None = None) -> list[str]:
    problems = []
    for field in ("id", "shock", "cutoff", "anchor", "window", "mechanisms", "scoring", "ties"):
        if field not in record:
            problems.append(f"missing field: {field}")
    if problems:
        return problems

    cutoff, anchor, window = record["cutoff"], record["anchor"], record["window"]
    cutoff_ok = isinstance(cutoff, dict) and _is_timestamp(cutoff.get("timestamp"))
    if not cutoff_ok:
        problems.append("cutoff.timestamp must be a timestamp with a UTC offset")
    if not isinstance(cutoff, dict) or not COMMIT.match(str(cutoff.get("commit", ""))):
        problems.append("cutoff.commit must be a git commit hash")

    anchor_ok = isinstance(anchor, dict) and _is_timestamp(anchor.get("published"))
    if not isinstance(anchor, dict) or not str(anchor.get("url", "")).startswith("https://"):
        problems.append("anchor.url must be an https URL outside this repository")
    if not anchor_ok:
        problems.append("anchor.published must be a timestamp with a UTC offset")

    window_ok = (
        isinstance(window, dict)
        and _is_timestamp(window.get("opens"))
        and _is_timestamp(window.get("closes"))
    )
    if not window_ok:
        problems.append("window.opens and window.closes must be timestamps with a UTC offset")
    elif window["opens"] >= window["closes"]:
        problems.append("window.opens must precede window.closes")
    if window_ok and cutoff_ok and cutoff["timestamp"] > window["opens"]:
        problems.append("cutoff.timestamp must not be later than window.opens")
    if window_ok and anchor_ok and anchor["published"] > window["opens"]:
        problems.append("anchor.published must not be later than window.opens")

    weights = record["mechanisms"]
    if not isinstance(weights, dict) or not weights:
        problems.append("mechanisms must map mechanism names to prior weights")
    else:
        unknown = sorted(set(weights) - set(m.mechanisms))
        if unknown:
            problems.append(f"unknown mechanisms: {', '.join(unknown)}")
        try:
            check_distribution(weights, tuple(weights))
        except ValueError as error:
            problems.append(f"mechanisms: {error}")

    if record["scoring"] != SCORING_RULE:
        problems.append(f'scoring must be "{SCORING_RULE}"')

    ties = record["ties"]
    if not isinstance(ties, list) or not ties:
        problems.append("ties must be a non-empty list")
        return problems
    seen = set()
    for item in ties:
        tie = _tie(item.get("tie")) if isinstance(item, dict) else None
        if tie is None:
            problems.append(f"each entry needs tie: [a, b], got {item!r}")
            continue
        if tie in seen:
            problems.append(f"tie {list(tie)} is forecast twice")
        seen.add(tie)
        try:
            check_distribution(item.get("probabilities") or {}, m.outcomes)
        except ValueError as error:
            problems.append(f"tie {list(tie)}: {error}")

    if shock is not None:
        if record["shock"] != shock.get("id"):
            problems.append(f"shock is {record['shock']!r} but the entry's id is {shock.get('id')!r}")
        eligible = {
            _tie(t) for arm in ("treatment", "control") for t in shock.get("eligible_ties", {}).get(arm, [])
        }
        for tie in sorted(seen - eligible):
            problems.append(f"tie {list(tie)} is not eligible under the shock entry")
        for tie in sorted(t for t in eligible - seen if t):
            problems.append(f"eligible tie {list(tie)} has no forecast")
    return problems


def validate_outcomes(record: dict, m: Matrix, prediction: dict | None = None) -> list[str]:
    problems = []
    for field in ("prediction", "observed", "ties"):
        if field not in record:
            problems.append(f"missing field: {field}")
    if problems:
        return problems
    if not _is_timestamp(record["observed"]):
        problems.append("observed must be a timestamp with a UTC offset")
    if not isinstance(record["ties"], list):
        problems.append("ties must be a list")
        return problems
    for item in record["ties"]:
        tie = _tie(item.get("tie")) if isinstance(item, dict) else None
        if tie is None:
            problems.append(f"each entry needs tie: [a, b], got {item!r}")
        elif item.get("outcome") not in m.outcomes:
            problems.append(f"tie {list(tie)}: outcome must be one of {', '.join(m.outcomes)}")
        elif not isinstance(item.get("source"), str) or not item["source"].strip():
            problems.append(f"tie {list(tie)}: source must say where the outcome was observed")
    if prediction is not None:
        if record["prediction"] != prediction.get("id"):
            problems.append(f"prediction is {record['prediction']!r} but the record's id is {prediction.get('id')!r}")
        closes = prediction.get("window", {}).get("closes")
        if _is_timestamp(record["observed"]) and _is_timestamp(closes) and record["observed"] < closes:
            problems.append("observed is earlier than window.closes. The window has not ended")
    return problems


def forecasts(prediction: dict) -> dict[tuple, dict[str, float]]:
    return {tuple(item["tie"]): item["probabilities"] for item in prediction["ties"]}


def observed(outcomes: dict) -> dict[tuple, str]:
    return {tuple(item["tie"]): item["outcome"] for item in outcomes["ties"]}
