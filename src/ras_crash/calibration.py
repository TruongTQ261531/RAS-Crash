"""Threshold calibration on externally selected normal development scores."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

import numpy as np
from numpy.typing import ArrayLike, NDArray

from .evaluation import _group_rows


def _available_scores(
    scores: ArrayLike, available: ArrayLike | None,
) -> tuple[NDArray[np.float64], NDArray[np.bool_]]:
    values = np.asarray(scores)
    if values.ndim != 1 or not values.size or values.dtype.kind not in "fiu":
        raise ValueError("scores must be a nonempty numeric vector")
    values = values.astype(np.float64, copy=False)
    mask = ~np.isnan(values) if available is None else np.asarray(available)
    if mask.dtype.kind != "b" or mask.shape != values.shape:
        raise ValueError("availability must be a boolean vector aligned with scores")
    if not np.isfinite(values[mask]).all():
        raise ValueError("available scores must be finite")
    return values, mask


@dataclass(frozen=True, eq=False)
class CalibrationDecision:
    alarms: NDArray[np.bool_]
    accepted: NDArray[np.bool_]


@dataclass(frozen=True)
class QuantileCalibration:
    """Fitted normal-score quantile thresholds, pooled or keyed by observed quality."""

    quantile: float
    minimum_count: int
    pooled_threshold: float | None
    thresholds: Mapping[str, float]
    normal_counts: Mapping[str, int]
    total_available_normals: int
    stratified: bool

    def decide(
        self, scores: ArrayLike, *, quality_groups: ArrayLike | None = None,
        available: ArrayLike | None = None,
    ) -> CalibrationDecision:
        """Apply fixed thresholds. Unsupported or unavailable rows abstain."""
        values, mask = _available_scores(scores, available)
        if self.stratified != (quality_groups is not None):
            raise ValueError("quality group presence must match calibration")
        applied = np.full(values.shape, np.nan)
        if self.stratified:
            for group, rows in _group_rows(quality_groups, len(values)).items():
                if group in self.thresholds:
                    applied[rows] = self.thresholds[group]
        elif self.pooled_threshold is not None:
            applied.fill(self.pooled_threshold)
        accepted = mask & np.isfinite(applied)
        return CalibrationDecision(accepted & (values >= applied), accepted)


def fit_quantile_calibration(
    normal_scores: ArrayLike, *, quantile: float, minimum_count: int,
    quality_groups: ArrayLike | None = None, available: ArrayLike | None = None,
) -> QuantileCalibration:
    """Use the higher empirical quantile and alarm at scores at or above it.

    Calibrate using development normals only. This empirical rule carries no
    distribution-free false-positive guarantee under ties, dependence or shift.
    """
    if (
        not np.isscalar(quantile) or np.asarray(quantile).dtype.kind not in "fiu"
        or not 0 < quantile < 1
    ):
        raise ValueError("quantile must be between 0 and 1, exclusive")
    if type(minimum_count) is not int or minimum_count < 1:
        raise ValueError("minimum_count must be a positive integer")
    values, mask = _available_scores(normal_scores, available)
    observed = values[mask]
    pooled = None
    counts = {}
    thresholds = {}
    if quality_groups is None:
        if observed.size >= minimum_count:
            pooled = float(np.quantile(observed, quantile, method="higher"))
    else:
        for group, rows in _group_rows(quality_groups, len(values)).items():
            scores = values[rows[mask[rows]]]
            counts[group] = len(scores)
            if len(scores) >= minimum_count:
                thresholds[group] = float(np.quantile(scores, quantile, method="higher"))
    return QuantileCalibration(
        float(quantile), minimum_count, pooled, MappingProxyType(thresholds),
        MappingProxyType(counts), len(observed), quality_groups is not None,
    )
