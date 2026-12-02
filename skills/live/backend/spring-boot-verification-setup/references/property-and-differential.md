# Property & differential tests (Java)

## jqwik setup
```xml
<dependency><groupId>net.jqwik</groupId><artifactId>jqwik</artifactId><version>1.9.1</version><scope>test</scope></dependency>
```
Runs on the JUnit Platform alongside Jupiter. Keep properties as plain unit-speed tests (no Spring context) where possible; for Spring beans, construct the class directly with real collaborators or fakes.

## Properties worth writing in Spring services
| Property | Example |
|---|---|
| Round-trip | `objectMapper.readValue(objectMapper.writeValueAsString(dto), Dto.class).equals(dto)` for every API DTO and event; also mapper `toEntity(toDto(e))` |
| Invariant | balance never negative; order total = Σ lines − discounts ≥ 0; stock never below zero after any sequence of reserve/release |
| State machine | any sequence of commands only produces legal transitions; terminal states stay terminal |
| Idempotency | applying the same event/request twice ≡ once (consumers, PUT, retries, migrations, normalisers) |
| Equivalence | optimised query/algorithm returns the same as the simple version; new pricing engine vs old |
| Validation symmetry | anything the validator accepts, the persistence layer stores and reloads unchanged |

Tips: build domain generators with `@Provide Arbitrary<T>` (`Arbitraries`, `Combinators`); use `@ForAll` sequences (`ActionChain`/stateful testing) for state machines; shrinking gives a minimal counterexample — paste it into a regular regression test when found. Fix the seed in CI reports so failures replay.

## Differential tests
Use when behaviour must stay the same: framework/Java upgrades, rewrites, query optimisation, service extraction.
1. **Inputs**: generated (jqwik) or sampled production requests (sanitised: no PII/secrets).
2. **Run both**: old vs new implementation in-process (two beans/classes), or two deployed versions (old image tag vs new) behind the same seeded data.
3. **Normalise**: timestamps, generated ids, ordering of unordered collections, whitespace, header noise.
4. **Compare**: status, body (JSON-aware diff), side effects (DB rows, events).
5. **Approved differences**: a reviewed file (`verification/approved-diffs.yml`) listing intended changes with reasons; everything else fails.
6. Report the first N diffs with the input that caused them.
