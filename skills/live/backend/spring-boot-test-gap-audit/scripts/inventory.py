#!/usr/bin/env python3
"""Read-only inventory of a Spring Boot repo: classifies production classes by kind and
test classes by type, and pairs them. Prints a markdown summary; writes nothing.

Usage: python3 inventory.py <repo-root> [--json]
Heuristic (annotations/imports/names). Verify unclear cases by reading the code.
"""
import json, os, re, sys
from collections import Counter, defaultdict

SKIP_DIRS = {".git", "target", "build", "node_modules", ".gradle", ".idea", "out", "generated", "generated-sources"}

PROD_KINDS = [  # (kind, regex) first match wins
    ("controller-advice", r"@(Rest)?ControllerAdvice\b"),
    ("controller", r"@(RestController|Controller)\b"),
    ("security-config", r"SecurityFilterChain|@EnableWebSecurity|@EnableMethodSecurity|WebSecurityConfigurerAdapter"),
    ("listener", r"@(KafkaListener|RabbitListener|JmsListener|SqsListener|StreamListener)\b|implements\s+MessageListener"),
    ("scheduler", r"@Scheduled\b|implements\s+(Job|Tasklet)\b|@EnableBatchProcessing"),
    ("entity", r"@(Entity|Document|Table)\b"),
    ("repository", r"@Repository\b|extends\s+(Jpa|Crud|PagingAndSorting|Mongo|Reactive\w*)Repository|JdbcTemplate|EntityManager"),
    ("config-properties", r"@ConfigurationProperties\b"),
    ("client", r"RestTemplate|RestClient|WebClient|@FeignClient|HttpClient\.new|java\.net\.http"),
    ("producer", r"KafkaTemplate|RabbitTemplate|JmsTemplate|StreamBridge|ApplicationEventPublisher"),
    ("mapper", r"@Mapper\b|class\s+\w*Mapper\b"),
    ("configuration", r"@Configuration\b|@SpringBootApplication\b"),
    ("service", r"@(Service|Component)\b"),
]
TEST_TYPES = [
    ("e2e", r"webEnvironment\s*=\s*SpringBootTest\.WebEnvironment\.(RANDOM|DEFINED)_PORT|webEnvironment\s*=\s*(RANDOM|DEFINED)_PORT|RestAssured|TestRestTemplate"),
    ("web-slice", r"@WebMvcTest|@WebFluxTest"),
    ("json-slice", r"@JsonTest"),
    ("persistence", r"@DataJpaTest|@DataJdbcTest|@DataMongoTest|@DataR2dbcTest"),
    ("client", r"@RestClientTest|MockRestServiceServer|WireMock"),
    ("architecture", r"@ArchTest|com\.tngtech\.archunit"),
    ("property", r"net\.jqwik|@Property\b"),
    ("contract", r"spring\.cloud\.contract|au\.com\.dius\.pact"),
    ("integration", r"@SpringBootTest"),
    ("unit", r"@Test\b|@ParameterizedTest"),
]
FLAGS = {
    "h2": r"\bH2\b|jdbc:h2|EmbeddedDatabase|@AutoConfigureTestDatabase(?!\s*\(\s*replace\s*=\s*(AutoConfigureTestDatabase\.)?Replace\.NONE)",
    "testcontainers": r"org\.testcontainers|@ServiceConnection|@Container\b",
    "mocks-own-beans": r"@(MockBean|MockitoBean)\b",
    "security-test": r"@WithMockUser|@WithAnonymousUser|SecurityMockMvcRequestPostProcessors|\.with\((jwt|user|csrf)\(",
    "security-off": r"addFilters\s*=\s*false|excludeAutoConfiguration\s*=\s*.*Security",
    "sleep": r"Thread\.sleep",
    "disabled": r"@Disabled|@Ignore\b",
    "awaitility": r"org\.awaitility",
    "messaging": r"KafkaContainer|RabbitMQContainer|@EmbeddedKafka|KafkaTemplate|RabbitTemplate",
}
ASSERT_RE = re.compile(r"assert|verify\(|expect|andExpect|\.then\(\)|should|statusCode\(")

def walk(root):
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            if fn.endswith((".java", ".kt")):
                yield os.path.join(dp, fn)

