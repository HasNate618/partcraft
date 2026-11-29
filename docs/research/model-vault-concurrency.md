Claim labels: **[DOC]** = stated in Cohere's documentation, cited inline; **[CLAIM]** = vendor
assertion without independent reproduction; **[NOT PUBLISHED]** = the number does not exist publicly;
**[INFERENCE]** = this brief's reasoning. Written 2026-11-29. No live calls were made.

# Cohere Model Vault: API reference, throughput, cost, and migration plan

**Addendum, 2026-11-29.** The vault offers a DeepSeek deployment on **2x B200 or 2x GB200**,
which is a 2- or 4-GPU replica rather than the single H100 assumed throughout §2. Section 2.6
recomputes on those units. It also corrects the resume claim in §2.5, which overstated the gap.


Research date: 2026 (pricing page footer reads "Cohere © 2026"; promotional GPU rates are
advertised "through March 31 '27", so they are presumed active).

Primary sources (all fetched directly, `?`/`.md` rendered form):

- <https://docs.cohere.com/docs/model-vault> (+ `/standard`, `/encrypted`, `/regions`,
  `/creating-a-vault`, `/managing-vaults`, `/monitoring`, `/quickstart`, `/vault-home`,
  `/model-vault-with-north`, `/text-watermarking`)
- <https://docs.cohere.com/docs/model-vault/standard/api-access>
- <https://docs.cohere.com/docs/model-vault/standard/supported-models>
- <https://docs.cohere.com/docs/model-vault/encrypted/api-usage>, `/encrypted/supported-models`,
  `/encrypted/faq`, `/encrypted/encryption-key-management`
- <https://docs.cohere.com/changelog/model-vault-open-models>
- <https://cohere.com/pricing> (GPU price table parsed from page HTML)
- Supporting: <https://docs.cohere.com/v2/docs/rate-limits>, `/reference/errors`, `/reference/chat`,
  `/docs/compatibility-api`, `/docs/structured-outputs`
- Local client under review: `partcraft/web/model.py`, `partcraft/web/app.py`,
  `partcraft/web/runs.py`, `partcraft/retry.py`, `partcraft/receipt.py`

**Labelling convention used throughout.** Every claim carries one tag:

| Tag | Meaning |
| --- | --- |
| `[DOC]` | Stated verbatim or directly implied by Cohere's published documentation |
| `[CLAIM]` | A vendor marketing assertion that the docs repeat but do not substantiate with numbers |
| `[INFERENCE]` | My reasoning from documented facts. Not vendor-stated. May be wrong. |
| `[NOT PUBLISHED]` | The number exists operationally but Cohere does not publish it. I do **not** substitute an estimate. |

No live model calls, no signups, no spend, nothing under `/home/nate/Projects/PartCraft` was modified.

---

## 1. API reference

### 1.1 What Model Vault actually is

`[DOC]` Model Vault is "a Cohere-managed inference environment for deploying and serving Cohere's
models and leading third-party open models … on isolated, dedicated infrastructure." You get a
dedicated network load balancer, reverse proxy, serving middleware, inference servers, and GPU
accelerators. Shared infrastructure is limited to authentication and the underlying
Kubernetes/compute nodes.

So: **it is a private catalogue of pre-hosted models, not a weights-upload service.** You do not
upload DeepSeek weights. You pick from a catalogue. There is a "Customized Cohere models" family in
the Standard Vault model list `[DOC]`, and the pricing page mentions "bespoke model customization"
`[DOC]`, but **no documented flow for uploading arbitrary third-party weights exists** anywhere in
the Model Vault docs, and no such API appears in the reference. Treat "bring your own weights" as
*not supported* until Cohere says otherwise.

Two product tiers, same deployment UX and same request/response shapes `[DOC]`:

| | Standard Vault | Encrypted Vault |
| --- | --- | --- |
| Dedicated infra | Yes | Yes |
| Cohere + open models | Yes | Yes (narrower list) |
| Zero Data Retention default | Yes | Yes |
| Regions | US, EU, Canada | US only (EU/CA "coming soon") |
| Protected in use (confidential computing) | No | Yes (TEE: Intel TDX or AMD SEV-SNP CPU + NVIDIA GPU in CC mode) |
| Remote attestation | No | Yes |
| Client requirement | Connect directly to vault endpoint | **Must** go through the Cohere OHTTP proxy |

Aggregate structural limits `[DOC]`: **three vaults per organization** (increase via sales rep);
a vault's name, type, and region **cannot be changed after creation**; a vault can hold more than one
model.

### 1.2 Hardware backings, and can you choose?

`[DOC]` Standard Vault supports NVIDIA **L4 24GB, A100 40GB, A100 80GB, H100 80GB, H200 141GB,
B200 192GB, GB200 192GB**, and AMD **MI300X 192GB**.

`[DOC]` "When a model runs on more than one GPU, you choose the GPU when you add it to a vault, and
the GPU determines the regions the model is available in." So yes — you choose, but only among the
GPUs the specific model supports, and the choice is region-constrained:

- US ("Global" in the app): every supported model and GPU `[DOC]`
- EU: only models that run on **B200 or L4** `[DOC]`
- Canada: only models that run on **GB200 or L4**; GB200 via Cohere sales `[DOC]`

`[DOC]` Encrypted Vaults run on **NVIDIA H100 80GB in confidential-computing mode**, one GPU per
model ("Every model below runs on one NVIDIA H100 80GB GPU in confidential-computing mode"). The
pricing table also lists a B200 192GB confidential-compute SKU `[DOC — pricing page]`.

### 1.3 Which models can be deployed

Standard Vault — Cohere families `[DOC]`: Command (incl. reasoning, multimodal, translation), North
(incl. North Mini Code), Embed, Rerank, Parse, Compass, Cohere Transcribe (+Arabic), Customized Cohere
models. Embed and Rerank are self-serve GA; generative models, bundles, speech, and customized models
"may require a waitlist" `[DOC]`.

Standard Vault — open-model families `[DOC]`: **DeepSeek**, GLM (Z.ai), MiMo (Xiaomi), Nemotron
(NVIDIA), Gemma (Google), GPT-OSS (OpenAI), Phi (Microsoft), Qwen (Alibaba), Ministral / Devstral /
Leanstral (Mistral AI).

Encrypted Vault — open-model families `[DOC]`: Gemma, GPT-OSS, Phi, Qwen, Ministral, Devstral.
**DeepSeek is *not* in the Encrypted Vault list.** GLM, MiMo, Nemotron, Leanstral are also absent.

#### Is DeepSeek available, and in what form?

