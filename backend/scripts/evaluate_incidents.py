"""Evaluate future-risk alerts against an independent event/coverage ledger."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.analytics.event_evaluation import evaluate_events  # noqa: E402


def read_jsonl(path):
    """Read and hash one immutable byte snapshot used by the whole report."""
    path = Path(path)
    raw = path.read_bytes()
    rows = []
    try:
        content = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path}: input is not UTF-8") from exc
    for line_number, line in enumerate(content.splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: invalid JSON") from exc
    manifest = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
    return rows, manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", required=True, help="independently adjudicated events JSONL")
    parser.add_argument("--alerts", required=True, help="all emitted future-risk alerts JSONL")
    parser.add_argument("--coverage", required=True, help="independently observed coverage JSONL")
    parser.add_argument("--source", required=True, choices=("real", "simulado"),
                        help="all input rows must have this same origin")
    parser.add_argument("--max-lead-hours", type=float, default=24)
    parser.add_argument("--output", help="write report here; default prints JSON to stdout")
    args = parser.parse_args()
    input_paths = [Path(value).resolve() for value in (args.events, args.alerts, args.coverage)]
    if len(set(input_paths)) != len(input_paths):
        parser.error("events, alerts and coverage must be separate files")
    if args.output and Path(args.output).resolve() in input_paths:
        parser.error("output must not overwrite an input file")
    try:
        (event_rows, event_manifest), (alert_rows, alert_manifest), (coverage_rows, coverage_manifest) = (
            read_jsonl(args.events), read_jsonl(args.alerts), read_jsonl(args.coverage))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    report = evaluate_events(event_rows, alert_rows, coverage_rows, source=args.source,
                             max_lead_hours=args.max_lead_hours)
    report["input_manifest"] = {
        "evaluator": "event_evaluation_v1",
        "events": {**event_manifest, "rows": len(event_rows)},
        "alerts": {**alert_manifest, "rows": len(alert_rows)},
        "coverage": {**coverage_manifest, "rows": len(coverage_rows)},
    }
    payload = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")


if __name__ == "__main__":
    main()
