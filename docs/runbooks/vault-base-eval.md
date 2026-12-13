# Vault base-model re-eval (reference arm)

**What:** `base-q8-unlim`'s job, done on a Vultr Model Vault deployment of stock
Qwen3.5-4B instead of locally — same 150-case bank, same client-side limits as the
local unlimited arms (`--max-calls 64`, I5 sampling, `--max-tokens 65536`).

**What it is not:** part of the matched Q8 pair. The vault's serving precision
(bf16 vs FP8) and stack are Vultr's choice, and there is no server-side thinking
budget to set. Label every result from this arm "vault-served, precision unspecified"
and keep it out of the tuned-vs-base McNemar. It replaces the *chained local*
`base-q8-unlim` only if you decide the cloud run is the one you want; the local
watcher is still armed and will start the local arm when tuned-unlim finishes
unless you kill it (`pkill -f chain_base_unlim`).

## Before you start the instance

- [ ] Budget check: `vultr account info` — balance is reported as a negative number
      (credit). Pending charges settle against it. H100 SKU `qw3-5-4b-l-azure-cc`
      is $4.25/hr, B200 `qw3-5-4b-xl` is $8.00/hr. A full unlimited arm is
      realistically 3–6 h at cloud throughput: **$13–26 (H100)**. If that exceeds
      remaining credit, do a `--limit` subset instead — a partial arm that finishes
      beats a full arm the balance kills mid-run. (Suspended instances keep their
      written records; `--resume` works, but only while credit lasts.)
- [ ] SKU choice: H100 unless you have a reason for B200. Precision is unspecified
      either way; B200's main edge is speed you may not be able to afford for long.
- [ ] From the console, copy down: base URL, model id/SKU string, API key.
      Export them only in your shell (the launcher reads env, never files):
      ```bash
      export VULTR_VAULT_BASE_URL=...   # e.g. https://api.vultrinference.com/v1
      export VULTR_VAULT_API_KEY=...
      export VULTR_VAULT_MODEL=...
      ```

## Smoke first (2 cases, ~2 min)

```bash
VAULT_LIMIT=2 VAULT_WORKERS=2 bash scripts/run_vault_eval.sh
```

The launcher probes `/models` and one tiny completion before starting, then runs
2 cases. Verify in `results/arms/base-vault-unlim/runs/*/attempts.jsonl`:

- `metadata.agent.turns[]` present with `prompt_tokens`/`completion_tokens`
  (the vault's usage block — if absent, note it; totals still accumulate)
- no `transport_error` spike (wrong model id / auth / rate limit shows up here)
- `metadata.endpoint` shows the vault URL

Concurrency: `--workers` is the number of cases generating at once, and on an
H100 running a 4B model the server can batch dozens of sequences — 4 workers
leaves most of the GPU idle and, under hourly billing, wastes money. Ladder it
during the smoke: run 2 cases at `VAULT_WORKERS=4`, then resume the same arm at
16, then 32, comparing aggregate completion tokens/second across the windows
(`metadata.agent.turns[].completion_tokens` summed by `created_at`). Stop climbing
when aggregate throughput flattens or `transport_error` (429s/timeouts) appears.
Expect the knee somewhere around 16–32. Restarting between rungs is safe:
`--resume` skips recorded cases, and each rung's records carry their own timestamps.

Rate-limit discovery: vault concurrency limits are unpublished (the free DeepSeek
tier was 4 concurrent / 40 req/min). If `transport_error` rates climb at a rung,
let the recorded errors accumulate, top up at the end by deleting those case dirs
and re-running with `--resume` — **never leave transport_error records indexed as
completions** (that's how 24 tuned-unlim cases were poisoned during the box
restart; the fix is deleting the dirs).

## Full run

```bash
bash scripts/run_vault_eval.sh          # full 150, resumes if arm.json exists
```

Watch `/tmp/vault-base-vault-unlim.log` and cost with `vultr account info` every
hour. Expected rate is unknown until the smoke's per-case times are in; extrapolate
from `latency_s`/token totals before committing to all 150 on the meter.

## Teardown (do not skip)

Delete the vault deployment/instance in the console (or via CLI if it has an
instance id) as soon as the arm finishes or you abandon it. These SKUs rebill
hourly at $4.25/$8.00 and there is no auto-stop.

## Reporting

In any table, this arm appears as its own row — "base (vault, precision
unspecified)" — next to, never merged with, the matched Q8 pair
(`tuned-q8`/`base-q8` at 4 calls, `tuned-q8-unlim` + local `base-q8-unlim`).