`[DOC]` **Yes — pre-hosted, in a Standard Vault only.** Cohere's own documentation uses the literal
model identifier `deepseek-v4-1-flash` in three separate places (the Standard Vault api-access page
cURL and Python examples, the Quickstart, and the changelog "Open Models and Regional Serving in
Model Vault"). You do not upload weights.

Important caveats:

- `[DOC]` "Set `model` to the model name shown on your vault's model card." The catalogue is
  **dynamic and region-dependent** — "the model catalogue shows the specific models and GPU options
  available in the region you selected." `deepseek-v4-1-flash` is therefore the documented *example*
  identifier, not a guarantee that this exact string is what your vault will expose.
- `[DOC]` "Specific model availability may change over time."
- `[NOT PUBLISHED]` The exact DeepSeek variants offered (V3.x? V4? which quantisation? parameter
  count? precision?), their context lengths, and how many GPUs per replica each needs. This is only
  visible in the "Add models" catalogue and the model detail page inside `vault.cohere.com`.

#### Licences / gating

`[DOC]` "Open models are provided under their developers' licenses. Review the license for each model
on its developer's model page before you deploy it." That is the entire licensing guidance. There is
**no documented gating process, no licence-acceptance flow, and no non-commercial-use prohibition**
stated. `[NOT PUBLISHED]` whether Cohere's DeepSeek serving carries any additional terms. This is a
real diligence item — DeepSeek's own model licence is not a standard OSI licence, and Cohere's docs
delegate the question to the model developer. **Get this confirmed in writing before building a
36,000-call teacher-generation pipeline on it.**

### 1.4 Deployment lifecycle

`[DOC]` The lifecycle is **app-driven** (`vault.cohere.com`), not API-driven:

1. **Create** — `New Vault +`, enter name + description, choose Standard/Encrypted, choose region
   (Global / EU / CAN). All three fields are immutable afterwards.
2. **Add models** — search/filter the catalogue; each entry shows type, context length, and hourly
   price for one replica on the GPU shown; pick GPU where applicable; set **min and max replicas**;
   click **Deploy**.
3. **Wait for ready** — vault status is one of `Pending`, `Deploying`, `Ready`, `Degraded`.
4. **Get endpoint + model name** — from the vault page ("Endpoint") and the model page ("Model
   name"). These are the two values you need for every request.
5. **Run** — pause, resume, duplicate, delete, or edit per model (edit = change min/max replicas).
   Pause/resume/duplicate/delete also exist at vault level.
6. **Delete** — vault-level menu.

**No management REST API is documented.** I checked the full docs sitemap and the API reference
index: there are no `create-vault`, `scale-vault`, `get-vault`, or `delete-vault` endpoints. `[INFERENCE]`
Vault lifecycle is therefore **manual/UI-only** unless you get an undocumented internal API from your
Cohere rep. This matters for CI and for automated scale-up before a big run — plan for a human step.

**Cold start:** `[NOT PUBLISHED]`. No cold-start duration appears anywhere in the Model Vault
documentation. Do not let anyone put a number in a plan without measuring it.

**Does it sleep when idle?** `[DOC]` Partially answered and it is the opposite of reassuring: you set
a **minimum** replica count. `[DOC]` Pausing "shuts down its replicas and halts all ongoing traffic."
There is no documented scale-to-zero. `[INFERENCE]` A `min_replicas = 0` may be accepted by the UI,
but no doc confirms it, and no doc describes idle-unload behaviour. **Assume replicas you configure
stay running and billing until you pause or delete them.**

### 1.5 Request format — OpenAI-compatible, or Cohere-native?

`[DOC]` **This depends on the model, and it is not a free choice.** Verbatim table from the
api-access page:

| Model | Cohere SDK / Cohere API (`/v2/*`) | OpenAI-compatible base URL |
| --- | --- | --- |
| Cohere models | Yes | `<VAULT_ENDPOINT_URL>/compatibility/v1` |
| Open models | **No** | `<VAULT_ENDPOINT_URL>/v1` |

`[DOC]` "Open models only accept OpenAI-compatible requests." They "don't accept Cohere API
(`/v2/*`) or `/compatibility/v1` requests."

**So for DeepSeek you get plain OpenAI Chat Completions at `<VAULT>/v1/chat/completions`.** No
translation layer is needed for open models. This is the single most important finding for our
migration: **the wire format we already speak is the correct one.**

`[DOC]` Minimum viable request (verbatim from the docs):

```bash
curl "<YOUR_VAULT_ENDPOINT_URL>/v1/chat/completions" \
  -H "Authorization: Bearer <COHERE_API_KEY>" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "deepseek-v4-1-flash",
    "messages": [{"role": "user", "content": "Hello from Model Vault!"}]
  }'
```

**Streaming:** `[DOC]` `stream: true` is documented and demonstrated for the OpenAI-compatible
/compatibility/v1 path (`client.chat.completions.create(..., stream=True)`). For open models on
`/v1` the docs do not show a streaming example, but the endpoint is described as the
"OpenAI-compatible Chat Completions API", so SSE with `choices[0].delta.content` and a `[DONE]`
sentinel is the expected shape. `[NOT PUBLISHED]` whether `stream_options: {"include_usage": true}`
is honoured. **Verify empirically before relying on streamed token counts.**

**Tool calling:** `[DOC]` For Cohere models, `tools`, `tool_choice`, and `strict_tools` are documented
on `/v2/chat` (`strict_tools` caps at 200 fields across all tools and is flagged "experimental").
`[NOT PUBLISHED]` For open models on `/v1`: no vault-specific documentation of `tools` /
`tool_choice` / parallel tool calls. `[INFERENCE]` It almost certainly works (it is the standard
OpenAI surface, and the underlying serving engines support it), but **tool-calling behaviour per
open model is not documented and must be smoke-tested per model.**

**Structured output / JSON schema:** `[DOC]` Cohere-native is `response_format: {"type":
"json_object"}` or `{"type": "json_object", "json_schema": {...}}`, plus `strict_tools: true` for
strict tool arguments. Documented constraint: "The parameter is not supported when used in
combination with the `documents` or `tools` parameters." `[NOT PUBLISHED]` Whether open models on
`/v1` honour `response_format` with a JSON schema, and with what strictness. `[INFERENCE]` Standard
OpenAI `response_format` will be passed through; schema-strictness guarantees are unverified.

**Max context:** `[NOT PUBLISHED]` per model. `[DOC]` The catalogue and the model detail page show
"context window" and "context length", but no public page lists per-model context for the open
models. Our workload peaks at ~4,000 input + 1,500 output tokens, which is 3–4 orders of magnitude
below any plausible context window for this class of model. `[INFERENCE]` Context is a non-issue for this
workload; `max_tokens` (output cap) is the field that can bite — see §6.

**Cohere-native `/v2/chat` — only if we switched to a Cohere model.** Field-by-field differences
from the OpenAI shape `[DOC]`:

| Concern | OpenAI shape | Cohere `/v2/chat` |
| --- | --- | --- |
| Message content | `"content": "text"` | `"content": [{"type": "text", "text": "..."}]` (content-block array) |
| Response text | `choices[0].message.content` | `message.content[0].text` |
| Finish reason | `choices[0].finish_reason` (`stop`/`length`) | top-level `finish_reason`, enum `COMPLETE`/`STOP_SEQUENCE`/`MAX_TOKENS`/`TOOL_CALL`/`ERROR`/`TIMEOUT` |
| Output cap | `max_tokens` | `max_tokens` (defaults to model max; over-max is silently capped, not rejected) |
| Sampling | `temperature`, `top_p`, `top_k` | `temperature` (default **0.3**), `p` (default **0.75**), `k` (default 0) |
| Stop | `stop` | `stop_sequences` (max **5** strings) |
| Penalties | `frequency_penalty`, `presence_penalty` | same names, range **0.0–1.0**, cannot both be set |
| Determinism | `seed` | `seed` (best-effort) |
| Tool strictness | `strict: true` per tool | `strict_tools: true` (whole request) |
| Usage | `usage.prompt_tokens`/`completion_tokens` | `usage.billed_units.{input_tokens,output_tokens}` and `usage.tokens.{input_tokens,output_tokens}` |
| System prompt | `role: "system"` | `role: "system"` (must be first) — OpenAI-compat path accepts `developer` |
| Reasoning budget | `reasoning_effort` | `token_budget` (thinking tokens) |

### 1.6 Authentication

`[DOC]` `Authorization: Bearer <COHERE_API_KEY>` — your ordinary Cohere API key, sent as a bearer
token. Both the raw-HTTP Cohere example (`-H "Authorization: bearer <COHERE_API_KEY>"`) and the
OpenAI-compatible example (`-H "Authorization: Bearer <COHERE_API_KEY>"`) appear; HTTP auth schemes
are case-insensitive, so both spellings are the same header.

**Project / deployment scoping:** `[NOT PUBLISHED]`. No `X-Project-Id`, no `X-Organization-Id`, no
per-vault key type is documented. There *is* an **API keys** entry in the Model Vault app's left-hand
menu `[DOC]`, which suggests vault-visible keys exist, but its semantics are undocumented. `[INFERENCE]`
The same org-level Cohere key works across all your vaults; the *endpoint URL* is what selects the
deployment, not the key. That means **one leaked key exposes every vault in the org** — treat the key
as a production secret.

For Encrypted Vaults `[DOC]`: you cannot call the endpoint directly. Traffic must traverse the
**Cohere OHTTP proxy**, run either as a local container
(`ghcr.io/cohere-ai/tng-ingress:latest`, publish a pinned tag in production) or as a Python wrapper
(`conseel`) that patches httpx. The proxy verifies remote attestation and refuses the connection if it
fails. Useful detail: **the standalone proxy accepts OpenAI-compatible clients pointed at
`http://127.0.0.1:8080/v1`**, so an Encrypted Vault needs no client code change at all — just a
different base URL.

### 1.7 Concurrency and rate limits

`[DOC]` The headline claim, stated twice on the overview page: "**no noisy neighbors, no rate limits,
and predictable performance at scale**" and "You get dedicated throughput with no rate limits, and pay
an hourly rate for each GPU your replicas run on."

`[DOC]` The published Cohere rate-limit table (500 req/min production for Command R-class chat, 1,000
rerank req/min, 2,000 embed inputs/min, 500 req/min default; trial keys 20 req/min and capped at
1,000 calls/month) is scoped to **`api.cohere.ai`, not to vault endpoints.** A vault is not an
`api.cohere.ai` host and the rate-limits page never mentions vaults. `[INFERENCE]` Those numbers do
**not** apply to Model Vault.

So, for the four numbers asked about:

| Limit | Status |
| --- | --- |
| Requests per minute | `[NOT PUBLISHED]` — explicitly claimed to be absent `[CLAIM]` |
| Tokens per minute | `[NOT PUBLISHED]` — same |
| Per-deployment concurrency cap | `[NOT PUBLISHED]` — no documented max in-flight requests, no `max_concurrency` knob |
| Do limits scale with replicas? | `[INFERENCE]` Yes, in the sense that *throughput* scales with replicas; there is no rate limit to scale |

`[DOC]` The monitoring dashboard exposes **First Token Latency**, **Queuing Latency**, and **Average
GPU Duty Cycle**. The existence of a "Queuing Latency" metric is the strongest documented signal that
requests *do* queue: when in-flight requests exceed what a replica can decode, latency grows rather
than returning 429. `[INFERENCE]` **Model Vault's backpressure mechanism is queueing, not throttling.**

**429 semantics / `Retry-After`:** `[NOT PUBLISHED]` for vaults. The `/reference/errors` page
documents 429 ("You are past the per minute request limit…", trial-key messaging) generically, and
documents 400/401/402/499/500, but nothing vault-specific and **nothing about `Retry-After` headers
anywhere**. `[DOC]` 402 is documented as billing-limit-reached — that one *is* plausible for a vault
whose org hits a spend cap, and it is a hard stop, not a retryable condition.

### 1.8 Autoscaling

`[DOC]` Per model you set a **minimum and maximum replica count**; "autoscaling available". The model
page shows replicas **awaiting, starting, and serving**, which confirms a multi-stage scale-up
(provision → start → serve).

`[NOT PUBLISHED]` Scale-up latency, scale-down behaviour, autoscaling trigger metric (queue depth?
GPU duty cycle?), cooldown windows, and whether burst concurrency above the provisioned replica count
is possible. **No burst/overflow capacity is documented** — there is no analogue of a serverless
burst tier. `[INFERENCE]` Concurrency you ask for beyond what the replicas can serve becomes queue
latency, not extra capacity.

### 1.9 Pricing model

`[DOC]` Purely **per GPU, per hour**, for both vault types: "you pay the hourly rate for each GPU your
model runs on, multiplied by the number of GPUs per replica and the number of replicas."

**Published prices** (`cohere.com/pricing`, USD, per GPU-hour; on-demand list price shown struck
through on the page, promotional rate is what you pay now):

| GPU | CC-capable | On-demand | Promotional (through 2026-03-31→'27) |
| --- | --- | --- | --- |
| L4 24GB | – | $3.00 | **$1.00** |
| A100 40GB | – | $3.25 | **$2.25** |
| A100 80GB | – | $3.50 | **$2.25** |
| MI300X 192GB | – | $6.00 | **$4.00** |
| H100 80GB | – | $6.25 | **$4.25** |
| H200 141GB | – | $7.25 | **$5.50** |
| H100 80GB | ✓ | $9.00 | **$4.25** |
| B200 192GB | – | $9.75 | **$8.00** |
| B200 192GB | ✓ | $12.00 | **$8.00** |
| GB200 192GB | – | $12.50 | **$10.00** |

What the published model does **not** contain:

- `[DOC]` **No per-token pricing.** The word "token" appears in the pricing page only in the vault
  usage dashboard, never as a billing unit.
- `[DOC]` **No cold-start charge**, no per-request charge, no minimum-billing increment (per-second /
  per-minute rounding) published.
- `[DOC]` "Pricing does not indicate GPU availability."
- `[DOC]` "Fixed or Flex pricing plans available"; reserved capacity, monthly and annual commits, and
  further promotional rates exist via sales (unpublished).
- `[NOT PUBLISHED]` **GPUs per replica per model.** This is the single biggest hole in any cost
  estimate: for DeepSeek it is shown in the app's model page, nowhere public.

`[INFERENCE]` Two consequences that dominate everything in Part 2: **(a) you are billed for wall
clock, not work**, so an idle replica costs exactly as much as a saturated one; and **(b) low
concurrency is enormously expensive**, because you burn hours at a fixed hourly rate while the GPU
sits mostly idle.

### 1.10 Data handling

`[DOC]` **Zero Data Retention is on by default** in Model Vault: "Cohere processes inputs and outputs
for inference but does not retain any prompts or responses." For Encrypted Vaults, keys are generated
inside the TEE and never shared with Cohere; "There are no operational, debug, or support paths that
bypass the TEE boundary."

`[DOC]` **Regions:** US (labelled "Global" in the app), EU, Canada — for Standard. US only for
Encrypted (EU/CA "coming soon"). Region is immutable, and inference for your vault runs on GPU
clusters in that region.

`[DOC]` **EU watermarking:** "Vaults hosted in the EU serve only watermarked versions of supported
text models," to support EU AI Act Article 50(2) marking. "API calls and responses do not change."
Detection tooling is access-gated. `[INFERENCE]` For teacher-generated training data, a watermark in
the outputs is a data-quality consideration: if the corpus is later used to train a student model that
ships in the EU, watermarked teacher text propagates into it. Worth a deliberate choice between
US-hosted (unwatermarked) and EU-hosted (watermarked) vaults rather than defaulting to EU for
residency reasons.

`[DOC]` Monitoring metrics for Encrypted Vaults "are derived from infrastructure telemetry and do not
expose the contents of your prompts or responses."

---

## 2. Throughput plan

### 2.1 Workload definition and stated assumptions

**Workload (given):** 36,000 teacher generations, nominally 3,000 part specs × 4 candidates × up to 3
attempts, plus "a few thousand" interview turns.

**Correction to the framing.** 3,000 × 4 × 3 = 36,000 is the **worst case** in which *every* candidate
needs all 3 attempts. A realistic mix (say 60% succeed first try, 30% on the second, 10% on the third)
is 3,000 × 4 × 1.5 = 18,000 requests. **All arithmetic below uses 36,000 as a deliberate upper
bound.** The real wall clock and cost will very likely be 40–60% lower. Every number here is
"no worse than".

**Token volume:**

| | Low | Mid (used) | High |
| --- | --- | --- | --- |
| Input tokens/request | 1,500 | **2,750** | 4,000 |
| Output tokens/request | 600 | **1,050** | 1,500 |
| Total input (36,000 req) | 54.0 M | **99.0 M** | 144.0 M |
| Total output (36,000 req) | 21.6 M | **37.8 M** | 54.0 M |

Midpoint arithmetic: `36,000 × 2,750 = 99,000,000` input; `36,000 × 1,050 = 37,800,000` output;
`136.8 M` tokens total.

**Latency and throughput assumptions — these are mine, not Cohere's.** Cohere publishes **no**
latency, time-to-first-token, or tokens-per-second figures for any Model Vault model. So:

- **A1. Per-request latency `L = 30 s`** at moderate load, decomposed as: prefill `2,750 tok ÷ ~2,000
  tok/s ≈ 1.4 s` + decode `1,050 tok ÷ ~40 tok/s ≈ 26.3 s` + `~2 s` network/queueing/scheduling
  overhead. Sensitivity to `L ∈ {15, 30, 60}` is tabulated in §2.3 so the conclusion does not rest on
  this guess.
- **A2. Sustained aggregate decode `G ≈ 2,000 output tok/s` per H100 80GB replica**, for a
  "flash"-tier model at high batch, FP8. This is what determines whether a requested concurrency is
  actually servable. It is a **guess**; if the deployed DeepSeek needs 8 GPUs per replica, `G` is
  per-*replica* not per-GPU, and `G` will be materially higher per replica while cost per replica-hour
  is 8×.
- **A3. 1 GPU per replica.** `[NOT PUBLISHED]` — DeepSeek's GPU count per replica is unknown. Cost
  scales linearly with this number, so treat all dollar figures as "× (GPUs per replica)".
- **A4. H100 80GB at the promotional $4.25/GPU-hour.** On-demand list rate is `$6.25`, also given.
- **A5. No rate limiting.** Per `[DOC]`, concurrency is bounded only by replicas. If a hidden
  per-deployment limit exists, these times are optimistic and unattainable — see §7.
- **A6.** Requests are homogeneous (midpoint token counts) and independent; no shared prefix caching
  is assumed. `[INFERENCE]` If the 2,750-token input shares a long common system prefix across all
  36,000 calls, prefix caching could cut prefill substantially, but prefill is only ~5% of `L` here,
  so it does not move the needle.

### 2.2 What binds first

`[DOC]` Neither RPM nor TPM binds: the vendor states there are no rate limits on a vault.

`[INFERENCE]` Therefore the binding constraint is **aggregate decode throughput of the replicas you
provision**, and the answer depends on concurrency in two regimes:

1. **Latency-bound regime (`C` small).** If `C` concurrent streams demand less than `G`, every request
   runs at full speed and `T = (N/C) × L`. Here **concurrency is the bottleneck and you are wasting
   money**: the GPU is underutilised while you pay full hourly rate.
2. **Throughput-bound regime (`C` large).** Once `C × (output tokens ÷ L) > G`, extra concurrency
   converts into queueing. Requests get slower, throughput plateaus at `G`, and **wall clock stops
   improving** until you add replicas.

The crossover is the useful number:

```
C_saturate = G ÷ (output_tokens / L) = 2,000 ÷ (1,050 / 30) ≈ 57 concurrent streams per replica
```

So **one replica saturates at ~57 concurrent requests.** Below that you are latency-bound; above it,
adding client concurrency is pure illusion unless you add replicas.

**Where model size enters.** `G` is inversely related to model size and to GPUs per replica:

- A small "flash" model: high `G`, low saturation `C`, cheap per hour → prefer modest concurrency.
- A large DeepSeek V3/V4-class model (671B MoE, needing many GPUs per replica): `G` per *replica* may
  actually be higher (more GPUs), but cost/replica-hour multiplies by the GPU count, and the
  saturation point per *GPU-dollar* falls. Practically: **bigger model ⇒ lower optimal concurrency,
  higher total cost, longer wall clock** — and the binding constraint becomes `GPUs per replica ×
  replicas` rather than any request-rate limit.

**Verdict: deployment concurrency binds first.** RPM and TPM are documented as absent, so the entire
planning problem reduces to sizing replicas against `G`.

### 2.3 Wall-clock table

Primary formula, `L = 30 s`, `N = 36,000`:

```
waves   = ceil(N / C)
T_secs  = waves × L
```

Then check the throughput implied by that concurrency, `achieved = C × 1,050 / L` output tok/s,
against per-replica capacity `G = 2,000`, and set `replicas = ceil(achieved / G)` — because if you
don't, the wall clock is not `waves × L`, it is `37.8 M ÷ G`.

| C | waves = ⌈36,000/C⌉ | T = waves × 30 s | = hours | achieved output tok/s | replicas needed (G=2000) | feasible as stated? |
| --- | --- | --- | --- | --- | --- | --- |
| 4 | 9,000 | 270,000 s | **75.00 h** | 140 | 1 | Yes (1 replica, ~7% of capacity) |
| 16 | 2,250 | 67,500 s | **18.75 h** | 560 | 1 | Yes (1 replica, ~28% of capacity) |
| 32 | 1,125 | 33,750 s | **9.375 h** | 1,120 | 1 | Yes (1 replica, ~56% of capacity) |
| 128 | 282 | 8,460 s | **2.35 h** | 4,480 | **3** | Only with 3 replicas. On 1 replica: capped at 2,000 tok/s → **5.25 h**, and per-request latency inflates to ~`128 ÷ 1.9 req/s ≈ 67 s` |

The last row is the one to read carefully. **Concurrency 128 on a single replica is not 2.35 h — it
is 5.25 h**, because 4,480 tok/s of demand meets 2,000 tok/s of capacity, the queue grows without
bound, and the latency figure in the formula becomes an output rather than an input. `2.35 h` is the
number *only* if you provision 3 replicas.

**Sanity check on the throughput floor.** Total GPU-seconds of decode work at `G = 2,000 tok/s`:
`37.8 M ÷ 2,000 = 18,900 GPU-s = 5.25 GPU-hours`. No configuration can beat 5.25 GPU-hours of decode
on one GPU; the table approaches it from above as concurrency rises. At `C=32`, `9.375 h` is 1.79× the
floor — i.e. 44% of GPU cycles are idle.

**Latency sensitivity.** If `L` is not 30 s, everything scales linearly:

| C | L = 15 s | L = 30 s | L = 60 s |
| --- | --- | --- | --- |
| 4 | 37.5 h | 75.0 h | 150.0 h |
| 16 | 9.38 h | 18.75 h | 37.5 h |
| 32 | 4.69 h | 9.375 h | 18.75 h |
| 128 | 1.18 h | 2.35 h | 4.70 h |

Note the *ordering* never changes and the throughput floor (`5.25 h` at `G=2,000`) truncates the
optimistic column from below. At `L=15 s` and `C=128`, 1.18 h is unreachable on one replica — the
floor of 5.25 h applies; you would need ~7 replicas to actually reach 1.18 h.

**Interview turns.** "A few thousand" — take 4,000 turns at roughly half the token volume
(~1,400 in / ~500 out each): `+5.6 M` input, `+2.0 M` output ≈ **+5%** on both time and cost. Within
noise; folds into the same session.

### 2.4 Cost table

Formula, straight from the documented pricing model:

```
cost = replicas × GPUs_per_replica × hours × hourly_rate
```

With `GPUs_per_replica = 1` (A3) and H100 80GB at promotional **$4.25**/GPU-h, list **$6.25**/GPU-h:

| C | replicas | hours | GPU-hours | **Promo cost** | List cost |
| --- | --- | --- | --- | --- | --- |
| 4 | 1 | 75.00 | 75.00 | **$318.75** | $468.75 |
| 16 | 1 | 18.75 | 18.75 | **$79.69** | $117.19 |
| 32 | 1 | 9.375 | 9.375 | **$39.84** | $58.59 |
| 128 | 3 | 2.35 | 7.05 | **$29.96** | $44.06 |
| 128 | 1 | 5.25 | 5.25 | **$22.31** | $32.81 |
| — | — | *throughput floor* | *5.25* | *$22.31* | *$32.81* |

Findings:

- **Concurrency is a cost lever, not just a speed lever.** C=4 costs **8.0× more** than C=32 for the
  same work ($318.75 vs $39.84), and **10.6× more** than C=128 on 3 replicas. That inversion only
  exists because billing is per GPU-hour: at low concurrency you rent an idle GPU for three days.
- **The cheap region is C≈32–128.** C=32 is the sweet spot for a *single* replica: the highest
  concurrency one replica can serve while still finishing in ~9.4 h, at $39.84.
- **C=128 is only worth it with 3 replicas** ($29.96, 2.35 h). On one replica, C=128 gives you 5.25 h
  at $22.31 — cheaper in dollars but 2.2× slower. Pick based on whether you value wall clock or the
  $7.65 difference. `[INFERENCE]` Take C=32 / 1 replica. It is the simplest operational shape, needs
  no autoscaling ramp, and $40 for the whole sweep is immaterial.
- **The real cost risk is idle time, not the sweep.** One replica left running for a week costs
  `168 × $4.25 = $714` — 18× the entire 36,000-call sweep at C=32. Leaving a vault `Ready` with
  `min_replicas ≥ 1` while you debug for three days dominates all of the above.
- **Multiply everything by GPUs-per-replica.** If DeepSeek needs 8×H200 (`$5.50` promo), the C=32
  sweep is `9.375 × 8 × 5.50 = $412.50`, not $39.84. **Get that number from the app's model page
  before committing to any budget.**
- The extra ~5% for interview turns is ~$2 at C=32. Ignore it.

### 2.5 Recommended execution shape

**Shard by spec, fan out by candidate — not the reverse.** Reasons:

- A spec is the natural unit of *validity*: a candidate is only meaningful alongside its siblings, and
  scoring/rejection is per-spec. Sharding by candidate would scatter a spec's four candidates across
  workers, and a partial spec at cutoff is wasted work.
- Attempts within a candidate are inherently **sequential** (`attempt k+1` consumes the typed harness
  failure from `attempt k`). Fanning out attempts would be wrong, not just wasteful.
- Four candidates per spec gives a natural concurrency unit of exactly 4.

Concretely: **`C = 32` ⇒ 8 workers, each holding one spec and running its 4 candidates concurrently.**
That maps cleanly onto the existing `ThreadPoolExecutor`.

**Checkpoint size / granularity.** One completed generation per record, appended to a per-shard
JSONL, flushed and `fsync`'d on each write:

```json
{"spec_id": "...", "candidate": 0, "attempt": 1, "status": "ok|failed", "run_id": "...", "ts": "..."}
```

Checkpointing per *generation*, not per batch, is right here: each generation is already 30 s of GPU
time (~$0.04 at C=32), so losing more than one is real money, and an append-only line costs nothing.
A "batch checkpoint every N" would only add risk for no throughput gain — there is no expensive
transaction to amortise.

**This is a change from today.** `partcraft/receipt.py` already writes `results/runs/<uuid4>/receipt.json`
atomically (`tmp` + `replace`) with a rich receipt, and `metadata` carries `arm` and `family`. But the
**run_id is a random `uuid4`**, and there is no `spec_id`/`candidate` in metadata. **Resume is
currently impossible without a deterministic key.** A 36,000-item sweep needs
`run_id = f(arm, spec_id, candidate, attempt)` (or a sidecar index), otherwise a restart cannot tell
what is done. This is the single required code change for resumability.

**Retry and backoff policy for 429s.** `[DOC]` No 429 is documented for vaults, and no `Retry-After`
is documented anywhere in Cohere's API. So the policy must be defensive but must not assume throttling
is the main failure mode. Recommended:

- **Classify first.** `429`, `503`, `502`, `504`, `500`, connection reset, read timeout → **transient,
  retry**. `400` (bad request, e.g. `max_tokens` over cap) and `402` (billing limit) → **fatal for that
  request; do not retry**; `402` should additionally halt the whole sweep, because every subsequent
  call will fail identically. `401` → halt immediately.
- **Backoff:** exponential with full jitter — `sleep = random(0, min(60, 2 × 2^attempt))` seconds,
  base 2 s, cap 60 s, **max 5 retries** (~62 s worst case per request). Full jitter is important
  because all your workers hit the same moment when a shared backend hiccups.
- **`Retry-After`:** honour it if present (`Retry-After` seconds or HTTP-date), else fall back to
  jittered backoff. Cheap to implement, and the only defence if Cohere does introduce throttling.
- **Never let one request kill the sweep.** After 5 retries, mark that `(spec, candidate)` as `failed`
  in the checkpoint and continue. A 36,000-item run that aborts at item 30,000 because of one bad
  request is a much worse outcome than four missing candidates.
- **Concurrency shedding:** maintain the concurrency target as a *ceiling*. If ≥10% of in-flight
  requests return 429/5xx, halve the effective ceiling; recover multiplicatively (AIMD) after a clean
  window. This is the standard answer when no documented limit exists to size against.
- **Timeouts:** `PARTCRAFT_MODEL_TIMEOUT_SECONDS` defaults to `180 s`, ~6× the assumed 30 s. Keep it
  for streaming (a slow first token plus a 1,500-token generation can legitimately exceed 60 s), but
  note that a hung request holds a concurrency slot for up to 3 minutes; consider 90 s.

**Resume.** On start, read all shard JSONL files into a completed-set of `(spec_id, candidate)` tuples
at `status=ok`, plus their attempt counts. Skip `ok` pairs; for pairs with `status=failed`, retry once
more if attempts remain. Because JSONL append is atomic-per-line and idempotent by key, an interrupted
write can only lose the last line — the request behind it is simply redone, costing ~$0.04.

**One long session or several short ones?** `[DOC]` You are billed per GPU-hour and pausing "shuts
down its replicas and halts all ongoing traffic." Therefore:

- **While the vault is up, long is better.** Splitting a run into five sessions while leaving the
  vault `Ready` between them costs *exactly the same* in GPU-hours and adds five restart
  opportunities. No benefit.
- **Short sessions only pay off if you actually pause the vault between them**, which stops billing —
  and then you pay an undocumented cold start on resume (§2.4, §7). `[NOT PUBLISHED]` how long that
  is.
- **Recommendation:** one continuous session of ~9.4 h at `C=32, 1 replica` ($39.84). If the work must
  be interleaved with other development, checkpoint granularly enough that you can pause between
  sessions and accept an unmeasured cold start, rather than leaving a replica idling for days.
  The idle-week scenario ($714) is the thing to avoid, not session length.

### 2.6 Recompute on the units actually offered: 2x B200 or 2x GB200

The deployment choice is a 2-GPU replica, not one H100. Two things scale at once: the hourly rate
multiplies by GPUs per replica, and the per-replica capacity `G` roughly multiplies with it. The
sweep therefore gets faster and, because billing is wall clock, usually cheaper as well.

Published per-GPU promotional rates (§1.9): B200 192GB **$8.00**, GB200 192GB **$10.00**.

`[INFERENCE]` Per-GPU decode throughput for Blackwell is taken as 2x to 3x an H100's, i.e.
4,000-6,000 tok/s against the 2,000 tok/s used in §2. That is the assumption this whole section
rests on and it is **unmeasured**; §5.3 is how it gets settled.

| Option | GPUs | $/GPU-h | Idle $/h | Capacity (tok/s) | Wall clock | Sweep cost |
| --- | --- | --- | --- | --- | --- | --- |
| 1x H100, C=32 (§2.3) | 1 | 4.25 | 4.25 | 2,000 | 9.4 h | $39.84 |
| **2x B200** | 2 | 8.00 | **16.00** | 8,000-12,000 | 0.9-1.3 h | **$14-21** |
| 2x GB200, if 2 GPUs | 2 | 10.00 | 20.00 | 8,000-12,000 | 0.9-1.3 h | $18-26 |
| 2x GB200, if 4 GPUs | 4 | 10.00 | 40.00 | 16,000-24,000 | 0.5-0.7 h | $20-28 |

After realistic inefficiency (the 44%-idle finding in §2.3 does not disappear), budget 1.5-2 hours
and $21-32 on 2x B200. Still cheaper and 5-10x faster than a single H100.

Two consequences:

- **Concurrency should roughly double.** §2.3's saturation point of ~57 streams per H100 replica
  becomes ~110 on a 2-GPU replica. C=32 would leave half the hardware idle at the same $16/h, so the
  plan is C=64 with a ramp test rather than C=32.
- **Idle burn is now the dominant risk.** $16/h is $384/day and $2,688/week on B200, and up to $6,720
  on a 4-GPU GB200 replica. Delete the deployment after the sweep; do not leave it `Ready`.

`[NOT PUBLISHED]` Whether "2x GB200" means two superchips (four GPUs) or two GPUs. A GB200 superchip
is two Blackwell GPUs plus a Grace CPU, so the phrase is genuinely ambiguous and the difference is a
factor of two in hourly cost. Read GPUs per replica off the model page.

**The model may not fit either configuration.** A full 671B model at fp8 needs ~670 GB, which exceeds
2x B200's 384 GB. A flash-class variant presumably fits with room for KV cache, and DeepSeek's MLA
keeps the KV side small, but this should be confirmed against the model card rather than assumed.

**Correction to §2.5's resume claim.** That section says "resume is currently impossible without a
deterministic key". That is overstated. `curate_case` already writes `attempts.jsonl` plus
`curation.json` per case, keys each harness run deterministically as `harness-attempt-{n}`, records
`case_id` and `attempt` in run metadata, and returns early when `resume=True` finds a complete index.
What does not exist is the **candidate** axis (a Task 12 concept, not yet implemented) and a
sweep-level index across cases.

---

## 3. Client migration: from the local OpenAI proxy to a Model Vault endpoint

### 3.1 What we run today

From `partcraft/web/app.py` and `partcraft/web/model.py`:

- `PARTCRAFT_MODEL_BASE_URL` defaults to `http://127.0.0.1:11434/v1` (env var, `Settings.from_env`).
- `PARTCRAFT_MODEL` defaults to `qwen3.5-4b-cad`; the live value is `opencode-go/deepseek-v4.1-flash`
  — note the **`opencode-go/` vendor prefix** and the **dotted** `v4.1`.
- `PARTCRAFT_MODEL_API_KEY` is **optional** (`model_api_key=os.environ.get(...) or None`); when absent
  no `Authorization` header is sent at all.
- Requests use **relative** paths against `base_url`: `POST /chat/completions`, `POST /chat/completions`
  again in `name_session`, and `GET /models` for `list_models()`/`health()`.
- Streaming payload: `{"model", "messages", "temperature": 0.2, "max_tokens": 16384, "stream": true}`.
- SSE parsing expects `data:` frames → `choices[0].delta.content` → `[DONE]`, and specifically treats
  `finish_reason == "length"` as "exhausted token budget".
- Errors: `raise_for_status()` → single catch → `ModelError("model_unavailable", str(exc))`.

### 3.2 Exact fields that differ

| # | Field | Today | Model Vault (Standard, open model) | Action |
| --- | --- | --- | --- | --- |
| 1 | Base URL | `http://127.0.0.1:11434/v1` | `https://<VAULT_ENDPOINT>` + **`/v1`** | Set `PARTCRAFT_MODEL_BASE_URL` to `<endpoint>/v1`. **Not** `/compatibility/v1` — that path is for *Cohere* models only; open models reject it `[DOC]` |
| 2 | `model` | `opencode-go/deepseek-v4.1-flash` | `deepseek-v4-1-flash` | Drop the vendor prefix, `v4.1` → `v4-1`, dots → dashes. **Read the authoritative string from your vault's model card** — docs' example is `deepseek-v4-1-flash`, and the catalogue is dynamic |
| 3 | `Authorization` | absent when key unset | `Bearer <COHERE_API_KEY>`, **mandatory** | Make `PARTCRAFT_MODEL_API_KEY` required at startup; fail fast with a clear error instead of silently sending unauthenticated requests |
| 4 | Auth header name | n/a | `Authorization` (scheme case-insensitive) | No change to the header construction in `model.py` — `f"Bearer {api_key}"` is already correct |
| 5 | Project / org scoping | n/a | none published | Nothing to add. Endpoint URL selects the deployment; the key is org-wide |
| 6 | `max_tokens` | `16384` | model-dependent, `[NOT PUBLISHED]` | **Likely a 400.** Set to ~2,000 (workload peaks at 1,500 output). A cap above the model's max may be rejected outright rather than silently clamped — Cohere's native API *does* silently cap, but OpenAI-shaped servers typically 400 |
| 7 | `temperature` | `0.2` | supported, range differs by backend | Keep. Note Cohere-native default is 0.3 and `p` defaults to 0.75; if we ever move to `/v2/chat`, sampling semantics shift under us |
| 8 | `stream` | `true` | supported for OpenAI-compat `[DOC]` (verified for `/compatibility/v1`; assumed for `/v1`) | Keep; smoke-test `[DONE]` and delta shape |
| 9 | `stream_options.include_usage` | not used | `[NOT PUBLISHED]` | Do not adopt as a correctness dependency |
| 10 | `GET /models` | used by `list_models()` → `health()` | `[NOT PUBLISHED]` | **Risk.** `/v1/models` is not documented for vaults. If absent, `health()` returns `False` and the UI may report the model unhealthy while it works fine. Relax `health()` to treat 404 on `/models` as unknown rather than down |
| 11 | Stop sequences | none | OpenAI `stop`; Cohere-native `stop_sequences` (max 5) | No change unless we switch to native |
| 12 | Structured output | none used | OpenAI `response_format` passed through `[NOT PUBLISHED]` for open models; Cohere-native `json_schema`/`strict_tools` documented | We rely on fenced-code-block parsing, so nothing to migrate. If tightening later, verify per model |
| 13 | Tool calling | none used | open models: undocumented on `/v1` | Not on our path. Verify only if the interview step grows tools |
| 14 | Error mapping | everything → `model_unavailable` | vault has 400/401/402/429/5xx with distinct meanings | **Add classification** (see §3.3) |
| 15 | TLS / egress | plain HTTP to localhost | HTTPS to Cohere; **no localhost** | Egress allowlist, and any sandbox that blocks outbound HTTPS now blocks inference |
| 16 | Vault availability | always up (local server) | requires `Ready` status; can be `Degraded` | Startup pre-flight: assert vault reachable before launching 36,000 calls |

**No request options are lost.** For an open model on `/v1` the surface is standard OpenAI Chat
Completions — there is no vault-specific field the OpenAI shape cannot carry. The additions are all
*operational* (item 15/16), not wire-format. This is why the migration is small.

**If we instead chose a Cohere model** (`/v2/chat` or `/compatibility/v1`), the translation work is
the table in §1.5: content-block arrays, `message.content[0].text`, top-level `finish_reason` with
`MAX_TOKENS` instead of `length`, `p`/`k` instead of `top_p`/`top_k`, `stop_sequences`, and
`usage.billed_units`. **Specifically, `model.py`'s `finish_reason == "length"` check would silently
stop working** — Cohere native returns `MAX_TOKENS`, so the "exhausted token budget" branch would never
fire and the user would see the generic "no assistant content" message. Not applicable to the DeepSeek
path, but worth knowing before anyone "simplifies" by switching to `/compatibility/v1`.

**If we ever need the Encrypted Vault** (not possible for DeepSeek today — DeepSeek is not in the
Encrypted model list `[DOC]`), the change is *only* the base URL: run
`ghcr.io/cohere-ai/tng-ingress:<pinned>` locally and point `PARTCRAFT_MODEL_BASE_URL` at
`http://127.0.0.1:8080/v1`. Zero code change `[DOC]`.

### 3.3 Minimal diff implied by the above

Three focused edits, no restructuring:

1. `app.py::Settings.from_env` — add a preflight that (a) requires `PARTCRAFT_MODEL_API_KEY` when the
   base URL is not loopback, (b) logs the resolved `base_url` + `model` once at startup so a
   misconfigured sweep is caught before 36,000 calls.
2. `model.py` — lower `max_tokens` from `16384` to `~2048`; add status-classified retry with jitter
   around the existing `self._client.stream(...)` call; split `ModelError("model_unavailable")` into
   `model_rate_limited` (429 — retryable) / `model_auth_failed` (401 — fatal) /
   `model_billing_limit` (402 — fatal, halt sweep) / `model_unavailable` (5xx/transport).
3. `receipt.py` — accept an explicit deterministic `run_id` (already supported as a kwarg) and thread
   `spec_id`/`candidate`/`attempt` through `metadata` so the sweep's checkpoint key exists.

`GET /models` handling is a fourth, optional item: soften `health()` for a 404.

---

## 4. Risks

### 4.1 If the deployment scales to zero mid-run

`[DOC]` There is no documented scale-to-zero; you configure a **minimum** replica count. `[INFERENCE]`
Two distinct hazards:

1. **If `min_replicas ≥ 1` and autoscaling has a floor, nothing scales to zero** and the risk is
   purely financial (idle burn). This is the likely configuration.
2. **If `min_replicas = 0` is accepted**, then between bursts the deployment unloads, and the cold
   start `[NOT PUBLISHED]` is paid on the next request — inside your request's timeout, or not.
   With `C=32` sending waves continuously, the deployment would never idle long enough to unload, but
   the *first* request of a resumed run would. `[INFERENCE]` A cold start loading a multi-GPU DeepSeek
   checkpoint plausibly takes minutes; our 180 s timeout could expire.

**Mitigation:** set `min_replicas = 1` for the duration of the sweep, never rely on scale-from-zero,
and issue a deliberate **warm-up request** (a 1-token completion) after resume and before the real
sweep, with a long timeout, and discard its result. Costs ~$0.04 and removes the entire class of
failure.

### 4.2 In-flight requests on redeploy / pause / edit

`[DOC]` "Pausing a model or a Vault **shuts down its replicas and halts all ongoing traffic**." That
is explicit: in-flight requests are killed, not drained.

`[DOC]` Editing a model changes min/max replicas. Editing or resuming an Encrypted Vault "re-attests
the deployment, and clients re-verify remote attestation on the next connection."

`[INFERENCE]` Consequences for a 9.4-hour sweep:

- Any pause — accidental, by a colleague, or by a maintenance event — **aborts every in-flight
  request at once**. With `C=32` that is up to 32 lost generations (~$1.30). Tolerable *if* the
  checkpoint is per-generation.
- Replicas "awaiting/starting" means a resize drains and restarts; expect a gap. **Do not edit
  replica counts mid-sweep.**
- `Degraded` status `[DOC]` exists as a vault state with no documented meaning. Treat it as "stop and
  investigate", not "keep going".
- Killing the *client* is safe by comparison — GPU time already spent is billed either way, but the
  checkpoint keeps the finished work.

**Mitigation:** set the replica range once, before the run; pause nothing until it finishes; checkpoint
per generation; wrap the sweep in a guard that refuses to start if the vault endpoint is not `Ready` /
reachable.

### 4.3 One long session vs several short ones

Covered in §2.5, restated as a risk: because **billing is per GPU-hour and pausing halts traffic**,
the cost of a session split is entirely determined by whether you pause the vault in the gap.

- Leave it up between sessions → identical cost, +N cold-start-free but N restart risks. Fine.
- Pause between sessions → billing stops (good), but each resume pays an **unmeasured** cold start and
  may need re-warming. Unknown, but bounded by a warm-up probe.
- **Never** leave a vault `Ready` with `min_replicas ≥ 1` for days while not running the sweep:
  `168 GPU-h × $4.25 = $714` for zero work.

**Recommendation:** one long session at `C=32`, `min_replicas = max_replicas = 1`, checkpoint per
generation, then pause the vault the moment it completes.

### 4.4 Risks not about scaling

- **Access gating.** `[DOC]` Generative models "may require a waitlist". DeepSeek in a Standard Vault
  may not be self-serve for our org. `[DOC]` **Three vaults per organization** is a hard cap that could
  block creating a dedicated teacher vault.
- **No management API** means vault creation, resizing, and pausing are manual UI steps. A CI-driven
  sweep cannot provision its own capacity.
- **Licence ambiguity** on DeepSeek (`[DOC]`: "review the license … on its developer's model page") is
  unresolved and is a legal question, not an engineering one.
- **`GET /models` may 404**, breaking `health()` even though inference works.
- **`max_tokens: 16384`** may be rejected as above the model cap, producing a 400 that the current
  error handling reports as a permanent `model_unavailable` failure with no retry.
- **Hidden per-deployment concurrency.** If Model Vault does enforce an undocumented in-flight cap,
  `C=128` returns 429s rather than queueing, and every time in §2.3 is unattainable. The only way to
  know is to measure — see §5.
- **EU watermarking** contaminating a teacher corpus intended for EU-serving student models.
- **Single org-wide API key** — one secret unlocks every vault.

---

## 5. The one measurement that would resolve most of this

Every uncertainty that materially changes the plan collapses to a single ~$0.10 experiment, which I
am not running (read-only task, no spend). Once a DeepSeek vault is `Ready`:

1. Read `GPUs per replica` and `context length` off the model page. (Fixes A3 and the cost scale.)
2. Send one 2,750-token-input / 1,000-token-output request; record wall time. (Fixes `L`.)
3. Ramp concurrency 1 → 2 → 4 → … → 128, 20 requests per level, and plot p50/p95 latency. The knee is
   `C_saturate`; the plateau is `G`; any 429s reveal an undocumented limit. (Fixes A2 and A5.)
4. Pause the model, wait 10 minutes, resume, and time the first successful request. (Fixes cold start.)

Cost of the experiment: a fraction of one GPU-hour, roughly $0.30–$3. It replaces every estimate in
§2 with a measurement.

---

## 6. Claims we could not verify

These are **not** gaps in my research effort; they are things Cohere does not publish. Each is marked
with what it would take to resolve.

| # | Unverified claim / missing number | Why it matters | How to resolve |
| --- | --- | --- | --- |
| 1 | **Cold-start duration** for any model, Standard or Encrypted | Determines whether scale-to-zero is usable and whether resume needs a warm-up probe | Measure (§5.4); ask Cohere support |
| 2 | **Whether scale-to-zero is possible** (`min_replicas = 0`) and idle-unload behaviour | Entire idle-cost model | Try it in the app, or ask |
| 3 | **GPUs per replica** for `deepseek-v4-1-flash` | Cost multiplies linearly by this; a factor-of-8 error is possible | Model page in `vault.cohere.com` |
| 4 | **Tokens/sec, TTFT, and any performance figure** for any vault model | All of §2 rests on assumptions A1/A2 | Measure (§5.2–5.3) |
| 5 | **Per-deployment concurrency cap**, if any | The docs say "no rate limits" but publish no cap | Ramp test (§5.3) |
| 6 | **Any 429 semantics or `Retry-After` header on a vault** | Retry policy correctness | Ramp test until a 429 appears |
| 7 | **Autoscaling scale-up latency**, trigger metric, cooldown | Whether a burst plan can rely on autoscaling at all | Grafana dashboard + timed resize |
| 8 | **Burst concurrency** above provisioned replicas | Docs describe no such tier; absence is not proof | Ask Cohere |
| 9 | **Per-model context length and max output tokens** for open models | Only affects us if `max_tokens` is capped low | Model page; or a 400 on `max_tokens` |
| 10 | **Exact DeepSeek variant(s) offered** (V3.x / V4.x / flash) and quantisation | Model quality and licence | Catalogue in the app |
| 11 | **Whether `deepseek-v4-1-flash` is the actual identifier** or only a doc example | A wrong `model` string is a 400 on every call | Model card |
| 12 | **Tool calling and `response_format` support for open models on `/v1`** | Not on our path today; would matter if the interview step gains tools or strict JSON | Per-model smoke test |
| 13 | **`GET /v1/models` availability** on vault endpoints | Our `health()` depends on it | `curl` it |
| 14 | **Whether `stream_options.include_usage` works** | Token accounting | `curl` it |
| 15 | **Anything about uploading custom / third-party weights** | Rules out "bring your own DeepSeek" | Ask sales |
| 16 | **DeepSeek licence terms as applied by Cohere's serving** | Legal exposure on a 36,000-call training-data pipeline | Written confirmation from Cohere + DeepSeek licence review |
| 17 | **Minimum billing increment** (per-second? per-minute? rounded up to the hour?) | Small effect at 9+ hours; large if you do many short runs | Billing dashboard after a short test |
| 18 | **Project/deployment scoping of API keys** | Blast radius of a leaked key; multi-team isolation | Ask Cohere; inspect the "API keys" menu in the vault app |
| 19 | **Whether the published rate-limit table applies to vaults** — I infer "no" from the docs' explicit "no rate limits" claim plus the fact that the table is written for `api.cohere.com` | If it *does* apply, 500 req/min would cap everything | Ask Cohere; empirically it is either absent or visible in a ramp test |
| 20 | **Meaning of `Degraded` vault status** | Operational response to a mid-run state change | Ask Cohere |
| 21 | **"Predictable performance at scale"** `[CLAIM]` — an unquantified marketing assertion | It is the basis of every wall-clock number above | Only measurement can substantiate it |

Two items deserve to be called out as **vendor claims rather than facts**:

- `[CLAIM]` "no noisy neighbors, no rate limits, and predictable performance at scale." The dedicated-
  infrastructure argument is documented and architectural. "No rate limits" is a stated product
  property. "Predictable performance" is unquantified and untested by me.
- `[CLAIM]` "no rate limits" appears in a page that also sells "elastic, unthrottled capacity." That is
  a reasonable reading, but there is no published SLA, no published throughput floor, and no published
  cap. Absence of a documented limit is not the same as absence of a limit, and neither is a guarantee.
