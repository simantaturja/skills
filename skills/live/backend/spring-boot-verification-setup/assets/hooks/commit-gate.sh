#!/usr/bin/env bash
# Claude Code PreToolUse hook (matcher: Bash). Gates `git commit` on fresh verify evidence.
# Modes: VERIFY_GATE=off|observe|enforce (env, else .claude/verify-gate.conf, default observe)
# Allows: matching fingerprint from verify.sh; commit message containing "Verification-Skipped:";
#         the next commit after two blocks in this session (so the agent never gets stuck).
set -uo pipefail
INPUT="$(cat)"
echo "$INPUT" | grep -Eq '"command"[[:space:]]*:[[:space:]]*"[^"]*git[^"]*commit' || exit 0

ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || exit 0; cd "$ROOT"
MODE="${VERIFY_GATE:-$(cat .claude/verify-gate.conf 2>/dev/null || echo observe)}"
[ "$MODE" = "off" ] && exit 0
OUT=".eng-audit/verify"; mkdir -p "$OUT"
SESSION="$(echo "$INPUT" | grep -oE '"session_id"[[:space:]]*:[[:space:]]*"[^"]+"' | sed 's/.*"\([^"]*\)"$/\1/')"
BLOCKS="$OUT/blocks-${SESSION:-unknown}"

echo "$INPUT" | grep -q 'Verification-Skipped:' && { echo "$(date -u +%FT%TZ) allowed-skip" >> "$OUT/gate.log"; exit 0; }

fingerprint() { # tree hash of the working tree (tracked + untracked, respects .gitignore), independent of staging
  local idx; idx="$(mktemp)"; cp "$(git rev-parse --git-dir)/index" "$idx" 2>/dev/null || true
  GIT_INDEX_FILE="$idx" git add -A -- . ':(exclude).eng-audit' >/dev/null 2>&1
  GIT_INDEX_FILE="$idx" git write-tree | cut -c1-16; rm -f "$idx"; }
LAST="$OUT/last-run.json"
if [ -f "$LAST" ] && grep -q '"result":"pass"' "$LAST" && grep -q "\"fingerprint\":\"$(fingerprint)\"" "$LAST"; then
  exit 0
fi

REASON="No passing verify run for the current code. Run .claude/skills/verify/verify.sh (smoke for behaviour changes), or add 'Verification-Skipped: <reason>' to the commit message."
if [ "$MODE" = "observe" ]; then
  echo "$(date -u +%FT%TZ) would-block session=${SESSION:-?}" >> "$OUT/gate.log"; exit 0
fi
COUNT=$(cat "$BLOCKS" 2>/dev/null || echo 0)
if [ "$COUNT" -ge 2 ]; then
  echo "$(date -u +%FT%TZ) allowed-after-2-blocks session=${SESSION:-?}" >> "$OUT/gate.log"; exit 0
fi
echo $((COUNT+1)) > "$BLOCKS"
echo "$(date -u +%FT%TZ) blocked session=${SESSION:-?}" >> "$OUT/gate.log"
echo "$REASON" >&2
exit 2   # exit 2 blocks the tool call and shows stderr to Claude
