import json
import math
from decimal import Decimal

import pytest

from platform_matching.common import (
    canonical,
    day,
    digest,
    integer,
    num,
    obj,
    precision,
    read_json,
    rows,
    stamp,
    text,
    unique_pairs,
)


def test_contract_guards(tmp_path):
    assert obj({"x": 1}, ["x"]) == {"x": 1}
    for value in [{}, {"x": 1, "secret": 2}, []]:
        with pytest.raises(ValueError):
            obj(value, ["x"])
    for value in [None, [], [1, 2]]:
        with pytest.raises(ValueError):
            rows(value, maximum=1)
    assert rows([], empty=True) == []
    assert text("a") == "a"
    for value in ["", 1, "a\n", "a" * 257]:
        with pytest.raises(ValueError):
            text(value)
    assert num("0.10") + num("0.20") == Decimal(".30")
    for value in [True, 1.1, "NaN", "Infinity", "bad", "1e99", "1" * 35, "1" * 101]:
        with pytest.raises(ValueError):
            num(value)
    with pytest.raises(ValueError):
        num("-1", minimum=0)
    with pytest.raises(ValueError):
        num("2", maximum=1)
    assert integer(1) == 1
    for value in [True, 1.2, -1]:
        with pytest.raises(ValueError):
            integer(value)
    assert day("2024-02-29").day == 29
    for value in ["2025-02-29", "20240101", 1]:
        with pytest.raises(ValueError):
            day(value)
    assert stamp("2026-01-01T02:00:00+02:00") == "2026-01-01T00:00:00.000000Z"
    for value in ["2026-01-01", 1]:
        with pytest.raises(ValueError):
            stamp(value)
    assert digest({"x": 1}) == digest({"x": 1}) and digest(b"a") != digest(b"b")
    with pytest.raises(ValueError):
        canonical({"x": math.nan})
    with pytest.raises(ValueError):
        unique_pairs([("a", 1), ("a", 2)])
    path = tmp_path / "input.json"
    path.write_text('{"a":1}')
    assert read_json(path) == {"a": 1}
    path.write_text('{"a":1,"a":2}')
    with pytest.raises(ValueError):
        read_json(path)
    path.write_text("NaN")
    with pytest.raises(ValueError):
        read_json(path)
    path.write_bytes(b" " * (10 * 1024 * 1024 + 1))
    with pytest.raises(ValueError):
        read_json(path)

    @precision
    def divide():
        return str(Decimal(1) / Decimal(3))

    assert len(divide()) == 62


def test_cli_contract_and_redacted_errors(tmp_path, monkeypatch, capsys):
    from platform_matching.cli import main

    path = tmp_path / "request.json"
    path.write_text('{"action":"bad","sensitive":"private"}')
    monkeypatch.setattr("sys.argv", ["stock-exchange-matching-engine", "run", "--file", str(path)])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2 and "private" not in capsys.readouterr().err
    monkeypatch.setattr("platform_matching.cli.analyze", lambda request: {"ok": True})
    main()
    output = json.loads(capsys.readouterr().out)
    assert (
        output["component_id"] == 41
        and output["result"] == {"ok": True}
        and len(output["input_sha256"]) == 64
    )
