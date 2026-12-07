# PartCraft benchmark

Frozen bank: 235 cases. Every arm answers the same prompts under the same decoding settings; only the model differs.

| arm | executes | geometry (all cases) | print-ready (all cases) | n |
| --- | --- | --- | --- | --- |
| base-qwen35-4b (baseline) | 6.0% (14/235) | 3.8% (9/235) | 4.7% (11/235) | 235 |
| base-repair3 | 6.8% (16/235) | 3.8% (9/235) | 5.1% (12/235) | 235 |
| sft-r32 | 58.7% (138/235) | 29.8% (70/235) | 26.0% (61/235) | 235 |
| sft-v2-qwen35-4b | 62.1% (146/235) | 34.0% (80/235) | 34.0% (80/235) | 235 |
| tuned-repair3 | 62.1% (146/235) | 34.0% (80/235) | 30.2% (71/235) | 235 |

## Failure shape

`code@stage` separates a reply that broke the output contract (`contract@contract`) from a program that called CadQuery wrongly (`contract_violation@execute`). Different causes, different fixes.

| failure (code@stage) | base-qwen35-4b | base-repair3 | sft-r32 | sft-v2-qwen35-4b | tuned-repair3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| contract_violation@execute | 122 | 116 | 37 | 22 | 15 |
| api_hallucination@execute | 49 | 48 | 8 | 11 | 10 |
| kernel_exception@execute | 11 | 13 | 23 | 26 | 29 |
| invalid_solid@measure | 2 | 1 | 26 | 26 | 34 |
| contract_violation@contract | 35 | 41 | 2 | 2 | 1 |
| syntax_error@compile | 2 | 0 | 1 | 2 | 0 |

## Paired comparisons

## base-repair3 vs base-qwen35-4b

| metric | kind | baseline | candidate | delta | 95% CI | wins | losses | McNemar p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | conditional | 6.0% | 6.8% | +0.9% | [-3.0%, +4.7%] | 12 | 10 | 0.8318 | 235 |
| geometry_pass | conditional | 66.7% | 100.0% | +33.3% | [+0.0%, +100.0%] | 1 | 0 | 1.0000 | 3 |
| print_ready | conditional | 100.0% | 100.0% | +0.0% | [+0.0%, +0.0%] | 0 | 0 | 1.0000 | 4 |
| e2e_geometry_pass | end-to-end | 3.8% | 3.8% | +0.0% | [-3.0%, +3.0%] | 7 | 7 | 1.0000 | 235 |
| e2e_print_ready | end-to-end | 4.7% | 5.1% | +0.4% | [-3.0%, +3.8%] | 8 | 7 | 1.0000 | 235 |

## sft-r32 vs base-qwen35-4b

| metric | kind | baseline | candidate | delta | 95% CI | wins | losses | McNemar p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | conditional | 6.0% | 58.7% | +52.8% | [+46.4%, +59.1%] | 125 | 1 | 0.0000 | 235 |
| geometry_pass | conditional | 72.7% | 100.0% | +27.3% | [+0.0%, +54.5%] | 3 | 0 | 0.2500 | 11 |
| print_ready | conditional | 83.3% | 83.3% | +0.0% | [+0.0%, +0.0%] | 0 | 0 | 1.0000 | 12 |
| e2e_geometry_pass | end-to-end | 3.8% | 29.8% | +26.0% | [+20.0%, +31.9%] | 62 | 1 | 0.0000 | 235 |
| e2e_print_ready | end-to-end | 4.7% | 26.0% | +21.3% | [+16.2%, +26.8%] | 51 | 1 | 0.0000 | 235 |

## sft-v2-qwen35-4b vs base-qwen35-4b

| metric | kind | baseline | candidate | delta | 95% CI | wins | losses | McNemar p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | conditional | 6.0% | 62.1% | +56.2% | [+49.4%, +63.0%] | 135 | 3 | 0.0000 | 235 |
| geometry_pass | conditional | 77.8% | 88.9% | +11.1% | [+0.0%, +33.3%] | 1 | 0 | 1.0000 | 9 |
| print_ready | conditional | 81.8% | 63.6% | -18.2% | [-45.5%, +0.0%] | 0 | 2 | 0.5000 | 11 |
| e2e_geometry_pass | end-to-end | 3.8% | 34.0% | +30.2% | [+24.3%, +36.2%] | 73 | 2 | 0.0000 | 235 |
| e2e_print_ready | end-to-end | 4.7% | 34.0% | +29.4% | [+23.0%, +35.7%] | 73 | 4 | 0.0000 | 235 |

## tuned-repair3 vs base-qwen35-4b

| metric | kind | baseline | candidate | delta | 95% CI | wins | losses | McNemar p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | conditional | 6.0% | 62.1% | +56.2% | [+49.4%, +63.0%] | 136 | 4 | 0.0000 | 235 |
| geometry_pass | conditional | 87.5% | 100.0% | +12.5% | [+0.0%, +37.5%] | 1 | 0 | 1.0000 | 8 |
| print_ready | conditional | 100.0% | 75.0% | -25.0% | [-62.5%, +0.0%] | 0 | 2 | 0.5000 | 8 |
| e2e_geometry_pass | end-to-end | 3.8% | 34.0% | +30.2% | [+24.3%, +36.2%] | 73 | 2 | 0.0000 | 235 |
| e2e_print_ready | end-to-end | 4.7% | 30.2% | +25.5% | [+19.6%, +31.5%] | 65 | 5 | 0.0000 | 235 |

