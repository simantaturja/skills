# Rule catalog (pick what fits; each rule lists reason → enforcement)

## Design & Spring usage
- Constructor injection only; no field/setter `@Autowired` → testability, explicit deps → ArchUnit `noFields().should().beAnnotatedWith(Autowired.class)`.
- Controllers: map, validate, delegate; no repositories in web layer → reuse & testability → ArchUnit layer rule.
- No JPA entities in controller signatures or response bodies → API/schema decoupling → ArchUnit on method return/param types.
- Config via validated `@ConfigurationProperties` records, not scattered `@Value` → ArchUnit/Checkstyle limit on `@Value` outside config package.
- Transactions at service/use-case layer only → ArchUnit: `@Transactional` only in `..service..`/`..application..`.
- Centralised error handling via `@ControllerAdvice`; domain exceptions, consistent error body (RFC 9457 `ProblemDetail`) → review + ArchUnit (no `ResponseEntity` built from caught `Exception` in controllers).
- One mapping approach (e.g. MapStruct or hand-written), one HTTP client (e.g. `RestClient`), one date/time API (`java.time`) → ArchUnit `noClasses().should().dependOnClassesThat()` for banned alternatives.
- No Lombok `@Data`/`@EqualsAndHashCode` on `@Entity` → ArchUnit.
- No circular dependencies; `allow-circular-references` stays false.
- Outbound HTTP clients must configure timeouts → review + bean factory convention.

## Architecture
- No package cycles → `slices().matching("..(*)..").should().beFreeOfCycles()`.
- Layering (web → application/service → domain ← infrastructure) → `layeredArchitecture()`.
- Package-by-feature for new code (if adopted) → review + ADR.

## Code quality
- Formatter enforced (Spotless).
- Null-safety: NullAway in annotated packages, `@Nullable` explicit.
- No `catch (Exception)` except at boundaries; no swallowed exceptions → Checkstyle `IllegalCatch` (+ baseline), Error Prone.
- No `System.out`, `printStackTrace` → Checkstyle `Regexp`.
- Limits: method cognitive complexity ≤ 15, class ≤ 500 lines (warn first) → PMD/Sonar.
- No duplication ≥ 100 tokens in new code → CPD in CI on changed modules.
- No commented-out code, no TODO without issue ref → Checkstyle `TodoComment` regex.

## Tests
- Unit tests by default; slices (`@WebMvcTest`, `@DataJpaTest`) over `@SpringBootTest`.
- Testcontainers with the production DB engine for persistence tests; no H2 for prod-DB behaviour.
- Every bug fix lands with a test that failed before the fix.
- Coverage floor on changed lines (e.g. 80%); PIT threshold on core domain packages.
- No `Thread.sleep` in tests (use Awaitility) → Checkstyle regex in test sources.

## Security & ops
- No secrets in repo → secret scanning (gitleaks) in CI.
- Actuator exposure restricted; `ddl-auto` = `validate`/`none` outside local.
- Dependency updates automated (Renovate/Dependabot) + OWASP/Snyk scan.
