# 41 — Stock Exchange Matching Engine

Atomic simulation price-time matching with resting-price fills and explicit TIF/self-match policy.

Documented local v0.1, Python 3.12/3.13. [Specification](docs/SPECIFICATION.md) · [Acceptance gate](docs/ACCEPTANCE.md) · [Security](SECURITY.md) · [Test evidence](docs/TEST_REPORT.md).

```sh
uv sync --locked
uv run stock-exchange-matching-engine run --file examples/request.json
uv run pytest -q --cov=platform_matching --cov-fail-under=90
uv run python scripts/smoke.py
uv run python scripts/benchmark.py
uv build
```

All examples are original synthetic fixtures. Stateful examples write private local state; choose the environment variable in the specification for isolation. These releases are simulation/research contracts, with deferred features and empirical validity limits stated explicitly. No live broker/exchange connection or public service is deployed.

## Owner and license

MIT © Dhruv Pratap Singh. [GitHub](https://github.com/iamdpsingh) · [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30) · [Portfolio](https://iamdpsingh.vercel.app/). [License](LICENSE). Shared scope/progress remains in the owner's private financial-platform-context repository. Third-party dependencies retain their licenses.
