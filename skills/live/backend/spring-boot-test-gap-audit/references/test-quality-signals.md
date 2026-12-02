# Test quality and agent-readiness signals

## Hollow and tautological tests
Search for and sample-read; report counts plus 2–3 concrete examples.
- **Mock-only verification**: test bodies whose only assertions are `verify(mock).method(...)`. They check that code calls things, not that results are right.
- **Mirror logic**: expected value computed with the same formula as production (`expected = price * qty * (1 - discount)`), or by calling the production helper. Shares the author's (or agent's) bug.
- **No or trivial assertions**: no `assert*`/`verify`/`expect`, or only `assertNotNull`, `assertTrue(true)`, `isNotEmpty()` on a result that's always non-empty.
- **Testing the mock**: stubbing a mock then asserting the stub's return value back.
- **Exception swallowing**: `try { ... } catch (Exception e) { }` in tests, or `assertThrows(Exception.class, ...)` that accepts any failure.
- **Snapshot without review**: large golden files regenerated automatically.

Grep starting points:
```bash
# tests with no assertion-like call (rough; read to confirm)
grep -rL -E "assert|verify\(|expect|andExpect|then\(\)|should" --include=*Test.java --include=*IT.java src/test
grep -rn "assertNotNull(" --include=*.java src/test | wc -l
grep -rn "Thread.sleep" --include=*.java src/test
grep -rn "@Disabled\|@Ignore" --include=*.java src/test
```

## Mutation testing (assertion strength)
Run only on sampled packages, and only if it works without editing the build:
```bash
./mvnw -B org.pitest:pitest-maven:mutationCoverage \
  -DtargetClasses='com.example.billing.*' -DtargetTests='com.example.billing.*' \
  -DtimestampedReports=false -Dthreads=4
```
- JUnit 5 projects need `pitest-junit5-plugin` declared as a plugin dependency. If it isn't already in the build, PIT finds no tests: report the cell as **unmeasured** and recommend adding it. Don't add it yourself.
- Gradle: only if the `info.solidsoft.pitest` plugin is already applied (`./gradlew pitest`).
- Interpretation for business logic: < 50% weak, 50–75% moderate, > 75% strong. Read the surviving mutants: they name exactly which conditions and values no test checks.

## Agent-readiness scoring (0–3)

| Dimension | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| One command | No documented way; needs manual env | Documented but multi-step | `./mvnw verify` works locally | + single-test and per-module commands documented in AGENTS.md/README |
| Speed | Only slow suite (> 15 min) | Unit layer exists but not separable | Fast layer < 5 min runnable alone | Fast layer < 2 min, per module; full suite < 10 min |
| Determinism | Known flaky, retries in CI | Some sleeps / order dependence | No sleeps, Awaitility, isolated data | 5× repeated runs clean |
| Isolation | Tests depend on each other or shared DB state | Cleanup scripts | Each test owns its data | Parallel-safe |
| Diagnosability | Bare asserts (`assertTrue`), timeouts without context | Some messages | AssertJ with descriptive failures; MockMvc prints on failure | E2E name the failed step with request/response and logs |
| Discoverability | No conventions | Partial | Consistent naming (`*Test`, `*IT`, `*E2E`) and mirrored packages | + canonical example tests referenced in AGENTS.md |
| Fidelity | H2, mocks of own code, security off | Mixed | Prod engine via Testcontainers for persistence | + real broker, real security, built-image smoke |

Measuring: time `./mvnw -B test` and `verify` (once each; ask first if large). Count `@SpringBootTest` (context restarts slow suites; count distinct context configurations and `@DirtiesContext`). For determinism, rerun suspicious tests 5× with `-Dtest=...` or `-Dit.test=...`.
