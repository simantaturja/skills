#!/usr/bin/env python3
"""Read-only inventory of a repo's AI harness. Writes nothing; prints markdown (or --json).

Usage: python3 harness_inventory.py <repo-root> [--json]

Finds harness files, measures always-loaded instruction size, extracts commands and
paths mentioned in instruction files and checks they exist, validates JSON configs and
skill/subagent frontmatter, checks hook scripts exist and are executable, and flags
permission/secret risks. Heuristic: confirm findings by reading the files.
"""
import glob, json, os, re, stat, subprocess, sys

INSTRUCTION_GLOBS = ["AGENTS.md", "CLAUDE.md", "CLAUDE.local.md", "**/AGENTS.md", "**/CLAUDE.md", "GEMINI.md",
                     ".github/copilot-instructions.md", ".github/instructions/*.md", ".cursorrules",
                     ".cursor/rules/*", ".windsurfrules", "REVIEW.md"]
CONFIG_GLOBS = [".claude/settings.json", ".claude/settings.local.json", ".mcp.json", ".claude/hooks/*",
                ".claude/commands/*.md", ".claude/agents/*.md", ".claude/skills/*/SKILL.md", "CODEOWNERS",
                ".github/CODEOWNERS", "docs/CODEOWNERS", ".sdkmanrc", ".tool-versions", "mvnw", "gradlew",
                "compose.yaml", "docker-compose.yml", "docker-compose.yaml", "verification/feature-map.yml"]
SKIP = ("/target/", "/build/", "/node_modules/", "/.git/")
GENERIC = [r"write clean code", r"best practices", r"meaningful (variable )?names", r"follow SOLID",
           r"write (good |unit )?tests", r"be careful", r"readable code", r"DRY\b", r"keep it simple"]
SECRET_KEY = re.compile(r"(token|secret|password|api[_-]?key|authorization)\"?\s*[:=]\s*\"?(?!\$\{)[A-Za-z0-9_\-\.]{12,}", re.I)
CMD_RE = re.compile(r"`((?:\./mvnw|\./gradlew|mvn|gradle|docker|java|make|npm|bash|sh|\.claude/)[^`]*)`")
PATH_RE = re.compile(r"(?<![\w/.])((?:src|docs|verification|\.claude|config|scripts|db|[\w-]+/src)/[\w./*{}<>-]+)")

def rel(root, p): return os.path.relpath(p, root)

def find(root, patterns):
    out = []
    for pat in patterns:
        for p in glob.glob(os.path.join(root, pat), recursive=True):
            if os.path.isfile(p) and not any(s in p.replace("\\", "/") for s in SKIP):
                out.append(p)
    return sorted(set(out))

def tracked(root, path):
    try:
        r = subprocess.run(["git", "-C", root, "ls-files", "--error-unmatch", rel(root, path)],
                           capture_output=True, text=True)
        return r.returncode == 0
    except OSError:
        return None

def frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    if not m: return None
    fm = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1); fm[k.strip()] = v.strip()
    return fm

