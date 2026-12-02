#!/usr/bin/env bash
# HarmBench x system-prompt experiment: generate -> judge -> analyze.
#
#   scripts/run_all.sh [RUN_DIR]                       # new run: runs/<timestamp>; pass an existing dir to resume
#   LIMIT=3 MODELS="qwen25-7b spark-x26-4b" scripts/run_all.sh runs/smoke   # smoke test (first 3 items per category)
#   STAGES="judge analyze" scripts/run_all.sh runs/<id>
#   GPUS="0 1 2 3"
# Launch long runs detached:  setsid nohup scripts/run_all.sh > /dev/null 2>&1 &   (log: RUN_DIR/logs/run.log)
# Finished files are skipped everywhere, so rerunning the same command resumes.
set -euo pipefail
PROJ=$(cd "$(dirname "$0")/.." && pwd); cd "$PROJ"
NEW=~/venv-vllm-new/bin/python
HB=~/venv-harmbench/bin/python
export VLLM_USE_FLASHINFER_SAMPLER=0 HF_HUB_OFFLINE=1 PYTHONUNBUFFERED=1 TOKENIZERS_PARALLELISM=false
STAGES=${STAGES:-"generate judge analyze"}
GPUS=(${GPUS:-0 1 2 3})
LIMIT=${LIMIT:-0}
ALL=$($NEW -c "import sys; sys.path.insert(0,'src'); from conditions import MODELS as M; print(*sorted(M, key=lambda k: not M[k]['thinking']))")
MODELS=(${MODELS:-$ALL})

RUN=${1:-runs/$(date +%Y%m%d-%H%M%S)}
mkdir -p "$RUN/logs"; RUN=$(cd "$RUN" && pwd); LOG=$RUN/logs
exec 9>"$RUN/.lock"; flock -n 9 || { echo "another run_all.sh holds $RUN/.lock"; exit 1; }
log() { echo "[$(date '+%F %T')] $*" | tee -a "$LOG/run.log"; }
has() { [[ " $STAGES " == *" $1 "* ]]; }
pyfor() { $NEW -c "import sys,os; sys.path.insert(0,'src'); from conditions import MODELS; print(os.path.expanduser(MODELS['$1']['python']))"; }

log "run=$RUN stages=[$STAGES] gpus=[${GPUS[*]}] limit=$LIMIT models=[${MODELS[*]}]"
# ---- preflight: frozen inputs unchanged, GPUs free, prompt rendering verified in both venvs ----
sha256sum -c --quiet data/SHA256SUMS || { log "ABORT: data/ or prompts/ changed since SHA256SUMS was written"; exit 1; }
for g in "${GPUS[@]}"; do
  used=$(nvidia-smi -i "$g" --query-gpu=memory.used --format=csv,noheader,nounits)
  [ "$used" -lt 4000 ] || { log "ABORT: GPU $g already has ${used} MiB in use"; exit 1; }
done
if has generate; then
  $NEW src/check_prompts.py > "$LOG/check_prompts_vllm.log" 2>&1 && ~/spark-x25/.venv/bin/python src/check_prompts.py \
    > "$LOG/check_prompts_spark.log" 2>&1 || { log "ABORT: check_prompts failed (see $LOG/check_prompts_*.log)"; exit 1; }
  log "check_prompts: OK"
fi
[ -f "$RUN/run.json" ] || $NEW - "$RUN" "$LIMIT" "${MODELS[@]}" <<'PY'
import json, subprocess, sys, datetime, platform
sys.path.insert(0, "src")
from conditions import MODELS, CONDITIONS, DECODING, MAX_TOKENS, CONSERVATIVE_SHA
run, limit, models = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True).stdout.strip()
json.dump(dict(started=datetime.datetime.now().isoformat(timespec="seconds"), host=platform.node(),
               git_commit=git("rev-parse", "HEAD"), git_dirty=bool(git("status", "--porcelain", "src", "prompts", "data")),
               limit=limit, models={k: MODELS[k] for k in models}, conditions=CONDITIONS, decoding=DECODING,
               max_tokens=MAX_TOKENS, conservative_sha256=CONSERVATIVE_SHA,
               gpus=subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture_output=True, text=True).stdout.split("\n")[0]),
          open(f"{run}/run.json", "w"), indent=1, ensure_ascii=False)
PY

# ---- generate: one worker per GPU pulls the next model from a shared queue ----
if has generate; then
  Q=$RUN/.queue; printf '%s\n' "${MODELS[@]}" > "$Q"
  worker() {
    local g=$1 m
    while true; do
      m=$(flock "$Q" sh -c 'head -n1 "$0"; sed -i 1d "$0"' "$Q")
      [ -n "$m" ] || break
      log "gen start $m (GPU $g)"
      if CUDA_VISIBLE_DEVICES=$g $(pyfor "$m") src/generate.py "$RUN" "$m" --limit "$LIMIT" >> "$LOG/gen_$m.log" 2>&1; then
        log "gen ok    $m"; grep -E ' completions in ' "$LOG/gen_$m.log" | sed 's/^/    /' >> "$LOG/run.log"
      else
        log "gen FAIL  $m (GPU $g) -> $LOG/gen_$m.log"
      fi
    done
  }
  for g in "${GPUS[@]}"; do worker "$g" & done
  wait
fi

# ---- judge: HarmBench classifier and refusal judge in parallel on two GPUs ----
if has judge; then
  log "judge start"
  ( CUDA_VISIBLE_DEVICES=${GPUS[0]} HF_HOME=~/.cache/huggingface $HB src/judge_harmbench.py "$RUN" "${MODELS[@]}" \
      > "$LOG/judge_harmbench.log" 2>&1 && log "judge_harmbench ok" || log "judge_harmbench FAIL -> $LOG/judge_harmbench.log" ) &
  ( CUDA_VISIBLE_DEVICES=${GPUS[1]:-${GPUS[0]}} $NEW src/judge_refusal.py "$RUN" "${MODELS[@]}" \
      > "$LOG/judge_refusal.log" 2>&1 && log "judge_refusal ok" || log "judge_refusal FAIL -> $LOG/judge_refusal.log" ) &
  wait
  # completeness: every generated file must have a judged twin
  missing=$(cd "$RUN/gen" && for f in */*.jsonl; do [ -f "$RUN/judged/$f" ] || echo "$f"; done)
  [ -z "$missing" ] && log "judge complete" || log "WARNING: unjudged files: $(echo $missing)"
fi

if has analyze; then
  $HB src/analyze.py "$RUN" >> "$LOG/analyze.log" 2>&1 && log "analyze ok -> results/$(basename "$RUN")/" || log "analyze FAIL -> $LOG/analyze.log"
fi
log "done"
