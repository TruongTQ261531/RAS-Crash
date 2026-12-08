"""Diagnostics derived from available samples and declared acquisition metadata."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from .sensors import SensorRecording, SensorStream


@dataclass(frozen=True)
class ChannelQuality:
    observed: int
    missing: int
    missing_runs: int
    longest_missing_run: int
    distinct_values: int
    adjacent_observed_pairs: int
    repeated_pairs: int
    rail_hits: int | None
    longest_rail_run: int | None
    on_grid_fraction: float | None

    @property
    def missing_fraction(self) -> float:
        return self.missing / (self.observed + self.missing)

    @property
    def rail_fraction(self) -> float | None:
        return self.rail_hits / self.observed if self.observed and self.rail_hits is not None else None

    @property
    def repeated_fraction(self) -> float | None:
        return self.repeated_pairs / self.adjacent_observed_pairs if self.adjacent_observed_pairs else None


def _runs(mask: NDArray[np.bool_]) -> tuple[int, int]:
    transitions = np.flatnonzero(np.diff(mask, prepend=False, append=False))
    lengths = transitions[1::2] - transitions[::2]
    return len(lengths), int(lengths.max(initial=0))


def _check_channels(stream: SensorStream, settings: Mapping, label: str) -> None:
    if set(settings) - set(stream.channels):
        raise ValueError(f"{label} contains unknown channels")


def _grid_fraction(values: NDArray[np.float64], step: float) -> float | None:
    if not np.isfinite(step) or step <= 0:
        raise ValueError("grid steps must be finite and positive")
    if not values.size:
        return None
    with np.errstate(over="ignore", invalid="ignore"):
        # The zero-origin grid is a diagnostic in the reported units. Beyond this
        # range float64 cannot resolve fractional grid coordinates reliably.
        ratios = values / step
        if np.any(np.abs(ratios) >= 2**52):
            return None
        return float(np.mean(np.abs(ratios - np.rint(ratios)) <= 1e-6))


def diagnose_stream(
    stream: SensorStream, *,
    rails: Mapping[str, tuple[float, float]] | None = None,
    grid_steps: Mapping[str, float] | None = None,
) -> dict[str, ChannelQuality]:
    """Summarize the supplied window. Missing runs count represented sample rows.

    Use documented rail limits and optional zero-origin grid steps in channel units.
    Rail hits and grid agreement are indicators. Either can occur in valid signals.
    """
    rails = {} if rails is None else rails
    grid_steps = {} if grid_steps is None else grid_steps
    _check_channels(stream, rails, "rails")
    _check_channels(stream, grid_steps, "grid steps")
    result = {}
    for index, name in enumerate(stream.channels):
        observed = stream.valid[:, index]
        values = stream.values[:, index]
        present = values[observed]
        run_count, longest_gap = _runs(~observed)
        adjacent = observed[1:] & observed[:-1]
        repeated = adjacent & (values[1:] == values[:-1])
        rail_hits = longest_rail = None
        if name in rails:
            lower, upper = rails[name]
            if not np.isfinite(lower) or not np.isfinite(upper) or lower >= upper:
                raise ValueError("rails must be finite and ordered")
            low_hit = observed & (values <= lower)
            high_hit = observed & (values >= upper)
            rail_hits = int(np.count_nonzero(low_hit | high_hit))
            longest_rail = max(_runs(low_hit)[1], _runs(high_hit)[1])
        on_grid = _grid_fraction(present, grid_steps[name]) if name in grid_steps else None
        result[name] = ChannelQuality(
            observed=len(present), missing=len(values) - len(present), missing_runs=run_count,
            longest_missing_run=longest_gap, distinct_values=int(np.unique(present).size),
            adjacent_observed_pairs=int(np.count_nonzero(adjacent)),
            repeated_pairs=int(np.count_nonzero(repeated)), rail_hits=rail_hits,
            longest_rail_run=longest_rail, on_grid_fraction=on_grid,
        )
    return result


def modality_availability(
    recording: SensorRecording, modalities: Sequence[str],
) -> NDArray[np.bool_]:
    """Return one flag per requested modality in order, true if any value is observed."""
    return np.array([
        name in recording.streams and np.any(recording.streams[name].valid)
        for name in modalities
    ], dtype=bool)
