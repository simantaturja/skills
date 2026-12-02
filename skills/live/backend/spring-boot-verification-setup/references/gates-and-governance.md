# Gates, protection & the learning loop

## Agent loop rules (add to AGENTS.md / CLAUDE.md)
- Before committing, run the verify skill (`smoke` for behaviour changes, `quick` for docs/refactors with full tests green).
- On failure: fix and re-run, at most **3 rounds**. Then stop, summarise what fails, the evidence, and what was tried — a human decides.
- Never skip, `@Disabled`, weaken assertions, add retries/sleeps, or edit checks to get green. Flaky test → find root cause; if impossible, delete it, write the reason in the commit and open an issue.
- Evidence is per-commit: if code changed after verification, verify again.

## Claude Code hooks (`.claude/settings.json`)
```json
{
  "hooks": {
    "PreToolUse": [
      { "matcher": "Bash",
        "hooks": [ { "type": "command", "command": ".claude/hooks/commit-gate.sh" } ] }
    ],
    "Stop": [
      { "hooks": [ { "type": "command", "command": ".claude/skills/verify/verify.sh quick --hook" } ] }
    ]
  }
}
```
Gate mode via `VERIFY_GATE=off|observe|enforce` (env or `.claude/verify-gate.conf`). Observe logs would-be blocks to `.eng-audit/verify/gate.log`; review them for false positives for 1–2 weeks before enforce.

## Stamping
Add `.eng-audit/verify/` to `.gitignore` (per-machine evidence; findings files elsewhere in `.eng-audit/` can stay tracked).

`prepare-commit-msg` adds `Verified-by: <mode|none>` and `Verified-tree: <fingerprint>` (a tree hash of the working tree at verify time, independent of staging). Query: `git log --since=1.month --grep='Verified-by: none' --oneline`. Install with `git config core.hooksPath .githooks`.

## Protection (checks out of reach of the change)
- `CODEOWNERS`: `/verification/ /.claude/ /REVIEW.md /.github/ /src/test/resources/archunit_store/ @team-leads`
- Branch protection: required status checks, code-owner review, dismiss stale approvals on new commits, require branches up to date.
- CI: run gate definitions from the base branch where supported (e.g. `pull_request_target` only with no checkout of untrusted code into privileged steps — or simpler: required checks + CODEOWNERS on workflow files). Report results against the head SHA; a result for an older commit doesn't count.

## REVIEW.md & diff-triggered checklist
- REVIEW.md: what the reviewer should focus on for *this* codebase (critical flows, known risk areas, severity tags: Important / Nit / Pre-existing).
- Reliability checklist: each item = trigger readable from the diff + the check + the incident/PR that motivated it. Reviewer applies only matching items (typically a handful).
- Tune one reviewer with better guidance and context from earlier rounds rather than stacking reviewers.

## Measure and learn
Monthly (or per release) record in `.eng-audit/verification-scorecard.md`:
- Reverts and escaped defects (bugs found after merge), linked to the check that should have caught them.
- % commits by `Verified-by:` value; observe-mode would-be blocks and false positives.
- Verify loop p50/p95 time per mode; flake rate.
Misses → rules: a pattern seen in ≥ 2 PRs/incidents and detectable from a diff becomes a candidate; try to disprove it (does it over-flag on clean merged PRs?); a human approves it into the checklist, REVIEW.md, ArchUnit or a test. Hand durable code rules to `spring-boot-engineering-standards`.
Prune quarterly: remove checks that never fire, always false-positive, or duplicate others.
