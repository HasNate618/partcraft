# Results by slice

`geometry` and `print-ready` are conditional on the case having checks at all: a
case with nothing to check it against is reported as unscored, not as a failure.

| arm | slice | n | executes | geometry | print-ready |
| --- | --- | --- | --- | --- | --- |
| base-v2bank | parametric | 48 | 4.2% | 100.0% | 100.0% |
| base-v2bank | open | 12 | 8.3% | — | 100.0% |
| base-v2bank | sampled-template | 171 | 5.8% | 44.4% | 90.0% |
| base-v2bank | sampled-human | 121 | 2.5% | — | 50.0% |
| base-v2bank | refusal | 11 | 0.0% | — | — |
| sft-v2-v2bank | parametric | 48 | 77.1% | 29.7% | 100.0% |
| sft-v2-v2bank | open | 12 | 58.3% | — | 83.3% |
| sft-v2-v2bank | sampled-template | 171 | 48.0% | 75.4% | 72.0% |
| sft-v2-v2bank | sampled-human | 121 | 52.9% | 75.8% | 69.4% |
| sft-v2-v2bank | refusal | 11 | 54.5% | 80.0% | 40.0% |
| sft-dpo-v2bank | parametric | 48 | 85.4% | 31.7% | 100.0% |
| sft-dpo-v2bank | open | 12 | 83.3% | — | 77.8% |
| sft-dpo-v2bank | sampled-template | 171 | 42.7% | 68.4% | 72.2% |
| sft-dpo-v2bank | sampled-human | 121 | 52.1% | 80.6% | 77.4% |
| sft-dpo-v2bank | refusal | 11 | 54.5% | 80.0% | 60.0% |
