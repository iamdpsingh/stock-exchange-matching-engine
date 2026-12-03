"""Price-time matching at resting prices, durable receipts, cancel-taker self-match policy."""

import os

from .common import obj, precision
from .core import config, levels, order
from .store import Store

INITIAL = {"config": None, "orders": {}, "sequence": 0, "trade_sequence": 0, "trades": []}


def transition(state, c):
    action = c["action"]
    orders = state["orders"]
    if action == "configure":
        value = config(c["config"])
        if state["config"] is not None and state["config"] != value:
            raise ValueError("Immutable matching configuration")
        state["config"] = value
        return {"config": value}
    if state["config"] is None:
        raise ValueError("Configure matching engine first")
    if action == "cancel":
        existing = orders[c["order_id"]]
        if existing["remaining_lots"] <= 0 or existing["owner"] != c["owner"]:
            raise ValueError("Only owner may cancel an open order")
        cancelled = existing["remaining_lots"]
        existing["remaining_lots"] = 0
        existing["status"] = "cancelled"
        return {"order": existing, "cancelled_lots": cancelled, "trades": []}
    if action != "submit":
        raise ValueError("Unknown matching action")
    incoming = order(c["order"], state["sequence"] + 1)
    if incoming["order_id"] in orders or len(orders) >= 10000:
        raise ValueError("Unique retained order ID required")
    state["sequence"] += 1
    side = incoming["side"]
    orders[incoming["order_id"]] = incoming
    opposite = [o for o in orders.values() if o["side"] != side and o["remaining_lots"] > 0]
    opposite.sort(
        key=lambda o: ((o["price_ticks"] if side == "buy" else -o["price_ticks"]), o["priority"])
    )

    def crosses(o):
        return incoming["type"] == "market" or (
            o["price_ticks"] <= incoming["price_ticks"]
            if side == "buy"
            else o["price_ticks"] >= incoming["price_ticks"]
        )

    if incoming["tif"] == "FOK":
        available = 0
        for maker in opposite:
            if not crosses(maker) or maker["owner"] == incoming["owner"]:
                break
            available += maker["remaining_lots"]
            if available >= incoming["remaining_lots"]:
                break
        if available < incoming["remaining_lots"]:
            unfilled = incoming["remaining_lots"]
            incoming.update(remaining_lots=0, status="cancelled")
            return {
                "order": incoming,
                "trades": [],
                "unfilled_lots": unfilled,
                "reason": "FOK_unavailable",
            }
    trades = []
    reason = None
    for maker in opposite:
        if incoming["remaining_lots"] == 0 or not crosses(maker):
            break
        if maker["owner"] == incoming["owner"]:
            reason = "self_match_cancel_taker"
            break
        quantity = min(maker["remaining_lots"], incoming["remaining_lots"])
        price = maker["price_ticks"]
        for o in [maker, incoming]:
            o["remaining_lots"] -= quantity
            o["filled_lots"] += quantity
            o["status"] = "filled" if o["remaining_lots"] == 0 else "partial"
        state["trade_sequence"] += 1
        trade = {
            "execution_id": f"T{state['trade_sequence']}",
            "maker_order_id": maker["order_id"],
            "taker_order_id": incoming["order_id"],
            "buy_order_id": incoming["order_id"] if side == "buy" else maker["order_id"],
            "sell_order_id": maker["order_id"] if side == "buy" else incoming["order_id"],
            "price_ticks": price,
            "quantity_lots": quantity,
        }
        trades.append(trade)
        state["trades"].append(trade)
    unfilled = incoming["remaining_lots"]
    if unfilled and (incoming["tif"] in {"IOC", "FOK"} or reason):
        incoming.update(remaining_lots=0, status="cancelled")
    return {
        "order": incoming,
        "trades": trades,
        "unfilled_lots": unfilled,
        "reason": reason,
        "levels": levels(orders),
    }


@precision
def analyze(request):
    obj(request, ["action"], ["id", "expected_revision", "config", "order", "order_id", "owner"])
    store = Store(os.environ.get("MATCHING_ROOT", ".local/matching"), 41, INITIAL)
    if request["action"] == "snapshot":
        snap = store.snapshot()
        return {**snap, "contract": "book-state-v1", "levels": levels(snap["state"]["orders"])}
    return store.apply(request, transition)
