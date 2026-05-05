"""Triangulation engine — pure Python statistical calculation.

No AI dependency. Uses NumPy for outlier detection, percentile estimation,
and interpolation. Every assumption is labeled explicitly.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass
class DataPoint:
    """A single numeric observation from a source."""
    value: float
    unit: str
    source_id: str
    source_title: str
    confidence: str  # high | medium | low
    metric: str  # market_volume, market_value, etc.
    context: str = ""


@dataclass
class TriangulatedEstimate:
    """Result of triangulating multiple data points for one metric."""
    metric: str
    method: str
    p10: float
    p50: float
    p90: float
    unit: str
    n_sources: int
    n_after_outlier_removal: int
    outliers_removed: list[float] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    derivation: str = ""
    source_ids: list[str] = field(default_factory=list)
    confidence_note: str = ""


# ── Confidence weights ───────────────────────────────────────────────

CONFIDENCE_WEIGHTS = {"high": 1.0, "medium": 0.7, "low": 0.4}


def _detect_outliers_iqr(values: list[float], factor: float = 1.5) -> tuple[list[float], list[float]]:
    """
    Remove outliers using Interquartile Range (IQR) method.
    Returns (filtered_values, removed_outliers).
    """
    if len(values) < 4:
        return values, []

    arr = np.array(values)
    q1 = np.percentile(arr, 25)
    q3 = np.percentile(arr, 75)
    iqr = q3 - q1

    lower = q1 - factor * iqr
    upper = q3 + factor * iqr

    filtered = [v for v in values if lower <= v <= upper]
    outliers = [v for v in values if v < lower or v > upper]

    # Never remove all values
    if len(filtered) == 0:
        return values, []

    return filtered, outliers


def _compute_percentiles(values: list[float]) -> tuple[float, float, float]:
    """Compute P10, P50, P90 from a list of values."""
    arr = np.array(values)
    p10 = float(np.percentile(arr, 10))
    p50 = float(np.percentile(arr, 50))
    p90 = float(np.percentile(arr, 90))
    return p10, p50, p90


def _interpolate_missing(
    values: list[float],
    metric: str,
) -> tuple[float, float, float, list[str]]:
    """
    When fewer than 3 data points exist, use interpolation.
    Returns (p10, p50, p90, assumptions).
    """
    assumptions = []

    if len(values) == 0:
        assumptions.append(f"ASSUMPTION: No data points for {metric}. Cannot estimate.")
        return 0.0, 0.0, 0.0, assumptions

    if len(values) == 1:
        v = values[0]
        p10 = v * 0.7
        p50 = v
        p90 = v * 1.4
        assumptions.append(
            f"ASSUMPTION: Only 1 data point ({v}). "
            f"P10 set to 70% of value, P90 set to 140% of value (±30% range)."
        )
        return p10, p50, p90, assumptions

    if len(values) == 2:
        low = min(values)
        high = max(values)
        spread = high - low
        p10 = low - spread * 0.2
        p50 = (low + high) / 2
        p90 = high + spread * 0.2
        assumptions.append(
            f"ASSUMPTION: Only 2 data points ({low}, {high}). "
            f"P50 = midpoint, P10/P90 extended by 20% of spread."
        )
        return max(0, p10), p50, p90, assumptions

    # 3+ values — standard percentile
    p10, p50, p90 = _compute_percentiles(values)
    return p10, p50, p90, assumptions


def triangulate_metric(data_points: list[DataPoint]) -> TriangulatedEstimate:
    """
    Triangulate multiple data points for a single metric.
    1. Weight by confidence
    2. Detect and remove outliers
    3. Compute 3-point estimate (P10/P50/P90)
    4. If fewer than 3 data points, interpolate and label
    """
    if not data_points:
        return TriangulatedEstimate(
            metric="unknown",
            method="none",
            p10=0, p50=0, p90=0,
            unit="unknown",
            n_sources=0,
            n_after_outlier_removal=0,
            assumptions=["No data points available for this metric."],
            derivation="No data points provided.",
            confidence_note="⚠️ No data — cannot estimate",
        )

    metric = data_points[0].metric
    unit = data_points[0].unit
    source_ids = list({dp.source_id for dp in data_points})

    # Extract values
    values = [dp.value for dp in data_points]
    n_original = len(values)

    # Build derivation narrative
    derivation_lines = [
        f"Metric: {metric}",
        f"Input data points (n={n_original}):",
    ]
    for dp in data_points:
        derivation_lines.append(
            f"  - {dp.value} {unit} (source: {dp.source_title}, confidence: {dp.confidence})"
        )

    # Outlier removal
    filtered, outliers = _detect_outliers_iqr(values)
    n_filtered = len(filtered)

    if outliers:
        derivation_lines.append(f"\nOutlier removal (IQR method):")
        derivation_lines.append(f"  Removed {len(outliers)} outlier(s): {outliers}")
        derivation_lines.append(f"  Remaining: {n_filtered} data points")

    # Compute estimates
    all_assumptions = []
    if n_filtered >= 3:
        p10, p50, p90 = _compute_percentiles(filtered)
        method = "statistical"
        derivation_lines.append(f"\nPercentile computation (n={n_filtered}):")
    else:
        p10, p50, p90, interp_assumptions = _interpolate_missing(filtered, metric)
        all_assumptions.extend(interp_assumptions)
        method = "interpolated"
        derivation_lines.append(f"\nInterpolation applied (n={n_filtered} < 3):")

    derivation_lines.append(f"  P10 = {p10:,.2f} {unit}")
    derivation_lines.append(f"  P50 = {p50:,.2f} {unit}")
    derivation_lines.append(f"  P90 = {p90:,.2f} {unit}")

    # Confidence note
    if n_filtered >= 5:
        confidence_note = "✅ High confidence — 5+ data points"
    elif n_filtered >= 3:
        confidence_note = "⚡ Moderate confidence — 3-4 data points"
    elif n_filtered >= 1:
        confidence_note = "⚠️ Low confidence — fewer than 3 data points, interpolation used"
    else:
        confidence_note = "❌ No data — cannot estimate"

    return TriangulatedEstimate(
        metric=metric,
        method=method,
        p10=round(p10, 2),
        p50=round(p50, 2),
        p90=round(p90, 2),
        unit=unit,
        n_sources=n_original,
        n_after_outlier_removal=n_filtered,
        outliers_removed=outliers,
        assumptions=all_assumptions,
        derivation="\n".join(derivation_lines),
        source_ids=source_ids,
        confidence_note=confidence_note,
    )


def triangulate_all(data_points: list[DataPoint]) -> list[TriangulatedEstimate]:
    """
    Group data points by metric and triangulate each group.
    Returns a list of TriangulatedEstimate objects.
    """
    # Group by metric
    by_metric: dict[str, list[DataPoint]] = {}
    for dp in data_points:
        by_metric.setdefault(dp.metric, []).append(dp)

    results = []
    for metric, points in by_metric.items():
        estimate = triangulate_metric(points)
        results.append(estimate)

    return results
