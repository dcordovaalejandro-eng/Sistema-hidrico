from datetime import datetime, timezone

import pytest

from app.services.analytics.event_evaluation import evaluate_events, wilson_interval


def event(event_id, kind, start, installation="site-1", origin="real"):
    return {"event_id": event_id, "instalacion_id": installation, "clase": kind,
            "inicio_utc": start, "origen": origin}


def alert(alert_id, kind, emitted, installation="site-1", origin="real"):
    return {"alerta_id": alert_id, "instalacion_id": installation, "clase": kind,
            "emitida_en_utc": emitted, "origen": origin}


def coverage(start, end, installation="site-1", origin="real"):
    return {"instalacion_id": installation, "desde_utc": start, "hasta_utc": end,
            "origen": origin}


def test_event_metrics_match_once_and_report_uncertainty_and_exposure():
    result = evaluate_events(
        [event("leak-1", "fuga", "2026-01-02T12:00:00Z"),
         event("low-1", "nivel_bajo", "2026-01-04T12:00:00Z")],
        [alert("alert-1", "fuga", "2026-01-02T06:00:00Z"),
         alert("alert-2", "fuga", "2026-01-03T13:00:00Z")],
        [coverage("2026-01-01T00:00:00Z", "2026-01-05T00:00:00Z")],
        source="real", max_lead_hours=24)

    assert result["counts"] == {"confirmed_events": 2, "evaluable_events": 2,
                                "left_censored_events": 0, "alerts": 2, "matched_events": 1,
                                "matched_left_censored_events": 0, "missed_events": 1,
                                "evaluable_false_alerts": 1, "right_censored_alerts": 0,
                                "installations": 1}
    assert result["metrics"]["precision"] == 0.5
    assert result["metrics"]["recall"] == 0.5
    assert result["metrics"]["f1"] == 0.5
    assert result["metrics"]["median_lead_hours"] == 6
    assert result["metrics"]["false_alerts_per_installation_day"] == pytest.approx(1 / 3)
    assert result["metrics"]["precision_wilson_95"][0] < 0.5 < result["metrics"]["precision_wilson_95"][1]
    assert result["unmatched_alert_ids"] == ["alert-2"]


def test_alert_cannot_be_reused_for_correlated_events():
    result = evaluate_events(
        [event("e1", "fuga", "2026-01-02T12:00:00Z"), event("e2", "fuga", "2026-01-02T13:00:00Z")],
        [alert("a1", "fuga", "2026-01-02T11:00:00Z")],
        [coverage("2026-01-01T00:00:00Z", "2026-01-03T00:00:00Z")], source="real")
    assert result["counts"]["matched_events"] == 1
    assert result["counts"]["missed_events"] == 1


def test_censoring_at_coverage_edges_does_not_become_fn_or_fp():
    result = evaluate_events(
        [event("early", "fuga", "2026-01-01T12:00:00Z"),
         event("observed", "fuga", "2026-01-02T18:00:00Z")],
        [alert("early-hit", "fuga", "2026-01-01T06:00:00Z"),
         alert("false", "fuga", "2026-01-01T20:00:00Z"),
         alert("true", "fuga", "2026-01-02T11:00:00Z"),
         alert("late", "fuga", "2026-01-03T02:00:00Z")],
        [coverage("2026-01-01T00:00:00Z", "2026-01-03T12:00:00Z")],
        source="real", max_lead_hours=24)

    assert result["counts"]["left_censored_events"] == 1
    assert result["counts"]["evaluable_events"] == 1
    assert result["counts"]["matched_events"] == 1
    assert result["counts"]["matched_left_censored_events"] == 1
    assert result["counts"]["missed_events"] == 0
    assert result["counts"]["evaluable_false_alerts"] == 1
    assert result["counts"]["right_censored_alerts"] == 1
    assert result["metrics"]["precision"] == pytest.approx(0.5)
    assert result["metrics"]["recall"] == 1
    assert result["unmatched_alert_ids"] == ["false"]
    assert result["right_censored_alert_ids"] == ["late"]


def test_alert_and_event_cannot_match_across_a_coverage_gap():
    result = evaluate_events(
        [event("after-gap", "fuga", "2026-01-02T11:00:00Z")],
        [alert("before-gap", "fuga", "2026-01-02T06:00:00Z")],
        [coverage("2026-01-01T00:00:00Z", "2026-01-02T10:00:00Z"),
         coverage("2026-01-02T10:30:00Z", "2026-01-03T12:00:00Z")],
        source="real", max_lead_hours=24)
    assert result["counts"]["matched_events"] == 0
    assert result["counts"]["missed_events"] == 0
    assert result["counts"]["right_censored_alerts"] == 1


def test_rejects_mixed_provenance_timezone_gaps_and_overlapping_coverage():
    with pytest.raises(ValueError, match="origin"):
        evaluate_events([], [alert("a", "fuga", "2026-01-01T00:00:00Z", origin="simulado")],
                        [coverage("2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z")], source="real")
    with pytest.raises(ValueError, match="timezone"):
        evaluate_events([event("e", "fuga", "2026-01-01T00:00:00")], [],
                        [coverage("2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z")], source="real")
    with pytest.raises(ValueError, match="overlap"):
        evaluate_events([], [], [coverage("2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z"),
                                 coverage("2026-01-01T12:00:00Z", "2026-01-03T00:00:00Z")], source="real")


def test_no_denominator_is_reported_as_unavailable_not_zero():
    result = evaluate_events([], [], [], source="simulado")
    assert result["metrics"]["precision"] is None
    assert result["metrics"]["recall"] is None
    assert result["metrics"]["false_alerts_per_installation_day"] is None
    assert wilson_interval(0, 0) is None
