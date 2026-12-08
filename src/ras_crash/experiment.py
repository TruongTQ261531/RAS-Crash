"""Ordered perturbation configurations and reproducibility metadata."""

from collections.abc import Mapping
from dataclasses import dataclass
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import tomllib
from types import MappingProxyType
from typing import Any

import numpy as np

from . import degradations
from .sensors import SensorRecording

OPERATORS = {
    "clip": degradations.clip,
    "gaussian_noise": degradations.gaussian_noise,
    "quantize": degradations.quantize,
    "random_missing": degradations.random_missing,
    "block_missing": degradations.block_missing,
    "modality_dropout": degradations.modality_dropout,
}
REQUIRED_PARAMETERS = {
    "clip": {"lower", "upper"},
    "gaussian_noise": {"std"},
    "quantize": {"step"},
    "random_missing": {"probability"},
    "block_missing": {"length"},
    "modality_dropout": set(),
}
RANDOM_OPERATORS = {"gaussian_noise", "random_missing", "block_missing"}


@dataclass(frozen=True, eq=False)
class Operation:
    name: str
    stream: str
    operator: str
    parameters: Mapping[str, Any]

    def __post_init__(self) -> None:
        if not all(isinstance(item, str) and item.strip()
                   for item in (self.name, self.stream, self.operator)):
            raise ValueError("operation name, stream and operator must be nonempty strings")
        if (
            self.operator not in OPERATORS or not isinstance(self.parameters, Mapping)
            or self.parameters.keys() != REQUIRED_PARAMETERS[self.operator]
        ):
            raise ValueError(f"unknown operator or unexpected parameters for {self.operator!r}")
        # Restrict values to the numeric scalars and channel maps accepted by the operators.
        frozen = {}
        for name, value in self.parameters.items():
            items = value.values() if isinstance(value, Mapping) else (value,)
            if any(type(item) not in (int, float) or not np.isfinite(float(item)) for item in items):
                raise ValueError(f"{name} needs finite numeric values")
            if isinstance(value, Mapping):
                if not value or any(not isinstance(key, str) or not key.strip() for key in value):
                    raise ValueError(f"{name} needs nonempty channel names")
                value = MappingProxyType(dict(value))
            frozen[name] = value
        object.__setattr__(self, "parameters", MappingProxyType(frozen))

    def to_dict(self) -> dict:
        return {
            "name": self.name, "stream": self.stream, "operator": self.operator,
            "parameters": {
                key: dict(value) if isinstance(value, Mapping) else value
                for key, value in self.parameters.items()
            },
        }


@dataclass(frozen=True, eq=False)
class ExperimentConfig:
    seed: int
    operations: tuple[Operation, ...] = ()

    def __post_init__(self) -> None:
        degradations.validate_seed(self.seed)
        operations = tuple(self.operations)
        if any(not isinstance(operation, Operation) for operation in operations):
            raise ValueError("operations must contain Operation objects")
        if len({item.name for item in operations}) != len(operations):
            raise ValueError("operation names must be unique")
        object.__setattr__(self, "operations", operations)

    def to_dict(self) -> dict:
        return {"seed": self.seed, "operations": [item.to_dict() for item in self.operations]}


def load_config(path: str | Path) -> ExperimentConfig:
    with Path(path).open("rb") as source:
        raw = tomllib.load(source)
    if "seed" not in raw or raw.keys() - {"seed", "operations"}:
        raise ValueError("config requires seed and accepts only seed and operations")
    operations = raw.get("operations", [])
    if not isinstance(operations, list):
        raise ValueError("operations must be an array of tables")
    fields = {"name", "stream", "operator", "parameters"}
    if any(not isinstance(item, dict) or item.keys() != fields for item in operations):
        raise ValueError("every operation needs name, stream, operator and parameters")
    return ExperimentConfig(raw["seed"], tuple(Operation(**item) for item in operations))


def apply_config(recording: SensorRecording, config: ExperimentConfig) -> SensorRecording:
    """Apply operations in order, with an independent generator for each named operation."""
    streams = dict(recording.streams)
    for op in config.operations:
        if op.stream not in streams:
            raise ValueError(f"operation {op.name!r} targets absent stream {op.stream!r}")
        parameters = dict(op.parameters)
        if op.operator in RANDOM_OPERATORS:
            parameters["rng"] = degradations.seeded_rng(config.seed, op.name)
        streams[op.stream] = OPERATORS[op.operator](streams[op.stream], **parameters)
    return SensorRecording(streams)


def _json_bytes(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, allow_nan=False, ensure_ascii=True, separators=(",", ":"),
    ).encode("ascii")


def recording_sha256(recording: SensorRecording) -> str:
    """Hash named stream metadata and canonical arrays, independent of mapping order."""
    digest = sha256(b"ras-crash-recording-v1\n")
    for name, stream in sorted(recording.streams.items()):
        digest.update(_json_bytes([name, stream.channels, stream.units, stream.values.shape]))
        digest.update(b"\n")
        digest.update(np.asarray(stream.timestamps_ns, dtype="<i8").tobytes())
        # Masked data have no numeric meaning. Encode them as zero and hash the mask separately.
        digest.update(np.where(stream.valid, stream.values, 0).astype("<f8").tobytes())
        digest.update(stream.valid.tobytes())
    return digest.hexdigest()


def reproduction_manifest(
    config: ExperimentConfig, *, input_recording: SensorRecording,
    output_recording: SensorRecording, input_id: str, evidence_scope: str,
    revision: str | None = None, worktree_dirty: bool | None = None,
) -> dict:
    """Bind configuration, inputs, outputs and environment without embedding sensor rows."""
    if any(not isinstance(value, str) or not value.strip() for value in (input_id, evidence_scope)):
        raise ValueError("input_id and evidence_scope must be nonempty strings")
    settings = config.to_dict()
    return {
        "schema": "ras-crash-reproducibility/1",
        "evidence_scope": evidence_scope,
        "input_id": input_id,
        "input_sha256": recording_sha256(input_recording),
        "output_sha256": recording_sha256(output_recording),
        "config": settings,
        "config_sha256": sha256(_json_bytes(settings)).hexdigest(),
        "rng": "NumPy PCG64 with SHA-256 operation namespaces",
        "environment": {
            "python": platform.python_version(), "numpy": np.__version__,
            "ras_crash": version("ras-crash"), "system": platform.system(),
            "machine": platform.machine(),
        },
        "source": {"revision": revision, "worktree_dirty": worktree_dirty},
    }
