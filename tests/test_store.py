import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from platform_matching.store import Store


def increment(state, c):
    state["count"] += c["delta"]
    if c.get("fail"):
        raise ValueError("transition failed")
    return {"count": state["count"]}


def test_atomic_receipts_cas_rollback_restart(tmp_path):
    root = tmp_path / "state"
    store = Store(root, 41, {"count": 0})
    command = {"id": "one", "delta": 1, "expected_revision": 0}
    first = store.apply(command, increment)
    assert (
        first["result"]["count"] == 1
        and first["revision"] == 1
        and store.apply(command, increment)["duplicate"]
    )
    assert Store(root, 41, {"count": 999}).snapshot()["state"]["count"] == 1
    for bad in [
        {**command, "delta": 2},
        {"id": "stale", "delta": 1, "expected_revision": 0},
        {"id": "fail", "delta": 5, "fail": True},
        {"id": "huge", "delta": 1, "raw": "x" * 65536},
    ]:
        with pytest.raises(ValueError):
            store.apply(bad, increment)
    assert store.snapshot()["state"]["count"] == 1
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda i: store.apply({"id": str(i), "delta": 1}, increment), range(20)))
    assert store.snapshot()["state"]["count"] == 21
    with pytest.raises(ValueError):
        Store(root, 999, {})

    def oversized(state, c):
        state["raw"] = "x" * (1024 * 1024)
        return {}

    with pytest.raises(ValueError):
        store.apply({"id": "oversized"}, oversized)

    def huge_response(state, c):
        return {"raw": "x" * (128 * 1024)}

    with pytest.raises(ValueError):
        store.apply({"id": "response"}, huge_response)
    with sqlite3.connect(store.path) as db:
        db.execute("UPDATE state SET body='{}'")
        db.commit()
    with pytest.raises(ValueError):
        store.snapshot()


def test_private_state_permissions(tmp_path):
    public = tmp_path / "public"
    public.mkdir(mode=0o755)
    with pytest.raises(ValueError):
        Store(public, 41, {})
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    (private / "state.db").symlink_to(public / "missing")
    with pytest.raises(ValueError):
        Store(private, 41, {})
    store = Store(tmp_path / "normal", 41, {})
    os.chmod(store.path, 0o644)
    with pytest.raises(ValueError):
        store.snapshot()
    with pytest.raises(ValueError):
        Store(tmp_path / "normal", 41, {})
