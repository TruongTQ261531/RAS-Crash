"""Composable perturbations with explicit masks and random generators."""

from collections.abc import Mapping
import hashlib

import numpy as np
from numpy.typing import ArrayLike

from .sensors import SensorStream


def validate_seed(seed: int) -> None:
    if type(seed) is not int or not 0 <= seed < 2**64:
        raise ValueError("seed must be an integer in [0, 2**64)")


def seeded_rng(seed: int, namespace: str) -> np.random.Generator:
    """Give each operation a reproducible PCG64 stream without global RNG state."""
    validate_seed(seed)
    if not isinstance(namespace, str) or not namespace:
        raise ValueError("namespace must be a nonempty string")
    digest = hashlib.sha256(namespace.encode("utf-8")).digest()
    entropy = int.from_bytes(digest, "little")
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, entropy])))


def _axis_values(
    stream: SensorStream, value: float | Mapping[str, float], label: str,
) -> ArrayLike:
    if isinstance(value, Mapping):
        if set(value) != set(stream.channels):
            raise ValueError(f"{label} mapping must contain exactly {stream.channels}")
        value = [value[channel] for channel in stream.channels]
    elif np.ndim(value) != 0:
        raise ValueError(f"{label} must be a scalar or a mapping by channel name")
    numbers = np.asarray(value)
    if numbers.dtype.kind not in "fiu" or not np.all(np.isfinite(numbers)):
        raise ValueError(f"{label} must contain finite numbers")
    return numbers.astype(np.float64)


def clip(
    stream: SensorStream, *, lower: float | Mapping[str, float],
    upper: float | Mapping[str, float],
) -> SensorStream:
    low = _axis_values(stream, lower, "lower")
    high = _axis_values(stream, upper, "upper")
    if np.any(low >= high):
        raise ValueError("clipping requires lower < upper for each channel")
    return stream.with_observations(np.clip(stream.values, low, high), stream.valid)


def gaussian_noise(
    stream: SensorStream, *, std: float | Mapping[str, float], rng: np.random.Generator,
) -> SensorStream:
    scale = _axis_values(stream, std, "std")
    if np.any(scale < 0):
        raise ValueError("noise standard deviations must be nonnegative")
    noise = rng.normal(scale=scale, size=stream.values.shape)
    return stream.with_observations(stream.values + noise, stream.valid)


def quantize(stream: SensorStream, *, step: float | Mapping[str, float]) -> SensorStream:
    """Round to a zero-origin grid using nearest, ties to even."""
    spacing = _axis_values(stream, step, "step")
    if np.any(spacing <= 0):
        raise ValueError("quantization steps must be positive")
    with np.errstate(over="raise", invalid="raise"):
        values = np.rint(stream.values / spacing) * spacing
    return stream.with_observations(values, stream.valid)


def random_missing(
    stream: SensorStream, *, probability: float, rng: np.random.Generator,
) -> SensorStream:
    """Drop observations independently per element."""
    if type(probability) not in (int, float) or not 0 <= probability <= 1:
        raise ValueError("missing probability must be a number in [0, 1]")
    valid = stream.valid & (rng.random(stream.values.shape) >= probability)
    return stream.with_observations(stream.values, valid)


def block_missing(
    stream: SensorStream, *, length: int, rng: np.random.Generator,
) -> SensorStream:
    """Drop one contiguous block of sample rows across the stream's channels."""
    if type(length) is not int or not 1 <= length <= len(stream.timestamps_ns):
        raise ValueError("block length must be between 1 and the stream sample count")
    start = int(rng.integers(len(stream.timestamps_ns) - length + 1))
    valid = stream.valid.copy()
    valid[start:start + length] = False
    return stream.with_observations(stream.values, valid)


def modality_dropout(stream: SensorStream) -> SensorStream:
    """Mask an entire stream while retaining channel metadata and timestamps."""
    return stream.with_observations(stream.values, np.zeros_like(stream.valid))
