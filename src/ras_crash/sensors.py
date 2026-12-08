"""Sensor streams on explicit, potentially asynchronous acquisition clocks."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

import numpy as np
from numpy.typing import ArrayLike, NDArray

NS_PER_SECOND = 1_000_000_000
AXES = ("x", "y", "z")
IMU_UNITS = {"accelerometer": "m/s^2", "gyroscope": "rad/s"}
GPS_UNITS = {"latitude": "deg", "longitude": "deg", "altitude": "m"}
GPS_BOUNDS = {"latitude": 90.0, "longitude": 180.0}


def validate_timestamps(timestamps_ns: ArrayLike) -> NDArray[np.int64]:
    """Convert nonempty, strictly increasing integer nanoseconds to signed int64."""
    values = np.asarray(timestamps_ns)
    if values.ndim != 1 or not values.size or values.dtype.kind not in "iu":
        raise ValueError("timestamps must be a nonempty vector of integer nanoseconds")
    limits = np.iinfo(np.int64)
    if int(values.min()) < limits.min or int(values.max()) > limits.max:
        raise ValueError("timestamps must fit in signed int64")
    timestamps = values.astype(np.int64, copy=True)
    if np.any(timestamps[1:] <= timestamps[:-1]):
        raise ValueError("timestamps must increase strictly")
    if int(timestamps[-1]) - int(timestamps[0]) > limits.max:
        raise ValueError("timestamp span exceeds signed int64 nanoseconds")
    return timestamps


@dataclass(frozen=True)
class SamplingSummary:
    sample_count: int
    duration_ns: int
    nominal_rate_hz: float | None
    max_relative_jitter: float | None


def sampling_summary(timestamps_ns: ArrayLike) -> SamplingSummary:
    """Use the median sample interval for nominal rate and peak relative jitter."""
    timestamps = validate_timestamps(timestamps_ns)
    if timestamps.size == 1:
        return SamplingSummary(1, 0, None, None)
    intervals = np.diff(timestamps)
    median = float(np.median(intervals))
    jitter = float(np.max(np.abs(intervals - median)) / median)
    return SamplingSummary(
        timestamps.size, int(timestamps[-1]) - int(timestamps[0]),
        NS_PER_SECOND / median, jitter,
    )


@dataclass(frozen=True, eq=False)
class SensorStream:
    """Numeric features with a per-value mask where True denotes observed data.

    With no mask, NaN denotes missingness. Explicitly masked values become NaN.
    Observed values must be finite. Rows and channels stay in their given order.
    """

    timestamps_ns: ArrayLike
    values: ArrayLike
    channels: tuple[str, ...]
    units: tuple[str, ...]
    valid: ArrayLike | None = None

    def __post_init__(self) -> None:
        timestamps = validate_timestamps(self.timestamps_ns)
        if isinstance(self.channels, str) or isinstance(self.units, str):
            raise ValueError("channels and units must be sequences of names")
        channels = tuple(self.channels)
        units = tuple(self.units)
        if (
            not channels or len(channels) != len(units)
            or any(not isinstance(name, str) or not name.strip() for name in channels + units)
            or len(set(channels)) != len(channels)
        ):
            raise ValueError("channels must be unique, nonempty names with one unit each")
        raw = np.asarray(self.values)
        if raw.dtype.kind not in "fiu" or raw.shape != (timestamps.size, len(channels)):
            raise ValueError("values must be a real numeric matrix of shape (samples, channels)")
        values = raw.astype(np.float64, copy=True)
        if self.valid is None:
            valid = ~np.isnan(values)
        else:
            valid = np.array(self.valid, copy=True)
            if valid.dtype.kind != "b" or valid.shape != values.shape:
                raise ValueError("valid must be a boolean matrix of the same shape as values")
        if not np.all(np.isfinite(values[valid])):
            raise ValueError("observed values must be finite")
        values[~valid] = np.nan
        for array in (timestamps, values, valid):
            array.setflags(write=False)
        object.__setattr__(self, "timestamps_ns", timestamps)
        object.__setattr__(self, "values", values)
        object.__setattr__(self, "channels", channels)
        object.__setattr__(self, "units", units)
        object.__setattr__(self, "valid", valid)

    def with_observations(self, values: ArrayLike, valid: ArrayLike) -> "SensorStream":
        return SensorStream(self.timestamps_ns, values, self.channels, self.units, valid)


@dataclass(frozen=True, eq=False)
class SensorRecording:
    """Named streams for an acquisition. Modalities may use separate timelines."""

    streams: Mapping[str, SensorStream]

    def __post_init__(self) -> None:
        streams = dict(self.streams)
        if not streams:
            raise ValueError("a recording needs at least one stream")
        for name, stream in streams.items():
            if not isinstance(name, str) or not name.strip() or not isinstance(stream, SensorStream):
                raise ValueError("stream names must be nonempty and map to SensorStream objects")
            if name in IMU_UNITS and (
                stream.channels != AXES or stream.units != (IMU_UNITS[name],) * len(AXES)
            ):
                raise ValueError(f"{name} needs x/y/z channels in {IMU_UNITS[name]}")
            if name == "gps":
                _validate_gps(stream)
        object.__setattr__(self, "streams", MappingProxyType(streams))


def _validate_gps(stream: SensorStream) -> None:
    if not GPS_BOUNDS.keys() <= set(stream.channels):
        raise ValueError("gps needs latitude and longitude channels")
    for column, (name, unit) in enumerate(zip(stream.channels, stream.units, strict=True)):
        if name in GPS_UNITS and unit != GPS_UNITS[name]:
            raise ValueError(f"gps {name} must use {GPS_UNITS[name]}")
        if name in GPS_BOUNDS:
            observed = stream.values[stream.valid[:, column], column]
            if np.any(np.abs(observed) > GPS_BOUNDS[name]):
                raise ValueError(f"gps {name} exceeds {GPS_BOUNDS[name]} degrees")
