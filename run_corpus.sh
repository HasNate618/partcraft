#!/usr/bin/env bash
# Corpus generation. Free Vultr by default; set TEACHER=vault to use the Cohere deployment.
set -euo pipefail
cd "$(dirname "$0")"
set -a; . ./.env; set +a
export PARTCRAFT_MODEL_API_KEY="${PARTCRAFT_TEACHER_API_KEY}"
TEACHER="${TEACHER:-free}"
case "$TEACHER" in
  free)
    DEFAULT_PROMPTS="data/cases/v2_retry_free.jsonl"
    MODEL="deepseek-v4.1-flash-1017:free"
    BASE_URL="https://api.vultrinference.com/v1"
    CONC="${CONC:-4}"; RPM_ARGS=(--rpm "${RPM:-30}") ;;
  paid)
    DEFAULT_PROMPTS="data/cases/v2_retry_vault.jsonl"
    MODEL="deepseek-v4.1-flash-1017"
    BASE_URL="https://api.vultrinference.com/v1"
    CONC="${CONC:-24}"; RPM_ARGS=() ;;
  vault)
    DEFAULT_PROMPTS="data/cases/v2_retry_vault.jsonl"
    export PYTHONPATH="$PWD/dns-shim"
    MODEL="deepseek-v4-1-flash"
    BASE_URL="https://api.partcraft-6atuog.cloud.cohere.com/v1"
    export PARTCRAFT_MODEL_API_KEY="${COHERE_API_KEY}"
    # Spacing request starts breaks the convoy: without it every worker finishes its reply at the
    # same moment, they all build at once, and the deployment idles at zero requests.
    CONC="${CONC:-24}"; RPM_ARGS=(--rpm "${RPM:-90}") ;;
esac
exec uv run python scripts/pretrial_teacher.py --agent --concurrency "$CONC" "${RPM_ARGS[@]}" \
  --prompts "${PROMPTS:-$DEFAULT_PROMPTS}" \
  --base-url "$BASE_URL" --model "$MODEL" \
  --max-tokens "${MAXTOK:-16000}" --max-context-tokens "${MAXCTX:-64000}" \
  --thinking-budget-words "${BUDGET:-0}" --timeout-s "${TIMEOUT:-240}" \
  --jitter-s "${JITTER:-45}" ${MONTAGE:+} ${MONTAGE_OFF:---no-montage} \
  --out "${OUT:-results/runs/corpus-local}"
