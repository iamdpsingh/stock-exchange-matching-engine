# Stock Exchange Matching Engine — local v0.1 contract

MATCHING_ROOT selects state using book-state-v1 order/config shapes. Submit orders with optional type limit/market and tif GTC/IOC/FOK. Market orders must be unpriced IOC. Match opposite open orders by best price then arrival priority, executing at maker price. Full FOK liquidity is checked before any fill; a self-owned maker acts as a cancel-taker barrier. A taker can partially fill against other owners before a later self-match cancels its remainder. IOC/market remainder cancels; GTC limit remainder rests. Trades and both order quantities commit atomically with command receipts. Only the asserted owner can cancel an open order, but owner metadata is not authentication. The internal matching book shares 42's contract; an explicit integration adapter seeds/synchronizes the separate 42 repository. Cross-repository mirroring is not a distributed transaction. Auctions, routing, pegs, stops, hidden liquidity and actual exchange connectivity are deferred.

## Common interface

`stock-exchange-matching-engine run --file request.json` returns component_id, contract=`local-analysis-v1`, input_sha256 and result. SDK: `platform_matching.engine.analyze(request)`. Financial inputs are finite exact decimal strings/integers within the documented helper bounds, not bool/binary floats. External decimals are capped at 34 digits/18 exponent places; internal arithmetic uses a 60-digit context. Statistical/solver functions explicitly use binary64. Unknown fields, duplicate JSON keys, nonfinite constants and requests over 10 MiB fail. Invalid/unavailable CLI operations exit 2 with generic redacted errors; SDK errors raise. State failures are not silently converted into successful execution.


## Durable local state

Mutations have unique command id and optional expected_revision. A single SQLite transaction checks current state, runs a trusted deterministic transition and writes state plus command receipt together. Identical commands return their original response even after later state changes; conflicting ID reuse or stale CAS fails. This is historical idempotency, not a fresh authorization decision. Failed transitions/size checks roll back. Snapshots checksum the state; private roots/files and symlink checks enforce a local filesystem boundary, not remote authentication or encryption. State is capped at 1 MiB, commands at 64 KiB, responses at 128 KiB and retained receipts at 100,000; no automatic pruning is implemented. Owner/venue identities are operator assertions. Use new roots for incompatible configurations.

## Evidence and rights

[Primary design reference](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins-14) informs conventions or scope; it is not a claim of complete standard/venue compliance, current rules, data rights or empirical validity. No third-party corpus, personal account or vendor market dataset is redistributed. Source metadata, model assumptions, roles and benchmark/rule choices must be reviewed by the operator. Tests and the executable example define the bounded release contract.
