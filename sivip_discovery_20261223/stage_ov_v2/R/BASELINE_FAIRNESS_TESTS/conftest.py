"""Run the standalone Stage O–V tests safely from the repository root."""

from pathlib import Path
import shutil
import sys

import pytest


STAGE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STAGE))


@pytest.fixture(autouse=True)
def stage_workspace(tmp_path, monkeypatch):
    """Keep relative input paths valid and generated CSVs away from frozen results."""
    model = Path("S/FROZEN_V2_CANDIDATE/ridge.json")
    (tmp_path / model.parent).mkdir(parents=True)
    shutil.copyfile(STAGE / model, tmp_path / model)
    (tmp_path / "P").mkdir()
    monkeypatch.chdir(tmp_path)
