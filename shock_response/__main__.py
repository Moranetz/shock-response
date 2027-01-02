"""Command line entry point. Run `python -m shock_response --help`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import claims as claims_module
from . import matrix as matrix_module
from . import registry, scoring
from .matrix import ROOT, UNSTATED

SHORT = {
    "persists": "persists",
    "dissolves": "dissolves",
    "transfers": "transfers",
    "channel-shift": "chan-shift",
    "off-vocabulary": "off-vocab",
    UNSTATED: ".",
}


def cmd_matrix(m, _args) -> int:
    width = max(len(name) for name in m.mechanisms) + 2
    columns = list(m.classes)
    for index, name in enumerate(columns, 1):
        print(f"  {index}  {name}")
    print()
    print((" " * width + "".join(f"{i:<11}" for i in range(1, len(columns) + 1))).rstrip())
    for mechanism in m.mechanisms:
        row = "".join(f"{SHORT[m.outcome(mechanism, c)]:<11}" for c in columns)
        print(f"{mechanism:<{width}}{row}".rstrip())
    print()
    print(". means the prose states no outcome for that pair.")
    return 0


def cmd_claims(m, _args) -> int:
    verdicts = claims_module.check(m)
    for v in verdicts:
        print(f"{'ok  ' if v.holds else 'FAIL'}  {v.source}: \"{v.quote}\"")
        print(f"      {v.kind}: {v.reason}")
    failed = sum(1 for v in verdicts if not v.holds)
    print(f"\n{len(verdicts) - failed} of {len(verdicts)} claims hold.")
    return 1 if failed else 0


def cmd_gaps(m, _args) -> int:
    pairs = m.unseparated_pairs()
    total = len(m.mechanisms) * (len(m.mechanisms) - 1) // 2
    print(f"Mechanism pairs no shock class separates on Task 1 outcomes: {len(pairs)} of {total}")
    for a, b in pairs:
        print(f"  {a} vs {b}")
    print(f"\nTask 1 outcomes no mechanism predicts: {', '.join(m.unpredicted_outcomes()) or 'none'}")
    print("\nPredictions Task 1 cannot express:")
    for cell in m.off_vocabulary_cells():
        print(f"  {cell.mechanism} under {cell.shock_class}")
    cells = len(m.mechanisms) * len(m.classes)
    print(f"\nMechanism and class pairs with no stated outcome: {m.unstated_count()} of {cells}")
    return 0


def _records(directory: Path) -> list[Path]:
    return sorted(p for p in directory.rglob("*.yml") if p.is_file())


def cmd_validate(m, args) -> int:
    root = Path(args.root)
    if not root.is_dir():
        print(f"FAIL  there is no folder at {root}")
        return 1
    shocks, predictions, results = (
        _records(root / name) for name in ("shocks", "predictions", "results")
    )
    by_id = {}
    failed = 0

    def report(path: Path, problems: list[str]) -> None:
        nonlocal failed
        print(f"{'FAIL' if problems else 'ok  '}  {path.relative_to(root)}")
        for problem in problems:
            print(f"      {problem}")
        failed += bool(problems)

    def read(path: Path) -> dict | None:
        try:
            record = registry.read_yaml(path)
        except (ValueError, registry.yaml.YAMLError) as error:
            report(path, [f"can't be read: {error}"])
            return None
        if not isinstance(record.get("id", ""), str):
            report(path, ["id must be text"])
            return None
        return record

    for path in shocks:
        entry = read(path)
        if entry is None:
            continue
        by_id[entry.get("id")] = entry
        report(path, registry.validate_shock(entry, m, path))
    prediction_by_id = {}
    for path in predictions:
        record = read(path)
        if record is None:
            continue
        prediction_by_id[record.get("id")] = record
        problems = registry.validate_prediction(record, m, by_id.get(record.get("shock")))
        if record.get("shock") not in by_id:
            problems.append(f"no shock entry with id {record.get('shock')!r}")
        report(path, problems)
    for path in results:
        record = read(path)
        if record is None:
            continue
        prediction = prediction_by_id.get(record.get("prediction"))
        problems = registry.validate_outcomes(record, m, prediction)
        if prediction is None:
            problems.append(f"no prediction record with id {record.get('prediction')!r}")
        report(path, problems)

    print(f"\n{len(shocks)} shock entries, {len(predictions)} prediction records, {len(results)} outcome records.")
    if not shocks and not predictions and not results:
        print("The registry is empty. Nothing was validated.")
    return 1 if failed else 0


def cmd_score(m, args) -> int:
    try:
        prediction = registry.read_yaml(Path(args.prediction))
        outcomes = registry.read_yaml(Path(args.outcomes))
    except (OSError, ValueError, registry.yaml.YAMLError) as error:
        print(f"FAIL  {error}")
        return 1
    problems = registry.validate_prediction(prediction, m)
    problems += registry.validate_outcomes(outcomes, m, prediction)
    if problems:
        for problem in problems:
            print(f"FAIL  {problem}")
        return 1
    result = scoring.score(registry.forecasts(prediction), registry.observed(outcomes))
    for tie, row in result["per_tie"].items():
        print(f"{tie[0]} - {tie[1]}: observed {row['observed']}, Brier {row['brier']:.4f}, log {row['log']:.4f}")
    for tie in result["unresolved"]:
        print(f"{tie[0]} - {tie[1]}: no outcome recorded, not scored")
    if result["n"]:
        print(f"\n{result['n']} ties scored. Mean Brier {result['mean_brier']:.4f}. Pooled log score {result['pooled_log']:.4f}.")
    else:
        print("\nNo ties scored.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m shock_response", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("matrix", help="print what each mechanism predicts under each shock class")
    sub.add_parser("claims", help="check the sentences in claims.toml against the matrix")
    sub.add_parser("gaps", help="print what the library cannot separate or express")
    validate = sub.add_parser("validate", help="validate every record under shocks/, predictions/ and results/")
    validate.add_argument("--root", default=str(ROOT), help="directory holding shocks/, predictions/ and results/")
    score = sub.add_parser("score", help="score one prediction record against one outcome record")
    score.add_argument("prediction")
    score.add_argument("outcomes")
    args = parser.parse_args(argv)
    handler = {
        "matrix": cmd_matrix,
        "claims": cmd_claims,
        "gaps": cmd_gaps,
        "validate": cmd_validate,
        "score": cmd_score,
    }[args.command]
    return handler(matrix_module.load(), args)


if __name__ == "__main__":
    sys.exit(main())
