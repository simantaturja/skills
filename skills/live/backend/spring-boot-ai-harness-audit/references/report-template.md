# AI harness audit — <repo> (<date>)

## Summary
<3–5 sentences: can a fresh agent work here unaided? Biggest blockers.>

## Scorecard
| Dimension | Score | Evidence |
|---|---|---|
| Correctness | | |
| Cold-start completeness | | |
| Build & test commands | | |
| Conventions & examples | | |
| Verification loop | | |
| Guardrails | | |
| Skills/commands/subagents | | |
| Context economy | | always-loaded: N lines (~N tokens) |
| Safety | | |
| Ownership & learning | | |

## Cold-start walkthrough
| Question | Answered by harness? | Where / what I had to guess |
|---|---|---|
| What is it, how organised | | |
| Build, all tests, one test, one module | | |
| Local prerequisites | | |
| Where new code goes + example to copy | | |
| How to verify | | |
| Never / stop and ask | | |

## Findings
### AH-001 — CLAUDE.md test command uses Gradle syntax in a Maven repo
- Severity: High | Layer: Instructions | Location: CLAUDE.md:14
- Says: `./gradlew test --tests OrderServiceTest`
- True: repo uses Maven wrapper; correct form `./mvnw test -Dtest=OrderServiceTest`
- Why it matters: agents run the wrong command, fail, and improvise.
- Replacement text:
  ```
  - Single test: `./mvnw test -Dtest=OrderServiceTest` (method: `-Dtest=OrderServiceTest#placesOrder`)
  ```

## Proposed root instruction file outline (from verified facts only)
1. What this service is (2–3 lines) and module map
2. Commands
3. Prerequisites
4. Structure and canonical examples
5. Conventions (with reasons)
6. Verification and definition of done
7. Never / stop and ask
8. Pointers (skills, ADRs, REVIEW.md)

## Backlog
| ID | Priority | Fix | Effort | Hand-off |
|---|---|---|---|---|

## Not checked
<items and reasons>
