# Spring Boot defect checklist

Each item: what to look for → grep hint → how to prove. Confirm against the detected Spring/Hibernate version.

## Contents
1. Proxy & transactions
2. JPA / Hibernate
3. Web & validation
4. Security
5. Concurrency & scheduling
6. Outbound integration & resilience
7. Data correctness
8. Configuration & operations

## 1. Proxy & transactions
- **Self-invocation bypasses proxy** (`@Transactional`, `@Async`, `@Cacheable`, `@Retryable`, `@PreAuthorize` called via `this.`) → `grep -rn "@Transactional\|@Async\|@Cacheable\|@Retryable"` then check callers in the same class → test that rollback, async or caching doesn't happen.
- **Annotation on private/final method or final class** → the proxy can't intercept → same proof.
- **Checked exceptions don't roll back by default** → `@Transactional` methods with `throws` of checked exceptions and no `rollbackFor` → test that the state persisted after the exception.
- **Remote calls or long work inside a transaction** (HTTP, messaging, file I/O) → hold connections, give partial-commit semantics → trace plus pool-exhaustion reasoning; a test with a slow stub.
- **Messaging without transactional coupling**: DB commit and message send not coordinated (lost or phantom events) → look for `kafkaTemplate.send` / `rabbitTemplate` inside `@Transactional`.
- **`REQUIRES_NEW` misuse** that causes deadlocks or orphaned commits; **`readOnly = true` on methods that write**.
- **Exception swallowed inside a transactional method** → marked rollback-only → `UnexpectedRollbackException` at the caller.
- **Mixing `jakarta.transaction.Transactional` and Spring's annotation** inconsistently (attributes are ignored).

## 2. JPA / Hibernate
- **N+1**: loops over a collection or association access in mapping code → prove with Hibernate `Statistics.getPrepareStatementCount()` or datasource-proxy assertions.
- **`spring.jpa.open-in-view`** default true → lazy loading in the view layer hides N+1 and holds connections → check config (Boot logs a warning).
- **EAGER to-many**, **cascade `REMOVE`/`ALL` on `@ManyToMany`**, **`orphanRemoval` with collection replacement** (`setItems(newList)`).
- **`equals`/`hashCode` on a generated id, or Lombok `@Data` on entities** → broken Sets and lazy-loading recursion → grep `@Data` on `@Entity` classes.
- **Missing `@Version`** where concurrent updates are possible → lost updates → a two-thread or two-transaction test.
- **Entities returned directly from controllers** → lazy exceptions, infinite recursion, overexposure of fields.
- **Derived `deleteBy`/`removeBy` queries** load then delete row by row; **bulk `@Modifying` queries** without `clearAutomatically` leave a stale persistence context.
- **Pagination with `JOIN FETCH` on collections** → in-memory paging (HHH90003004 / HHH000104 warning).
- **Native queries built by string concatenation** → SQL injection (see Security).

## 3. Web & validation
- **Missing `@Valid`/`@Validated`** on `@RequestBody`, or constraints on nested objects without `@Valid` cascade.
- **Inconsistent or missing `@ControllerAdvice`** → stack traces leak, 500 returned instead of 4xx.
- **Mass assignment**: binding request bodies straight to entities.
- **Wrong idempotency**: non-idempotent `PUT`/`DELETE`, or retries creating duplicates.
- **Unbounded inputs**: page size without a cap, file upload without limits.

## 4. Security
- **`permitAll()` or path matchers broader than intended**; ordering bugs in matchers; trailing-slash and path-variant mismatches between Security and MVC.
- **CSRF disabled on cookie-session apps**; permissive CORS (`allowedOrigins("*")` with credentials).
- **Method security not enabled** (`@EnableMethodSecurity`) while `@PreAuthorize` is used.
- **IDOR**: loading by id without an ownership check.
- **Injection**: string-built JPQL/SQL/SpEL, `Runtime.exec`, unsafe deserialization, SSRF in URL-taking endpoints.
- **Actuator endpoints exposed** (`management.endpoints.web.exposure.include=*`) without security.
- **Secrets in config or VCS** → report file and key only, never the value.
- **Logging of PII or tokens.**
- Prove with `@WebMvcTest` plus `spring-security-test` (`@WithMockUser`, anonymous requests).

## 5. Concurrency & scheduling
- **Mutable state in singleton beans** (non-final fields written at runtime, `HashMap` caches, `SimpleDateFormat`).
- **`@Async` without a configured executor**, or with unbounded queues; lost `SecurityContext`/MDC across threads.
- **`@Scheduled` running on every replica** without ShedLock or equivalent → duplicate processing.
- **Check-then-act on the DB** without locks or unique constraints → race test with two threads.
- **`parallelStream()` calling into transactional or lazy-loading code.**

## 6. Outbound integration & resilience
- **No connect/read timeouts** on `RestTemplate`, `RestClient`, `WebClient` or `HttpClient` → grep the builders.
- **`.block()` inside reactive chains or on event-loop threads.**
- **Retries without backoff or idempotency**; circuit breakers wrapping the wrong call.
- **Connection pool sizing** (Hikari `maximumPoolSize`) vs. thread counts; missing leak detection.
- **Message listeners**: no dead-letter handling, poison messages causing infinite redelivery, non-idempotent consumers.

## 7. Data correctness
- **`BigDecimal.equals`** (scale-sensitive) instead of `compareTo`; `double` used for money.
- **`LocalDateTime` used for instants**; server-default time zone dependence; `new Date()` in logic (untestable).
- **`Optional.get()` without a check**; ignored return values (`String.replace`, `stream` without terminal operation).
- **Integer overflow** in counters or ids; integer division where a fraction was expected.
- **Enum `ORDINAL` persistence** (reordering corrupts data).

## 8. Configuration & operations
- **Profile-specific beans missing in prod profiles**; `@ConditionalOnProperty` defaults that differ between environments.
- **`@ConfigurationProperties` without validation** → silent nulls.
- **`ddl-auto=update/create` outside dev**; migration drift between entities and Flyway/Liquibase scripts.
- **Health checks** that depend on downstreams (cascading restarts).
- **Graceful shutdown** not configured for consumers and schedulers.
