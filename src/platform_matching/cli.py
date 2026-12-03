import argparse
import sqlite3

from .common import canonical, digest, read_json
from .engine import analyze


def main():
    parser = argparse.ArgumentParser(
        description="Component 41: stock-exchange-matching-engine; local v0.1"
    )
    parser.add_argument("command", choices=["run"])
    parser.add_argument("--file", required=True)
    args = parser.parse_args()
    try:
        request = read_json(args.file)
        result = analyze(request)
        print(
            canonical(
                {
                    "component_id": 41,
                    "contract": "local-analysis-v1",
                    "input_sha256": digest(request),
                    "result": result,
                }
            )
        )
    except (
        ValueError,
        TypeError,
        KeyError,
        OSError,
        sqlite3.Error,
        ArithmeticError,
        RecursionError,
        SyntaxError,
    ):
        parser.exit(2, '{"error":"Invalid or unavailable input; operation rejected"}\n')
