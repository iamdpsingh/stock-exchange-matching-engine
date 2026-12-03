"""Shared local book-state v1 shapes: integer price ticks and quantity lots."""

from .common import integer, num, obj, text


def config(value):
    obj(value, ["symbol", "currency", "tick_size", "lot_size"])
    text(value["symbol"])
    text(value["currency"], 3)
    if num(value["tick_size"], minimum=0) <= 0 or num(value["lot_size"], minimum=0) <= 0:
        raise ValueError("Positive tick/lot units required")
    return value


def order(value, sequence):
    obj(value, ["order_id", "owner", "side", "price_ticks", "quantity_lots"], ["type", "tif"])
    text(value["order_id"])
    text(value["owner"])
    side = value["side"]
    kind = value.get("type", "limit")
    tif = value.get("tif", "GTC")
    quantity = integer(value["quantity_lots"], 1, 10**9)
    if (
        side not in {"buy", "sell"}
        or kind not in {"limit", "market"}
        or tif not in {"GTC", "IOC", "FOK"}
    ):
        raise ValueError("Invalid order type/side/time-in-force")
    if kind == "limit":
        integer(value["price_ticks"], 1, 10**9)
    elif value["price_ticks"] is not None or tif != "IOC":
        raise ValueError("Market orders must be unpriced IOC")
    return {
        **value,
        "type": kind,
        "tif": tif,
        "priority": sequence,
        "remaining_lots": quantity,
        "filled_lots": 0,
        "status": "open",
    }


def levels(orders):
    result = {}
    for side in ["buy", "sell"]:
        aggregate = {}
        for o in orders.values():
            if o["side"] == side and o["remaining_lots"] > 0:
                aggregate[o["price_ticks"]] = (
                    aggregate.get(o["price_ticks"], 0) + o["remaining_lots"]
                )
        result["bids" if side == "buy" else "asks"] = [
            {"price_ticks": p, "quantity_lots": aggregate[p]}
            for p in sorted(aggregate, reverse=side == "buy")
        ]
    return result
