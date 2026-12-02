# Test-type matrix: what each kind of component needs

Detect component kinds with the inventory script, then check each required type. "Catches" says which agent mistakes the type exists to stop, so every gap has a stated risk.

## Contents
1. Test types and what they catch
2. Component kind → required test types
3. Failure scenarios to look for per entry point
4. Detecting existing tests by type

## 1. Test types and what they catch

| Type | Spring form | Catches |
|---|---|---|
| Unit | plain JUnit, no Spring context, real collaborators or fakes | logic errors, boundaries, rounding, branching |
| Web slice | `@WebMvcTest` / `@WebFluxTest` + `MockMvc` | request mapping, validation (`@Valid`), JSON shape, status codes, `@ControllerAdvice` mapping, method security |
| JSON slice | `@JsonTest` | serialization of DTOs/events: field names, dates, enums, nulls, unknown fields |
| Persistence | `@DataJpaTest` with Testcontainers (same engine as prod) | queries, mappings, constraints, cascades, N+1 (query counts), locking |
| Migration | Flyway/Liquibase run on the real engine against empty and previous-schema DB; entity ↔ schema validation (`ddl-auto=validate`) | broken migrations, schema/entity drift, non-backward-compatible changes |
| Integration | `@SpringBootTest` with real DB/broker via Testcontainers | wiring, transactions and rollback, proxies (`@Transactional`, `@Async`, `@Cacheable`), config binding |
| Messaging | listener + producer against a real broker (Testcontainers Kafka/RabbitMQ) | serialization, redelivery, idempotency, DLT/poison messages, ordering assumptions |
| Outbound client | `@RestClientTest` or WireMock | request shape, timeouts, 4xx/5xx/malformed responses, retries |
| Security | `spring-security-test` (`@WithMockUser`, anonymous, wrong user) | missing authz, IDOR, over-broad `permitAll`, CSRF/CORS |
| Contract | Spring Cloud Contract or Pact (consumer/provider) | breaking API or event changes for other services |
| E2E | real HTTP against the running app (RANDOM_PORT or built image) with real deps | the whole flow working; integration of everything above |
| Property | jqwik | invariants, round-trips, idempotency, edge cases the author didn't think of |
| Characterization / differential | approval or golden-master tests; old vs new comparison | behaviour changes during refactors, upgrades, rewrites |
| Resilience | WireMock faults, Toxiproxy | timeouts, partial failure, retry storms, circuit breakers |
| Concurrency | parallel threads/transactions on a real DB | lost updates, double processing, race conditions |
| Config / startup | context loads per production profile; `@ConfigurationProperties` validation tests | missing beans or properties in prod profiles, silent defaults |
| Architecture | ArchUnit | layer violations, cycles, banned patterns (field injection, entities in API) |
| Regression | a test added with a bug fix that fails without the fix | the same bug coming back |

## 2. Component kind → required test types

✱ = required for critical/hotspot components; ○ = recommended; others n/a unless the component does something unusual.

