# E2E for Spring Boot: patterns that give agents real evidence

## Choosing fidelity
- **In-process** (`@SpringBootTest(webEnvironment = RANDOM_PORT)`): real HTTP, real serialization, real security filter chain, real DB/broker via Testcontainers. Fast enough for every critical flow. Misses: packaging, startup config from env, container image issues.
- **Black-box** (built image + compose, test client outside the JVM or in a separate test module): highest fidelity, slower. Use for a smoke subset (login, top 3–5 critical flows, health) and before release.
- Never mock your own beans in E2E. Stub only true third parties (WireMock), and assert what was sent to them.

## Setup (Boot 3.1+)
```java
@TestConfiguration(proxyBeanMethods = false)
class E2EContainers {
  @Bean @ServiceConnection PostgreSQLContainer<?> postgres() { return new PostgreSQLContainer<>("postgres:16-alpine"); }
  @Bean @ServiceConnection KafkaContainer kafka() { return new KafkaContainer(DockerImageName.parse("apache/kafka:3.7.0")); }
}
```
- Use the **same DB engine and major version as production**. Reuse containers across tests (singleton/`@ServiceConnection` beans in a shared config) to keep the suite fast.
- WireMock: `wiremock-spring-boot` (`@EnableWireMock`) or a `WireMockExtension` with the client base URL injected via `@DynamicPropertySource`.
- Security: obtain a real token through the real flow, or use a test issuer (e.g. a local JWKS via WireMock) — don't disable security in E2E.
- Build: failsafe runs `**/*E2E.java` under a profile (`-Pe2e`) so `quick` stays fast; `full` includes it.

## Failure diagnostics (the part most suites lack)
A failing E2E must tell the agent what step failed and why:
1. **Named steps**: wrap each user-level step (`register`, `add item`, `checkout`) — see `assets/java/E2ESteps.java`.
2. **Request/response on failure**: RestAssured `.filter(new RequestLoggingFilter(LogDetail.ALL, captureStream))` + response capture, or log via `enableLoggingOfRequestAndResponseIfValidationFails()`.
3. **App logs for that request**: send `X-Request-Id`/`traceparent`; capture app logs with `OutputCaptureExtension` (in-process) or `docker compose logs` (black-box), filter by the id.
4. **State**: on failure, dump relevant DB rows (JdbcTemplate) and consumed/produced messages.
5. Write the bundle to `target/e2e-reports/<test>/<step>.md` and print a one-paragraph summary to the console.

## Asynchrony
`await().atMost(Duration.ofSeconds(10)).untilAsserted(() -> ...)` — bounded, polling, explains the last failed assertion. For schedulers, trigger the job bean method directly or make the schedule configurable for the `verify` profile.

## Data and isolation
- Each test creates its own users/orders with unique ids (`UUID`/random suffix); never rely on order or shared fixtures being untouched.
- Prefer creating data through the public API (exercises more code); fall back to repositories for setup only.
- Parallel-safe tests make the loop faster; avoid `@DirtiesContext` (kills context caching).

## Smoke run (verify skill `smoke` mode)
Boot jar/image on the `verify` profile → poll `/actuator/health/readiness` (timeout) → run critical flows from `feature-map.yml` with curl/HTTP client or the black-box E2E module → grep logs for `ERROR`/`Exception` not expected by the flow → write `.eng-audit/verify/smoke-report.md` → tear down (always, via trap).
