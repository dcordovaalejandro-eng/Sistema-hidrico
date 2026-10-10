from datetime import timedelta
from zoneinfo import ZoneInfo

from app.services.analytics.engine import analyze, forecast, hourly
from app.services.analytics.features import consumption_from_counters
from test_analytics import START, dataset


def test_rows_received_after_query_cutoff_cannot_change_result():
    rows = dataset(count=144)
    end = START + timedelta(hours=144)
    future = dict(rows[-1], valor=99999, available_at=end + timedelta(seconds=1))
    assert analyze(rows + [future], end) == analyze(rows, end)


def test_bulk_backfill_cannot_produce_historical_validation_metrics():
    rows = dataset(count=144)
    series = hourly(rows)
    assert forecast(series, 'consumo_l', 24, ZoneInfo('UTC')) is not None
    arrival = START + timedelta(hours=144)
    assert forecast(series, 'consumo_l', 24, ZoneInfo('UTC'),
                    {t: arrival for t, _ in series}) is None
    result = analyze([dict(r, available_at=arrival) for r in rows], arrival)
    assert result['predicciones'] == []


def test_on_time_closed_hours_preserve_forecast():
    series = hourly(dataset(count=144))
    expected = forecast(series, 'consumo_l', 24, ZoneInfo('UTC'))
    actual = forecast(series, 'consumo_l', 24, ZoneInfo('UTC'),
                      {t: t + timedelta(hours=1) for t, _ in series})
    assert actual == expected


def test_counter_bucket_keeps_latest_contributing_arrival():
    rows = dataset('contador_l', count=2, function=lambda i: i * 100)
    arrival = START + timedelta(hours=5)
    rows[0]['available_at'] = arrival
    rows[1]['available_at'] = START + timedelta(hours=1)
    result, = consumption_from_counters(rows, START + timedelta(hours=6))
    assert result['available_at'] == arrival
