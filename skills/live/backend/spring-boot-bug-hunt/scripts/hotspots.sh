#!/usr/bin/env bash
# Rank Java files by git churn (commits in the last N months) x lines of code.
# Usage: hotspots.sh [months=12] [top=25]
set -euo pipefail
MONTHS="${1:-12}"; TOP="${2:-25}"
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "Not a git repo"; exit 1; }
git log --since="${MONTHS} months ago" --name-only --pretty=format: -- '*.java' \
  | grep -v '^$' | grep -v '/test/' | sort | uniq -c \
  | while read -r churn file; do
      [ -f "$file" ] || continue
      loc=$(wc -l < "$file")
      echo "$((churn * loc)) $churn $loc $file"
    done \
  | sort -rn | head -n "$TOP" \
  | awk 'BEGIN{printf "%-10s %-6s %-6s %s\n","score","churn","loc","file"}{printf "%-10s %-6s %-6s %s\n",$1,$2,$3,$4}'
