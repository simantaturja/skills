# Unnecessary complexity & dead code

Ask for each candidate: "Would a senior engineer delete or flatten this and lose nothing?" If you can't articulate what it buys, it's a candidate. Check ADRs and docs for intent first.

## Unnecessary complexity
- **Single-implementation interfaces** (`FooService` + `FooServiceImpl`) with no second impl, no module boundary, no test seam need → extra file per change. Watch: interfaces at module/port boundaries or for published APIs are fine.
- **Pass-through layers**: Controller → Facade → Service → Manager → Repository where middle layers only delegate → count methods whose body is a single delegating call.
- **Speculative generality**: abstract base classes with one subclass, generic type parameters used with one type, strategy/factory for one variant, plugin systems with one plugin, unused extension hooks.
- **Reinventing Spring/Java**: homegrown retry, cache, scheduler, event bus, validation, config loading, HTTP wrappers → use Spring Retry/Resilience4j, Spring Cache, `@Scheduled`, `ApplicationEventPublisher`, Bean Validation.
- **Over-configuration**: many `@Bean` definitions replacing auto-config with identical settings; profiles that differ only trivially.
- **Indirection by reflection/annotations** where a plain method call would do; custom annotations + aspects used in one place.
- **Mapping chains**: Entity → DTO → Model → ViewModel with field-by-field copies and no transformation.
- **Defensive layering**: wrapping every library in an adapter "in case we switch" with no plan to switch.

## Dead code & dead weight
- **Unused classes/methods**: IntelliJ headless inspection (`idea inspect` / `inspect.sh` with "Unused declaration"), or reference search. Watch: Spring beans, `@EventListener`, `@Scheduled`, Jackson/JPA reflection, `META-INF/spring` imports, public library APIs, SPI.
- **Unused endpoints**: zero traffic in access logs / actuator `http.server.requests` over a representative period (ask the user for data; never assume).
- **Unused dependencies**: `dependency:analyze` "Unused declared" (verify — runtime-only deps like JDBC drivers show as unused).
- **Stale feature flags** permanently on/off; branches never taken.
- **Commented-out code, TODOs older than a year, deprecated methods with no callers.**
- **Unused config properties**: keys in `application*.yml` not bound anywhere (grep the key and its relaxed-binding variants).
