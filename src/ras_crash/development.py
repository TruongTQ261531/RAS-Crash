"""Aggregate clipping-exposure checks for canonical development windows."""

from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from numbers import Real

import numpy as np
from numpy.typing import NDArray

from .evaluation import SplitWindow, audit_split_leakage
from .sensors import SensorStream


@dataclass(frozen=True)
class DevelopmentWindow:
    """One canonical window per source event or documented normal interval."""

    event_id: str
    label: str
    window: SplitWindow
    stream: SensorStream | None


@dataclass(frozen=True)
class GroupSupport:
    known_groups: int
    windows_without_id: int


@dataclass(frozen=True)
class AxisEvidence:
    split: str
    label: str
    event_count: int
    observed_events: int
    absent_stream_events: int
    observed_samples: int
    masked_samples: int
    group_support: dict[str, GroupSupport]
    observed_clusters: int
    observed_minimum: float | None
    observed_maximum: float | None
    median_event_absolute_peak: float | None
    p95_event_absolute_peak: float | None
    events_at_a_rail: int | None
    events_outside_rails: int | None
    clusters_outside_rails: int | None
    peak_alarm_events: int | None
    peak_alarms_lost_after_clipping: int | None
    clusters_with_lost_peak_alarms: int | None


@dataclass(frozen=True)
class DevelopmentEvidence:
    axis: str
    unit: str | None
    rails: tuple[float, float] | None
    cluster_namespace: str
    peak_threshold: float | None
    strata: tuple[AxisEvidence, ...]
    cross_split_findings: dict[str, int]
    duplicate_content_digests: int
    windows_without_content_digest: int


def summarize_development_axis(
    events: Iterable[DevelopmentWindow], *, axis: str, development_splits: Sequence[str],
    cluster_namespace: str, rails: tuple[float, float] | None = None,
    peak_threshold: float | None = None,
) -> DevelopmentEvidence:
    """Summarize one channel in a bounded pilot after license and provenance checks.

    The caller supplies canonical event IDs and scopes group IDs and time ranges.
    A declared rail is a test limit in the channel's units. Equality at a rail
    and strict exceedance are reported separately. Only strict exceedance shows
    which observed events would change under ideal hard clipping. Counts of
    distinct cluster IDs require independent acquisition evidence to interpret.
    An optional fixed peak threshold reports alarm losses using the same mask.
    """
    if not all(isinstance(name, str) and name.strip() for name in (axis, cluster_namespace)):
        raise ValueError("axis and cluster namespace must be nonempty strings")
    if isinstance(development_splits, str) or not development_splits:
        raise ValueError("explicit allowed development splits are required")
    if any(not isinstance(name, str) or not name.strip() for name in development_splits):
        raise ValueError("development split names must be nonempty strings")
    if rails is not None:
        if len(rails) != 2 or any(
            not isinstance(limit, Real) or isinstance(limit, bool) or not np.isfinite(limit)
            for limit in rails
        ) or rails[0] >= rails[1]:
            raise ValueError("rails require ordered finite lower and upper limits")
        rails = (float(rails[0]), float(rails[1]))

    if peak_threshold is not None and (
        rails is None or not rails[0] < 0 < rails[1]
        or not isinstance(peak_threshold, Real) or isinstance(peak_threshold, bool)
        or not np.isfinite(peak_threshold) or peak_threshold <= 0
    ):
        raise ValueError("peak threshold requires a positive finite value and rails spanning zero")

    allowed = set(development_splits)
    units: set[str] = set()
    event_ids: set[str] = set()
    windows: list[SplitWindow] = []
    strata: dict[tuple[str, str], list[tuple[DevelopmentWindow, int | None]]] = defaultdict(list)
    for event in events:
        if any(not isinstance(key, str) or not key.strip() for key in (event.event_id, event.label)):
            raise ValueError("event IDs and labels must be nonempty strings")
        if event.window.split not in allowed:
            raise ValueError("window is outside the declared development splits")
        if event.event_id in event_ids:
            raise ValueError("duplicate canonical event ID")
        event_ids.add(event.event_id)
        windows.append(event.window)
        column = None
        if event.stream is not None:
            if axis not in event.stream.channels:
                raise ValueError("present stream is missing the requested axis")
            column = event.stream.channels.index(axis)
            units.add(event.stream.units[column])
            timestamps = event.stream.timestamps_ns
            if timestamps[0] < event.window.start_ns or timestamps[-1] >= event.window.stop_ns:
                raise ValueError("stream timestamps must be inside the source window")
        strata[event.window.split, event.label].append((event, column))
    if not windows or len(units) > 1:
        raise ValueError("evidence requires windows and consistent channel units")

    findings = Counter(finding.kind for finding in audit_split_leakage(windows))
    digests = Counter(window.content_sha256 for window in windows)
    unhashed = digests.pop(None, 0)
    return DevelopmentEvidence(
        axis=axis, unit=next(iter(units), None), rails=rails, cluster_namespace=cluster_namespace,
        peak_threshold=float(peak_threshold) if peak_threshold is not None else None,
        strata=tuple(_summarize_stratum(key, entries, cluster_namespace, rails, peak_threshold)
                     for key, entries in sorted(strata.items())),
        cross_split_findings=dict(sorted(findings.items())),
        duplicate_content_digests=sum(count > 1 for count in digests.values()),
        windows_without_content_digest=unhashed,
    )


