# Code smells & Spring good-practice violations

Each item: signal → detection hint → why it hurts (principle) → watch-outs.

## 1. Class & method design
- **God service / god class**: many injected deps, many public methods, mixed concerns → PMD GodClass, constructor parameter count → Single responsibility; every change touches it and merges conflict. Watch: orchestrators at the edge may legitimately coordinate; judge cohesion, not just size.
- **Long method / deep nesting**: cognitive complexity > 15 → hard to read and test in isolation.
- **Feature envy / anemic-vs-misplaced logic**: service methods that mostly manipulate one entity's fields → move behaviour next to data.
- **Primitive obsession**: ids, money, emails as raw `String`/`long`/`double` → value objects or records prevent mix-ups.
- **Long parameter lists / boolean flag params** → hidden branching; split methods or introduce a parameter object.
- **Shotgun surgery**: one concept change requires edits across many packages → `git log` co-change of files.

## 2. Spring-specific practice violations
- **Field injection (`@Autowired` on fields)** → hides dependencies, untestable without Spring; use constructor injection (final fields).
- **Business logic in controllers** → can't reuse from listeners/jobs; controllers should map, validate, delegate.
- **Entities exposed in APIs** → API coupled to schema, lazy-loading and overexposure; use DTOs/records.
- **`@Value` sprawl** → scattered, unvalidated config; group in validated `@ConfigurationProperties` records.
- **Catch-all handling** (`catch (Exception e)` logging and continuing, or per-controller try/catch) → centralise in `@ControllerAdvice`, use domain exceptions.
- **Static utilities with state or hidden I/O** → untestable, global coupling.
- **Lombok `@Data`/`@EqualsAndHashCode` on entities**, `@Builder` on JPA entities → correctness and lifecycle traps.
- **`ApplicationContext.getBean` / service locator use** → hidden dependency graph.
- **Circular dependencies** (or `spring.main.allow-circular-references=true`) → design knot.
- **Transactions declared on controllers or repositories ad hoc** → unclear boundaries; declare at service/use-case level.

## 3. Architecture & modularity
- **Package cycles / layer violations** → ArchUnit `slices().should().beFreeOfCycles()`, `layeredArchitecture()`; or jdeps → changes ripple unpredictably.
- **Package-by-layer at scale** (`controller/`, `service/`, `repository/` with hundreds of classes) → features smeared across the tree; consider package-by-feature.
- **"common"/"shared" module everyone depends on** that keeps growing → hidden coupling hub.
- **Leaky integrations**: external client DTOs used deep in the domain → wrap behind a port/adapter.

## 4. Consistency
- Several ways of doing the same thing: mapping (MapStruct + manual + ModelMapper), HTTP clients (RestTemplate + WebClient + Feign), date libs, error formats, logging styles. Pick one, record it, migrate opportunistically.

## 5. Test-suite health
- **Everything is `@SpringBootTest`** → slow feedback; prefer unit tests and slices (`@WebMvcTest`, `@DataJpaTest`).
- **Mocking what you own / mocking everything** → tests verify wiring, not behaviour; PIT score low.
- **Assertion-free or `assertNotNull`-only tests**; tests asserting on log output only.
- **Flaky tests** (time, ordering, shared DB state, `Thread.sleep`) → erode trust in the suite.
- **H2 standing in for production DB** → false confidence; Testcontainers.
- **Test data builders duplicated per test class** → shared fixtures/builders.
