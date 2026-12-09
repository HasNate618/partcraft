# PartCraft benchmark

Frozen bank: 30 cases. Every arm answers the same prompts under the same decoding settings; only the model differs.

| arm | executes | geometry (all cases) | print-ready (all cases) | n |
| --- | --- | --- | --- | --- |
| vultr-deepseek-flash (baseline) | 96.7% (29/30) | 86.7% (26/30) | 86.7% (26/30) | 30 |
| vultr-qwen38-flash | 83.3% (25/30) | 70.0% (21/30) | 70.0% (21/30) | 30 |
| vultr-qwen38-flash-free | 80.0% (24/30) | 63.3% (19/30) | 63.3% (19/30) | 30 |

## Failure shape

`code@stage` separates a reply that broke the output contract (`contract@contract`) from a program that called CadQuery wrongly (`contract_violation@execute`). Different causes, different fixes.

| failure (code@stage) | vultr-deepseek-flash | vultr-qwen38-flash | vultr-qwen38-flash-free |
| --- | ---: | ---: | ---: |
| contract_violation@contract | 1 | 2 | 3 |
| contract_violation@execute | 0 | 3 | 0 |
| api_hallucination@execute | 0 | 0 | 3 |

## Paired comparisons

## vultr-qwen38-flash vs vultr-deepseek-flash

| metric | kind | baseline | candidate | delta | 95% CI | wins | losses | McNemar p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | conditional | 96.7% | 83.3% | -13.3% | [-26.7%, -3.3%] | 0 | 4 | 0.1250 | 30 |
| geometry_pass | conditional | 88.0% | 84.0% | -4.0% | [-16.0%, +8.0%] | 1 | 2 | 1.0000 | 25 |
| print_ready | conditional | 100.0% | 100.0% | +0.0% | [+0.0%, +0.0%] | 0 | 0 | 1.0000 | 20 |
| e2e_geometry_pass | end-to-end | 86.7% | 70.0% | -16.7% | [-33.3%, +0.0%] | 1 | 6 | 0.1250 | 30 |
| e2e_print_ready | end-to-end | 86.7% | 70.0% | -16.7% | [-33.3%, +0.0%] | 1 | 6 | 0.1250 | 30 |

## vultr-qwen38-flash-free vs vultr-deepseek-flash

| metric | kind | baseline | candidate | delta | 95% CI | wins | losses | McNemar p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | conditional | 96.7% | 80.0% | -16.7% | [-33.3%, +0.0%] | 1 | 6 | 0.1250 | 30 |
| geometry_pass | conditional | 87.0% | 82.6% | -4.3% | [-21.7%, +13.0%] | 2 | 3 | 1.0000 | 23 |
| print_ready | conditional | 100.0% | 100.0% | +0.0% | [+0.0%, +0.0%] | 0 | 0 | 1.0000 | 17 |
| e2e_geometry_pass | end-to-end | 86.7% | 63.3% | -23.3% | [-43.3%, -3.3%] | 2 | 9 | 0.0654 | 30 |
| e2e_print_ready | end-to-end | 86.7% | 63.3% | -23.3% | [-43.3%, -3.3%] | 2 | 9 | 0.0654 | 30 |