| Component kind (detection) | Required |
|---|---|
| REST controller (`@RestController`, `@Controller`) | ✱ web slice (happy + validation + error mapping), ✱ security (anonymous, wrong role, other user's resource), ○ contract if consumed by other teams, ✱ E2E for critical flows |
| Exception handler (`@ControllerAdvice`) | ✱ web slice: each exception → status + `ProblemDetail` body; unknown exception → no stack trace leak |
| Service / use case with logic (`@Service`, has branching) | ✱ unit, ✱ integration if `@Transactional` with writes (rollback on failure, checked exceptions), ○ property for money/state/invariants, ○ concurrency if read-modify-write |
| Domain model / value objects / calculators | ✱ unit, ○ property (invariants, round-trips) |
| Repository with custom queries (`@Query`, derived queries beyond findById, Criteria/Specifications) | ✱ persistence on the production engine; ○ query-count assertion for collection fetches |
| Plain `JpaRepository` with no custom methods | n/a (covered through services/E2E) |
| Entity (`@Entity`) | ✱ migration/schema validation (via `ddl-auto=validate` context test), ○ persistence for cascades, `@Version`, equals/hashCode |
| Flyway/Liquibase migration (`db/migration`, changelogs) | ✱ migration test on real engine; ○ upgrade-from-previous-schema test for data migrations |
| Message listener (`@KafkaListener`, `@RabbitListener`, `@JmsListener`, `@SqsListener`) | ✱ messaging integration on real broker, ✱ idempotency (same message twice), ✱ poison message / DLT behaviour |
| Message producer / outbox | ✱ JSON slice for event payloads, ○ contract for events consumed by others, ✱ integration proving publish happens only on commit |
| Outbound HTTP client (`RestClient`, `RestTemplate`, `WebClient`, Feign, `HttpClient`) | ✱ outbound client test: success, 4xx, 5xx, timeout, malformed body; ○ contract |
| Scheduler (`@Scheduled`, Quartz, batch jobs) | ✱ unit/integration of the job body (invoked directly), ○ concurrency/lock behaviour across instances |
| Security config (`SecurityFilterChain`, method security) | ✱ security tests per endpoint group: anonymous, authenticated wrong role, correct role; CSRF/CORS where relevant |
| `@ConfigurationProperties` | ✱ binding + validation test (missing/invalid values fail fast) |
| Configuration / profiles | ✱ context-loads test per production-like profile (with real deps or service connections), not only default |
| Mappers (MapStruct or manual) | ✱ unit for non-trivial mappings; ○ property round-trip; n/a for pure field copies verified elsewhere |
| Cache (`@Cacheable`, `@CacheEvict`) | ○ integration: key correctness, eviction on write |
| Async (`@Async`, executors, `CompletableFuture`) | ○ integration: error handling, context propagation (security/MDC) |
| Critical user flow (from feature map / map.md) | ✱ E2E happy path + main failure modes, ✱ regression for past incidents |
| Whole codebase | ✱ architecture tests (if the team has layering rules), ○ differential if a migration/upgrade is in progress |

## 3. Failure scenarios per entry point

Mark a component ◐ if its tests cover only the happy path. Look for:
- **HTTP**: invalid body (each constraint), missing/extra fields, wrong types, not found, conflict/duplicate, unauthenticated, forbidden, other user's resource, oversized/empty collections, pagination limits.
- **Messages**: duplicate delivery, out-of-order, malformed payload, unknown event version, downstream failure mid-processing.
- **Outbound calls**: timeout, connection refused, 4xx, 5xx, slow response, malformed or partial body.
- **Persistence**: unique-constraint violation, optimistic-lock conflict, transaction rollback leaving no partial state.
- **Time and boundaries**: end of month/year, DST transitions, timezone, zero/negative/max values, rounding.

## 4. Detecting existing tests by type

| Type | Signals in test code |
|---|---|
| Unit | no Spring test annotations; `new Service(...)`; `@ExtendWith(MockitoExtension.class)` |
| Web slice | `@WebMvcTest`, `@WebFluxTest`, `MockMvc`, `WebTestClient` without full context |
| JSON slice | `@JsonTest`, `JacksonTester` |
| Persistence | `@DataJpaTest`, `@DataJdbcTest`, `@DataMongoTest`; check `@AutoConfigureTestDatabase(replace = NONE)` + Testcontainers vs embedded H2 |
| Integration | `@SpringBootTest` (no web env or MOCK), Testcontainers, `@ServiceConnection` |
| E2E | `@SpringBootTest(webEnvironment = RANDOM_PORT/DEFINED_PORT)` + real HTTP client; black-box test modules; `*E2E` |
| Messaging | `KafkaContainer`, `RabbitMQContainer`, `@EmbeddedKafka`, `KafkaTemplate` in tests |
| Outbound client | `@RestClientTest`, `MockRestServiceServer`, WireMock (`@EnableWireMock`, `WireMockExtension`) |
| Security | `spring-security-test`, `@WithMockUser`, `@WithAnonymousUser`, `.with(jwt())`, `.with(user(...))` |
| Contract | `spring-cloud-contract`, `au.com.dius.pact`, `contracts/` folder |
| Property | `net.jqwik`, `@Property`, `@ForAll` |
| Architecture | `com.tngtech.archunit`, `@ArchTest` |
| Migration | Flyway/Liquibase in a Testcontainers test; `spring.jpa.hibernate.ddl-auto=validate` in test config |
| Concurrency | `ExecutorService`/`CountDownLatch`/`CompletableFuture` in tests touching repositories |
| Resilience | WireMock `withFault`, `withFixedDelay`; Toxiproxy |

**Fidelity flags** (make the cell ◐ even if the test exists): H2/HSQL/Derby while prod uses another engine; `@MockBean`/`@MockitoBean` replacing your own repositories or services in tests named integration/E2E; security disabled (`excludeAutoConfiguration` of security, `permitAll` test configs, `addFilters = false`); embedded brokers for behaviour that depends on real broker semantics.
