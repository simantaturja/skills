# Test gap audit — <service> (<date>)

## Summary
<3–5 sentences: can the suite be trusted to catch agent mistakes? Biggest risks.>

## Agent-readiness scorecard
| Dimension | Score (0–3) | Evidence |
|---|---|---|
| One command | | |
| Speed | | `test`: Xm Ys, `verify`: Xm Ys |
| Determinism | | |
| Isolation | | |
| Diagnosability | | |
| Discoverability | | |
| Fidelity | | |

## Test pyramid snapshot
| Type | Count | Notes |
|---|---|---|
| Unit | | |
| Web slice | | |
| Persistence | | engine: |
| Integration | | |
| E2E | | |
| Messaging / client / security / contract / property / architecture | | |

Mutation scores (sampled): `<package>`: NN% — surviving pattern: …
Coverage (if available): line NN%, branch NN%.

## Matrix
Legend: ✓ present · ◐ partial (happy-path only / low fidelity / weak asserts) · ✗ missing · – n/a

| Component (kind) | Unit | Web | Persist | Migr | Integ | Msg | Client | Sec | Contract | E2E | Property | Regr | Evidence |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OrderController (controller) | – | ◐ | – | – | – | – | – | ✗ | – | ✗ | – | – | OrderControllerTest (happy path only) |

Critical flows:
| Flow | E2E | Failure modes covered | Regression tests for incidents |
|---|---|---|---|

## Backlog
### TG-001 — Checkout has no test for payment-provider timeout
- Type: Outbound client + E2E failure mode | Priority: P1 | Effort: S
- Target: payments/PaymentClient.java (hotspot #3); flow: checkout
- Scenario: provider responds after 31s → order stays PENDING_PAYMENT, no duplicate charge on retry, 503 ProblemDetail to caller
- Where: src/test/java/.../payments/PaymentClientTest.java (copy pattern from ShippingClientTest)
- Risk closed: agents changing retry/timeout config can double-charge without any failing test
- Rule candidate: yes — every outbound client has timeout + 5xx tests

## Audit coverage
Sampled: … Not measured: … (reason)
