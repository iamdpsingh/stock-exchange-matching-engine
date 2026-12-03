import json
import os
from pathlib import Path


def prepare(root):
    for name in [
        "BOOK_ROOT",
        "MATCHING_ROOT",
        "FEED_ROOT",
        "OMS_ROOT",
        "REPLAY_ROOT",
        "PORTFOLIO_ROOT",
        "ENFORCEMENT_ROOT",
    ]:
        os.environ[name] = str(root / name)
    return json.loads((Path(__file__).resolve().parents[1] / "examples/request.json").read_text())
