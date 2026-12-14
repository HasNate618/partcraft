# PartCraft

[![CI](https://github.com/HasNate618/partcraft/actions/workflows/ci.yml/badge.svg)](https://github.com/HasNate618/partcraft/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Model on Hugging Face](https://img.shields.io/badge/Hugging%20Face-Qwen3.5--4B--PartCraft%20(GGUF%20%2B%20LoRA)-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co/hasnate/qwen3.5-4b-partcraft-cad)
[![Dataset on Hugging Face](https://img.shields.io/badge/Hugging%20Face-Dataset%20(PartCraft%20v2)-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co/datasets/hasnate/partcraft-cad)

**I fine-tuned Qwen3.5-4B to write editable CAD code from a plain-English
3D-printing request. On 150 cases kept out of training, the base model made a
working part on 4 of them (2.7%), and the fine-tuned model made one on 80
(53.3%).**

![Three held-out prompts with their renders: a wall-mounted coat peg, an open desk box, and a round spacer for a 5 mm bolt](docs/assets/hero-v3.png)

A request can look like "a wall-mounted coat peg, 60 mm back plate, two screw
holes". The model answers with a [CadQuery](https://cadquery.readthedocs.io/)
program. CadQuery is Python that builds a 3D CAD model. I run the program on
OpenCascade, which gives me a solid I can measure when the program works and
a failure when it doesn't. PrusaSlicer then checks whether that solid can be
printed.

I use those same checks when I pick training examples and when I score the
model, so another AI model isn't grading the output.

I wrote the pipeline that collected and checked the training data, the
training code, the harness that runs and judges the programs, and the local
web dashboard.

## Results

The 150 test cases are 79 casual requests and 71 that include dimensions.
Each model got one attempt per case, and up to 4 tool calls.

| model | executes | print-ready |
|---|---:|---:|
| Base `Qwen3.5-4B` | 2.7% (4/150) | 2.7% (4/150) |
| **PartCraft v2** | **53.3% (80/150)** | **48.3% (72/149)** |
| Teacher (DeepSeek V4.1 Flash) | 88.0% (132/150) | 85.1% (126/148) |

- **Executes** means the program ran and produced one valid solid.
- **Print-ready** means that solid also passed the slicer check.
- The teacher is the larger model that wrote most of the training data. It's
  in the table for comparison. It ran with different settings: temperature
  0.0 and low reasoning effort, while the 4B models ran at 0.6.

On the same cases, the fine-tuned model was 50.7 points ahead of the base
model on execution. It succeeded on 79 cases the base model missed, and
missed 3 that the base model got. The 95% confidence interval is
[+42.0, +59.3] points.

![Stacked bars of the 150 held-out cases per arm: the base model executes 4 and mostly fails by
inventing or misusing the CadQuery API; epoch 2 executes 80 and its remaining failures are mostly
invalid solids](docs/assets/failures.png)

The failures changed too:

| most common failure | base | PartCraft v2 |
|---|---:|---:|
| Invented a CadQuery function or option that doesn't exist | 96 | 5 |
| Ran, but produced a broken solid (empty, split in pieces, or not watertight) | 5 | 32 |

The base model usually fails before it builds any geometry, often by calling
a CadQuery function that doesn't exist. After fine-tuning, that happens 5
times instead of 96. What's left is mostly broken solids, 32 of them, up
from 5. I'd spend the next pass on those.

The full numbers are in
[`docs/reviews/partcraft-v2-full-record.md`](docs/reviews/partcraft-v2-full-record.md).

## How it works

The model works in a loop with two tools:

1. **`build`** submits a complete CadQuery program.
2. **`edit`** changes one part of the current program and rebuilds it.

After a build, the harness runs the program and tells the model whether it
passed, along with the size, the volume, and whether the solid is valid and
watertight. The model can try again from that, up to 4 tool calls. A part
counts as accepted only when the harness says so.

Each program runs in a separate process with limits. OpenCascade measures
the solid, and PrusaSlicer checks whether it can be printed. The training
examples use this same loop.

## Data and training

A larger teacher model went through that loop on requests picked by a
deterministic sampler over part categories and constraints. I ran and
checked every program it wrote. A turn only became a training example if it
led to a part that passed. I didn't scrape CAD code for this. The training
set is 2,578 conversations.

| | |
|---|---|
| Base model | `Qwen/Qwen3.5-4B` |
| Method | QLoRA fine-tune (LoRA on a 4-bit copy of the base model), 2 epochs |
| Training data | 2,578 conversations (2,204 fit the 24,576-token budget: 17.2M trained tokens) |
| Hardware | Rented 2x NVIDIA A16 (16 GB each), about 28 hours for the main training run |
| Cost | About $40 of GPU rental in total, within a $60 budget. The A16 was the largest card the account credit would rent, which is also why context stopped at 24,576 |
| Released files | GGUF files (Q8_0 and Q4_K_M) and the LoRA adapter |

Training hit a few bugs that didn't show up in the loss curve, and I spent a
lot of time tracking those down. The notes are in the
[full record](docs/reviews/partcraft-v2-full-record.md).

I tried one more training pass, where the fine-tuned model learned from its
own successful attempts. I couldn't tell that it helped, so the released
model is the first fine-tune. The details are in the full record.

Weights and adapter:
[`hasnate/qwen3.5-4b-partcraft-cad`](https://huggingface.co/hasnate/qwen3.5-4b-partcraft-cad).
Training data:
[`hasnate/partcraft-cad`](https://huggingface.co/datasets/hasnate/partcraft-cad).

## Limits

- **A program can run and still not be the part that was asked for.**
  "Executes" means one valid solid, not that every dimension matches the
  request. Only 19 of the 71 dimensioned test cases had dimension checks,
  so I don't report a geometry score.
- **Print-ready means it slices** with one pinned PrusaSlicer profile on a
  250 x 210 x 210 mm bed. I didn't print the parts.
- **One connected solid per request.** Requests that need an assembly are
  refused.
- **Text only.** I didn't train or test it on images.
- **One training run, and one attempt per case**, so I don't know how much
  the numbers would move if I ran it again.
- **Context length stopped at 24,576 tokens**, because that was the most
  that fit on a 16 GB card.

## Run it

The model expects a client that runs the `build`/`edit` tools and sends the
results back, like the dashboard below. A plain chat client won't match the
numbers above.

Download the GGUF files from the
[Hugging Face repo](https://huggingface.co/hasnate/qwen3.5-4b-partcraft-cad),
which also has the LoRA adapter under `adapter/`. Then serve the model:

```bash
llama-server -m qwen3.5-4b-partcraft-cad-Q8_0.gguf \
  -ngl 99 -c 49152 --jinja --parallel 2 --host 127.0.0.1 --port 8080
```

Q8_0 (4.48 GB) is the version I used for the results. Q4_K_M (2.74 GB) is
also published, but I didn't score it on the test set.

Set up the harness and run the tests:

```sh
nix develop && uv sync --python 3.12
make test        # fast lane
make test-all    # includes the slower tests that run the kernel and slicer
make lint
```

CadQuery needs some OpenGL/X11 libraries, and the Nix shell provides them.
To run one program through the checks:

```sh
nix develop -c uv run python - <<'PY'
from pathlib import Path
from partcraft.pipeline import run_program

program = "```python\nimport cadquery as cq\nresult = cq.Workplane('XY').box(40, 25, 4)\n```\n"
result = run_program(program, prompt="make a plate", results_dir=Path("results"))
print(result["execution"].measurement["bbox_mm"], result["print_verdict"]["print_ready"])
PY
```

Local dashboard (localhost only; API keys stay in memory and are never
written to disk):

```sh
nix develop -c uv run uvicorn partcraft.web.app:create_app --factory --host 127.0.0.1 --port 8000
```

## Reproduce the results

The repo has the frozen test cases (`data/cases/eval-v3/`), the manifest
that pins the training data by hash, and the recorded settings and outputs
for each model I evaluated, under `results/arms/`. The same test set,
settings and comparison output are also on Hugging Face under
[`eval/`](https://huggingface.co/hasnate/qwen3.5-4b-partcraft-cad/tree/main/eval).

With the model served:

```sh
python scripts/run_arm.py --cases data/cases/eval-v3/cases-150.jsonl \
  --name tuned-q8 --endpoint http://127.0.0.1:8080/v1 --model partcraft \
  --agent-loop --temperature 0.6 --top-p 0.95 --top-k 20 --presence-penalty 0.0
python scripts/compare_arms.py --baseline base-q8 tuned-q8
```

## Where things live

| path | what it is |
|---|---|
| `partcraft/` | running and measuring programs, slicer checks, the agent loop, training and data curation |
| `data/cases/eval-v3/` | the held-out test cases and the frozen 150-case subset |
| `data/sft/corpus-v2-clean.manifest.json` | hash and counts for the training data |
| `results/arms/` | recorded settings and outputs for the evaluated models |
| `docs/reviews/partcraft-v2-full-record.md` | full write-up: data, training, results, costs |
| `docs/runbooks/train-on-rental.md` | how the fine-tune was run on rented GPUs |
| `docs/research/finetune-run-1.md` | the first fine-tune (v1) and what it got wrong |
| `scripts/export_gguf.py` | converts the trained model to GGUF |

## License

The code is [Apache-2.0](LICENSE). The weights on Hugging Face are
Apache-2.0, derived from `Qwen/Qwen3.5-4B`. The training data under `data/`
was generated by models through third-party teacher APIs and is kept for
reproducibility and research.
