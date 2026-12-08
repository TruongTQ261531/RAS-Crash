"""Small, protocol-neutral evaluation and split auditing utilities."""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from heapq import heappop, heappush
from numbers import Integral

import numpy as np
from numpy.typing import ArrayLike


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
