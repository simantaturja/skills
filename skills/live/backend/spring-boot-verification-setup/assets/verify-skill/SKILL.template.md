---
name: verify
description: Verify changes to this service by running them. Use before every commit and whenever you need evidence that a change works: builds, runs tests, boots the app with real dependencies and drives the critical user flows from verification/feature-map.yml. Use after any code change in this repo, even small ones.
---

# Verify this service

Run the change and look at the evidence. Passing unit tests alone is not verification.

## Pick the mode
- `quick`: docs, comments, pure refactors (with tests unchanged).
- `full`: any production code change.
- `smoke`: any behaviour change touching a flow in `verification/feature-map.yml`, config, security, persistence, messaging or startup. Run it after `full` passes.

```bash
.claude/skills/verify/verify.sh quick|full|smoke
```

## Reading the results
- E2E failures name the failed step. Read the report in `target/e2e-reports/<flow>/`: request/response, app log lines for the request id, DB state.
- Smoke writes `.eng-audit/verify/smoke-report.md`.
- For a behaviour change, also check the flow's expected results in the feature map yourself: status, body, DB rows, events. Don't stop at a green exit code.

## Rules
- Fix and re-run up to **3 rounds**. If it still fails, stop and report what fails, the evidence, and what you tried.
- Never skip or disable a test, weaken an assertion, add sleeps or retries, or edit checks under `verification/` or `.claude/` to get green.
- If code changed after a green run, run verify again. Evidence counts only for the code it ran against.
- If you change a flow's behaviour on purpose, update `verification/feature-map.yml` in the same change and say so; code owners review it.
