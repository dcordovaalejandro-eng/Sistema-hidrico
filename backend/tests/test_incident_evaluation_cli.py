import json
import hashlib
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def test_cli_writes_machine_readable_separate_provenance_report(tmp_path):
    origin = "simulado"
    events = [{"event_id": "e-1", "instalacion_id": "i-1", "clase": "fuga",
               "inicio_utc": "2026-01-02T12:00:00Z", "origen": origin}]
    alerts = [{"alerta_id": "a-1", "instalacion_id": "i-1", "clase": "fuga",
               "emitida_en_utc": "2026-01-02T06:00:00Z", "origen": origin}]
    coverage = [{"instalacion_id": "i-1", "desde_utc": "2026-01-01T00:00:00Z",
                 "hasta_utc": "2026-01-03T00:00:00Z", "origen": origin}]
    events_path, alerts_path, coverage_path, report_path = [tmp_path / name for name in
        ("events.jsonl", "alerts.jsonl", "coverage.jsonl", "report.json")]
    write_jsonl(events_path, events)
    write_jsonl(alerts_path, alerts)
    write_jsonl(coverage_path, coverage)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "evaluate_incidents.py"),
                    "--events", str(events_path), "--alerts", str(alerts_path),
                    "--coverage", str(coverage_path), "--source", "simulado",
                    "--output", str(report_path)], check=True, capture_output=True, text=True)
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["procedencia"] == "simulado"
    assert report["counts"]["matched_events"] == 1
    assert report["metrics"]["precision"] == report["metrics"]["recall"] == 1
    assert report["input_manifest"]["events"]["rows"] == 1
    assert report["input_manifest"]["events"]["sha256"] == hashlib.sha256(
        events_path.read_bytes()).hexdigest()


def test_cli_refuses_to_overwrite_an_input_file(tmp_path):
    origin = "simulado"
    events_path, alerts_path, coverage_path = [tmp_path / name for name in
        ("events.jsonl", "alerts.jsonl", "coverage.jsonl")]
    write_jsonl(events_path, [{"event_id": "e-1", "instalacion_id": "i-1", "clase": "fuga",
                               "inicio_utc": "2026-01-02T12:00:00Z", "origen": origin}])
    write_jsonl(alerts_path, [])
    write_jsonl(coverage_path, [{"instalacion_id": "i-1", "desde_utc": "2026-01-01T00:00:00Z",
                                "hasta_utc": "2026-01-03T00:00:00Z", "origen": origin}])
    original = events_path.read_bytes()
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "evaluate_incidents.py"),
        "--events", str(events_path), "--alerts", str(alerts_path),
        "--coverage", str(coverage_path), "--source", origin, "--output", str(events_path)],
        capture_output=True, text=True)
    assert result.returncode == 2
    assert "output must not overwrite an input file" in result.stderr
    assert events_path.read_bytes() == original
