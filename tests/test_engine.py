import copy

import pytest

from platform_matching.engine import analyze


def submit(i, side, price, qty=5, owner=None, **extra):
    return {
        "id": "submit" + i,
        "action": "submit",
        "order": {
            "order_id": i,
            "owner": owner or i,
            "side": side,
            "price_ticks": price,
            "quantity_lots": qty,
            **extra,
        },
    }


def test_price_time_partial_and_quantity_conservation(example):
    analyze(example)
    analyze(submit("s1", "sell", 101, 3))
    analyze(submit("s2", "sell", 100, 2))
    analyze(submit("s3", "sell", 100, 4))
    taker = submit("buy", "buy", 101, 5)
    r = analyze(taker)["result"]
    assert [(t["maker_order_id"], t["quantity_lots"], t["price_ticks"]) for t in r["trades"]] == [
        ("s2", 2, 100),
        ("s3", 3, 100),
    ]
    state = analyze({"action": "snapshot"})["state"]
    assert (
        state["orders"]["s3"]["remaining_lots"] == 1
        and state["orders"]["s1"]["remaining_lots"] == 3
        and state["orders"]["buy"]["filled_lots"] == 5
    )
    assert sum(t["quantity_lots"] for t in state["trades"]) == 5 and analyze(taker)["duplicate"]
    sale = analyze(submit("sell", "sell", 99, 2))["result"]
    assert not sale["trades"]
    r = analyze(submit("market", "buy", None, 10, type="market", tif="IOC"))["result"]
    assert len(r["trades"]) == 3 and r["order"]["status"] == "cancelled" and r["unfilled_lots"] == 4


def test_fok_atomicity_and_self_match_cancel_taker(example):
    analyze(example)
    analyze(submit("maker", "sell", 100, 3, owner="same"))
    r = analyze(submit("fok", "buy", 100, 5, tif="FOK"))["result"]
    assert r["reason"] == "FOK_unavailable" and not r["trades"]
    assert analyze({"action": "snapshot"})["state"]["orders"]["maker"]["remaining_lots"] == 3
    r = analyze(submit("self", "buy", 100, 2, owner="same"))["result"]
    assert r["reason"] == "self_match_cancel_taker" and r["order"]["status"] == "cancelled"
    r = analyze(submit("full", "buy", 100, 3, tif="FOK"))["result"]
    assert r["order"]["status"] == "filled" and r["trades"][0]["quantity_lots"] == 3


def test_cancel_owner_and_invalid_orders(example):
    with pytest.raises(ValueError):
        analyze(submit("x", "buy", 100))
    analyze(example)
    analyze(submit("b", "buy", 99))
    with pytest.raises(ValueError):
        analyze({"id": "wrong", "action": "cancel", "order_id": "b", "owner": "other"})
    analyze({"id": "cancel", "action": "cancel", "order_id": "b", "owner": "b"})
    with pytest.raises(ValueError):
        analyze({"id": "again", "action": "cancel", "order_id": "b", "owner": "b"})
    with pytest.raises(ValueError):
        analyze({**submit("b", "buy", 99), "id": "reused-order"})
    with pytest.raises(ValueError):
        analyze(submit("bad", "buy", None, type="market", tif="GTC"))
    changed = copy.deepcopy(example)
    changed["id"] = "change"
    changed["config"]["tick_size"] = "2"
    with pytest.raises(ValueError):
        analyze(changed)
    with pytest.raises(ValueError):
        analyze({"id": "bad", "action": "bad"})
