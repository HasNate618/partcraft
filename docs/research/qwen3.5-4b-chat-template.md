# Research: Qwen3.5-4B chat-template behaviour

**Source of truth retrieved:** `chat_template.jinja` fetched in full, twice, from
- https://huggingface.co/Qwen/Qwen3.5-4B/raw/main/chat_template.jinja
- https://huggingface.co/Qwen/Qwen3.5-4B/resolve/main/chat_template.jinja

File lives at repo revision `1eef1f4e0bc57dec8f814d1e4c714c8e0065d261` ("Upload folder using huggingface_hub", Feb 27) and is the file's only revision on `main` (https://huggingface.co/Qwen/Qwen3.5-4B/commits/main/chat_template.jinja). 7.76 kB.

Note: in the excerpts below, `<think`+`>` is written as `<think>`; the crawler's HTML-tag escaping makes one trailing character ambiguous in places (flagged explicitly where it matters).

## Summary

Qwen3.5-4B is a ChatML template with a multimodal `render_content` macro, a **single merged `user` turn for a run of `tool` messages** wrapped in `<tool_response>`, XML-style tool calls (`<function=…><parameter=…>`), `<think>` always emitted after `assistant\n` when thinking is on, and a `last_query_index` scan that **only `user` messages (not `tool`) can reset**. It is materially different from Qwen3 in tool-call format, generation prompt, and system-message handling.

---

## 1. `role: "tool"` messages

```jinja
{%- elif message.role == "tool" %}
    {%- if loop.previtem and loop.previtem.role != "tool" %}
        {{- '<|im_start|>user' }}
    {%- endif %}
    {{- '\n<tool_response>\n' }}
    {{- content }}
    {{- '\n</tool_response>' }}
    {%- if not loop.last and loop.nextitem.role != "tool" %}
        {{- '<|im_end|>\n' }}
    {%- elif loop.last %}
        {{- '<|im_end|>\n' }}
    {%- endif %}
{%- else %}
    {{- raise_exception('Unexpected message role.') }}
{%- endif %}
```

- **Never** emits `<|im_start|>tool`. A tool message is folded into a `<|im_start|>user` turn wrapped in `<tool_response>`.
- **Consecutive tool messages are merged into ONE user turn**: the opener is emitted only when the previous message is not a tool; `<|im_end|>` closes only the run.
- **Therefore a regex over `<|im_start|>(\w+)` cannot align rendered turns to message roles.** Turn count = #system + #user + #assistant + #tool-runs (+1 synthetic system turn if `tools` is passed and `messages[0]` is not a system message).
- Hazard: a transcript that *starts* with a tool message gets **no** opener (`loop.previtem` is undefined) — malformed output. Confirmed as a known wart by a third-party typed reimplementation: https://docs.rs/ancient-tokenizer/latest/src/ancient_tokenizer/qwen35.rs.html ("`<|im_start|>user` only when the previous message exists and is not a tool (a conversation that starts with a tool message has no opener)").

## 2. Thinking blocks — `last_query_index`

```jinja
{%- set ns = namespace(multi_step_tool=true, last_query_index=messages|length - 1) %}
{%- for message in messages[::-1] %}
    {%- set index = (messages|length - 1) - loop.index0 %}
    {%- if ns.multi_step_tool and message.role == "user" %}
        {%- set content = render_content(message.content, false)|trim %}
        {%- if not(content.startswith('<tool_response>') and content.endswith('</tool_response>')) %}
            {%- set ns.multi_step_tool = false %}
            {%- set ns.last_query_index = index %}
        {%- endif %}
    {%- endif %}
{%- endfor %}
{%- if ns.multi_step_tool %}
    {{- raise_exception('No user query found in messages.') }}
{%- endif %}
```

and the assistant branch:

```jinja
{%- set reasoning_content = '' %}
{%- if message.reasoning_content is string %}
    {%- set reasoning_content = message.reasoning_content %}
{%- else %}
    {%- if '</think' in content %}
        {%- set reasoning_content = content.split('</think')[0].rstrip('\n').split('<think')[-1].lstrip('\n') %}
        {%- set content = content.split('</think')[-1].lstrip('\n') %}
    {%- endif %}
{%- endif %}
{%- set reasoning_content = reasoning_content|trim %}
{%- if loop.index0 > ns.last_query_index %}
    {{- '<|im_start|>' + message.role + '\n<think' + '\n' + reasoning_content + '\n</think' + '\n\n' + content }}
{%- else %}
    {{- '<|im_start|>' + message.role + '\n' + content }}
{%- endif %}
```

