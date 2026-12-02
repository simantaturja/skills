---
name: spring-boot-test-gap-audit
description: Read-only audit that maps which types of tests a Spring Boot / Java codebase (Maven or Gradle) is missing for safe agentic development — so AI agents get a test suite that catches their mistakes. Builds a component × test-type matrix (unit, slice, real-DB integration, messaging, migration, security, contract, E2E, property, resilience, concurrency, regression), checks assertion strength with mutation testing, finds untested failure scenarios and fidelity gaps (H2, mocks, disabled security), scores how agent-ready the suite is (speed, determinism, diagnosability), and produces a prioritised backlog. Changes no code, tests or build files. Use whenever the user asks what tests are missing, how good the test suite is, whether tests can be trusted to catch agent mistakes, test coverage or test strategy for a Spring service, or wants a test audit before letting agents loose on a codebase.
---

# Spring Boot Test Gap Audit

For agentic development the test suite is the agent's oracle: it is how an agent learns it got something wrong. A suite with high line coverage can still let agents ship broken code, because the bugs agents make (contract breaks, transaction semantics, serialization, migrations, authorization, failure handling) are only caught by **specific types** of test. This skill maps which types each part of the codebase needs, which exist, and how much the existing ones can be trusted.

## Read-only contract

This is an audit. It must not change the repository.
- Never edit source, tests, build files, config or CI. Don't add plugins or dependencies.
- Tools run through CLI goals only (fully qualified Maven goals or Gradle tasks that already exist), and their output stays in `target/` or `build/`.
- The only file written is the report, `.eng-audit/test-gaps.md`. If the user wants zero writes, put the report in the reply instead.
- **Ask before long-running steps**: a full test run on a large repo, mutation testing beyond a small sample, or repeated runs to detect flakiness. Give the estimated time.
- If a measurement can't run (no Docker, build broken), say so and continue with static analysis. Mark those cells as unmeasured rather than guessing.

State is shared with the other Spring Boot skills in `.eng-audit/`. Reuse `map.md` (entry points, integrations), `bugs.md` (for regression-test checks), hotspots and `verification-gaps.md` if they exist.

## Phase 0 — Inventory

1. Detect the build tool, Java, Spring Boot and test library versions (JUnit 4/5, AssertJ, Mockito, Testcontainers, WireMock, RestAssured, jqwik, ArchUnit, Pact or Spring Cloud Contract, Awaitility, PIT).
2. Build the **component inventory**: run `python3 <skill-dir>/scripts/inventory.py <repo>`. It classifies production classes by kind (controller, service, repository, entity, listener, scheduler, client, config, mapper, security config, migration…) and test classes by type, and pairs them by name and reference. Treat its output as a starting point; verify unclear cases by reading.
3. Note the critical flows and hotspots: from `.eng-audit/map.md` and the hotspot script if present, otherwise from controllers and git churn.
4. Record what the tests actually run against: DB engine in tests vs production, whether security is disabled in tests, which collaborators are mocked in tests named `*IT`/`*IntegrationTest`.

## Phase 1 — Required vs present (the matrix)

For each component (and each critical flow), look up the **required test types** in `references/test-type-matrix.md`, then check which exist. Mark each cell:
- ✓ **present**: a test of that type covers the component, including at least one failure scenario.
- ◐ **partial**: exists but happy path only, wrong fidelity (H2, mocked DB, security off), or weak assertions.
- ✗ **missing**.
- n/a: the type doesn't apply. Trivial code (getters, generated code, plain config holders, records with no logic) is n/a — never recommend tests for it.

Evidence for every ✓ and ◐: the test file path. "Covered by `ApplicationTests`" is not evidence.

## Phase 2 — Trustworthiness of existing tests

Coverage shows what ran, not what was checked. Measure what the tests would actually catch, using `references/test-quality-signals.md`:

1. **Assertion strength**: run PIT on 2–4 critical or hotspot packages (ask first; use `-DtargetClasses` / `-DtargetTests` to keep it small). Report the mutation score per package and the surviving-mutant patterns (e.g. "boundary conditions in pricing never asserted").
2. **Coverage, as a secondary signal**: if a JaCoCo report exists or the build can produce one through a CLI goal, record line and branch coverage per package. High coverage with a low mutation score is the clearest warning sign.
3. **Tautological and hollow tests**: tests that only verify mocks were called, recompute the expected value with the same logic as production, have no assertions or only `assertNotNull`, or test the mock instead of the code. These can't catch an agent's mistake because they share its assumptions.
4. **Scenario gaps**: for each critical flow and entry point, compare tested scenarios to the failure modes in the matrix reference: validation errors, not-found, conflicts, auth failures, downstream timeouts and 5xx, duplicate messages, empty and boundary inputs. Most suites test only the happy path.
5. **Regression gaps**: list fixed bugs (`git log --grep -iE 'fix|bug|hotfix'` over 12 months, plus `.eng-audit/bugs.md`) and check whether each fix commit added or changed a test. A fix without a test is a bug waiting to return when an agent edits that code.

## Phase 3 — Agent-readiness of the suite

Score each dimension 0–3 using `references/test-quality-signals.md` § Agent-readiness:

| Dimension | Question |
|---|---|
| One command | Can an agent run all tests, and one test, with a single documented command? |
| Speed | Is there a fast layer (< 2 min) an agent can run on every edit? Is it runnable per module? |
| Determinism | Flaky tests, `Thread.sleep`, order dependence, shared DB state, time and timezone dependence, retry plugins? |
| Isolation | Does each test pass when run alone? |
| Diagnosability | Do failures say what broke (assertion messages, named steps, request/response), or just "expected true"? |
| Discoverability | Consistent naming and location so an agent knows where a new test goes and which existing test to copy? |
| Fidelity | Do the tests run against the same DB engine, broker and security as production? |

Measuring determinism needs repeated runs. Ask before rerunning the integration suite (5 runs is usually enough to find obvious flakiness), and limit it to the suspected tests if the suite is slow.

## Phase 4 — Prioritise

Rank gaps by **risk × change frequency**. Agents will edit hotspots most, so an untested failure mode in a hotspot matters far more than a missing unit test in stable code. Within that order:
1. Critical flows with no E2E or no failure-scenario coverage.
2. Missing test types for high-risk component kinds: migrations, security config, listeners, outbound clients, transactional services handling money or state.
3. Hollow or tautological tests in hotspots (they give false confidence, which is worse than no test).
4. Fixed bugs without regression tests.
5. Agent-readiness blockers (flaky or slow suites) — these undermine every other test.

## Phase 5 — Report

Write `.eng-audit/test-gaps.md` using the structure in `references/report-template.md`:
1. **Summary** (3–5 sentences): how far the suite can be trusted to catch agent mistakes, and the biggest risks.
2. **Agent-readiness scorecard** (the seven dimensions, 0–3, with evidence).
3. **Test pyramid snapshot**: counts by test type, total runtime, mutation scores sampled.
4. **The matrix**: components and critical flows × test types, ✓/◐/✗/n/a with evidence paths. For large codebases, show critical and hotspot components in full and summarise the rest by package.
5. **Backlog** with stable IDs (`TG-001`, …): test type, target component, the scenario to test, where the test should go, the existing test to copy as a pattern, the risk it closes, and effort (S/M/L).
6. **Audit coverage**: what was sampled, what couldn't be measured, and why.

Then reply with the summary, scorecard and top 10 backlog items. Offer next steps without doing them: have agents write the top items one at a time (each test should fail when the behaviour is broken; check with a quick mutation), hand infrastructure gaps (no local boot, no E2E harness, no verify loop) to `spring-boot-verification-setup`, and hand recurring patterns (e.g. "every listener needs an idempotency test") to `spring-boot-engineering-standards` as rule candidates.