def _summarize_stratum(
    key: tuple[str, str], entries: list[tuple[DevelopmentWindow, int | None]],
    cluster_namespace: str, rails: tuple[float, float] | None, peak_threshold: float | None,
) -> AxisEvidence:
    group_ids: dict[str, set[str]] = defaultdict(set)
    groups_present: Counter[str] = Counter()
    observed_clusters: set[str] = set()
    outside_clusters: set[str] = set()
    lost_alarm_clusters: set[str] = set()
    minima: list[float] = []
    maxima: list[float] = []
    peaks: list[float] = []
    observed = masked = absent = at_rail = outside = 0
    peak_alarms = lost_alarms = 0
    for event, column in entries:
        groups = dict(event.window.groups)
        for name, identifier in groups.items():
            group_ids[name].add(identifier)
            groups_present[name] += 1
        if event.stream is None:
            absent += 1
            continue
        mask: NDArray[np.bool_] = event.stream.valid[:, column]
        values = event.stream.values[:, column][mask]
        observed += values.size
        masked += mask.size - values.size
        if not values.size:
            continue
        cluster = groups.get(cluster_namespace)
        if cluster is not None:
            observed_clusters.add(cluster)
        low, high = float(values.min()), float(values.max())
        minima.append(low)
        maxima.append(high)
        peak = max(abs(low), abs(high))
        peaks.append(peak)
        if rails is not None:
            at_rail += int(np.any((values == rails[0]) | (values == rails[1])))
            if low < rails[0] or high > rails[1]:
                outside += 1
                if cluster is not None:
                    outside_clusters.add(cluster)
            if peak_threshold is not None and peak >= peak_threshold:
                peak_alarms += 1
                # Clipping is monotone, so only the extrema are needed here.
                clipped_low = min(max(low, rails[0]), rails[1])
                clipped_high = min(max(high, rails[0]), rails[1])
                clipped_peak = max(abs(clipped_low), abs(clipped_high))
                if clipped_peak < peak_threshold:
                    lost_alarms += 1
                    if cluster is not None:
                        lost_alarm_clusters.add(cluster)
    namespaces = group_ids.keys() | {"session", "vehicle", "route", cluster_namespace}
    support = {
        name: GroupSupport(len(group_ids[name]), len(entries) - groups_present[name])
        for name in sorted(namespaces)
    }
    median, p95 = (float(x) for x in np.quantile(peaks, [0.5, 0.95])) if peaks else (None, None)
    return AxisEvidence(
        split=key[0], label=key[1], event_count=len(entries), observed_events=len(peaks),
        absent_stream_events=absent, observed_samples=observed, masked_samples=masked,
        group_support=support, observed_clusters=len(observed_clusters),
        observed_minimum=min(minima, default=None), observed_maximum=max(maxima, default=None),
        median_event_absolute_peak=median, p95_event_absolute_peak=p95,
        events_at_a_rail=at_rail if rails is not None else None,
        events_outside_rails=outside if rails is not None else None,
        clusters_outside_rails=len(outside_clusters) if rails is not None else None,
        peak_alarm_events=peak_alarms if peak_threshold is not None else None,
        peak_alarms_lost_after_clipping=lost_alarms if peak_threshold is not None else None,
        clusters_with_lost_peak_alarms=len(lost_alarm_clusters) if peak_threshold is not None else None,
    )