def classify(text, rules):
    for name, rx in rules:
        if re.search(rx, text):
            return name
    return None

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(64)
    root = os.path.abspath(sys.argv[1]); as_json = "--json" in sys.argv
    prod, tests = {}, {}
    migrations = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        if re.search(r"db[/\\](migration|changelog)", dp):
            migrations += [os.path.relpath(os.path.join(dp, f), root) for f in fns]
    for path in walk(root):
        rel = os.path.relpath(path, root)
        try:
            text = open(path, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        name = os.path.splitext(os.path.basename(path))[0]
        if re.search(r"(^|[/\\])src[/\\](test|it|integrationTest|e2e)[/\\]", rel):
            ttype = classify(text, TEST_TYPES)
            if not ttype:
                continue
            flags = [k for k, rx in FLAGS.items() if re.search(rx, text)]
            n_tests = len(re.findall(r"@(Test|ParameterizedTest|Property|ArchTest|RepeatedTest)\b", text))
            no_assert = not ASSERT_RE.search(text)
            # a class that is only mocked in this test is not tested by it
            ref_text = "\n".join(l for l in text.splitlines() if not re.search(r"@(MockBean|MockitoBean|Mock|SpyBean)\b|mock\(", l))
            ref_text = re.sub(r"@(MockBean|MockitoBean|Mock|SpyBean)\b[^;]*;", "", ref_text)
            tests[rel] = {"name": name, "type": ttype, "flags": flags, "tests": n_tests, "no_assert": no_assert, "text": ref_text}
        elif re.search(r"(^|[/\\])src[/\\]main[/\\]", rel):
            kind = classify(text, PROD_KINDS) or "other"
            if re.search(r"^\s*(public\s+)?(interface|enum|@interface)\b", text, re.M) and kind in ("other", "service"):
                kind = "type-only"
            lines = text.count("\n")
            prod[rel] = {"name": name, "kind": kind, "lines": lines,
                         "transactional": bool(re.search(r"@Transactional\b", text)),
                         "custom_query": bool(re.search(r"@Query\b|Specification|CriteriaBuilder|findBy\w+And|JdbcTemplate", text))}

    # pair: test file named like the class, or test text references the class name as a word
    by_prod = defaultdict(list)
    for t in tests.values():
        for p in prod.values():
            if t["name"].startswith(p["name"]) or re.search(r"\b" + re.escape(p["name"]) + r"\b", t["text"]):
                by_prod[p["name"]].append((t["name"], t["type"]))

    kind_count = Counter(p["kind"] for p in prod.values())
    type_count = Counter(t["type"] for t in tests.values())
    flag_count = Counter(f for t in tests.values() for f in t["flags"])
    untested = defaultdict(list)
    for p in prod.values():
        if p["kind"] in ("type-only", "other", "configuration") or p["lines"] < 15:
            continue
        if not by_prod.get(p["name"]):
            untested[p["kind"]].append(p["name"])

    if as_json:
        out = {"prod_kinds": kind_count, "test_types": type_count, "test_flags": flag_count,
               "migrations": len(migrations), "untested_by_kind": untested,
               "components": {p["name"]: {"kind": p["kind"], "lines": p["lines"], "transactional": p["transactional"],
                                         "custom_query": p["custom_query"], "tests": by_prod.get(p["name"], [])}
                              for p in prod.values() if p["kind"] != "type-only"},
               "no_assert_tests": [t["name"] for t in tests.values() if t["no_assert"]]}
        print(json.dumps(out, indent=2, default=list)); return

    print(f"# Test inventory: {root}\n")
    print("## Production classes by kind")
    for k, v in kind_count.most_common(): print(f"- {k}: {v}")
    print(f"- migrations (files): {len(migrations)}")
    print("\n## Test classes by type (most specific signal)")
    for k, v in type_count.most_common(): print(f"- {k}: {v}")
    print(f"- test methods total: {sum(t['tests'] for t in tests.values())}")
    print("\n## Test flags (files)")
    for k, v in flag_count.most_common(): print(f"- {k}: {v}")
    na = [t["name"] for t in tests.values() if t["no_assert"]]
    print(f"\n## Test files with no assertion-like call: {len(na)}")
    for n in na[:20]: print(f"- {n}")
    print("\n## Components with no referencing test (>=15 lines, excl. config/type-only)")
    for k in sorted(untested):
        names = untested[k]
        print(f"- {k} ({len(names)}): " + ", ".join(sorted(names)[:25]) + (" …" if len(names) > 25 else ""))
    print("\n## Tested components and the test types touching them (first 60)")
    shown = 0
    for p in sorted(prod.values(), key=lambda x: (x["kind"], x["name"])):
        ts = by_prod.get(p["name"])
        if not ts or p["kind"] == "type-only": continue
        types = sorted({t for _, t in ts})
        extra = (" tx" if p["transactional"] else "") + (" custom-query" if p["custom_query"] else "")
        print(f"- {p['name']} [{p['kind']}{extra}]: {', '.join(types)}")
        shown += 1
        if shown >= 60: print("- …"); break

if __name__ == "__main__":
    main()
