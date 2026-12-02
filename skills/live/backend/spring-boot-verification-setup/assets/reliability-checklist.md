# Reliability checklist (diff-triggered)

Reviewer: read the diff, apply only items whose trigger matches. Each item cites why it exists; add incidents/PRs as they happen. Prune items that never fire.

| # | Trigger (visible in diff) | Check | Why / source |
|---|---|---|---|
| R1 | New or changed Flyway/Liquibase migration | Backward compatible with the currently deployed version (rolling deploy): no drop/rename of columns still read; new NOT NULL has default; large-table changes don't lock | Expand–contract |
| R2 | Field added/removed/renamed in API DTO or event | Old clients/consumers still work: unknown fields ignored, removed fields deprecated first, event schema versioned | Contract stability |
| R3 | Changes under `SecurityFilterChain`, `@PreAuthorize`, request matchers | New/changed endpoints have explicit authz; E2E covers anonymous + wrong-user cases | Access control |
| R4 | `@Transactional` added/moved/attributes changed | Self-invocation, rollback on checked exceptions, no remote calls inside, propagation intended | Proxy & rollback traps |
| R5 | New outbound HTTP/messaging call | Timeouts, retries with backoff only if idempotent, failure handled, stub added to verify profile and E2E | Resilience |
| R6 | `application*.yml` key renamed/removed, `@ConfigurationProperties` changed | All environments' config updated; validation on new properties; no silent default change | Config drift |
| R7 | Kafka/Rabbit listener changed | Idempotent handling, poison message / DLT behaviour, ordering assumptions | At-least-once delivery |
| R8 | `@Scheduled` added or changed | Runs once across replicas (lock), safe to overlap or prevented | Duplicate processing |
| R9 | JPA entity relationship/fetch changed | N+1 checked (query count), cascade/orphanRemoval intent, open-in-view off | Performance & data loss |
| R10 | Logging statements added with request/user data | No PII, tokens or secrets logged | Privacy |
| R11 | Dependency or Spring Boot version bump | Release notes breaking changes, smoke run green, differential tests if behaviour must not change | Upgrade regressions |
| R12 | Cache annotations added/changed | Key correctness, eviction on writes, no caching of user-specific data under shared key | Stale/leaked data |
