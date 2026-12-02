---
name: spring-boot-engineering-standards
description: Establish and enforce engineering standards and best practices in Spring Boot / Java codebases (Maven or Gradle), for both human developers and AI coding agents. Writes AGENTS.md/CLAUDE.md conventions, adds executable guardrails (Spotless, Checkstyle, Error Prone/NullAway, ArchUnit, JaCoCo, PIT), ratchets existing violations so builds stay green, wires CI gates, agent hooks, ADRs and a review checklist. Use whenever the user wants coding standards, conventions, guardrails, quality gates, "make agents write consistent code", engineering culture or best practices, to prevent regressions after an audit, or to onboard AI agents onto a Spring codebase.
---

# Spring Boot Engineering Standards

Turn "how we build here" into something every human and agent follows by default. Prose that nobody enforces drifts, so this skill prefers **executable rules**, rolls them out with **ratchets** so nothing breaks on day one, and gives every rule a **reason** so people understand it instead of resenting it.

This skill **changes the repository**: build files, CI, new docs. Propose first, show the diffs, and apply only after the user confirms. Make each guardrail its own reviewable change.

State lives in `.eng-audit/`, shared with `spring-boot-bug-hunt` and `spring-boot-maintainability-audit`. Findings there marked `Candidate rule: yes` are the main input to this skill.

## Phase 0 — Baseline

1. Detect the build tool, Java and Spring Boot versions, modules, and the CI system (`.github/workflows`, `Jenkinsfile`, `.gitlab-ci.yml`, …).
2. Inventory what already exists: formatter, Checkstyle, PMD, SpotBugs, Sonar, ArchUnit, JaCoCo, `AGENTS.md`/`CLAUDE.md`, ADRs, PR templates, pre-commit hooks. Build on these rather than replacing them.
3. Infer the **de facto conventions** from the best-maintained code: how DTOs are mapped, how errors are handled, the package structure, test style. Then pick 2–4 **canonical example classes** — a controller, a service, a repository or adapter, and a test — that show the conventions done well.
4. Read `.eng-audit/*.md` for candidate rules, if they exist.
5. Time the local `verify` build; fast feedback is part of the standard.

## Phase 1 — Decide the standard

Write `.eng-audit/standards-plan.md`: a table of proposed conventions. Each row has the convention, its **reason** (the principle, or the finding ID that motivated it), the **enforcement level**, and the rollout stage.

The enforcement levels, in order of preference:
1. **Auto-fixed** (the formatter applies it).
2. **Tool-enforced** (Checkstyle, Error Prone/NullAway, SpotBugs).
3. **Test-enforced** (ArchUnit, coverage, mutation thresholds).
4. **Review-only** (checklist). Use this only for what tools can't check, such as naming quality or design fit.

Start from `references/rule-catalog.md` and keep only the rules that fit this codebase and its findings. Ten enforced rules beat fifty aspirational ones. Confirm the plan with the user before changing anything.

## Phase 2 — Executable guardrails

Add these as separate changes. Use pinned plugin versions, and keep each change small enough to review. Snippets are in `references/build-snippets.md`.

1. **Formatting:** Spotless (google-java-format or palantir-java-format). Run `apply` locally and `check` in CI. Do the reformat commit alone, and add it to `.git-blame-ignore-revs`.
2. **Static rules:** Checkstyle for a short ruleset of conventions; Error Prone with NullAway for null-safety where feasible; SpotBugs for bug patterns.
3. **Architecture:** add ArchUnit tests in `src/test/java/.../architecture/` for layering, no package cycles, Spring practices (no field injection, no entities in web layer), and naming. Templates are in `assets/ArchitectureTest.java`.
4. **Tests and quality:** a JaCoCo coverage threshold on changed code, or a modest global floor; PIT on core domain packages as a nightly or CI job.
5. **One local gate:** `./mvnw verify` / `./gradlew check` must run the same checks as CI, so "green locally" means "green in CI".

## Phase 3 — Ratchet; don't break the build

Existing violations must not block today's work, and new violations must not get in.

- **ArchUnit:** wrap rules in `FreezingArchRule.freeze(...)`. This records current violations in a store, fails only on new ones, and shrinks automatically as violations are fixed. Commit the store.
- **Checkstyle / SpotBugs / PMD:** use baseline or suppression files generated from today's code, or apply rules only to changed files in CI.
- **Sonar** (if used): apply the quality gate to **new code** only.
- **Rollout stages:**
  1. *warn*: report only, about 1–2 weeks.
  2. *fail on new code*.
  3. *tighten*: lower thresholds and burn down the frozen violations.

  Record each rule's stage in the plan.

## Phase 4 — Agent and human guidance

1. Write or refresh **`AGENTS.md`** (plus `CLAUDE.md` pointing to it, if the team uses Claude Code) from `assets/AGENTS.template.md`. Keep it under about 150 lines, concrete, and pointing at the canonical example classes. It must include the exact commands, the conventions, and a short "never do" list.
2. **Agent hooks** (Claude Code `.claude/settings.json`): after edits, run the formatter and a fast compile; before finishing, run the relevant tests. See `references/build-snippets.md`.
3. **ADRs:** create `docs/adr/` with the template, and record the 3–5 decisions that shaped the standard (for example: "Constructor injection only", "Testcontainers for persistence tests").
4. **Review checklist and definition of done:** add `.github/pull_request_template.md` (or the equivalent) from `assets/review-checklist.md`. It covers only what tools can't check.

## Phase 5 — Scorecard and handover

Write `.eng-audit/scorecard.md` and report to the user:
- Rules by enforcement level and rollout stage.
- Frozen violation counts per rule. These are the baseline; the trend should fall.
- Local `verify` time.
- Audit metrics, if available: hotspot complexity, duplication, PIT score.
- Next tightening steps, with dates the team proposes.

Re-running this skill later should update the scorecard and propose the next ratchet step, not start over.

## Principles to convey (in AGENTS.md, ADRs and review comments)

Standards stick when people know why. Tie every rule to one of these:
- **Change cost:** code is read and changed far more than it is written.
- **One way to do a thing:** consistency beats local cleverness.
- **Make illegal states unrepresentable:** types, validation and constraints instead of comments.
- **Fast, trustworthy feedback:** tests that fail for real reasons and run quickly.
- **Simplicity:** remove layers and abstractions that don't earn their keep.
- **Evidence over opinion:** claims about bugs, performance or "unused" code need proof.
