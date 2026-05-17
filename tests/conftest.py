"""Shared fixtures."""

from pathlib import Path

import pytest

DATA_DIR = Path(__file__).parent / "data"


@pytest.fixture
def data_dir() -> Path:
    return DATA_DIR


@pytest.fixture
def sample_log(data_dir: Path) -> str:
    return str(data_dir / "cookie_log.csv")
