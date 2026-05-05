import pytest
from app.services.triangulation import (
    DataPoint,
    triangulate_metric,
    _detect_outliers_iqr,
    _compute_percentiles,
    _interpolate_missing,
)

def test_detect_outliers_iqr():
    # Less than 4 items, no outlier detection should happen
    filtered, outliers = _detect_outliers_iqr([10, 100])
    assert filtered == [10, 100]
    assert outliers == []

    # Obvious outlier
    filtered, outliers = _detect_outliers_iqr([10, 12, 14, 15, 1000])
    assert 1000 in outliers
    assert 12 in filtered

def test_compute_percentiles():
    values = [10, 20, 30, 40, 50]
    p10, p50, p90 = _compute_percentiles(values)
    assert p10 == 14.0
    assert p50 == 30.0
    assert p90 == 46.0

def test_interpolate_missing():
    # 0 items
    p10, p50, p90, _ = _interpolate_missing([], "metric")
    assert p10 == 0
    assert p50 == 0

    # 1 item
    p10, p50, p90, _ = _interpolate_missing([100], "metric")
    assert p10 == 70.0
    assert p50 == 100.0
    assert p90 == 140.0

    # 2 items
    p10, p50, p90, _ = _interpolate_missing([100, 200], "metric")
    # Low = 100, High = 200, spread = 100
    # p10 = 100 - 20 = 80
    # p50 = 150
    # p90 = 200 + 20 = 220
    assert p10 == 80.0
    assert p50 == 150.0
    assert p90 == 220.0

def test_triangulate_metric():
    dps = [
        DataPoint(value=100.0, unit="USD", source_id="1", source_title="A", confidence="high", metric="market_value"),
        DataPoint(value=120.0, unit="USD", source_id="2", source_title="B", confidence="high", metric="market_value"),
        DataPoint(value=150.0, unit="USD", source_id="3", source_title="C", confidence="high", metric="market_value"),
    ]
    estimate = triangulate_metric(dps)
    assert estimate.metric == "market_value"
    assert estimate.unit == "USD"
    assert estimate.method == "statistical"
    assert estimate.n_sources == 3
    assert estimate.n_after_outlier_removal == 3
