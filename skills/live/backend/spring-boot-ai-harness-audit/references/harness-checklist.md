# AI harness checklist

## Contents
1. Where harness files live
2. Instruction files
3. Skills, slash commands, subagents
4. Hooks
5. Permissions and MCP
6. Review, verification, ownership
7. Spring Boot cold-start facts the harness must state
8. Scoring rubric

## 1. Where harness files live (check all; verify current paths in tool docs)
- Shared instructions: `AGENTS.md`, `CLAUDE.md` (root and in subdirectories/modules), imports referenced from them (`@path` lines).
- Personal/local: `CLAUDE.local.md` and similar — should be git-ignored, not committed.
- Claude Code project config: `.claude/settings.json` (shared), `.claude/settings.local.json` (personal, should be ignored), `.claude/skills/*/SKILL.md`, `.claude/commands/*.md`, `.claude/agents/*.md`, `.mcp.json`.
- Review: `REVIEW.md`, PR templates, `CODEOWNERS`.
- Other agents: `.github/copilot-instructions.md`, `.github/instructions/*.md`, `.cursor/rules/*`, `.cursorrules`, `.windsurfrules`, `GEMINI.md`, `.aider.conf.yml`. Several tools in one repo must not contradict each other; prefer one source (e.g. AGENTS.md) that others point to.
- Supporting: `README.md`, `CONTRIBUTING.md`, `docs/adr/`, `verification/feature-map.yml`, `.sdkmanrc`/`.tool-versions`/toolchains.

## 2. Instruction files
Good:
- Starts with what the service is and the module map (a few lines).
- **Exact commands**: build, all tests, one test (Maven: `-Dtest=Class#method`; Gradle: `--tests`), one module (`-pl module -am`), format, run locally with profile.
- Prerequisites: JDK version, Docker, env vars (names only), seed data.
- **Conventions with reasons**, each pointing at a canonical example class that exists.
- **Never list** specific to this repo (applied migrations, ddl-auto, security config, new dependencies, disabling checks).
- **Stop-and-ask rules**: when to escalate (3 failed verify rounds, schema changes, authz changes, ambiguous requirements).
- How to verify (link to verify skill / commands) and what "done" means.
- Nested files per module only where the module differs; nearest file holds module specifics.

Bad (each is a finding):
- Commands or paths that don't exist; wrong versions; example classes that were renamed.
- Generic advice an agent already follows ("write tests", "use meaningful names", "follow best practices").
- Long essays, full architecture docs, or procedures inline (move procedures to skills, docs to links).
- Rules a tool could enforce stated only as prose (hand to standards skill).
- Contradictions between files or with enforced rules.
- Personal preferences or local paths committed in shared files.
- Emphasis inflation (everything IMPORTANT/MUST) — dilutes the few rules that matter.

## 3. Skills, slash commands, subagents
- Skills: frontmatter `name` and `description` present; description says what it does **and when to use it** with concrete trigger phrases; body is procedural; referenced scripts/files exist; long reference material split into files loaded on demand; no secrets.
- Repo-local skills cover recurring repo tasks: `verify` (essential), adding an endpoint/migration/listener the house way, release steps, debugging a local stack.
- Slash commands: still valid, not duplicating skills, arguments documented.
- Subagents: single clear purpose; tool list restricted to what the purpose needs (a reviewer doesn't need write tools); description says when to delegate.
- Overlap: two skills or commands that do the same thing → agents pick inconsistently.

## 4. Hooks
- Expected moments: after edits (format + fast compile), before the agent stops (fast test layer / verify quick), before commits (gate — see verification skill), optionally session start (print branch, environment status).
- Each hook: script exists, is executable, uses repo-relative paths, finishes fast (after-edit hooks run constantly — seconds, not minutes), prints an actionable message on failure (what failed, which command to run), and its blocking semantics are correct for the tool (check current docs for exit codes/JSON output).
- Red flags: hooks calling the network, hooks that modify files outside formatting, hooks that silently swallow failures (`|| true`), hooks committed in `settings.local.json` instead of shared settings.

## 5. Permissions and MCP
- Least privilege: allow the repo's build/test commands specifically, not every shell command; ask for destructive commands (`rm -rf`, `git push --force`, `git reset --hard`, DB drops, `docker system prune`).
- Deny reading secrets: `.env*`, `**/application-*secret*`, keystores, `*.pem`, `*.key`, cloud credential files.
- No broad web/network allows without reason.
- MCP servers: each one used by the team's workflow; configured with env-var references, never inline tokens; documented in the instructions (what it's for); scoped (read-only where possible, e.g. DB MCP pointed at a local or read replica, never production write).

## 6. Review, verification, ownership
- REVIEW.md exists and is specific to this repo (see verification skill); severity tags.
- A verify path exists and is referenced from the instructions; local gate matches CI.
- CODEOWNERS covers harness files (`AGENTS.md`, `CLAUDE.md`, `.claude/`, `.mcp.json`, `REVIEW.md`, `verification/`).
- Learning loop: a place where repeated agent mistakes and review comments become rules (lessons section, REVIEW.md updates, standards rules), and evidence it's used (git history of harness files).
- Pruning: harness files changed in the last 6 months? Rules referencing removed code?

## 7. Spring Boot cold-start facts the harness must state
- Wrapper command and JDK version (and how it's pinned).
- Whether Docker is required (Testcontainers, compose) and what happens without it.
- Profiles: which to use locally, in tests, never locally.
- How to run: all tests, one test, one module, integration/E2E tests (failsafe profile), the fast layer.
- Local dependencies: compose file or `spring-boot-docker-compose`, seed data, how to reset the DB.
- Migrations: tool, location, naming, "never edit applied migrations".
- Config and secrets: where properties live, how local secrets are supplied (names only).
- Package structure and where each kind of class goes; canonical examples per kind.
- Test conventions: naming (`*Test`, `*IT`, `*E2E`), slices vs full context, Testcontainers usage.

## 8. Scoring rubric (0–3)
| Dimension | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| Correctness | Stale/wrong commands or paths | Several mismatches | Minor drift | Every command/path/version verified true |
| Cold-start completeness | Agent must guess most answers | Half answered | ≤ 2 guesses | All six questions answered from the harness |
| Build & test commands | None | Build only | Build + all tests + one test | + module, fast layer, E2E, format |
| Conventions & examples | None | Generic prose | Repo-specific with reasons | + existing canonical examples per kind |
| Verification loop | None | "run tests" | Verify command/skill | + hooks and CI parity, linked from instructions |
| Guardrails | None | CI only | Hooks or permissions | Hooks + least-privilege permissions + never list |
| Skills/commands/subagents | None | Ad hoc, overlapping | Useful, valid | Cover recurring tasks, well-described, no overlap |
| Context economy | > 500 lines always loaded or mostly generic | Long, some filler | Focused, some duplication | Short root, progressive disclosure, no filler |
| Safety | Secrets readable/committed, destructive allowed | Partial denies | Secrets denied | + destructive ops ask, MCP scoped, no inline tokens |
| Ownership & learning | Unowned, never updated | Updated ad hoc | Owned via CODEOWNERS | + mistakes → rules route, regular pruning |
