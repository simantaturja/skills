#!/usr/bin/env bash
# Verify loop for a Spring Boot service. Modes: quick | full | smoke   (add --hook when run from a Claude Code hook)
# Adapt the CONFIG section to the service. Requires: bash, curl, docker (smoke), git.
set -uo pipefail

# ---- CONFIG ---------------------------------------------------------------
BUILD="./mvnw -B -q"                      # or "./gradlew -q"
QUICK_CMD="$BUILD spotless:check test"    # gradle: "./gradlew -q spotlessCheck test"
FULL_CMD="$BUILD verify -Pe2e"            # runs ITs + in-process E2E via failsafe
PACKAGE_CMD="$BUILD -DskipTests package"
APP_JAR_GLOB="target/*.jar"               # gradle: build/libs/*.jar
PROFILE="verify"
PORT="${VERIFY_PORT:-18080}"
HEALTH_URL="http://localhost:${PORT}/actuator/health/readiness"
COMPOSE_FILE="compose.yaml"               # deps only (db, broker, wiremock)
SMOKE_FLOWS="verification/smoke"          # one executable script per critical flow; each exits non-zero on failure
BOOT_TIMEOUT=120
# ---------------------------------------------------------------------------

MODE="${1:-quick}"; HOOK="${2:-}"
ROOT="$(git rev-parse --show-toplevel)"; cd "$ROOT" || exit 1
OUT=".eng-audit/verify"; mkdir -p "$OUT"
START=$(date +%s)

fingerprint() { # tree hash of the working tree (tracked + untracked, respects .gitignore), independent of staging
  local idx; idx="$(mktemp)"; cp "$(git rev-parse --git-dir)/index" "$idx" 2>/dev/null || true
  GIT_INDEX_FILE="$idx" git add -A -- . ':(exclude).eng-audit' >/dev/null 2>&1
  GIT_INDEX_FILE="$idx" git write-tree | cut -c1-16; rm -f "$idx"; }

record() { # $1 = mode, $2 = result
  local secs=$(( $(date +%s) - START ))
  printf '{"mode":"%s","result":"%s","fingerprint":"%s","seconds":%s,"at":"%s"}\n' \
    "$1" "$2" "$(fingerprint)" "$secs" "$(date -u +%FT%TZ)" > "$OUT/last-run.json"
  echo "$(date -u +%FT%TZ) $1 $2 ${secs}s" >> "$OUT/history.log"
}

fail() {
  record "$MODE" "fail"
  echo "VERIFY FAILED ($MODE): $1" >&2
  # In a Stop hook, exit 2 feeds stderr back to Claude so it keeps working on the failure.
  [ "$HOOK" = "--hook" ] && exit 2 || exit 1
}

run_quick() { echo "▶ quick"; eval "$QUICK_CMD" || fail "format/compile/unit tests"; }
run_full()  { echo "▶ full";  eval "$FULL_CMD"  || fail "verify (see target/failsafe-reports and target/e2e-reports)"; }

run_smoke() {
  echo "▶ smoke"
  eval "$PACKAGE_CMD" || fail "package"
  local jar; jar=$(ls $APP_JAR_GLOB 2>/dev/null | grep -v plain | head -1); [ -n "$jar" ] || fail "no jar found"
  local log="$OUT/smoke-app.log"; : > "$log"
  local report="$OUT/smoke-report.md"
  cleanup() { [ -n "${APP_PID:-}" ] && kill "$APP_PID" 2>/dev/null; docker compose -f "$COMPOSE_FILE" down -v >/dev/null 2>&1; }
  trap cleanup EXIT

  docker compose -f "$COMPOSE_FILE" up -d --wait || fail "dependencies did not start (docker compose)"
  java -jar "$jar" --spring.profiles.active="$PROFILE" --server.port="$PORT" > "$log" 2>&1 &
  APP_PID=$!

  local waited=0
  until curl -fsS "$HEALTH_URL" >/dev/null 2>&1; do
    sleep 2; waited=$((waited+2))
    kill -0 "$APP_PID" 2>/dev/null || { tail -60 "$log" >&2; fail "app exited during startup (log: $log)"; }
    [ "$waited" -ge "$BOOT_TIMEOUT" ] && { tail -60 "$log" >&2; fail "not ready after ${BOOT_TIMEOUT}s"; }
  done

  { echo "# Smoke report $(date -u +%FT%TZ)"; echo; echo "Startup: ${waited}s"; echo; } > "$report"
  local failed=0
  for flow in "$SMOKE_FLOWS"/*; do
    [ -x "$flow" ] || continue
    if BASE_URL="http://localhost:${PORT}" "$flow" >> "$report" 2>&1; then
      echo "- PASS $(basename "$flow")" >> "$report"
    else
      echo "- FAIL $(basename "$flow")" >> "$report"; failed=1
    fi
  done

  local errors; errors=$(grep -E "ERROR|Exception" "$log" | grep -vE "$(cat verification/expected-log-errors.txt 2>/dev/null || echo '^$')" | head -40)
  if [ -n "$errors" ]; then { echo; echo "## Unexpected errors in app log"; echo '```'; echo "$errors"; echo '```'; } >> "$report"; failed=1; fi

  [ "$failed" -eq 0 ] || { cat "$report" >&2; fail "smoke flows or log check (report: $report)"; }
  echo "smoke OK (report: $report)"
}

case "$MODE" in
  quick) run_quick ;;
  full)  run_quick; run_full ;;
  smoke) run_smoke ;;
  *) echo "usage: verify.sh quick|full|smoke [--hook]"; exit 64 ;;
esac
record "$MODE" "pass"
echo "VERIFY PASSED ($MODE) in $(( $(date +%s) - START ))s"
