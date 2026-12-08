"""Small, protocol-neutral evaluation and split auditing utilities."""

from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from heapq import heappop, heappush
from numbers import Integral

import numpy as np
from numpy.typing import ArrayLike, NDArray

from .degradations import seeded_rng


@dataclass(frozen=True)
class BinaryEvaluation:
    positive_support: int
    negative_support: int
    evaluated: int
    total: int
    true_positive: int
    false_positive: int
    true_negative: int
    false_negative: int

    @property
    def coverage(self) -> float:
        return self.evaluated / self.total

    @property
    def precision(self) -> float | None:
        denominator = self.true_positive + self.false_positive
        return self.true_positive / denominator if denominator else None

    @property
    def recall(self) -> float | None:
        denominator = self.true_positive + self.false_negative
        return self.true_positive / denominator if denominator else None

    @property
    def f1(self) -> float | None:
        denominator = 2 * self.true_positive + self.false_positive + self.false_negative
        return 2 * self.true_positive / denominator if denominator else None


def evaluate_binary(
    labels: ArrayLike, scores: ArrayLike, *, threshold: float,
    valid: ArrayLike | None = None,
) -> BinaryEvaluation:
    """Evaluate labelled rows with finite scores at a caller-supplied threshold."""
    truth = np.asarray(labels)
    predictions = np.asarray(scores)
    if (
        truth.ndim != 1 or not truth.size or truth.shape != predictions.shape
        or truth.dtype.kind not in "biu" or not np.all((truth == 0) | (truth == 1))
        or predictions.dtype.kind not in "fiu"
    ):
        raise ValueError("expected aligned nonempty vectors of binary labels and real scores")
    if not np.isscalar(threshold) or np.asarray(threshold).dtype.kind not in "fiu":
        raise ValueError("threshold must be a finite real number")
    mask = np.ones(truth.shape, dtype=bool) if valid is None else np.asarray(valid)
    if mask.dtype.kind != "b" or mask.shape != truth.shape:
        raise ValueError("valid must be a boolean vector aligned with the labels")
    if not np.isfinite(threshold) or not np.all(np.isfinite(predictions[mask])):
        raise ValueError("threshold and evaluated scores must be finite")
    positive = truth[mask].astype(bool)
    selected = predictions[mask] >= threshold
    return BinaryEvaluation(
        positive_support=int(np.count_nonzero(positive)),
        negative_support=int(np.count_nonzero(~positive)),
        evaluated=int(positive.size),
        total=int(truth.size),
        true_positive=int(np.count_nonzero(positive & selected)),
        false_positive=int(np.count_nonzero(~positive & selected)),
        true_negative=int(np.count_nonzero(~positive & ~selected)),
        false_negative=int(np.count_nonzero(positive & ~selected)),
    )


@dataclass(frozen=True)
class SelectiveEvaluation:
    conditional: BinaryEvaluation
    total_positive: int
    total_negative: int

    @property
    def coverage(self) -> float:
        return self.conditional.coverage

    @property
    def positive_coverage(self) -> float | None:
        return self.conditional.positive_support / self.total_positive if self.total_positive else None

    @property
    def negative_coverage(self) -> float | None:
        return self.conditional.negative_support / self.total_negative if self.total_negative else None

    @property
    def unconditional_recall(self) -> float | None:
        return self.conditional.true_positive / self.total_positive if self.total_positive else None

    @property
    def unconditional_fpr(self) -> float | None:
        return self.conditional.false_positive / self.total_negative if self.total_negative else None

    @property
    def conditional_fpr(self) -> float | None:
        count = self.conditional.negative_support
        return self.conditional.false_positive / count if count else None

    @property
    def selective_risk(self) -> float | None:
        accepted = self.conditional.evaluated
        errors = self.conditional.false_negative + self.conditional.false_positive
        return errors / accepted if accepted else None


def _selective_inputs(
    labels: ArrayLike, alarms: ArrayLike, accepted: ArrayLike,
) -> tuple[NDArray[np.bool_], NDArray[np.bool_], NDArray[np.bool_]]:
    truth, alarms, accepted = map(np.asarray, (labels, alarms, accepted))
    if (
        truth.ndim != 1 or not truth.size or truth.shape != alarms.shape
        or truth.shape != accepted.shape or truth.dtype.kind not in "biu"
        or not np.all((truth == 0) | (truth == 1))
        or alarms.dtype.kind != "b" or accepted.dtype.kind != "b"
    ):
        raise ValueError("expected aligned binary labels and boolean alarm and acceptance masks")
    if np.any(alarms & ~accepted):
        raise ValueError("abstained rows cannot produce alarms")
    return truth.astype(bool), alarms, accepted


