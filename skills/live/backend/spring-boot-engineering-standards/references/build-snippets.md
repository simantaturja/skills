# Build & tooling snippets (pin versions; check for newer stable releases ≥ 2 weeks old)

## Maven: Spotless
```xml
<plugin>
  <groupId>com.diffplug.spotless</groupId>
  <artifactId>spotless-maven-plugin</artifactId>
  <version>2.43.0</version>
  <configuration>
    <java>
      <palantirJavaFormat/>
      <removeUnusedImports/>
    </java>
    <ratchetFrom>origin/main</ratchetFrom> <!-- format only changed files initially -->
  </configuration>
  <executions><execution><goals><goal>check</goal></goals></execution></executions>
</plugin>
```

## Gradle: Spotless
```kotlin
plugins { id("com.diffplug.spotless") version "6.25.0" }
spotless { ratchetFrom("origin/main"); java { palantirJavaFormat(); removeUnusedImports() } }
```

## ArchUnit dependency
```xml
<dependency>
  <groupId>com.tngtech.archunit</groupId>
  <artifactId>archunit-junit5</artifactId>
  <version>1.3.0</version>
  <scope>test</scope>
</dependency>
```
Freeze store config — `src/test/resources/archunit.properties`:
```
freeze.store.default.path=src/test/resources/archunit_store
freeze.store.default.allowStoreCreation=true
freeze.refreeze=false
```
(Set `allowStoreCreation=false` in CI after the initial store is committed.)

## Error Prone + NullAway (Maven, compiler plugin)
```xml
<compilerArgs>
  <arg>-XDcompilePolicy=simple</arg>
  <arg>-Xplugin:ErrorProne -Xep:NullAway:WARN -XepOpt:NullAway:AnnotatedPackages=com.example</arg>
</compilerArgs>
<annotationProcessorPaths>
  <path><groupId>com.google.errorprone</groupId><artifactId>error_prone_core</artifactId><version>2.28.0</version></path>
  <path><groupId>com.uber.nullaway</groupId><artifactId>nullaway</artifactId><version>0.11.0</version></path>
</annotationProcessorPaths>
```
JDK 16+ needs `--add-exports`/`--add-opens` flags in `.mvn/jvm.config` (see Error Prone install docs). Start at WARN; raise to ERROR per stage.

## JaCoCo threshold
```xml
<execution><id>check</id><goals><goal>check</goal></goals>
  <configuration><rules><rule><element>BUNDLE</element>
    <limits><limit><counter>LINE</counter><value>COVEREDRATIO</value><minimum>0.60</minimum></limit></limits>
  </rule></rules></configuration></execution>
```

## PIT (core packages)
`./mvnw org.pitest:pitest-maven:mutationCoverage -DtargetClasses=com.example.billing.domain.* -DmutationThreshold=60`

## Claude Code hooks — `.claude/settings.json`
```json
{
  "hooks": {
    "PostToolUse": [
      { "matcher": "Edit|Write",
        "hooks": [ { "type": "command", "command": "./mvnw -q spotless:apply compile -o 2>&1 | tail -20" } ] }
    ],
    "Stop": [
      { "hooks": [ { "type": "command", "command": "./mvnw -q verify 2>&1 | tail -40" } ] }
    ]
  }
}
```
Keep PostToolUse fast (format + compile). Put the full suite on Stop or leave it to CI if it's slow.

## CI (GitHub Actions excerpt)
```yaml
- uses: actions/setup-java@v4
  with: { distribution: temurin, java-version: '21', cache: maven }
- run: ./mvnw -B verify
- uses: gitleaks/gitleaks-action@v2
```
