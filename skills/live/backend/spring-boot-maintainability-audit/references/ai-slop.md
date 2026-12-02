# AI slop: recognisable patterns of low-value generated code

Judge the code, not its origin; these patterns are harmful whoever wrote them. They tend to arrive in bulk from AI-assisted sessions, often with inconsistent style between files. Each needs a concrete example in the finding.

## Noise
- **Comments that restate code** (`// Save the user` above `userRepository.save(user)`), javadoc that paraphrases the method name, section banners.
- **Log spam**: entering/exiting logs on every method, logging then rethrowing (double logs), emoji or chatty log messages, logging full objects (PII risk).
- **Verbose names without meaning**: `processData`, `handleRequest`, `UserServiceHelperUtil`, `*Manager`/`*Handler`/`*Processor` proliferation.

## Fake robustness
- **Defensive null checks on values that cannot be null** (constructor-injected beans, `@NotNull`-validated input, non-null collections from repositories).
- **Catch-log-rethrow or catch-and-return-null** blocks everywhere; `catch (Exception e)` around code that throws nothing checked.
- **Redundant validation** repeated at controller, service and entity for the same field with different rules.
- **Retry/timeout code copied ad hoc** instead of one configured mechanism.

## Duplication & inconsistency
- **Near-duplicate DTOs/records** for the same concept (`UserDto`, `UserResponse`, `UserData`, `UserModel`) differing by one field.
- **Parallel helpers** doing the same thing in different files (three date formatters, two slug generators).
- **Style drift between files**: different exception styles, mapping approaches, Optional usage, builder vs constructor — signals each file was generated in isolation.

## Hallucination & dead weight
- **Config properties that don't exist**: keys in `application.yml` that no binding or Spring metadata knows → check against `META-INF/spring-configuration-metadata.json` in the dependency jars and `@ConfigurationProperties` classes; Spring ignores unknown keys silently.
- **Annotations that do nothing in context** (`@Transactional` on private methods, `@Async` without `@EnableAsync`, `@Valid` on non-validated params, `@Component` on classes also defined as `@Bean`).
- **Unused parameters, imports, private methods; wrapper methods that only delegate.**
- **Dependencies added for one trivial use** (Guava/Apache Commons for one call that the JDK has).

## Hollow tests
- Tests that mock every collaborator and verify only that mocks were called.
- `assertNotNull(result)` as the only assertion; tests with no assertion; tests named `testMethod1`.
- Tests that re-implement the production logic to compute the expected value.
- Proof: PIT mutation score on the package; surviving mutants show which tests don't test.

## Detection hints
- `grep -rn "catch (Exception" --include=*.java | wc -l`, `grep -rn "if (.* == null)" ` in classes with constructor injection.
- Count `*Dto|*Response|*Request|*Model` classes per concept name.
- Compare style across files in the same layer; outliers are often generated.