Answers:

- Reasoning is emitted **only for assistant turns with index > `last_query_index`**, where `last_query_index` is the index of the **last real user message** — the first `user` found scanning backwards whose trimmed rendered content is **not** wrapped in `<tool_response>…</tool_response>`.
- **Not "any user message"** — only that one. Everything at or before it drops reasoning.
- **A `tool` message is never a query.** The scan tests `message.role == "user"` only, so `role: "tool"` cannot reset it. (Third-party confirmation of exactly this reading: https://huggingface.co/wckwan/qwen3-8b_solver_iter2/blob/main/chat_template.jinja — "The upstream Qwen3 template only advances `last_query_index` on real user messages (not `role: \"tool\"`). In tool-use flows the only real user message is the initial query, so ALL assistant turns end up after `last_query_index` and their thinking is preserved".)
- **This is the hazard you asked about.** Real tool transcripts keep interleaved reasoning: `[user, asst, tool, asst, tool, asst]` → all assistants render `<think>`. But if your pipeline delivers the tool result as a **`user` turn without the `<tool_response>` wrapper**, that turn becomes `last_query_index` and **every earlier assistant's reasoning is silently dropped — no error**. If it *is* wrapped, the template skips it and stays safe. That `startswith('<tool_response>')` guard exists precisely to make vLLM-style tool→user conversion safe.
- If no qualifying user message exists at all → hard `raise_exception('No user query found in messages.')`.
- Note Qwen3.5 also `|trim`s content *before* splitting on the think tags, so trailing newlines in targets are stripped.

## 3. `tools`

```jinja
{%- if tools and tools is iterable and tools is not mapping %}
    {{- '<|im_start|>system\n' }}
    {{- "# Tools\n\nYou have access to the following functions:\n\n<tools>" }}
    {%- for tool in tools %}
        {{- "\n" }}
        {{- tool | tojson }}
    {%- endfor %}
    {{- "\n</tools>" }}
    {{- '\n\nIf you choose to call a function ONLY reply in the following format with NO suffix:\n\n<tool_call>\n<function=example_function_name>\n<parameter=example_parameter_1>\nvalue_1\n</parameter>\n<parameter=example_parameter_2>\nThis is the value for the second parameter\nthat can span\nmultiple lines\n</parameter>\n</function>\n</tool_call>\n\n<IMPORTANT>\nReminder:\n- Function calls MUST follow the specified format: an inner <function=...></function> block must be nested within <tool_call></tool_call> XML tags\n- Required parameters MUST be specified\n- You may provide optional reasoning for your function call in natural language BEFORE the function call, but NOT after\n- If there is no function call available, answer the question like normal with your current knowledge and do not tell the user about function calls\n</IMPORTANT>' }}
    {%- if messages[0].role == 'system' %}
        {%- set content = render_content(messages[0].content, false, true)|trim %}
        {%- if content %}
            {{- '\n\n' + content }}
        {%- endif %}
    {%- endif %}
    {{- '<|im_end|>\n' }}
{%- else %}
    {%- if messages[0].role == 'system' %}
        {%- set content = render_content(messages[0].content, false, true)|trim %}
        {{- '<|im_start|>system\n' + content + '<|im_end|>\n' }}
    {%- endif %}
{%- endif %}
```

- The template contract is the `tools` variable; transformers' `apply_chat_template(..., tools=[...])` supplies it. (Standard transformers feature; I did **not** re-fetch the transformers docs page in this run — UNCONFIRMED as to a docs URL, but the template proves the contract.)
- It adds **both**: a `# Tools` heading, the raw JSON schemas inside `<tools>…</tools>` (`tool | tojson`), *and* a worked format example plus an `<IMPORTANT>` reminder — all inside **one synthetic `<|im_start|>system` turn**.
- If `messages[0]` is a system message, its content is **merged into that same system turn** (`'\n\n' + content`), not emitted as a second turn. If there is no system message, a system turn is **synthesized anyway**.
- **If `tools` is omitted but the row contains assistant `tool_calls`, the template still renders the tool-call XML.** The tool-call block is inside the assistant branch, unconditional on `tools`. Nothing is dropped or misformatted; the only loss is the `# Tools` schema preamble. So a no-`tools` row is renderable but **train/serve mismatched** against a served model that does get a `# Tools` block.
- `tools` being a *mapping* (dict) rather than a list silently skips the block (`tools is not mapping`).

## 4. Tool-call output format — **XML, not JSON/Hermes**

```jinja
{%- if message.tool_calls and message.tool_calls is iterable and message.tool_calls is not mapping %}
    {%- for tool_call in message.tool_calls %}
        {%- if tool_call.function is defined %}
            {%- set tool_call = tool_call.function %}
        {%- endif %}
        {%- if loop.first %}
            {%- if content|trim %}
                {{- '\n\n<tool_call>\n<function=' + tool_call.name + '>\n' }}
            {%- else %}
                {{- '<tool_call>\n<function=' + tool_call.name + '>\n' }}
            {%- endif %}
        {%- else %}
            {{- '\n<tool_call>\n<function=' + tool_call.name + '>\n' }}
        {%- endif %}
        {%- if tool_call.arguments is defined %}
            {%- for args_name, args_value in tool_call.arguments|items %}
                {{- '<parameter=' + args_name + '>\n' }}
                {%- set args_value = args_value | tojson | safe if args_value is mapping or (args_value is sequence and args_value is not string) else args_value | string %}
                {{- args_value }}
                {{- '\n</parameter>\n' }}
            {%- endfor %}
        {%- endif %}
        {{- '</function>\n</tool_call>' }}
    {%- endfor %}
{%- endif %}
{{- '<|im_end|>\n' }}
```

- Delimiters: `<tool_call>\n<function=NAME>\n` … `<parameter=KEY>\nVALUE\n</parameter>\n` … `</function>\n</tool_call>`.
- `tool_calls[i].function` is unwrapped if present (OpenAI shape) or used directly (already-flat shape).
- Arguments **must be a mapping**: `tool_call.arguments|items` — a JSON *string* raises (real-world failure in llama.cpp/minja: "Unknown (built-in) filter 'items' for type String", https://github.com/ggml-org/llama.cpp/issues/19872).
- Scalar values go through Python `| string`: **`None` → `None`, `True` → `True`, `1.5` → `1.5`**. Only mappings and non-string sequences get `tojson`. This teaches the model Python literals where the vLLM `qwen3_coder` parser expects JSON `null`/`true` — reported as an upstream mismatch in https://github.com/vllm-project/vllm/issues/38885.
- Parallel calls are separated by a single `\n` between `</tool_call>` and the next `<tool_call>`; the first block gets `\n\n` before it iff the assistant content is non-empty.

## 5. Exact token boundaries of an assistant turn

- Header, always: `<|im_start|>assistant\n`.
- Thinking rendered (index > last_query_index):
  `<|im_start|>assistant\n<think>\n{reasoning}\n</think>\n\n{content}`
- Thinking suppressed: `<|im_start|>assistant\n{content}` (no think tags at all — not empty tags).
- Turn always ends `<|im_end|>\n` (after any tool-call XML).
- `add_generation_prompt=True`:

```jinja
{%- if add_generation_prompt %}
    {{- '<|im_start|>assistant\n' }}
    {%- if enable_thinking is defined and enable_thinking is false %}
        {{- '<think>\n\n</think>\n\n' }}
    {%- else %}
        {{- '<think>\n' }}
    {%- endif %}
{%- endif %}
```

So with thinking on the prompt ends `…<|im_start|>assistant\n<think>\n` and the **first generated token is the first reasoning token**. Mask boundary: start loss at the token after `<|im_start|>assistant\n` (which for training rows is `<think>`), end before `<|im_end|>`. Whether `<think>` is a single special token is UNCONFIRMED (checkpoint not available locally).

## 6. Multimodal

```jinja
{%- macro render_content(content, do_vision_count, is_system_content=false) %}
    {%- if content is string %}
        {{- content }}
    {%- elif content is iterable and content is not mapping %}
        {%- for item in content %}
            {%- if 'image' in item or 'image_url' in item or item.type == 'image' %}
                {%- if is_system_content %}
                    {{- raise_exception('System message cannot contain images.') }}
                {%- endif %}
                {%- if do_vision_count %}
                    {%- set image_count.value = image_count.value + 1 %}
                {%- endif %}
                {%- if add_vision_id %}
                    {{- 'Picture ' ~ image_count.value ~ ': ' }}
                {%- endif %}
                {{- '<|vision_start|><|image_pad|><|vision_end|>' }}
            {%- elif 'video' in item or item.type == 'video' %}
                ...
                {{- '<|vision_start|><|video_pad|><|vision_end|>' }}
            {%- elif 'text' in item %}
                {{- item.text }}
            {%- else %}
                {{- raise_exception('Unexpected item type in content.') }}
            {%- endif %}
```

- Input is **OpenAI-style content parts**; the template accepts `{"type":"image"}`, `{"image_url": …}`, or a bare `image` key, and `{"type":"text","text":…}`.
- Output is **`<|vision_start|><|image_pad|><|vision_end|>`** — one `image_pad` placeholder, which the processor then expands to N vision tokens. Confirmed by independent write-ups: https://www.canva.dev/blog/engineering/local-jev-multimodal-llms-in-production/ ("In the rendered prompt the image appears as a single `<|image_pad|>` token sitting between `<|vision_start|>` and `<|vision_end|>`… the processor replaces the one `<|image_pad|>` with one pad token per patch") and https://docs.pytrio.com/en/guide/vision.
- **System messages may not contain images** (hard raise). There is *no* role gate for user vs assistant vs tool — `render_content` runs for every role with `do_vision_count=true`, so an image inside a `tool` message renders vision tokens inside `<tool_response>` (matches https://github.com/ashhart/TensorFold/blob/main/docs/vision.md: "Tool results (`role: \"tool\"`) take `image_url` parts the same way… the model's chat template renders them inside the tool response").
- **An image-bearing user turn still counts as a query.** The backwards scan uses `render_content(…, false)` and checks only `startswith('<tool_response>')`; a vision-prefixed user message never matches that, so it resets `last_query_index` like any other user turn — **including an image-only turn**.
- `add_vision_id` prefixes `Picture N: `; numbering is global across all messages.

## 7. `enable_thinking`

- Yes, a template kwarg, tested as `{%- if enable_thinking is defined and enable_thinking is false %}`.
- **Default when omitted: thinking ON.** Only an explicit `false` disables it. The model card states: "Qwen3.5 models operate in thinking mode by default, generating thinking content signified by `<think>\n...</think>\n\n` before producing the final responses" (https://huggingface.co/Qwen/Qwen3.5-4B).
- Served via `chat_template_kwargs: {'enable_thinking': ...}` (model card examples).
- vLLM confirms this is a **change from Qwen3**: "the chat template of Qwen3.5 appends the first `<think>\n` by default which wasn't the behavior of the old Qwen3 model" — https://github.com/vllm-project/vllm/issues/34684.

---

## What differs from Qwen3 (loudly — this is the whole point)

Qwen3 reference: https://huggingface.co/unsloth/Qwen3-8B/blob/main/chat_template.jinja and https://github.com/huggingface/trl/blob/3aa95196/trl/chat_templates/qwen3.jinja, plus HF commit https://huggingface.co/Qwen/Qwen3-8B/commit/895c8d171bc03c30e113cd7a28c02494b5e068b7.

| Aspect | Qwen3 | Qwen3.5-4B |
|---|---|---|
| Tool-call payload | `<tool_call>\n{"name": "X", "arguments": {…}}\n</tool_call>` — **JSON inside XML** | `<tool_call>\n<function=X>\n<parameter=k>\nv\n</parameter>\n</function>\n</tool_call>` — **XML** |
| Tools preamble | "# Tools…You may call one or more functions…" + `<tools>`…`</tools>`, no `<IMPORTANT>` block | adds `</function>`, an explicit format example, and an `<IMPORTANT>` reminder block |
| Generation prompt, thinking ON | nothing after `assistant\n` | **always `<think>\n`** |
| Empty-reasoning guard | `{%- if loop.last or (not loop.last and reasoning_content) %}` | **removed** — empty think blocks are emitted |
| `tools` condition | `{%- if tools %}` | `{%- if tools and tools is iterable and tools is not mapping %}` |
| Non-last `system` message | rendered as a `<|im_start|>system` turn | **`raise_exception('System message must be at the beginning.')`** |
| No real user query | silently proceeds | **`raise_exception('No user query found in messages.')`** |
| Leading `tool` message | opener emitted (`loop.first or …`) | **no opener** (`loop.previtem and …`) |
| Multimodal | none | `render_content` macro, vision/video tokens |
| Content coercion | `message.content is string` else `''` | `render_content(...)`, raises on bad types |

Portability bug worth knowing: `tool_call.arguments|items` broke llama.cpp's minja (fixed there in https://github.com/ggml-org/llama.cpp/issues/19872 / PR #19635); upstream discussion of an "attuned" rewrite at https://github.com/QwenLM/Qwen3/issues/1831 and https://huggingface.co/Qwen/Qwen3.5-35B-A3B/discussions/4.

---

## UNCONFIRMED

- Byte-exact spelling of the split literal (`</think` vs `</think>`); rendering output is unambiguous (`</think>`) but the crawler's tag escaping makes one trailing character uncertain. Functionally equivalent for well-formed content.
- Whether `<think>` / `</think>` are single special tokens.
- Whether `tokenizer_config.json`'s embedded `chat_template` field is byte-identical to the standalone `chat_template.jinja` (transformers prefers the `.jinja` file; not separately fetched).
- The `ancient-tokenizer` claim that 0.8B/2B ship a *different* template where thinking is off unless `enable_thinking=true` (https://docs.rs/ancient-tokenizer/latest/src/ancient_tokenizer/qwen35.rs.html). Irrelevant to 4B per that source, but I did not fetch a 2B template to verify.

---

## Assertions a masking test should make for a tool transcript row

Row: `[system(+tools), user, assistant(reasoning + tool_calls), tool, assistant]`, rendered with `apply_chat_template(..., tools=[...], tokenize=True)`.

1. **No `<|im_start|>tool` anywhere.** Assert the substring is absent.
2. **Exactly 5 `<|im_start|>` turns**, roles `['system','user','assistant','user','assistant']` — i.e. the tool turn is a `user` turn. Do not assert `len(turns) == len(messages)`.
3. **Tool block is byte-exact:** `<|im_start|>user\n<tool_response>\n{content}\n</tool_response><|im_end|>\n` — one `\n` after `user`, single `\n` around `<tool_response>/</tool_response>`, and `<|im_end|>` closes it.
4. **Consecutive-tool merge:** with two `tool` messages, exactly **one** `<|im_start|>user` opener and **one** `<|im_end|>` for the run, but `count('<tool_response>') == 2`.
5. **Reasoning preserved across the tool loop:** `text.count('<think>') == number_of_assistant_turns` (2 here). This is the regression test for the "tool result delivered as a bare user turn" bug — repeat the row with the tool result rewritten as `role: "user"` **without** the `<tool_response>` wrapper and assert `<think>` count drops to **1**.
6. **Reasoning-strip control:** same row with a genuine follow-up user message → assert only the final assistant turn carries `<think>` (count == 1).
7. **Assistant header exact:** turn begins `<|im_start|>assistant\n<think>\n`; loss mask's first `True` is the `<think>` token and the mask does **not** cover `<|im_start|>assistant\n`; mask ends before `<|im_end|>`.
8. **Tool-call XML shape:** `<tool_call>\n<function=NAME>\n<parameter=K>\n…\n</parameter>\n</function>\n</tool_call>`; assert `'{"name":'` appears **nowhere** (that's Qwen3/Hermes, not Qwen3.5).
9. **Scalar arg literals:** `True`/`False`/`None` (Python) not `true`/`false`/`null`; `None` in arguments renders as the 4 characters `None`.
10. **`tools` present:** rendered text contains `# Tools`, `<tools>`, `</tools>`, `<IMPORTANT>`; system turn count is 1 and user content is appended into it (`\n\n` + content), not a second system turn.
11. **`tools` absent but `tool_calls` present:** `<tool_call>` XML still present; `# Tools` absent.
12. **Negative cases raise, don't silently mis-format:** row with no real user message (only a `<tool_response>`-wrapped user turn) → `'No user query found in messages.'`; mid-conversation `system` → `'System message must be at the beginning.'`; role `developer`/`function` → `'Unexpected message role.'`; image inside system content → `'System message cannot contain images.'`
13. **`enable_thinking` default:** omitting the kwarg must yield a trailing `<|im_start|>assistant\n<think>\n`; `enable_thinking=False` must yield `<|im_start|>assistant\n<think>\n\n</think>\n\n`.
14. **`|trim` is applied:** no trailing whitespace immediately before `<|im_end|>`, and none of the assistant's content is double-trimmed inside the think block.
