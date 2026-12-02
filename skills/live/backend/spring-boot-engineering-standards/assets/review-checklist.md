## What & why
<!-- Problem, approach, link to issue/ADR -->

## Checklist (tools already check formatting, architecture rules, coverage — focus on what they can't)
- [ ] Behaviour change has a test that failed before the change (bug fixes especially)
- [ ] Names say what things do in domain language; no new `*Helper`/`*Manager` without reason
- [ ] No new layer, interface or abstraction without a second real use
- [ ] Business rule lives in one place (no copy of existing logic)
- [ ] Error cases handled deliberately (not swallowed, not catch-all)
- [ ] Transaction boundaries and remote calls considered; timeouts set
- [ ] Security: authz on new endpoints, no secrets or PII in logs
- [ ] DB changes via migration, backward compatible for rolling deploys
- [ ] Refactoring and behaviour changes in separate commits
- [ ] AI-assisted code reviewed line by line; no restating comments or dead code

## Definition of done
`./mvnw verify` green · reviewed · ADR added if a convention changed · docs/AGENTS.md updated if commands or conventions changed
