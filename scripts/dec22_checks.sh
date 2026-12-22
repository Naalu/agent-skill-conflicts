#!/usr/bin/env bash
# Reruns the checks of 2026-12-22 (run log) and the live search probe, in order.
# Everything printed also goes to data/private/dec22_checks.log (git-ignored).
# A step that fails is reported and the script carries on with the next one.
cd "$(dirname "$0")/.." || exit 1
mkdir -p data/private
LOG=data/private/dec22_checks.log
export GITHUB_TOKEN="${GITHUB_TOKEN:-$(gh auth token)}"
: > "$LOG"
failed=()

step() {  # step <label> <command...>
  local label="$1"; shift
  printf '\n===== %s  (%s) =====\n' "$label" "$(date '+%H:%M:%S')" | tee -a "$LOG"
  "$@" 2>&1 | tee -a "$LOG"
  if [ "${PIPESTATUS[0]}" -ne 0 ]; then
    printf '!!!!! FAILED: %s\n' "$label" | tee -a "$LOG"
    failed+=("$label")
  fi
}

step "1  project subset: tree-based fence"             uv run python src/p2_tree_fence.py
step "2  project subset: verification"                 uv run python src/p2_tree_fence.py verify
step "3  discovery trace: runs by size"                uv run python src/discovery_trace.py explore
step "4  share missing by walk zone"                   uv run python src/discovery_trace.py sample
step "5  rows at the size by copies of the content"    uv run python src/discovery_trace.py crosstab
step "6  copied against unique within one byte size"   uv run python src/discovery_trace.py within
step "7  predictions from the engine's design"         uv run python src/discovery_trace.py engine
step "8  repositories by share of copied content"      uv run python src/discovery_trace.py repos
step "9  checks of the account"                        uv run python src/discovery_trace.py verify
step "10 two-factor table: other populations"          uv run python src/discovery_trace.py robust
step "11 stars, repository averages, every boundary"   uv run python src/discovery_trace.py rank
step "12 attribution, histogram, stamps"               uv run python src/discovery_trace.py extras
step "13 live search probe: run (about 40 minutes)"    uv run python src/search_probe.py run
step "14 live search probe: report"                    uv run python src/search_probe.py report

printf '\n===== done (%s) =====\n' "$(date '+%H:%M:%S')" | tee -a "$LOG"
if [ "${#failed[@]}" -eq 0 ]; then
  echo "all 14 steps finished" | tee -a "$LOG"
else
  printf 'steps that failed: %s\n' "${failed[*]}" | tee -a "$LOG"
fi
echo "full output: $LOG"
