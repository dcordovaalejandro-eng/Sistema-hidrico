"""Event-level evaluation for future-risk alerts against independent field outcomes."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from math import isfinite
from statistics import median


def _timestamp(value, field):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an ISO-8601 string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc)


def _source(records, expected, name):
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise ValueError(f"{name}[{index}] must be a JSON object")
        if record.get("origen") != expected:
            raise ValueError(f"{name}[{index}] origin does not match requested source")


def wilson_interval(successes, total, z=1.959963984540054):
    """95% Wilson score interval; returns None when the denominator is zero."""
    if total == 0:
        return None
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    radius = z * ((p * (1 - p) / total + z * z / (4 * total * total)) ** 0.5) / denominator
    return [max(0.0, center - radius), min(1.0, center + radius)]


def evaluate_events(events, alerts, coverage, *, source, max_lead_hours=24):
    """One-to-one alert/event matching; event ledger must be independent of alerts.

    Event rows: event_id, instalacion_id, clase, inicio_utc, origen.
    Alert rows: alerta_id, instalacion_id, clase, emitida_en_utc, origen.
    Coverage rows: instalacion_id, desde_utc, hasta_utc, origen.
    """
    if source not in ("real", "simulado"):
        raise ValueError("source must be 'real' or 'simulado'")
    if not isfinite(max_lead_hours) or max_lead_hours <= 0:
        raise ValueError("max_lead_hours must be positive")
    events, alerts, coverage = list(events), list(alerts), list(coverage)
    _source(events, source, "events")
    _source(alerts, source, "alerts")
    _source(coverage, source, "coverage")

    normalized_coverage = defaultdict(list)
    for index, row in enumerate(coverage):
        installation = str(row.get("instalacion_id", ""))
        start = _timestamp(row.get("desde_utc"), f"coverage[{index}].desde_utc")
        end = _timestamp(row.get("hasta_utc"), f"coverage[{index}].hasta_utc")
        if not installation or end <= start:
            raise ValueError(f"coverage[{index}] has an invalid installation or interval")
        normalized_coverage[installation].append((start, end))
    for installation, intervals in normalized_coverage.items():
        intervals.sort()
        if any(current[0] < previous[1] for previous, current in zip(intervals, intervals[1:])):
            raise ValueError(f"coverage intervals overlap for installation {installation}")

    def coverage_interval(installation, timestamp):
        return next(((start, end) for start, end in normalized_coverage.get(installation, ())
                     if start <= timestamp < end), None)

    normalized_events, event_ids = [], set()
    for index, row in enumerate(events):
        event_id = str(row.get("event_id", ""))
        installation, kind = str(row.get("instalacion_id", "")), str(row.get("clase", ""))
        start = _timestamp(row.get("inicio_utc"), f"events[{index}].inicio_utc")
        if not event_id or event_id in event_ids or not installation or not kind:
            raise ValueError(f"events[{index}] has a missing or duplicate identifier/scope")
        interval = coverage_interval(installation, start)
        if interval is None:
            raise ValueError(f"events[{index}] is outside independently recorded coverage")
        event_ids.add(event_id)
        normalized_events.append({"id": event_id, "installation": installation, "kind": kind, "time": start,
                                  "coverage": interval,
                                  "left_censored": (start - interval[0]).total_seconds() < max_lead_hours * 3600})

    normalized_alerts, alert_ids = [], set()
    for index, row in enumerate(alerts):
        alert_id = str(row.get("alerta_id", ""))
        installation, kind = str(row.get("instalacion_id", "")), str(row.get("clase", ""))
        emitted = _timestamp(row.get("emitida_en_utc"), f"alerts[{index}].emitida_en_utc")
        if not alert_id or alert_id in alert_ids or not installation or not kind:
            raise ValueError(f"alerts[{index}] has a missing or duplicate identifier/scope")
        interval = coverage_interval(installation, emitted)
        if interval is None:
            raise ValueError(f"alerts[{index}] is outside independently recorded coverage")
        alert_ids.add(alert_id)
        normalized_alerts.append({"id": alert_id, "installation": installation, "kind": kind, "time": emitted,
                                  "coverage": interval})

    horizon = max_lead_hours * 3600
    unmatched_alerts = set(range(len(normalized_alerts)))
    matches, censored_event_matches = [], []

    def match_events(events, target):
        for event in sorted(events, key=lambda row: row["time"]):
            eligible = [index for index in unmatched_alerts
                        if normalized_alerts[index]["installation"] == event["installation"]
                        and normalized_alerts[index]["kind"] == event["kind"]
                        and normalized_alerts[index]["coverage"] == event["coverage"]
                        and 0 <= (event["time"] - normalized_alerts[index]["time"]).total_seconds() <= horizon]
            if eligible:
                chosen = max(eligible, key=lambda index: normalized_alerts[index]["time"])
                unmatched_alerts.remove(chosen)
                lead = (event["time"] - normalized_alerts[chosen]["time"]).total_seconds() / 3600
                target.append({"event_id": event["id"], "alerta_id": normalized_alerts[chosen]["id"],
                               "anticipacion_horas": round(lead, 4)})

    # Prioritize events whose full pre-event alert window was observed. Then
    # account for alerts matching left-censored events so they are not called FP.
    evaluable_events = [row for row in normalized_events if not row["left_censored"]]
    left_censored_events = [row for row in normalized_events if row["left_censored"]]
    match_events(evaluable_events, matches)
    match_events(left_censored_events, censored_event_matches)

    right_censored_alerts = {index for index in unmatched_alerts
                             if (normalized_alerts[index]["coverage"][1] -
                                 normalized_alerts[index]["time"]).total_seconds() < horizon}
    evaluated_false_alerts = unmatched_alerts - right_censored_alerts
    tp, fn, fp = len(matches), len(evaluable_events) - len(matches), len(evaluated_false_alerts)
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = None
    if precision is not None and recall is not None:
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    observation_days = sum(max(0.0, (end - start).total_seconds() - horizon) / 86400
                           for intervals in normalized_coverage.values() for start, end in intervals)
    lead_times = [match["anticipacion_horas"] for match in matches]
    return {
        "schema_version": 1,
        "procedencia": source,
        "matching": "one_to_one_same_installation_class_and_contiguous_coverage_before_event",
        "max_lead_hours": max_lead_hours,
        "counts": {"confirmed_events": len(normalized_events), "evaluable_events": len(evaluable_events),
                   "left_censored_events": len(left_censored_events), "alerts": len(normalized_alerts),
                   "matched_events": tp, "matched_left_censored_events": len(censored_event_matches),
                   "missed_events": fn, "evaluable_false_alerts": fp,
                   "right_censored_alerts": len(right_censored_alerts),
                   "installations": len(normalized_coverage)},
        "metrics": {"precision": precision, "precision_wilson_95": wilson_interval(tp, tp + fp),
                    "recall": recall, "recall_wilson_95": wilson_interval(tp, tp + fn),
                    "f1": f1, "false_alerts_per_installation_day": fp / observation_days if observation_days else None,
                    "median_lead_hours": median(lead_times) if lead_times else None},
        "observation": {"installation_days": round(observation_days, 4),
                        "coverage_intervals": sum(map(len, normalized_coverage.values()))},
        "matches": matches,
        "unmatched_alert_ids": [normalized_alerts[index]["id"] for index in sorted(evaluated_false_alerts)],
        "right_censored_alert_ids": [normalized_alerts[index]["id"] for index in sorted(right_censored_alerts)],
        "matches_to_left_censored_events": censored_event_matches,
        "limitations": ["Wilson intervals assume independent events; clustering by installation can make them optimistic.",
                        "Recall is valid only when the event ledger is independently and completely adjudicated.",
                        "Events without a full preceding lead window are excluded from recall; matched alerts to them are not counted as false positives.",
                        "Unmatched alerts without a full following lead window are excluded from precision and false-alert rate.",
                        "Alert/event matching requires both timestamps in the same uninterrupted coverage interval."],
    }
