# PartCraft benchmark

Frozen bank: 352 cases. Every arm answers the same prompts under the same decoding settings; only the model differs.

| arm | executes | geometry (scored cases) | print-ready (scored cases) | unscored |
| --- | --- | --- | --- | --- |
| base-v2bank (baseline) | 4.5% (16/352) | 1.7% (6/347) | 3.7% (13/351) | 1 |
| sft-dpo-v2bank | 53.1% (187/352) | 26.2% (77/294) | 37.4% (120/321) | 31 |
| sft-v2-repair3 | 61.4% (216/352) | 36.5% (105/288) | 46.2% (150/325) | 27 |
| sft-v2-v2bank | 54.0% (190/352) | 28.6% (85/297) | 36.5% (118/323) | 29 |

## Failure shape

`code@stage` separates a reply that broke the output contract (`contract@contract`) from a program that called CadQuery wrongly (`contract_violation@execute`). Different causes, different fixes.

| failure (code@stage) | base-v2bank | sft-v2-v2bank | sft-dpo-v2bank | sft-v2-repair3 |
| --- | ---: | ---: | ---: | ---: |
| contract_violation@execute | 171 | 46 | 43 | 25 |
| api_hallucination@execute | 88 | 33 | 36 | 12 |
| invalid_solid@measure | 1 | 46 | 51 | 56 |
| kernel_exception@execute | 15 | 35 | 34 | 41 |
| contract_violation@contract | 57 | 2 | 1 | 1 |
| syntax_error@compile | 4 | 0 | 0 | 1 |

## Paired comparisons

## sft-v2-v2bank vs base-v2bank

| metric | kind | baseline | candidate | delta | 95% CI | wins | losses | McNemar p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | conditional | 4.5% | 54.0% | +49.4% | [+44.0%, +54.8%] | 180 | 6 | 0.0000 | 352 |
| geometry_pass | conditional | 50.0% | 100.0% | +50.0% | [+16.7%, +83.3%] | 3 | 0 | 0.2500 | 6 |
| print_ready | conditional | 90.0% | 80.0% | -10.0% | [-30.0%, +0.0%] | 0 | 1 | 1.0000 | 10 |
| e2e_geometry_pass | end-to-end | 2.0% | 28.7% | +26.7% | [+21.3%, +32.1%] | 82 | 3 | 0.0000 | 296 |
| e2e_print_ready | end-to-end | 4.0% | 36.6% | +32.6% | [+27.3%, +37.9%] | 110 | 5 | 0.0000 | 322 |

## sft-dpo-v2bank vs base-v2bank

| metric | kind | baseline | candidate | delta | 95% CI | wins | losses | McNemar p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | conditional | 4.5% | 53.1% | +48.6% | [+43.2%, +54.3%] | 177 | 6 | 0.0000 | 352 |
| geometry_pass | conditional | 66.7% | 100.0% | +33.3% | [+0.0%, +66.7%] | 2 | 0 | 0.5000 | 6 |
| print_ready | conditional | 90.0% | 80.0% | -10.0% | [-40.0%, +20.0%] | 1 | 2 | 1.0000 | 10 |
| e2e_geometry_pass | end-to-end | 2.0% | 26.3% | +24.2% | [+19.1%, +29.4%] | 73 | 2 | 0.0000 | 293 |
| e2e_print_ready | end-to-end | 4.1% | 37.5% | +33.4% | [+27.8%, +39.1%] | 113 | 6 | 0.0000 | 320 |

## sft-v2-repair3 vs base-v2bank

| metric | kind | baseline | candidate | delta | 95% CI | wins | losses | McNemar p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | conditional | 4.5% | 61.4% | +56.8% | [+51.1%, +62.2%] | 206 | 6 | 0.0000 | 352 |
| geometry_pass | conditional | 50.0% | 100.0% | +50.0% | [+16.7%, +83.3%] | 3 | 0 | 0.2500 | 6 |
| print_ready | conditional | 88.9% | 100.0% | +11.1% | [+0.0%, +33.3%] | 1 | 0 | 1.0000 | 9 |
| e2e_geometry_pass | end-to-end | 2.1% | 36.6% | +34.5% | [+28.9%, +40.1%] | 102 | 3 | 0.0000 | 287 |
| e2e_print_ready | end-to-end | 4.0% | 46.3% | +42.3% | [+36.7%, +47.8%] | 142 | 5 | 0.0000 | 324 |

