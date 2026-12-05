from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SAFE_DIR = (
    REPO_ROOT
    / "Data"
    / "S1A_S6_RAW__0SDH_20141204T052654_20141204T052724_003565_00434B_3B72.SAFE"
)


@pytest.fixture(scope="session")
def safe_dir() -> Path:
    if not SAFE_DIR.is_dir():
        pytest.skip(f"sample SAFE product not found at {SAFE_DIR}")
    return SAFE_DIR


@pytest.fixture(scope="session")
def hh_dat_path(safe_dir: Path) -> Path:
    matches = list(safe_dir.glob("*-hh-*.dat"))
    matches = [m for m in matches if "annot" not in m.name and "index" not in m.name]
    if not matches:
        pytest.skip("no HH measurement .dat file found")
    return matches[0]
