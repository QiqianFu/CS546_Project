# Existing-answer S/C/U evaluation

Existing answers only; automated evidence-relative estimates, U is not falsehood

Judge: gpt-6.1-sol / medium. Automated labels; these trial outputs are not formal experiment results.

| Model | Scored / expected | Failed | Missing | Zero claims | S | C | U | S rate | Mean S | Mean claims | Mean words (scored) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-5.6-sol | 1/1 | 0 | 0 | 0 | 14 | 0 | 4 | 0.7778 | 14 | 18 | 128 |
| qwen-flash | 1/1 | 0 | 0 | 0 | 16 | 0 | 1 | 0.9412 | 16 | 17 | 117 |

C quantitative comparison threshold met: False

S/C/U evidence quotes are validated substrings, not semantic proof; human review remains necessary.
Rates pool claims within model; mean_response rates separately average non-null response rates.
Missing/failed responses have null counts and rates; zero-claim scored answers have zero counts and null rates.
C rate differences are null unless at least 10 C claims and 5% C overall; raw C counts/rates remain descriptive.
Pair differences only use same-topic scored partners; rates require nonzero claims on both sides.

See claims.json/claims.csv for original quotes, judgments and exact source evidence; manifest.json contains the separate author mapping.
