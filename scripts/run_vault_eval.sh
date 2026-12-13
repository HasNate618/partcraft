#!/bin/bash
# Base-model re-eval on a Vultr Model Vault deployment, with the same limits as the
# local tuned-q8-unlim arm (max-calls 64, I5 sampling, 150-case bank).
#
# This arm is a REFERENCE measurement, not part of the matched Q8 pair: the serving
# precision and stack behind the vault endpoint are whatever Vultr runs (bf16 or FP8
# on H100/B200), and the server-side thinking budget cannot be set from here. Record
# it that way in any write-up; do not merge it into the tuned-vs-base McNemar.
#
# Defaults are the deployed Cohere Model Vault (B200) for this project. The API key
# is resolved, in order: $CO_API_KEY, $COHERE_API_KEY, then ~/.vault_key (chmod 600,
# one line). It is never written anywhere by this script.
# Optional overrides:
#   VULTR_VAULT_BASE_URL / VULTR_VAULT_MODEL   endpoint and model id
#   VAULT_WORKERS          concurrent cases (default 32)
#   VAULT_LIMIT            smoke size with --limit (default: unset = full bank)
#   VAULT_NAME             arm name (default base-vault-unlim)
set -u
cd "$(dirname "$0")/.." || exit 1

if [ -z "${CO_API_KEY:-}" ] && [ -f ~/.vault_key ]; then
  CO_API_KEY=$(head -1 ~/.vault_key | tr -d '[:space:]')
fi
: "${CO_API_KEY:?set CO_API_KEY or create ~/.vault_key (chmod 600)}"
export COHERE_API_KEY="$CO_API_KEY"
VULTR_VAULT_API_KEY="$CO_API_KEY"
BASE="${VULTR_VAULT_BASE_URL:-https://api.partcraft-6atuog.cloud.cohere.com/v1}"
BASE="${BASE%/}"
VULTR_VAULT_MODEL="${VULTR_VAULT_MODEL:-qwen-3-5-4b}"
NAME="${VAULT_NAME:-base-vault-unlim}"
WORKERS="${VAULT_WORKERS:-32}"
LIMIT_ARG=()
[ -n "${VAULT_LIMIT:-}" ] && LIMIT_ARG=(--limit "$VAULT_LIMIT")
RESUME=()
# arm.json is only written at arm end; any recorded case means a previous run exists.
ls "results/arms/$NAME/runs"/*/curation.json >/dev/null 2>&1 && RESUME=(--resume)

echo "== vault smoke: GET $BASE/models"
curl -s -m 30 "$BASE/models" -H "Authorization: Bearer $VULTR_VAULT_API_KEY" \
  | head -c 400; echo
echo "== vault smoke: tiny completion (model=$VULTR_VAULT_MODEL)"
curl -s -m 180 "$BASE/chat/completions" \
  -H "Authorization: Bearer $VULTR_VAULT_API_KEY" -H "Content-Type: application/json" \
  -d "{\"model\":\"$VULTR_VAULT_MODEL\",\"messages\":[{\"role\":\"user\",\"content\":\"Say hi in one word.\"}],\"max_tokens\":64,\"temperature\":0.6}" \
  | head -c 400; echo
echo "== launching $NAME endpoint=$BASE model=$VULTR_VAULT_MODEL workers=$WORKERS limit=${VAULT_LIMIT:-none} resume=${RESUME[*]:-no}"
echo "   cost guardrail: H100 SKU is \$4.25/hr, B200 \$8.00/hr. Remaining credit is finite;"
echo "   check `vultr account info` before and after, and delete the instance when done."

setsid nohup nix develop -c uv run python -u scripts/run_arm.py \
  --cases data/cases/eval-v3/cases-150.jsonl \
  --name "$NAME" \
  --agent-loop --max-calls 64 \
  --temperature 0.6 --top-p 0.95 --top-k 20 --presence-penalty 0.0 \
  --max-tokens 65536 \
  --endpoint "$BASE" --model "$VULTR_VAULT_MODEL" \
  --workers "$WORKERS" \
  "${RESUME[@]}" "${LIMIT_ARG[@]}" \
  > "/tmp/vault-${NAME}.log" 2>&1 < /dev/null &
echo "$NAME pid $! log /tmp/vault-${NAME}.log"
