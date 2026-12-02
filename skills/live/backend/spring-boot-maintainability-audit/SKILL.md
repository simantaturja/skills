---
name: spring-boot-maintainability-audit
description: Maintainability and code-health audit for Spring Boot / Java codebases (Maven or Gradle) covering code smells, duplicated logic, unnecessary complexity, dead code, Spring good-practice violations, weak tests and AI-generated slop, then safe behaviour-preserving refactoring. Use whenever the user wants to reduce tech debt, simplify or clean up a codebase, find duplication or over-engineering, assess maintainability, review AI-written code quality, plan refactoring, or asks why changes in a Spring service are slow or risky — even if they don't say "audit".
---

# Spring Boot Maintainability Audit

Find what makes this codebase expensive to change and produce a prioritised, schedulable backlog. Then, only when asked, refactor safely.

Three rules keep this useful rather than opinionated:
1. **Metrics anchor judgment.** Start from tool output and hotspots; agent judgment covers what tools can't see.
2. **Every finding names its principle.** Explain *why* it raises the cost of change. That builds engineering understanding, not just compliance.
3. **The audit is read-only.** Refactoring happens one item per change, behind characterization tests, and only when the user asks.

State lives in `.eng-audit/` at the repo root, shared with the `spring-boot-bug-hunt` and `spring-boot-engineering-standards` skills. Reuse `.eng-audit/map.md` if it exists. If `.eng-audit/bugs.md` exists, don't re-report those bugs here.

## Phase 0 — Context and intent

1. Detect the build tool (`./mvnw` / `./gradlew`), Java version, Spring Boot version and module layout.
2. Read existing intent before judging: ADRs (`docs/adr`, `adr/`), `AGENTS.md`/`CLAUDE.md`/`CONTRIBUTING.md`, ArchUnit tests, and quality configs. A structure that is mandated or documented is not a smell. Report it as a question at most.
3. Write or update `.eng-audit/map.md` (modules, layers, entry points) if it's missing.

## Phase 1 — Measure

Run the tools without editing the build file. Use fully-qualified goals for Maven, or Gradle init scripts. If a tool fails, note it and continue.

- **Duplication:** `./mvnw -B pmd:cpd -Dcpd.minimumTokens=100` (or `org.apache.maven.plugins:maven-pmd-plugin:<version>:cpd`).
- **Size and complexity:** run PMD with the rules `GodClass`, `CognitiveComplexity`, `NcssCount`, `CouplingBetweenObjects`, `ExcessiveParameterList`, plus SonarQube if available.
- **Hotspots:** `bash <skill-dir>/scripts/hotspots.sh 12 40`.
- **Dependencies:** `./mvnw -B dependency:analyze` (Gradle: the `dependency-analysis` plugin if present).
- **Tests:** total runtime, count of `@SpringBootTest` vs slice tests, and a JaCoCo report if available. Run PIT on 1–3 hotspot packages to gauge assertion strength.

Default thresholds are flags for review, not verdicts, and can be tuned per codebase:

| Signal | Threshold |
|---|---|
| Method cognitive complexity | > 15 |
| Method length | > 60 lines |
| Class size | > 500 lines, or > 10 injected dependencies |
| Constructor parameters | > 7 |
| CPD duplicate | ≥ 100 tokens |
| PIT mutation score on a hotspot | < 50% |

## Phase 2 — Prioritise

Rank by **change cost**: hotspot score (churn × size or complexity) combined with how central the code is (fan-in). Complex code that nobody touches is Low no matter how ugly it is. Focus the review on the top ~20 hotspots plus anything the tools flagged hard.

## Phase 3 — Review by category

Run one focused pass per category. Each has detailed patterns, detection hints and false-positive warnings in the reference files:

- **Code smells and Spring practice violations:** `references/smells-and-practices.md`
- **Unnecessary complexity and dead code:** `references/complexity-and-dead-code.md`
- **AI slop:** `references/ai-slop.md`
- **Test-suite health:** in `references/smells-and-practices.md`, section 5.

**Semantic duplication pass.** This is the most valuable pass and tools miss it. Compare classes with similar names or roles (`*Service`, `*Mapper`, `*Validator`, `*Client`, `*Util`) and look for the same business rule implemented twice in different shapes, such as discount calculation, status transitions, date handling or permission checks. Divergent copies of a rule are where drift bugs come from.

**Before flagging, check:**
- Is it framework wiring? Beans, `@EventListener`, Jackson, JPA callbacks and reflection make code look unused or odd.
- Is it a deliberate seam, such as a module boundary, a test seam or a public API contract?
- Would removing or simplifying it actually reduce change cost?

## Phase 4 — Record

Append to `.eng-audit/maintainability.md` with stable IDs (`MA-001`, …), checking for duplicates first.

```
### MA-012 — Discount rule implemented twice with diverging rounding
- Category: Semantic duplication | Impact: High | Effort: M | Status: open
- Locations: pricing/CartService.java:120, checkout/InvoiceService.java:88
- Evidence: Both compute tiered discount; Cart uses HALF_UP, Invoice uses HALF_EVEN → totals differ by 0.01 on some carts.
- Principle: Single source of truth for business rules — every change must otherwise be made twice, and copies drift.
- Proposal: Extract DiscountPolicy (domain), call from both; characterization test on current Cart output first.
- Candidate rule: yes — ArchUnit: pricing logic only in pricing.domain.
```

How to rate impact:
- **High:** in a top hotspot, causing drift or defects, or blocking common changes.
- **Medium:** slows changes regularly.
- **Low:** cosmetic, or in rarely touched code.

Size effort as **S** (< ½ day), **M** (1–3 days) or **L** (needs a plan).

Set `Candidate rule` to `yes` when the problem recurs and a tool could prevent it. The standards skill picks these up.

## Phase 5 — Report

Reply with:
1. A summary of 3–5 sentences.
2. A metrics snapshot, kept as the baseline for later comparison.
3. A value × effort view.
4. A suggested sequence: quick wins first (high impact, small effort), then structural items.
5. The top recurring patterns, with the principle behind each.
6. What was not covered.

Link to the full file. Offer two follow-ups: refactor specific items, or hand candidate rules to the standards skill.

## Refactoring protocol (only when asked)

1. Pick **one** finding per change.
2. Pin current behaviour with **characterization tests** covering the affected paths. Record outputs as they are, even odd ones. They must pass before you change anything.
3. Refactor in small behaviour-preserving steps: extract, inline, move, delete. Don't mix in feature changes or bug fixes. If you find a bug, record it in `.eng-audit/bugs.md` and keep going.
4. Run the full `verify`. Then show the measurable delta (complexity, lines, duplicates, layers or dependencies removed) and mark the finding `done`.
5. If you can't pin behaviour well enough to refactor safely, say so and stop at the proposal.
