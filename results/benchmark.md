# PartCraft benchmark

Frozen bank: 235 cases. Every arm answers the same prompts under the same decoding settings; only the model differs.

| arm | executes | geometry (scored cases) | print-ready (scored cases) | unscored |
| --- | --- | --- | --- | --- |
| base-qwen35-4b (baseline) | 6.0% (14/235) | 3.9% (9/233) | 4.7% (11/234) | 1 |
| base-repair3 | 6.8% (16/235) | 3.9% (9/231) | 5.1% (12/235) | 0 |
| sft-dpo-qwen35-4b | 60.9% (143/235) | 39.0% (82/210) | 40.0% (82/205) | 30 |
| sft-r32 | 58.7% (138/235) | 32.6% (70/215) | 30.8% (61/198) | 37 |
| sft-v2-qwen35-4b | 62.1% (146/235) | 37.7% (80/212) | 38.8% (80/206) | 29 |

## Failure shape

`code@stage` separates a reply that broke the output contract (`contract@contract`) from a program that called CadQuery wrongly (`contract_violation@execute`). Different causes, different fixes.

| failure (code@stage) | base-qwen35-4b | base-repair3 | sft-r32 | sft-v2-qwen35-4b | sft-dpo-qwen35-4b |
| --- | ---: | ---: | ---: | ---: | ---: |
| contract_violation@execute | 122 | 116 | 37 | 22 | 24 |
| api_hallucination@execute | 49 | 48 | 8 | 11 | 23 |
| kernel_exception@execute | 11 | 13 | 23 | 26 | 20 |
| contract_violation@contract | 35 | 41 | 2 | 2 | 5 |
| invalid_solid@measure | 2 | 1 | 26 | 26 | 20 |
| syntax_error@compile | 2 | 0 | 1 | 2 | 0 |

## Paired comparisons

## base-repair3 vs base-qwen35-4b

| metric | kind | baseline | candidate | delta | 95% CI | wins | losses | McNemar p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | conditional | 6.0% | 6.8% | +0.9% | [-3.0%, +4.7%] | 12 | 10 | 0.8318 | 235 |
| geometry_pass | conditional | 66.7% | 100.0% | +33.3% | [+0.0%, +100.0%] | 1 | 0 | 1.0000 | 3 |
| print_ready | conditional | 100.0% | 100.0% | +0.0% | [+0.0%, +0.0%] | 0 | 0 | 1.0000 | 4 |
| e2e_geometry_pass | end-to-end | 3.9% | 3.9% | +0.0% | [-3.0%, +3.0%] | 7 | 7 | 1.0000 | 230 |
| e2e_print_ready | end-to-end | 4.7% | 5.1% | +0.4% | [-3.0%, +3.8%] | 8 | 7 | 1.0000 | 234 |

## sft-r32 vs base-qwen35-4b

| metric | kind | baseline | candidate | delta | 95% CI | wins | losses | McNemar p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | conditional | 6.0% | 58.7% | +52.8% | [+46.4%, +59.1%] | 125 | 1 | 0.0000 | 235 |
| geometry_pass | conditional | 72.7% | 100.0% | +27.3% | [+0.0%, +54.5%] | 3 | 0 | 0.2500 | 11 |
| print_ready | conditional | 83.3% | 83.3% | +0.0% | [+0.0%, +0.0%] | 0 | 0 | 1.0000 | 12 |
| e2e_geometry_pass | end-to-end | 4.2% | 32.6% | +28.4% | [+22.3%, +34.4%] | 62 | 1 | 0.0000 | 215 |
| e2e_print_ready | end-to-end | 5.6% | 31.0% | +25.4% | [+19.3%, +31.5%] | 51 | 1 | 0.0000 | 197 |

## sft-v2-qwen35-4b vs base-qwen35-4b

| metric | kind | baseline | candidate | delta | 95% CI | wins | losses | McNemar p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | conditional | 6.0% | 62.1% | +56.2% | [+49.4%, +63.0%] | 135 | 3 | 0.0000 | 235 |
| geometry_pass | conditional | 77.8% | 88.9% | +11.1% | [+0.0%, +33.3%] | 1 | 0 | 1.0000 | 9 |
| print_ready | conditional | 81.8% | 63.6% | -18.2% | [-45.5%, +0.0%] | 0 | 2 | 0.5000 | 11 |
| e2e_geometry_pass | end-to-end | 4.2% | 37.7% | +33.5% | [+26.9%, +40.1%] | 73 | 2 | 0.0000 | 212 |
| e2e_print_ready | end-to-end | 5.4% | 39.0% | +33.7% | [+26.8%, +41.0%] | 73 | 4 | 0.0000 | 205 |

## sft-dpo-qwen35-4b vs base-qwen35-4b

| metric | kind | baseline | candidate | delta | 95% CI | wins | losses | McNemar p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | conditional | 6.0% | 60.9% | +54.9% | [+48.5%, +61.7%] | 131 | 2 | 0.0000 | 235 |
| geometry_pass | conditional | 80.0% | 90.0% | +10.0% | [+0.0%, +30.0%] | 1 | 0 | 1.0000 | 10 |
| print_ready | conditional | 90.9% | 81.8% | -9.1% | [-27.3%, +0.0%] | 0 | 1 | 1.0000 | 11 |
| e2e_geometry_pass | end-to-end | 4.3% | 39.0% | +34.8% | [+28.1%, +41.4%] | 74 | 1 | 0.0000 | 210 |
| e2e_print_ready | end-to-end | 5.4% | 40.2% | +34.8% | [+27.9%, +41.7%] | 73 | 2 | 0.0000 | 204 |

