---
name: spring-boot-verification-setup
description: Assess and build a rock-solid verification layer for Spring Boot / Java services (Maven or Gradle) so agents and humans prove changes work by running them, not by trusting unit tests alone. Covers a repo-local verify skill that boots the app with real dependencies and drives end-to-end flows, a feature map as the E2E rubric, diagnosable E2E tests, property tests (jqwik), differential tests for migrations, flaky-test policy, commit stamping, observe/enforce commit gates, protected checks the change can't modify, diff-triggered reliability checklists, REVIEW.md, and turning escaped bugs into rules. Use whenever the user asks about E2E tests, verification loops, smoke tests, "how do agents know their change works", trusting AI-written code, quality gates on agent commits, test strategy for a Spring service, or what verification is missing in a repo.
---

# Spring Boot Verification Setup

Verification means **running the change**. An agent that can boot the service, drive real user flows and read the evidence catches its own mistakes. An agent that only runs unit tests can pass them and still break the feature. This skill finds what a repository is missing, then builds the verification layer in stages:
1. A fast, trustworthy **verify loop** with E2E evidence.
2. **Property and differential tests** that aren't biased the way the code's author was.
3. **Gates** that the change being judged can't modify.

This skill **changes the repo and CI**. Assess first, propose, show diffs, and apply only after the user confirms, one stage at a time. Every new gate starts in observe mode.

State lives in `.eng-audit/`, shared with `spring-boot-bug-hunt`, `spring-boot-maintainability-audit` and `spring-boot-engineering-standards`. Reuse `.eng-audit/map.md` (entry points, integrations) if it exists. Rule candidates go to the standards skill.

## Phase 0 — Gap assessment (read-only)

Work through `references/gap-checklist.md` and write `.eng-audit/verification-gaps.md`. It should contain:
- A maturity level per area, from **L0 (absent)** to **L3 (rock solid)**.
- What exists, with paths.
- What's missing.
- The risk of each gap.
- A proposed sequence of stages.

**Measure, don't guess.** Time `verify` three times. Run the existing integration suite 5–10 times to detect flakiness. Count tests by type. Check whether the app can boot locally with one command.

Report the gaps to the user, prioritised, and confirm which stages to build.

## Stage 1 — Make the app bootable and observable

Before E2E is possible, verify you can do the following. Fix each gap as a small change.

- **One-command dependencies:** a `compose.yaml` for the DB, broker, cache and mail stubs. Spring Boot 3.1+ `spring-boot-docker-compose` starts it automatically. Alternatively, Testcontainers `@ServiceConnection` in a `TestApplication` main.
- **A `verify` (or `local`) profile:** deterministic config, third parties stubbed with WireMock, a seed-data strategy, and no real outbound email or payments.
- **Readiness:** actuator `health/readiness` is exposed on the verify profile, so scripts wait on health instead of sleeping.
- **Diagnosability:** a correlation id per request in logs (`traceId` via Micrometer Tracing or an MDC filter), structured or at least greppable logs, and `ProblemDetail` error bodies.

## Stage 2 — The feature map (the E2E rubric)

Create `verification/feature-map.yml` from `assets/feature-map.yml`. Use the controllers, listeners and schedulers in `.eng-audit/map.md` as the inventory, and describe each flow **from the caller's point of view**: steps, endpoints, preconditions, expected observable results (status, body fields, DB state, emitted events), and failure modes. Mark each flow as `critical` or `standard`, and give it an `owner`.

Ask the code owners to review and correct the map. It's their rubric, and it should flag what they would flag.

## Stage 3 — End-to-end tests that explain their failures

Follow `references/e2e-spring.md`. In summary:

- **In-process E2E** covers every critical flow: `@SpringBootTest(webEnvironment = RANDOM_PORT)`, real dependencies via Testcontainers `@ServiceConnection`, third parties via WireMock, and HTTP calls through RestAssured or `RestClient`. Name the tests `*E2E`, run them with failsafe in an `e2e` profile, and keep them separate from unit tests.
- **Black-box E2E** covers a smoke subset run against the **built image** (`spring-boot:build-image` or the Dockerfile) plus compose. This catches packaging, configuration and startup problems that in-process tests miss.
- **Every failure names the failed step** and attaches the request and response, the relevant app log lines (filtered by correlation id), and, where useful, the DB rows. Use the `E2ESteps` helper in `assets/java/`. A bare timeout or "expected 200 but was 500" is not acceptable output.
- **Asynchronous outcomes** (events, schedulers) are asserted with Awaitility and a bounded timeout. Never use `Thread.sleep`.
- **Test data:** each test creates its own data with unique keys. Never depend on test order or on leftovers from another test.

