# Results by slice

`geometry` and `print-ready` are conditional on the case having checks at all: a
case with nothing to check it against is reported as unscored, not as a failure.

| arm | slice | n | executes | geometry | print-ready |
| --- | --- | --- | --- | --- | --- |
| sft-v2-repair3 | parametric | 48 | 85.4% | 39.0% | 100.0% |
| sft-v2-repair3 | open | 12 | 83.3% | — | 80.0% |
| sft-v2-repair3 | sampled-template | 171 | 56.7% | 77.3% | 78.1% |
| sft-v2-repair3 | sampled-human | 121 | 56.2% | 86.1% | 76.1% |
