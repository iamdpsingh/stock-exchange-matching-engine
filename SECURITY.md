# Security and simulation boundaries

Trusted local host/account and registered Python transitions only. JSON/text is data; no eval, generated shell command, agent tool access, external broker routing or automatic outbound provider request is used. All actual execution routes in this component set are simulation-only. Owner/source/role strings are metadata, not remote authentication or authority. Operator rule/source inputs and the filesystem/clock owner are trusted.

Private SQLite state (where used) has 0700 roots, 0600 files, parameterized values, checksums, atomic commands and immutable receipts. It is plaintext and can be rewritten by its owner; no external notarization, multi-tenant isolation or distributed transaction is claimed. Use stable operation IDs with cooperating downstream systems; historical cached approval/receipts are not new authorization after a kill switch. Limits fail rather than silently discard history.

Keep private account records, order flows, credentials and runtime data out of public Git. Use data you have rights to process. Synthetic correctness/coverage/audits do not certify financial, legal, security or predictive validity. Report vulnerabilities privately via the owner profile without credentials/private datasets in public issues.