def _selective_summary(
    truth: NDArray[np.bool_], alarms: NDArray[np.bool_], accepted: NDArray[np.bool_],
) -> SelectiveEvaluation:
    positives = int(np.count_nonzero(truth))
    conditional = evaluate_binary(truth, alarms.astype(np.uint8), threshold=1, valid=accepted)
    return SelectiveEvaluation(conditional, positives, len(truth) - positives)


def evaluate_selective(
    labels: ArrayLike, alarms: ArrayLike, *, accepted: ArrayLike,
) -> SelectiveEvaluation:
    """Count abstentions as non-detections in unconditional recall and FPR."""
    return _selective_summary(*_selective_inputs(labels, alarms, accepted))


def _group_rows(groups: ArrayLike, count: int) -> dict[str, NDArray[np.intp]]:
    values = np.asarray(groups, dtype=object)
    if values.shape != (count,) or any(
        not isinstance(value, str) or not value.strip() for value in values
    ):
        raise ValueError("group IDs must be aligned nonempty strings")
    names, codes, sizes = np.unique(values, return_inverse=True, return_counts=True)
    rows = np.split(np.argsort(codes, kind="stable"), np.cumsum(sizes)[:-1])
    return dict(zip(names, rows, strict=True))


@dataclass(frozen=True)
class WorstGroupFPR:
    group: str | None
    fpr: float | None
    minimum_negatives: int
    per_group: tuple[tuple[str, SelectiveEvaluation], ...]


def worst_group_fpr(
    labels: ArrayLike, alarms: ArrayLike, *, accepted: ArrayLike, groups: ArrayLike,
    minimum_negatives: int = 1,
) -> WorstGroupFPR:
    """Find the highest unconditional FPR among observed groups with enough negatives.

    Report all observed groups with their coverage and support. On a tie, return
    the first group in sorted order. Callers verify that required groups appear.
    """
    if type(minimum_negatives) is not int or minimum_negatives < 1:
        raise ValueError("minimum_negatives must be a positive integer")
    truth, decisions, mask = _selective_inputs(labels, alarms, accepted)
    per_group = tuple(
        (name, _selective_summary(truth[rows], decisions[rows], mask[rows]))
        for name, rows in _group_rows(groups, len(truth)).items()
    )
    supported = [
        (name, result.unconditional_fpr) for name, result in per_group
        if result.total_negative >= minimum_negatives
    ]
    group, fpr = max(supported, key=lambda item: item[1]) if supported else (None, None)
    return WorstGroupFPR(group, fpr, minimum_negatives, per_group)


@dataclass(frozen=True)
class GroupBootstrapInterval:
    estimate: float | None
    lower: float | None
    upper: float | None
    confidence: float
    group_count: int
    usable_resamples: int
    discarded_resamples: int


def group_bootstrap_ci(
    groups: ArrayLike, statistic: Callable[[NDArray[np.intp]], float | None], *,
    seed: int, resamples: int, confidence: float,
) -> GroupBootstrapInterval:
    """Percentile interval from resampling whole independent groups with replacement.

    The callback receives the sampled row indices, including all rows each time
    a group is drawn. Use the same indices for paired comparisons. Return None
    for undefined statistics. Bounds require a point estimate and two usable draws.
    """
    if type(resamples) is not int or resamples < 2:
        raise ValueError("resamples must be an integer of at least two")
    if (
        not np.isscalar(confidence) or np.asarray(confidence).dtype.kind not in "fiu"
        or not 0 < confidence < 1
    ):
        raise ValueError("confidence must be between 0 and 1, exclusive")
    values = np.asarray(groups, dtype=object)
    if values.ndim != 1 or not values.size:
        raise ValueError("groups must be a nonempty vector")
    by_group = tuple(_group_rows(values, len(values)).values())
    group_count = len(by_group)
    if group_count < 2:
        raise ValueError("cluster bootstrap requires at least two independent groups")
    rng = seeded_rng(seed, "group-bootstrap")

    def evaluate(rows: NDArray[np.intp]) -> float | None:
        score = statistic(rows)
        if score is None:
            return None
        if not np.isscalar(score) or np.asarray(score).dtype.kind not in "fiu" or not np.isfinite(score):
            raise ValueError("bootstrap statistic must return a finite number or None")
        return float(score)

    estimate = evaluate(np.arange(len(values), dtype=np.intp))
    samples = []
    for _ in range(resamples):
        sampled = rng.integers(group_count, size=group_count)
        result = evaluate(np.concatenate([by_group[index] for index in sampled]))
        if result is not None:
            samples.append(result)
    lower = upper = None
    if estimate is not None and len(samples) >= 2:
        tail = (1 - confidence) / 2
        bounds = np.quantile(samples, [tail, 1 - tail])
        lower, upper = map(float, bounds)
    return GroupBootstrapInterval(
        estimate, lower, upper, float(confidence), group_count,
        len(samples), resamples - len(samples),
    )


