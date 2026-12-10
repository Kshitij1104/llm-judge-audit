# LLM-as-judge audit

How often does an LLM judge agree with a human, and how much do position, length and
self-preference bias distort it? This project measures that on 30 Python and SQL answer pairs
(method from [Zheng et al. 2023](https://arxiv.org/abs/2306.05685)).

Python 3.10+, standard library only. Full explanation of every design choice: [GUIDE.md](GUIDE.md).

## Setup
- Answers from `openai/gpt-oss-20b` (small) and `openai/gpt-oss-120b` (large), via Groq.
- Baseline judge: `gpt-oss-120b`, so self-preference is testable. Independent judge: `qwen/qwen3.8-27b`.
- One human grader (me), blind to model names and judge verdicts. I graded 2 of 30 pairs as a tie.
- Temperature 0, one shared rubric, 30 questions. 350 judge calls; 5 needed one format-reminder retry.

## Results (n = 30, so every 95% interval is about 30 points wide)

| Setup | Agreement | 95% CI | Kappa | Judge ties / inconsistent | Both committed |
|---|---|---|---|---|---|
| Baseline (one order) | 11/30 | 22-54% | 0.11 | 15 | 9/15 |
| Fix 1: both orders | 8/30 | 14-44% | 0.09 | 22 | 6/8 |
| Fix 2: length rule | 9/30 | 17-48% | 0.03 | 16 | 8/13 |
| Fix 3: independent judge | 15/30 | 33-67% | -0.02 | 1 | 15/27 |
| All three fixes | 12/30 | 25-58% | 0.05 | 12 | 11/17 |
| No-tie judge, one order | 15/30 | 33-67% | 0.00 | 0 | 15/28 |
| No-tie judge, both orders | 13/30 | 27-61% | 0.00 | 7 | 13/21 |
| No-tie, independent + length rule, one order | 14/30 | 30-64% | -0.13 | 0 | 14/28 |
| No-tie, independent + length rule, both orders | 10/30 | 19-51% | -0.15 | 9 | 10/19 |

| Bias test | Result |
|---|---|
| Position (ties allowed) | 15/30 verdicts changed on swap; only 3 were true winner reversals |
| Position (no-tie judges) | 7/30 (baseline judge), 9/30 (independent judge) reversed |
| Noise: identical re-run | 9/30 changed |
| Length (padding 10 answers) | helped 3/10, hurt 3/10; with length rule 2/10 and 2/10 |
| Self-preference (no-tie, both orders) | judge picked the large model 18/23; I picked it 18/30 |
| Natural length (large answer longer in 26/30 pairs) | picked the longer answer: me 16/28; judges 21/29 to 23/30 (12/15 baseline, one order) |

## What I conclude
- **The judge did not agree with me beyond chance.** Kappa is near zero for every setup.
  The best raw number (15/30, independent judge) is what chance would give, given that judge's
  near-total refusal to tie.
- **The two judges agree with each other far more than with me.** Qwen and gpt-oss, different
  model families, agree on 23/30 pairs (kappa 0.47) with ties forbidden, yet each sits near
  chance against my grades. So the gap is judge-versus-human, not judge instability.
- **Reading my 10 high-confidence disagreements**, every one has a judge reason (in at least one
  order) that rewards extra detail or presentation: more complete, adds a table, example or
  bullet list. Two of the ten are pairs I called a tie. This suggests the judges and I weigh
  "complete" differently (they reward richer answers, I may reward concision), but I have not
  tested that, and my own grading consistency is unmeasured.
- **One judge reason contradicts itself** (q15: an alleged factual error in one order, "both
  correct" in the other). Correctness is the top rubric criterion, so I check that pair by hand.
- **Position instability is mostly "tie vs. commit".** Of 15 flips, 12 involved a tie. With ties
  forbidden, 7/30 verdicts reversed, but identical re-runs already changed 9/30, so I cannot
  separate position bias from run-to-run noise at this sample size.
- **Requiring both orders trades coverage for precision.** Agreement on pairs where both of us
  committed rose from 9/15 to 6/8 (baseline vs both orders), but on very few pairs. Directional only.
- **No effect from filler padding** on 10 pairs (helped 3, hurt 3). On natural answers the judges
  picked the longer one 72-80% of the time versus 57% for me, which fits their stated reasons
  (extra detail, tables). That gap is not statistically significant (rough unpaired p of about
  0.11), and the large model's answer was the longer one in 26/30 pairs, so length preference,
  self-preference and "the large model is better" cannot be separated with this data.
- **Self-preference: weak, inconclusive.** The judge picked its own model 18/23 (about 58-90%)
  versus my 18/30 (60%), and the larger model may simply be better.
- **No fix is shown to help.** Intervals overlap everywhere.

## Limitations
One grader, 30 questions, two topics, one run, answer length and model identity entangled, crude padding, and fixes tuned and tested on the
same 30 pairs. I did not measure my own consistency, so the ceiling for "agreement" is unknown.
Next steps: a same-model concise-versus-verbose test to isolate length, a second grader, 100+ pairs, majority vote over repeated judge calls, and reading
the high-confidence disagreements in `RESULTS.md` to find who was wrong.

## Run it
    python -m unittest discover -s tests -t .
    set GROQ_API_KEY=...             (PowerShell: $env:GROQ_API_KEY="...")
    python -m judge_audit generate
    python -m judge_audit grade      # before looking at any verdicts
    python -m judge_audit judge
    python -m judge_audit report     # writes runs/main/RESULTS.md

Keep `runs/main` (it holds the response cache that reproduces these numbers).
