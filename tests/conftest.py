import json
from pathlib import Path

import pytest


@pytest.fixture
def example(tmp_path, monkeypatch):
    for name in [
        "BOOK_ROOT",
        "MATCHING_ROOT",
        "FEED_ROOT",
        "OMS_ROOT",
        "REPLAY_ROOT",
        "PORTFOLIO_ROOT",
        "ENFORCEMENT_ROOT",
    ]:
        monkeypatch.setenv(name, str(tmp_path / name))
    return json.loads((Path(__file__).resolve().parents[1] / "examples/request.json").read_text())
