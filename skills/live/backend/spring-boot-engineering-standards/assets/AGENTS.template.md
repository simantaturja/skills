# AGENTS.md — <service name>

Read this before changing code. Keep changes small and consistent with the canonical examples.

## Commands
- Build + all checks (must pass before you finish): `./mvnw verify`
- Format: `./mvnw spotless:apply`
- Single test: `./mvnw test -Dtest=ClassNameTest`
- Run locally: `./mvnw spring-boot:run -Dspring-boot.run.profiles=local` (needs Docker for Testcontainers)

## Stack
Java <ver>, Spring Boot <ver>, <DB> via Spring Data JPA, Flyway, <messaging>, Testcontainers.

## Structure
<package-by-feature | layered> — `com.example.<feature>.{web,application,domain,infrastructure}`

## Canonical examples (copy these patterns)
- Controller: `<path>/OrderController.java`
- Service / use case: `<path>/PlaceOrderService.java`
- Persistence adapter: `<path>/OrderRepository.java`
- Unit test: `<path>/PlaceOrderServiceTest.java`
- Integration test: `<path>/OrderControllerIT.java`

## Conventions (why in parentheses)
- Constructor injection, final fields (explicit deps).
- Controllers map, validate (`@Valid`) and delegate (reuse, testability).
- DTOs/records at the API edge; never return entities (API ≠ schema).
- `@Transactional` on service methods only; no remote calls inside transactions.
- Errors: throw domain exceptions; `GlobalExceptionHandler` maps to `ProblemDetail`.
- Config: `@ConfigurationProperties` records with validation, not `@Value`.
- Mapping: <MapStruct | manual>. HTTP: `RestClient` with timeouts. Time: `java.time.Instant` for timestamps.
- Tests: unit first, slices next, `@SpringBootTest` for critical flows; Testcontainers, not H2. Bug fixes come with a test that failed first.

## Never
- Add a dependency without asking.
- Disable, skip or weaken a check, test or ArchUnit rule; never edit the ArchUnit freeze store by hand.
- Change `ddl-auto`, security config or Flyway migrations already applied.
- Add comments that restate code, catch-log-rethrow blocks, or null checks on non-null values.
- Mix refactoring with behaviour changes in one change.

## Decisions
See `docs/adr/`. If you need to deviate from a convention, propose an ADR instead.