## Stage 4 — The repo-local verify skill (the agent's hands and eyes)

Install the verify skill into the service repo at `.claude/skills/verify/`, as close to the code as possible: copy `assets/verify-skill/SKILL.template.md` to `.claude/skills/verify/SKILL.md` and `assets/verify-skill/verify.sh` beside it. For a multi-module repo, give each deployable its own verify skill. Adapt `verify.sh` to the build and the feature map. It provides three modes:

| Mode | What it runs | Budget |
|---|---|---|
| `quick` | format check, compile, unit tests for changed modules | < 2 min |
| `full` | `verify` including ITs and in-process E2E | < 10 min |
| `smoke` | boots the real app on the `verify` profile with compose dependencies, waits for readiness, drives the critical flows over HTTP, greps logs for errors, writes a report, tears down | < 5 min |

On success, the script records a fingerprint of the working tree in `.eng-audit/verify/last-run.json`. Evidence is only valid for the exact code it ran against.

**Stress-test the verify loop before calling it done.** Run each mode 10 times. Every flaky result must be root-caused. Record the run times in the gaps file. A verify loop that is slow or flaky trains agents to rerun instead of fix.

## Stage 5 — Property and differential tests

Follow `references/property-and-differential.md`:
- **Property tests** (jqwik) for things that must always hold: JSON round-trip of DTOs and events, money and quantity invariants, state-machine legality, idempotent endpoints and consumers, and equivalence between optimised and straightforward implementations. Start with the 3–5 properties tied to critical flows and past bugs (`.eng-audit/bugs.md`).
- **Differential tests** when behaviour must not change, such as a Boot 2→3 or Java upgrade, a rewrite, or a query optimisation. Replay the same inputs (generated, or sampled and sanitised production traffic) against old and new. Normalise irrelevant fields like timestamps, ids and ordering, and keep an approved-differences list.

## Stage 6 — Gates the change can't game

Follow `references/gates-and-governance.md`. Each item is a separate, confirmed change, and each new gate starts in **observe** mode:

1. **Agent loop rules** in `AGENTS.md`/`CLAUDE.md`:
   - Use the verify skill before every commit.
   - Fix failing checks for up to **three rounds**, then stop and escalate with evidence.
   - Never skip, weaken or retry a check until it passes; never add sleeps.
   - A flaky test gets root-caused, or deleted with a written reason and an issue.
2. **Hooks:** a `Stop` hook that runs `verify.sh quick`, and a commit gate (`assets/hooks/commit-gate.sh`) with modes `off`, `observe` and `enforce`. It allows the commit when the verify fingerprint matches the code being committed. It also allows a commit message carrying `Verification-Skipped: <reason>`, and lets the next commit through after two blocks in a session so the agent never gets stuck.
3. **Stamping:** add a `Verified-by:` git trailer (`smoke`, `full`, `quick` or `none`) via `assets/hooks/prepare-commit-msg`, so unverified commits can be found with `git log --grep`.
4. **Protected checks:** use CODEOWNERS and branch protection for `verification/`, `.claude/`, `REVIEW.md`, CI workflows, the ArchUnit freeze store and test configuration. Where the CI system allows, take gate definitions from the base branch, not from the PR. Results only count for the head commit they ran on.
5. **Cheap checks first:** run `quick` locally, then `full` before the PR, then CI. Never use shared CI to discover a compile error.
6. **Diff-triggered reliability checklist and `REVIEW.md`:** start from `assets/reliability-checklist.md`, whose triggers are Spring-specific, and `assets/REVIEW.md`. The reviewer runs only the items whose trigger matches the diff.

## Stage 7 — Close the loop

Set up the routine in `references/gates-and-governance.md` § "Measure and learn":
- **Track:** reverts, escaped defects, the share of commits by `Verified-by:` value, would-be blocks in observe mode, and verify-loop time and flake rate.
- **Turn misses into rules:** an escaped bug or review comment that appears in at least two PRs and can be detected from a diff becomes a candidate rule. Try to disprove it, then a human approves it into `reliability-checklist.md`, `REVIEW.md`, an ArchUnit rule or a test.
- **Prune** checks and rules on a schedule. A check nobody trusts is worse than no check.

## Report

Reply with:
1. The gap summary, with a maturity level per area.
2. The stages completed in this session, with what changed and what was measured (verify times, flake runs).
3. The gates and their current modes.
4. The next stage, and what it needs from the team (owner review of the feature map, branch protection settings only an admin can change).