@dataclass(frozen=True)
class SplitWindow:
    sample_id: str
    split: str
    timeline: str
    start_ns: int
    stop_ns: int
    groups: tuple[tuple[str, str], ...] = ()
    content_sha256: str | None = None

    def __post_init__(self) -> None:
        if any(not isinstance(value, str) or not value.strip() for value in
               (self.sample_id, self.split, self.timeline)):
            raise ValueError("sample ID, split and timeline must be nonempty strings")
        if (
            not isinstance(self.start_ns, Integral) or isinstance(self.start_ns, bool)
            or not isinstance(self.stop_ns, Integral) or isinstance(self.stop_ns, bool)
            or self.start_ns >= self.stop_ns
        ):
            raise ValueError("a window must have ordered integer bounds [start_ns, stop_ns)")
        object.__setattr__(self, "start_ns", int(self.start_ns))
        object.__setattr__(self, "stop_ns", int(self.stop_ns))
        groups = tuple(self.groups)
        if any(not isinstance(group, (list, tuple)) for group in groups):
            raise ValueError("groups must contain pairs of group kinds and IDs")
        groups = tuple(tuple(group) for group in groups)
        if any(
            len(group) != 2 or any(not isinstance(value, str) or not value.strip() for value in group)
            for group in groups
        ) or len({kind for kind, _ in groups}) != len(groups):
            raise ValueError("groups require one nonempty ID per distinct group kind")
        object.__setattr__(self, "groups", groups)
        digest = self.content_sha256
        if digest is not None and (
            not isinstance(digest, str) or len(digest) != 64
            or any(char not in "0123456789abcdef" for char in digest)
        ):
            raise ValueError("content_sha256 must be a lowercase SHA-256 hex digest")


@dataclass(frozen=True, order=True)
class LeakageFinding:
    kind: str
    key: str
    splits: tuple[str, ...]
    sample_ids: tuple[str, ...] = ()


def _shared_findings(
    buckets: Mapping[tuple[str, str], set[str]],
) -> list[LeakageFinding]:
    return [
        LeakageFinding(kind, key, tuple(sorted(splits)))
        for (kind, key), splits in buckets.items() if len(splits) > 1
    ]


def audit_split_leakage(windows: Iterable[SplitWindow]) -> tuple[LeakageFinding, ...]:
    """Report cross-split sample/group/content reuse and overlap on shared timelines."""
    buckets: dict[tuple[str, str], set[str]] = defaultdict(set)
    timelines: dict[str, list[SplitWindow]] = defaultdict(list)
    for window in windows:
        buckets["sample_id", window.sample_id].add(window.split)
        for namespace, identifier in window.groups:
            buckets[f"group:{namespace}", identifier].add(window.split)
        if window.content_sha256 is not None:
            buckets["content_sha256", window.content_sha256].add(window.split)
        timelines[window.timeline].append(window)
    findings = _shared_findings(buckets)
    for timeline, entries in timelines.items():
        entries.sort(key=lambda item: item.start_ns)
        expirations: list[tuple[int, int]] = []
        active: dict[str, set[int]] = defaultdict(set)
        for index, current in enumerate(entries):
            while expirations and expirations[0][0] <= current.start_ns:
                _, expired = heappop(expirations)
                split = entries[expired].split
                active[split].remove(expired)
                if not active[split]:
                    del active[split]
            for split, indices in active.items():
                if split == current.split:
                    continue
                for match in indices:
                    findings.append(LeakageFinding(
                        "temporal_overlap", timeline, tuple(sorted((split, current.split))),
                        tuple(sorted((current.sample_id, entries[match].sample_id))),
                    ))
            active[current.split].add(index)
            heappush(expirations, (current.stop_ns, index))
    return tuple(sorted(set(findings)))
