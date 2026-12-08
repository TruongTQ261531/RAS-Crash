"""Run the original synthetic fixture through the configured sensor pipeline."""

import argparse
import json
from pathlib import Path
import subprocess

from ras_crash.experiment import apply_config, load_config, reproduction_manifest
from ras_crash.synthetic import EVIDENCE_SCOPE, FIXTURE_ID, synthetic_recording

ROOT = Path(__file__).resolve().parents[1]


def git_value(*args: str) -> str | None:
    try:
        return subprocess.check_output(
            ["git", *args], cwd=ROOT, text=True, stderr=subprocess.DEVNULL, timeout=5,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/synthetic_smoke.toml")
    args = parser.parse_args()
    config = load_config(args.config)
    original = synthetic_recording()
    output = apply_config(original, config)
    revision = git_value("rev-parse", "HEAD")
    status = git_value("status", "--porcelain", "--untracked-files=all")
    manifest = reproduction_manifest(
        config, input_recording=original, output_recording=output, input_id=FIXTURE_ID,
        evidence_scope=EVIDENCE_SCOPE, revision=revision,
        worktree_dirty=None if status is None else bool(status),
    )
    print(json.dumps(manifest, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
