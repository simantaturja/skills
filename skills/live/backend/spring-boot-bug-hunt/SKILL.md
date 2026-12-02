---
name: spring-boot-bug-hunt
description: Systematic, evidence-based bug audit of Spring Boot / Spring Framework Java codebases (Maven or Gradle, Boot 2 or 3). Use whenever the user wants to find bugs, audit, review, health-check or assess risk in a Spring or Java backend — including phrases like "review my backend", "find problems in this service", "why is prod flaky", "tech debt audit", "check for N+1 / transaction / security issues", or before a release or takeover of an unfamiliar Spring codebase. Produces verified, prioritised findings, not a lint dump.
---

# Spring Boot Bug Hunt

Find real, reachable bugs in a Spring Boot codebase and prove them. The goal is a short list of findings the team believes, not a long list they ignore. Two rules drive everything below: **evidence decides confidence**, and **the audit is read-only** (no production code changes unless the user explicitly asks for fixes).

Work through the phases in order. Persist state in `.eng-audit/` at the repo root (shared with the `spring-boot-maintainability-audit` and `spring-boot-engineering-standards` skills) so work can resume across sessions and multiple agents don't duplicate effort. Reuse `.eng-audit/map.md` if it already exists.

## Phase 0 — Setup and ground truth

1. Detect the build tool and use its wrapper: `./mvnw` or `./gradlew`. Never assume Maven.
2. Record versions — Java, Spring Boot, Spring Security, Hibernate. They change what is a bug (javax vs jakarta, Security 5 vs 6 DSL, Hibernate 5 vs 6 query behaviour). Every finding must be correct for the detected version.
3. Run the full build with tests (`./mvnw -B verify` / `./gradlew build`). Record failing and flaky tests; they are findings in their own right.
4. Run static analysis **without editing the build file**, via fully-qualified plugin goals, e.g. `./mvnw -B com.github.spotbugs:spotbugs-maven-plugin:4.8.6.4:check -Dspotbugs.failOnError=false`. Optionally PMD and OWASP Dependency-Check the same way. If a tool can't run, note it and continue.
5. Triage tool output. Keep only items that indicate incorrect behaviour, security exposure or data risk. Style and lint issues are not bugs — drop them or list them in a separate low section.

## Phase 1 — Recon map

Write `.eng-audit/map.md` covering:
- Modules and their responsibilities.
- **Entry points**: `@RestController`/`@Controller`, `@KafkaListener`/`@RabbitListener`/`@JmsListener`, `@Scheduled`, `@EventListener`, `CommandLineRunner`, batch jobs.
- Persistence: entities, repositories, datasource and pool config, migrations (Flyway/Liquibase).
- Security: `SecurityFilterChain` beans, method security, auth mechanism.
- Config: profiles, `application*.yml/properties`, externalised settings.
- Outbound integrations: HTTP clients, messaging producers, caches.

Never print secret values. Reference only the file and key.

## Phase 2 — Prioritise and scope

Rank areas by risk rather than by package:
1. Entry points reachable by external users.
2. Authentication, authorisation, and anything touching money, inventory or state transitions.
3. Hotspots: run `bash <skill-dir>/scripts/hotspots.sh` (git churn × file size).
4. Code with low test coverage, if a JaCoCo report exists.

For large repos (roughly 50k+ lines or many modules), write the plan to `.eng-audit/plan.md` and confirm scope with the user before going deep.

## Phase 3 — Hunt

For each prioritised area, work through `references/spring-checklist.md`. It is grouped by category with grep hints, so search rather than reading every file. Trace from the entry point inward: a defect matters only if a real call path reaches it.

Run one focused pass per category (transactions, JPA, security, concurrency, integration, data correctness, config) rather than one pass per file. Focused passes catch far more.

## Phase 4 — Evidence and verification

Assign each candidate an evidence tier. Confidence follows the tier.

| Tier | Evidence | Confidence |
|---|---|---|
| E1 | Failing automated test reproducing the bug | Confirmed |
| E2 | Runtime proof: logs, SQL count / Hibernate statistics, actuator output, HTTP request against a running app | Confirmed |
| E3 | Complete code-path trace from entry point to defect, with file:line at each hop | Likely |
| E4 | Pattern match without a traced reachable path | Suspected — report only in an appendix |

Repro test rules:
- Put repro tests in `src/test/java/.../bughunt/` and name them `BH<id>_<shortName>Test`. They must fail now and pass once fixed.
- Use Testcontainers with the real database engine for persistence bugs; H2 hides dialect, locking and constraint behaviour.
- Prove N+1 with a query-count assertion (Hibernate `Statistics` or a datasource proxy), not by inspection.
- Use the narrowest test slice that reproduces: `@WebMvcTest`, `@DataJpaTest`, then `@SpringBootTest`.

Set `Candidate rule` to `yes` when a tool or test could stop the bug class from recurring; the `spring-boot-engineering-standards` skill picks these up.

Then run an **adversarial verification pass** over every finding and try to disprove it:
- Is the path actually reachable in production config and profiles?
- Is it handled upstream (validation, filter, global handler, DB constraint)?
- Does the detected version already behave differently?
- Is it intended behaviour documented in code or tests?

Downgrade or drop anything that fails. Note "disproved" candidates briefly so they aren't rediscovered later.

## Phase 5 — Record

Append to `.eng-audit/bugs.md` using this exact format, with stable IDs (`BH-001`, …). Check for duplicates before adding.

```
### BH-007 — Payment status lost when refund call times out
- Severity: High   | Category: Transactions | Evidence: E1 | Status: open
- Location: billing/RefundService.java:84 (entry: RefundController#refund)
- Problem: Remote call inside @Transactional; on timeout a checked exception escapes, so the transaction commits the PENDING state with no retry.
- Impact: Orders stuck in PENDING; customer charged without refund record.
- Evidence: BH007_RefundTimeoutTest fails (expected ROLLED_BACK, got PENDING).
- Suggested fix: Move remote call outside the transaction; add rollbackFor or an outbox pattern.
- Candidate rule: yes — ArchUnit: no HTTP client calls from @Transactional service methods.
```

Severity rubric:
- **Critical**: security breach, data loss or corruption, or money error reachable by external users.
- **High**: wrong results or outages under realistic load or input.
- **Medium**: failure under edge conditions, or a significant performance defect.
- **Low**: latent risk, or hard to reach.

## Phase 6 — Report

Reply to the user with:
1. A summary of 3–5 sentences.
2. Counts by severity.
3. The top findings, Critical and High first.
4. Explicitly, what was **not** covered (skipped modules, tools that failed, untestable areas).

Link to `.eng-audit/bugs.md` for the full list. Do not start fixing. Offer to fix specific IDs, one per change, each verified by its repro test going green.
