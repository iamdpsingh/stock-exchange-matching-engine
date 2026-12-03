"""Bounded JSON, exact decimals and deterministic local contracts."""

import hashlib
import json
import re
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation, localcontext
from functools import wraps
from pathlib import Path


def obj(value, required=(), optional=()):
    if (
        not isinstance(value, dict)
        or set(value) - set(required) - set(optional)
        or set(required) - set(value)
    ):
        raise ValueError("Unexpected or missing fields")
    return value


def rows(value, maximum=10000, empty=False):
    if not isinstance(value, list) or len(value) > maximum or (not value and not empty):
        raise ValueError("Invalid list size")
    return value


def text(value, maximum=256):
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value) > maximum
        or any(ord(c) < 32 for c in value)
    ):
        raise ValueError("Invalid text")
    return value


def num(value, minimum=None, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (str, int)) or len(str(value)) > 100:
        raise ValueError("Decimal string or integer required")
    try:
        result = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("Invalid decimal") from exc
    if (
        not result.is_finite()
        or len(result.as_tuple().digits) > 34
        or abs(result.as_tuple().exponent) > 18
    ):
        raise ValueError("Decimal exceeds finite precision bounds")
    if minimum is not None and result < minimum or maximum is not None and result > maximum:
        raise ValueError("Number outside bounds")
    return result


def integer(value, minimum=0, maximum=10000):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError("Invalid integer")
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("ISO date required")
    return date.fromisoformat(value)


def stamp(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp required")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("Aware timestamp required")
    return parsed.astimezone(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")


def canonical(value):
    return json.dumps(
        value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    )


def digest(value):
    return hashlib.sha256(
        value if isinstance(value, bytes) else canonical(value).encode()
    ).hexdigest()


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def read_json(path):
    with Path(path).open("rb") as file:
        data = file.read(10 * 1024 * 1024 + 1)
    if len(data) > 10 * 1024 * 1024:
        raise ValueError("Input exceeds 10 MiB")
    return json.loads(
        data,
        object_pairs_hook=unique_pairs,
        parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonfinite JSON")),
    )


def precision(function):
    @wraps(function)
    def wrapped(*args, **kwargs):
        with localcontext() as context:
            context.prec = 60
            return function(*args, **kwargs)

    return wrapped
