---
name: spring-boot-ai-harness-audit
description: Read-only audit of how well a Spring Boot / Java repository (Maven or Gradle) equips AI coding agents (the AI harness), covering AGENTS.md / CLAUDE.md and nested instruction files, skills, slash commands, subagents, hooks, permissions, MCP servers, REVIEW.md and other tools' rule files. Checks that every command and path the harness names actually works, finds stale, contradictory, bloated or generic guidance, runs a cold-start walkthrough as a fresh agent would, and scores the harness with a prioritised improvement backlog and ready-to-paste replacement text. Changes nothing in the repo. Use whenever the user wants to improve their repo for Claude Code or other coding agents, review CLAUDE.md/AGENTS.md, audit agent setup, hooks or skills, asks why agents keep making the same mistakes in a repo, or wants the repo "agent-ready".
---

# Spring Boot AI Harness Audit

The harness is everything in a repo that shapes how an agent works there: what it reads first, which commands it runs, which skills and subagents it can call, which hooks check its work, and what it is allowed to do. A good harness lets a fresh agent build, change and verify the code without a human filling gaps. A bad one is worse than none: agents follow stale or wrong instructions confidently.

This skill finds out which one the repo has and what to change.

## Read-only contract

- Never edit, create or delete files in the repo except the report `.eng-audit/harness-audit.md`. If the user wants zero writes, put the report in the reply.
- Don't change settings, permissions, hooks or MCP config, and don't install anything.
- **Only run commands with no side effects**: `./mvnw -v`, `./mvnw -q -o help:evaluate`, `--help`, `git log`, `ls`, reading files. Don't run hooks, don't start the app, don't run scripts whose effect you haven't read. If checking a command needs a side-effecting run (a full build), say "unverified: needs a run" instead of running it, unless the user explicitly allows it.
- Never print secret values found in config or MCP files; reference the file and key only.

State lives in `.eng-audit/`, shared with the other Spring Boot skills. Reuse `map.md`, `verification-gaps.md`, `test-gaps.md` and `scorecard.md` if present instead of re-measuring.

Product schemas (settings keys, hook events, skill and subagent frontmatter) change over time. When a finding depends on an exact field name or behaviour, check the current Claude Code (or other tool's) documentation rather than relying on memory, and say so if you couldn't.

## Phase 0 — Inventory the harness

Run `python3 <skill-dir>/scripts/harness_inventory.py <repo>`. It lists every harness file, measures instruction-file sizes, extracts the commands and paths they mention, checks that referenced paths and scripts exist (and are executable), validates JSON settings and skill/subagent frontmatter, and flags permission and secret-exposure risks. It writes nothing.

Then read each harness file yourself. The script finds mechanical problems; you judge content.

## Phase 1 — Correctness: does the harness tell the truth?

Stale instructions are the most damaging finding. For each instruction file, skill and command:
- Every **command** it names exists and matches the build (`./mvnw` present? the Maven/Gradle tasks and profiles exist in the build files? the test-filter syntax right for the build tool?).
- Every **path** and **canonical example class** exists.
- Stated **versions** (Java, Spring Boot, DB) match the build files.
- **Conventions** described match the code: spot-check 3–5 claims against real classes (e.g. "we use constructor injection", "MapStruct for mapping", "errors via ProblemDetail").
- No **contradictions** between files: root vs nested instruction files, AGENTS.md vs CLAUDE.md vs Copilot/Cursor rules, instructions vs ArchUnit/Checkstyle rules, instructions vs hooks.

Each mismatch is a finding with file:line, what it says, what is true, and the replacement text.

## Phase 2 — Cold-start walkthrough

Act as a fresh agent that knows nothing but what the harness gives it. Using only the harness (instruction files, skills, README links from them), try to answer each question below and record where you'd get stuck or have to guess:

1. What does this service do, and how is the code organised?
2. How do I build it, run all tests, run one test, run one module?
3. What do I need locally (JDK version, Docker for Testcontainers, profiles, seed data, local secrets)?
4. Where does a new endpoint, entity, migration, listener or test go, and which existing class should I copy?
5. How do I verify a change actually works (beyond unit tests)?
6. What must I never do here, and when must I stop and ask a human?

Each "had to guess" is a gap. Answer from the harness only; then note whether the answer was discoverable from code anyway (lower severity) or not at all (higher).

## Phase 3 — Review each harness layer

Use `references/harness-checklist.md` for detailed criteria per layer:
- **Instruction files**: size and focus, progressive disclosure, specificity, the "never" list, stop-and-ask rules, nested per-module files, generic filler.
- **Skills and slash commands**: trigger-worthy descriptions, valid structure, scripts present, no duplication with instructions.
- **Subagents**: clear purpose, limited tools, model and permissions appropriate.
- **Hooks**: present for the right moments (format/compile after edits, tests before stopping, commit gate), fast, actionable failures, scripts present and executable, not trivially bypassed.
- **Permissions**: least privilege, denies for secrets and destructive operations, no broad network or shell allows without reason.
- **MCP servers**: needed, scoped, no secrets committed, documented.
- **Review and verification**: REVIEW.md, verify skill, CI parity with the local gate (reuse `verification-gaps.md`).
- **Ownership and learning loop**: harness files owned (CODEOWNERS), changes reviewed, a route for turning repeated agent mistakes into rules, and periodic pruning.

## Phase 4 — Context economics

Instruction files load into every session, so every line has a cost.
- Measure size (lines, approximate tokens) of always-loaded files, including imports.
- Flag **generic filler** an agent already knows ("write clean code", "follow SOLID", "add comments"), **duplication** across files, **content that belongs elsewhere**: long procedures → a skill (loaded on demand); rules a tool can enforce → Checkstyle/ArchUnit/hooks (via `spring-boot-engineering-standards`); architecture essays → linked docs.
- Target: root instruction file under ~150 lines of repo-specific facts, with details one hop away.

## Phase 5 — Score and report

Score each dimension 0–3 with evidence, using the rubric in `references/harness-checklist.md` § Scoring:
Correctness · Cold-start completeness · Build & test commands · Conventions & examples · Verification loop · Guardrails (hooks, permissions) · Skills/commands/subagents · Context economy · Safety (secrets, destructive actions) · Ownership & learning loop.

Write `.eng-audit/harness-audit.md` using `references/report-template.md`:
1. Summary and scorecard.
2. Cold-start walkthrough results.
3. Findings with stable IDs (`AH-001`, …): severity, file:line, problem, why it matters for agents, and **ready-to-paste replacement text** where the fix is textual.
4. A **proposed outline** for the root instruction file, sized to this repo, built from verified facts only.
5. A prioritised backlog: stale or wrong instructions first, then cold-start blockers, then missing guardrails, then context trimming.
6. What wasn't checked and why.

Reply with the summary, scorecard and top findings. Offer next steps without doing them: apply the textual fixes (a separate, confirmed change), hand guardrail and rule work to `spring-boot-engineering-standards`, and verify-loop and gate work to `spring-boot-verification-setup`.