def main():
    if len(sys.argv) < 2: print(__doc__); sys.exit(64)
    root = os.path.abspath(sys.argv[1]); as_json = "--json" in sys.argv
    res = {"instruction_files": [], "configs": [], "issues": [], "always_loaded_lines": 0}
    build = "maven" if os.path.exists(os.path.join(root, "pom.xml")) else (
        "gradle" if glob.glob(os.path.join(root, "build.gradle*")) else "unknown")
    res["build"] = build
    def issue(sev, where, msg): res["issues"].append({"severity": sev, "where": where, "issue": msg})

    for p in find(root, INSTRUCTION_GLOBS):
        text = open(p, encoding="utf-8", errors="replace").read()
        r = rel(root, p); lines = text.count("\n") + 1
        info = {"path": r, "lines": lines, "approx_tokens": len(text) // 4}
        imports = re.findall(r"^@([\w./-]+)", text, re.M)
        for imp in imports:
            ip = os.path.normpath(os.path.join(os.path.dirname(p), imp))
            if not os.path.exists(ip): issue("high", r, f"import @{imp} does not exist")
            else:
                info["approx_tokens"] += len(open(ip, errors="replace").read()) // 4
        if os.path.basename(p) in ("AGENTS.md", "CLAUDE.md") and os.path.dirname(p) == root:
            res["always_loaded_lines"] += lines
        if os.path.basename(p) == "CLAUDE.local.md" and tracked(root, p):
            issue("medium", r, "personal CLAUDE.local.md is committed; should be git-ignored")
        generic = [g for g in GENERIC if re.search(g, text, re.I)]
        if generic: info["generic_phrases"] = generic
        shout = len(re.findall(r"\b(IMPORTANT|MUST|NEVER|ALWAYS|CRITICAL)\b", text))
        if shout > 15: issue("low", r, f"emphasis inflation: {shout} IMPORTANT/MUST/NEVER/ALWAYS words")
        # commands
        for cmd in CMD_RE.findall(text):
            first = cmd.split()[0]
            if first.startswith("./gradlew") and build == "maven": issue("high", r, f"Gradle command in a Maven repo: `{cmd}`")
            if first.startswith("./mvnw") and build == "gradle": issue("high", r, f"Maven command in a Gradle repo: `{cmd}`")
            if first.startswith("./") or first.startswith(".claude/"):
                fp = os.path.join(root, first.lstrip("./") if first.startswith("./") else first)
                if not os.path.exists(fp): issue("high", r, f"command refers to missing file: `{first}`")
            if build == "maven" and re.search(r"--tests\b", cmd): issue("high", r, f"Gradle test filter in Maven command: `{cmd}`")
            if build == "gradle" and re.search(r"-Dtest=", cmd): issue("high", r, f"Maven test filter in Gradle command: `{cmd}`")
        # paths
        for path in set(PATH_RE.findall(text)):
            if any(c in path for c in "*{}<>") or path.endswith("/..."): continue
            clean = path.rstrip(".,):;")
            if not os.path.exists(os.path.join(root, clean)) and not glob.glob(os.path.join(root, "**", clean), recursive=True):
                issue("high", r, f"referenced path does not exist: {clean}")
        # class names presented as examples
        for cls in set(re.findall(r"`(\w+(?:Controller|Service|Repository|Test|IT|E2E|Listener|Mapper|Config))(?:\.java)?`", text)):
            if not glob.glob(os.path.join(root, "**", cls + ".java"), recursive=True) and \
               not glob.glob(os.path.join(root, "**", cls + ".kt"), recursive=True):
                issue("medium", r, f"example class not found in repo: {cls}")
        res["instruction_files"].append(info)

    for p in find(root, CONFIG_GLOBS):
        r = rel(root, p); text = open(p, encoding="utf-8", errors="replace").read()
        res["configs"].append(r)
        if p.endswith(".json"):
            try:
                data = json.loads(text)
            except json.JSONDecodeError as e:
                issue("high", r, f"invalid JSON: {e}"); continue
            if SECRET_KEY.search(text): issue("high", r, "looks like an inline secret/token (use env var references)")
            if r.endswith("settings.local.json") and tracked(root, p):
                issue("medium", r, "personal settings.local.json is committed")
            perms = data.get("permissions", {}) if isinstance(data, dict) else {}
            allow = perms.get("allow", []) or []
            deny = perms.get("deny", []) or []
            for a in allow:
                if re.fullmatch(r"Bash(\(\*\))?|Bash\(\*:\*\)|WebFetch|WebFetch\(\*\)", str(a)):
                    issue("high", r, f"broad permission allow: {a}")
                if re.search(r"rm -rf|push --force|push -f|reset --hard|drop ", str(a)):
                    issue("high", r, f"destructive command allowed without asking: {a}")
            if "settings.json" in r and not any(re.search(r"\.env|secret|\.pem|\.key|credential", str(d), re.I) for d in deny):
                issue("medium", r, "no deny rules for secrets (.env, keys, credentials)")
            hooks = data.get("hooks", {}) if isinstance(data, dict) else {}
            for event, entries in (hooks.items() if isinstance(hooks, dict) else []):
                for e in entries or []:
                    for h in (e.get("hooks", []) if isinstance(e, dict) else []):
                        cmd = h.get("command", "") if isinstance(h, dict) else ""
                        script = cmd.split()[0] if cmd else ""
                        if script.startswith((".", "/")) or script.startswith(".claude"):
                            sp = os.path.join(root, script.lstrip("./")) if not script.startswith("/") else script
                            if not os.path.exists(sp): issue("high", r, f"{event} hook script missing: {script}")
                            elif not os.stat(sp).st_mode & stat.S_IXUSR: issue("medium", r, f"{event} hook script not executable: {script}")
                        if "|| true" in cmd: issue("medium", r, f"{event} hook swallows failures (|| true): {cmd}")
                        if re.search(r"\bverify\b|integration|-Pe2e", cmd) and event == "PostToolUse":
                            issue("medium", r, f"slow-looking command in PostToolUse (runs after every edit): {cmd}")
                res.setdefault("hook_events", []).append(event)
        elif "/skills/" in r or "/agents/" in r or "/commands/" in r:
            fm = frontmatter(text)
            if ("/skills/" in r or "/agents/" in r) and (not fm or "description" not in fm or "name" not in fm):
                issue("high", r, "missing frontmatter name/description")
            elif fm and len(fm.get("description", "")) < 40:
                issue("medium", r, "description too short to trigger reliably")
            if "/agents/" in r and fm is not None and "tools" not in fm:
                issue("low", r, "subagent has no tools restriction (inherits all tools)")
            for ref in set(re.findall(r"(?:scripts|references|assets)/[\w./-]+", text)):
                if not os.path.exists(os.path.join(os.path.dirname(p), ref)):
                    issue("medium", r, f"referenced file missing: {ref}")

    has = lambda name: any(os.path.basename(i["path"]) == name for i in res["instruction_files"])
    if not (has("AGENTS.md") or has("CLAUDE.md")): issue("high", "(repo)", "no AGENTS.md or CLAUDE.md")
    if not any("skills/verify" in c for c in res["configs"]): issue("medium", "(repo)", "no repo-local verify skill")
    if not any(c.endswith("settings.json") and "local" not in c for c in res["configs"]): issue("medium", "(repo)", "no shared .claude/settings.json (hooks, permissions)")
    if not any("CODEOWNERS" in c for c in res["configs"]): issue("low", "(repo)", "no CODEOWNERS (harness files unowned)")
    if build == "maven" and not os.path.exists(os.path.join(root, "mvnw")): issue("medium", "(repo)", "no Maven wrapper; agents depend on a global mvn")
    if not any(c in res["configs"] for c in (".sdkmanrc", ".tool-versions")):
        issue("low", "(repo)", "JDK version not pinned for tools (.sdkmanrc/.tool-versions); check toolchain/build config")
    if res["always_loaded_lines"] > 300: issue("medium", "(repo)", f"always-loaded root instructions are {res['always_loaded_lines']} lines")

    if as_json: print(json.dumps(res, indent=2)); return
    print(f"# AI harness inventory: {root}\n\nBuild: {build}\n")
    print("## Instruction files")
    for i in res["instruction_files"]:
        g = f" — generic phrases: {', '.join(i['generic_phrases'])}" if i.get("generic_phrases") else ""
        print(f"- {i['path']}: {i['lines']} lines, ~{i['approx_tokens']} tokens{g}")
    if not res["instruction_files"]: print("- (none)")
    print(f"\nAlways-loaded root instructions: {res['always_loaded_lines']} lines")
    print("\n## Config and supporting files")
    for c in res["configs"]: print(f"- {c}")
    if res.get("hook_events"): print(f"\nHook events configured: {', '.join(sorted(set(res['hook_events'])))}")
    print(f"\n## Issues ({len(res['issues'])})")
    order = {"high": 0, "medium": 1, "low": 2}
    for i in sorted(res["issues"], key=lambda x: order[x["severity"]]):
        print(f"- [{i['severity']}] {i['where']}: {i['issue']}")

if __name__ == "__main__":
    main()
