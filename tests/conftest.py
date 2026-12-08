import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))


@pytest.fixture
def repo(tmp_path):
    import helpers
    return helpers.make_repo(tmp_path)
