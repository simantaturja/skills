# REVIEW.md — guidance for the reviewer (human or Claude)

Read from the default branch. Changes to this file need code-owner approval.

## Focus for this service
- Critical flows (see `verification/feature-map.yml`): checkout, refunds, authentication. Any change touching them must show smoke evidence (`Verified-by: smoke`).
- Apply only the items in `verification/reliability-checklist.md` whose trigger matches the diff.
- Check the evidence, not just the code: does the E2E or smoke run cover the changed behaviour, including the failure modes in the feature map?

## Tag every finding
- **Important**: must fix before merge (correctness, security, data, contract break).
- **Nit**: optional improvement.
- **Pre-existing**: problem that was already there; note it, don't block the author.

## Don't flag
- Formatting and anything enforced by Spotless, Checkstyle or ArchUnit; the build handles it.
- Style preferences not written in AGENTS.md.

## Escalate to a human when
- Verification failed 3 rounds, checks under `verification/` or `.claude/` changed, migrations are not backward compatible, or authz changed.
