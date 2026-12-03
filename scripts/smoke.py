import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from demo_support import prepare


def main():
    with tempfile.TemporaryDirectory(prefix="matching-smoke-") as directory:
        root = Path(directory)
        request = prepare(root)

        def call(value, expected=0):
            path = root / "request.json"
            path.write_text(json.dumps(value))
            result = subprocess.run(  # noqa: S603 — fixed installed CLI, no shell
                [
                    str(Path(sys.executable).parent / "stock-exchange-matching-engine"),
                    "run",
                    "--file",
                    str(path),
                ],
                env=os.environ.copy(),
                capture_output=True,
                text=True,
                timeout=30,
            )  # noqa: S603 — fixed installed CLI, synthetic temporary input, no shell
            assert result.returncode == expected, result.stderr
            return json.loads(result.stdout)["result"] if expected == 0 else result.stderr

        result = call(request)
        assert result["result"]["config"]["symbol"] == "SYN"
        call(
            {
                "id": "maker",
                "action": "submit",
                "order": {
                    "order_id": "s",
                    "owner": "seller",
                    "side": "sell",
                    "price_ticks": 100,
                    "quantity_lots": 5,
                },
            }
        )
        taker = {
            "id": "taker",
            "action": "submit",
            "order": {
                "order_id": "b",
                "owner": "buyer",
                "side": "buy",
                "price_ticks": 101,
                "quantity_lots": 3,
            },
        }
        trade = call(taker)["result"]["trades"][0]
        assert (
            trade["quantity_lots"] == 3 and trade["price_ticks"] == 100 and call(taker)["duplicate"]
        )
        error = call({"private_secret": "must-not-leak"}, 2)
        assert "must-not-leak" not in error
    print(
        "PASS: component 41 actual CLI, independent expected values, deterministic restart/retry or stateless reproduction and redacted invalid input"
    )


if __name__ == "__main__":
    main()
