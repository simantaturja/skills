# Verification gap checklist

Score each area L0–L3. Record evidence (paths, timings, counts). L3 is the target for critical flows.

| Area | L0 absent | L1 basic | L2 solid | L3 rock solid |
|---|---|---|---|---|
| Local boot | Needs manual setup / shared envs | README steps | One command (compose/Testcontainers) | One command, deterministic `verify` profile, readiness probe, stubs for all 3rd parties |
| Feature map | None | Informal list / API docs | `feature-map.yml` for critical flows | All flows, owners reviewed, expected results incl. DB/events |
| E2E tests | None, or only `contextLoads` | A few happy paths | Every critical flow in-process with real DB/broker | + black-box smoke on built image; failures name step + evidence |
| Test isolation | Shared DB, order-dependent | Cleanup scripts | Per-test data, unique keys | Parallel-safe |
| Flakiness | Unknown | Known flaky list | Measured; no sleeps; Awaitility | 10× clean runs; flaky → fixed or deleted w/ reason |
| Verify loop for agents | None | "run mvn verify" in docs | `.claude/skills/verify` + script | quick/full/smoke modes, budgets met, fingerprinted evidence |
| Property tests | None | — | jqwik on core invariants | Properties tied to critical flows + past bugs |
| Differential tests | None (if migrating: high risk) | Manual comparisons | Replay harness w/ normalisation | + production-traffic sample, approved-diff list |
| Hooks & gates | None | CI only | Stop hook + commit gate (observe) | Enforce mode, stamping, escalation after 3 rounds |
| Protected checks | Anyone/any PR edits tests & CI | — | CODEOWNERS on checks | + branch protection, checks from base branch, results tied to head SHA |
| Review guidance | None | Generic PR template | REVIEW.md | + diff-triggered reliability checklist with incident links |
| Learning loop | None | Postmortems not linked to checks | Escaped bugs → tests | Metrics tracked, misses → rules, scheduled pruning |

## Detection hints
- Boot: `compose.yaml`/`docker-compose*.yml`, `spring-boot-docker-compose` dep, `@ServiceConnection`, `TestApplication`/`TestcontainersConfiguration`.
- E2E: `webEnvironment = RANDOM_PORT|DEFINED_PORT`, RestAssured/`TestRestTemplate`/`WebTestClient`, failsafe plugin, `*IT`/`*E2E`.
- Flakiness: `Thread.sleep` in tests, `@RepeatedTest`, retry plugins (`rerunFailingTestsCount`, `surefire.rerunFailingTestsCount`), `@Disabled` without reason, CI reruns.
- H2 in test scope while prod is Postgres/MySQL/Oracle → fidelity gap.
- Properties: `net.jqwik` dependency. Agents: `.claude/`, `AGENTS.md`, `CLAUDE.md`, hooks in `.claude/settings.json`.
- Protection: `CODEOWNERS`, CI files reading config from PR branch.
