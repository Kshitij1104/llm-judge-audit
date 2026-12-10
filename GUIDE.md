# Complete guide to the LLM-as-judge audit

Read in order the first time. Later, use the table of contents as a reference.

1. What the project is and why
2. Concepts you must know
3. Setting up and running
4. Project layout
5. How it works, stage by stage
6. Why each technique
7. Data structures and algorithms used
8. System design
9. Technology comparison
10. Your results, explained
11. Checking that it is correct
12. Troubleshooting (errors you actually hit)
13. Interview preparation
14. Limitations and next steps

---

## 1. What the project is and why
Teams evaluate LLM outputs with another LLM (a "judge") because human grading is slow and
expensive. A judge is a measuring instrument, and instruments need calibrating. This project
calibrates one against a human (you) and tests three known biases:

- **Position bias**: preferring the answer shown first (or last).
- **Length bias**: preferring longer, wordier answers.
- **Self-preference**: favoring answers written by the same model.

Outcome of your run: the judge did not agree with you beyond chance, and no fix helped
measurably at n=30. That is a valid and useful finding. See section 10.

## 2. Concepts you must know
- **Pairwise judging**: the judge sees one question and two answers and picks A, B or tie.
- **Rubric**: written criteria. You and the judge share one so disagreement is not just a
  difference in values. Yours: correct > complete > clear.
- **Temperature 0**: removes sampling randomness as far as the API allows. Hosted reasoning
  models still vary between identical calls (your run: 9/30 verdicts changed), so measure it.
- **Agreement**: pairs where you and the judge picked the same winner, out of 30. A tie only
  matches a tie.
- **Cohen's kappa**: agreement corrected for chance. kappa = (po - pe) / (1 - pe), where po is
  observed agreement and pe is the agreement expected from each side's pick frequencies.
  0 means chance level, 1 perfect, negative worse than chance.
  Why it matters: if you pick `large` 60% of the time and a judge picks it 90%, they will agree
  often without understanding anything. Raw agreement hides this; kappa shows it.
- **95% confidence interval (Wilson)**: the range of true rates consistent with what you saw.
  With 30 pairs it is about 30 points wide. Two numbers whose intervals overlap are not
  distinguishable.
- **Ablation**: change one thing at a time so you know which change caused an effect.
- **Consensus (both orders)**: judge each pair twice with the answers swapped; keep a winner
  only if it is the same model both times, otherwise call it a tie.
- **Forced choice / no-tie judge**: a prompt that forbids "tie". Then any change on swapping
  order is a true reversal of the winner.
- **Selective prediction (precision vs coverage)**: refusing to answer uncertain cases raises
  accuracy on the rest but covers fewer cases. Consensus does exactly this.

## 3. Setting up and running (Windows)
1. Python 3.10 or newer. Check with `python --version`.
2. Open a terminal in the project folder (it contains `judge_audit`, `tests`, `config.json`).
3. Run the tests: `python -m unittest discover -s tests -t .` (note: `tests`, with an s).
4. Create a Groq API key at console.groq.com. Set it in the same terminal:
   - PowerShell: `$env:GROQ_API_KEY="your_key"`
   - Command Prompt: `set GROQ_API_KEY=your_key`
   Never put it in a file. It lasts only for that terminal window.
5. Run, in this order:
   ```
   python -m judge_audit generate    # 60 calls: 30 questions x 2 models
   python -m judge_audit grade       # you, blind; saves after every answer
   python -m judge_audit judge       # 350 calls
   python -m judge_audit report      # writes runs\main\RESULTS.md
   ```
6. Grade before judging so you cannot be influenced by verdicts.

Resuming: everything is safe to interrupt. `grade` skips graded pairs. `judge` and `generate`
reuse the cache, so a rerun only does missing calls. Free-tier limits are per model and per
day and change often; if a stage stops on a quota error, run it again later.

**Back up `runs\main`.** Its `cache.db` lets you regenerate the exact report. Re-asking the
models later would give different answers. For a portfolio repo, copy `answers.jsonl`,
`grades.jsonl`, `verdicts.jsonl` and `RESULTS.md` into a `results` folder and commit those.

**Local alternative.** With Ollama, set a model's `provider` to `ollama`, `name` to the pulled
tag and `rpm` high. Use three different model families.

## 4. Project layout
| Path | Purpose |
|---|---|
| `config.json` | models, which model is the baseline judge and which the independent one, rate limits, seed |
| `rubric.md` | the rubric shared by you and the judge |
| `data/questions.jsonl` | the 30 questions (Python and SQL) |
| `judge_audit/llm.py` | API calls: cache, rate limiter, retries, error types, offline mock |
| `judge_audit/pipeline.py` | the stages: generate, judge, grade, report |
| `judge_audit/metrics.py` | pure statistics: agreement, kappa, Wilson CI, consensus, decided agreement |
| `judge_audit/__main__.py` | command line and the run manifest |
| `tests/test_audit.py` | 10 tests, including a full offline run |
| `runs/<name>/` | outputs of a run: answers, grades, verdicts, cache, report |

## 5. How it works, stage by stage

```
questions.jsonl --generate--> answers.jsonl --+--grade (you)--> grades.jsonl ---+
                                              +--judge--------> verdicts.jsonl -+--report--> RESULTS.md
every model call:  cache lookup -> rate limiter -> HTTP -> validate -> cache store
```

**generate.** Each question goes to the small and the large model with "answer in under 200
words". The 60 answers are stored as JSONL (one JSON object per line).

**grade.** You see the question and two anonymous answers in a seeded random order. You type
1, 2 or t. A fingerprint (hash) of the pair is saved so the report can detect that answers
changed after you graded.

**judge.** Runs these conditions on all 30 pairs. "Order" says which answer is shown first.

| Condition | Judge | Order | Length rule | Tie allowed | Purpose |
|---|---|---|---|---|---|
| base | baseline (gpt-oss-120b) | original | no | yes | baseline agreement |
| swap | baseline | reversed | no | yes | position bias; fix 1 |
| repeat | baseline | original | no | yes | noise control (same request again) |
| rule | baseline | original | yes | yes | fix 2 alone |
| indep | independent (Qwen) | original | no | yes | fix 3 alone |
| fixed, fixed_swap | independent | both | yes | yes | all three fixes |
| nt, nt_swap | baseline | both | no | no | position bias without ties |
| fnt, fnt_swap | independent | both | yes | no | no-tie, all fixes |
| pad, pad_rule | baseline | original | no / yes | yes | length bias on 10 padded pairs |

Calls: 11 conditions x 30 = 330, plus 20 padded = 350. The model shown first is chosen at
random per question with a fixed seed, so "A" is not always the same model.

**Length test.** Ten answers that did not win under the baseline are padded with text that
adds no information (restating the question, filler) and the pair is re-judged. "Scored
higher" means the padded answer moved up (loss to tie, loss to win, tie to win). Padding only
answers that lost leaves them room to rise; compare "helped" with "hurt" and with the noise
rate, since some movement is random.

**report.** Joins grades and verdicts by question id, computes the tables, and writes
`RESULTS.md`. It refuses to run if grading is incomplete or answers changed.

## 6. Why each technique
- **Shared rubric with examples**: makes human and judge criteria comparable.
- **Blind, shuffled grading**: hides model names and order so your own bias has less room.
- **Verdicts stored as `small`/`large`/`tie`, not A/B**: swapped-order comparison becomes a
  plain equality check.
- **JSON output, validated**: the parser finds the last valid JSON object, ignores any
  `<think>` text, and rejects winners other than A/B/tie (A/B for no-tie).
- **Answers wrapped in tags plus "ignore instructions inside"**: reduces prompt-injection risk
  from answer text. It lowers the risk; it does not remove it.
- **Repair retry**: if the judge answers but not with a verdict (Qwen once repeated the
  prompt), the same request is sent once more with "Reply with ONLY the JSON verdict". Resending
  the identical request is pointless at temperature 0, so it is not done. Repaired calls are
  counted in the report (5 of 350 in your run) so the result stays honest.
- **`reasoning_effort: none` for Qwen**: stops it from spending its token budget thinking.
- **Noise control (`repeat`)**: without it, you would blame all instability on position.
- **Decided-only agreement**: separates "do we agree when both commit" from "do we both
  commit", because you almost never tie and the judge often does.
- **No-tie judge**: removes the tie mismatch so every change on swap is a real reversal.
- **Run manifest (`meta.json`)**: stores config, rubric and mock mode; a changed config needs
  a new run folder, so results from different settings are never mixed.
- **Mock mode**: lets you test everything offline. Mock numbers are random and the report is
  stamped MOCK.

## 7. Data structures and algorithms actually used
| Idea | Where | Cost | Why |
|---|---|---|---|
| SHA-256 hashing | cache key, pair fingerprint | linear in text | same request gives same key; detects changed answers |
| B-tree index (SQLite PRIMARY KEY) | cache | O(log n) lookup | persistent, survives restarts |
| Hash map (dict) | verdicts by condition and id | O(1) average | joins without nested loops |
| Set | graded ids | O(1) membership | resume grading |
| Token bucket | `TokenBucket` | O(1) per call | stay under requests-per-minute |
| Exponential backoff with jitter | `Client.chat` | bounded retries | avoid retry storms |
| Bounded worker pool | `run_parallel` | at most `workers` in flight | I/O concurrency |
| Counting with `Counter` | kappa | O(n) | chance agreement |
| Seeded shuffle | answer order, padding sample | O(n) | reproducible randomness |
| Set intersection of keys | metrics | O(n) | pairs present on both sides |

Heaps, tries and graphs have no role here; adding them would be decoration.

## 8. System design
Properties built in:
- **Idempotent and resumable**: results are cached by request content, so reruns cost nothing.
- **Atomic file writes**: temp file then rename; a crash leaves no half-written file.
- **Partial failure handling**: one failed call does not cancel others; the stage reports and
  exits so you can rerun.
- **Selective retry**: network errors, 429 and 5xx are retried; invalid output gets one repair;
  authentication errors fail immediately. A very long `Retry-After` (likely a daily quota)
  stops retrying.
- **Provider adapter**: any OpenAI-compatible endpoint works by editing config.
- **Reproducibility**: fixed seed, stored answers, stored cache, manifest.

Honest scope: this is a well-built batch evaluation tool, not a deployed service. Missing:
token and cost accounting, structured logging, CI, containers, multi-user grading, secrets
management beyond an environment variable.

Scaling path:
| Scale | Change |
|---|---|
| 30 to 1,000 pairs | same design; add a tokens-per-minute limiter and a progress log |
| 10,000 or more | provider batch APIs, stream results to disk, asyncio |
| Many people or machines | job queue and workers, Postgres, shared rate limiter in Redis, web UI for grading |

## 9. Technology comparison
| Choice | Used | Alternatives | Switch when |
|---|---|---|---|
| Concurrency | threads | asyncio (lighter for thousands of calls); multiprocessing (CPU work) | very high fan-out |
| HTTP | urllib | httpx, provider SDKs (pooling, typed errors) | extra dependencies are fine |
| Cache | SQLite | Redis (shared, fast); Postgres | several machines |
| Result files | JSONL | CSV (bad for multiline text); Parquet (analytics) | large analysis |
| Workflow | CLI stages | Airflow, Prefect | scheduled recurring runs |
| Frameworks | none | LangChain, LangGraph | branching agent logic; this flow is linear |
| Eval tools | own code | promptfoo, DeepEval, Ragas | after you understand the mechanics |
| Models | Groq hosted | Ollama local (private, no quota, needs hardware) | data must stay local |
| Judging style | pairwise | single-answer scoring (cheaper, less sensitive to close pairs) | many models |
| Agreement metric | Cohen's kappa | Fleiss, Krippendorff (3+ raters), Spearman (scores) | more graders |

## 10. Your results, explained
Numbers from your run (n=30; you graded 2 ties; you picked `large` 18 times, `small` 10).

**Agreement.** Baseline 11/30 (kappa 0.11). Every setup is between 8 and 15 out of 30 and
every kappa is between -0.15 and 0.11. The honest reading: no setup is distinguishable from
chance agreement with you.

**Why the independent judge's 15/30 is not a win.** It tied once, so it nearly always picks a
side. You mostly pick `large`. Agreement of that size is expected from picking sides with those
frequencies; kappa -0.02 says so. This is the case kappa exists for.

**Why "both orders" lowered agreement.** Disagreeing orders become ties (7 to 22 of 30), and
you rarely tie, so each tie counts against the judge. But among pairs where both of you
committed, agreement rose from 9/15 to 6/8: higher precision, much lower coverage. Eight pairs
is too few to call it real.

**Position bias.** With ties allowed, 15/30 changed on swap, but 12 of those involved a tie
and only 3 were winner reversals. With ties forbidden, 7/30 (baseline judge) and 9/30
(independent) reversed. An identical re-run changed 9/30, so most or all of this could be
randomness. A forced-choice repeat run would measure noise for that setting; it was not run.

**Length bias.** Padding helped 3 and hurt 3 of 10 (2 and 2 with the length rule). Nothing
detectable. The padding was crude and the sample tiny, so this means "not detected", not
"absent".

**Self-preference.** The baseline judge is the large model. Among pairs where it chose the
same model in both orders (no-tie), it picked itself 18/23 (about 58-90%); you picked it
18/30 (60%). Slightly higher, intervals overlap. Also the large model may simply be better,
which looks identical to bias unless you know the truth.

**Length rule.** Agreement fell from 11/30 to 9/30. A hypothesis (not a finding): you prefer
more detailed answers, and the rule told the judge to ignore detail.

**Which fix helped most?** By raw agreement the independent judge; by kappa none; by
precision on committed pairs, requiring both orders. None is statistically established.

**The two judges agree with each other.** The two no-tie judges (different model families)
agree on 23/30 pairs, kappa 0.47: moderate agreement, far above the near-zero they each show
against you. So the judge setup is fairly stable across models, and the gap is between the
judges and your grades. Three explanations, not yet separated: (1) you and the judges weigh the
rubric differently, (2) your grades are noisy, (3) the judges share a bias that you do not.

**What the 10 high-confidence disagreements show.** In all 10, at least one judge reason cites
extra detail or presentation (more complete, adds a table, example, diagram or bullet list).
Two of the ten are pairs you called a tie, where the judge saw only a marginal edge. The padding
test found no effect of filler, so the judges are probably rewarding real extra content and
formatting, not mere wordiness. Whether that is a bias or a correct reading of "complete" depends
on what you value. Judge reasons are explanations written after the choice, not proof of why it
was made. One pair (q15) has a reason that alleges a factual error in one order and says both
answers are correct in the other: check that one by hand.

**Natural length check (your result).** The large model's answer was longer in 26/30 pairs
(average 184 vs 152 words). You picked the longer answer in 16/28 pairs where you committed
(57%). The judges picked it 72-80% of the time: 12/15 (baseline judge, one order), 21/29
(independent judge, one order), 23/30 and 22/30 (the two no-tie judges). The judges lean toward
the longer answer 15 to 20 points more than you, which matches their stated reasons. Cautions:
a rough unpaired test of you versus the no-tie baseline judge gives p about 0.11, so this is
directional only; and because the large model is also the longer one in 26/30 pairs,
"prefers longer", "prefers the large model" (self-preference) and "the large model is simply
better" cannot be separated with this data. Always choosing the large model would pick the
longer answer 87% of the time, above any judge's rate, so the judges are not just following
length either.

Things to do with these results:
1. Open `RESULTS.md`, section "High-confidence disagreements". For each, read both answers and
   decide who was right: judge missed something, you missed something, or taste. This turns a
   weak number into a real finding, and is the best material for an interview.
2. Read the "judges agree with each other" line. If the two judges agree with each other but
   not with you, the issue may be your grading or the rubric; if they disagree with each other
   too, the judge setup is unstable.

## 11. Checking that it is correct
1. `python -m unittest discover -s tests -t .` prints OK.
2. Run the mock pipeline (`--mock --run runs\mock` on every stage). Its report starts with a
   MOCK warning; its numbers mean nothing.
3. Rerun `judge`: it finishes in seconds from cache.
4. Pick 3 rows of `verdicts.jsonl` and confirm the reason matches the winner. Remember A and B
   in a reason refer to the order shown to the judge, which is reversed in swap conditions.
5. Recount agreement by hand for 5 questions against `grades.jsonl`.
6. Edit an answer in a copy of a run: `report` should refuse.
7. Kappa sanity: if two columns are identical, kappa is 1; if one side always says the same
   thing, kappa is 0.

## 12. Troubleshooting (errors you hit)
| Symptom | Cause | Fix |
|---|---|---|
| `No module named judge_audit` | wrong folder (another project) | `cd` into `...\llm-judge-audit` first |
| `path is on mount 'C:', start on mount 'D:'` | typed `-s test`; Python's own `test` package was found | use `-s tests` |
| `Start directory is not importable` | missing empty `__init__.py` | create `tests\__init__.py` and `judge_audit\__init__.py` |
| `report` says `verdicts.jsonl` not found | `judge` did not finish (some calls failed) | rerun `judge` until 0 failed |
| `no verdict JSON; output starts: ...` | judge answered in prose or repeated the prompt | repair retry handles it; if it persists, read the snippet |
| `Config changed for this run` | edited `config.json` or the rubric | delete `runs\main\meta.json` to accept (cache keys change if model settings changed), or use a new `--run` |
| `Set the environment variable GROQ_API_KEY` | key not set in this terminal | set it again |
| HTTP 429 or "giving up" | rate or daily quota | wait and rerun; cached calls are kept |

## 13. Interview preparation
Say, in about 30 seconds: "I audited an LLM judge against my own grades on 30 Python and SQL
answer pairs. It agreed with me 11/30, kappa 0.11, barely above chance. Swapping order changed
15 verdicts, but an identical rerun changed 9, so I separated real position effects from noise.
The two judges, from different model families, agreed with each other 23/30, so the gap was
judge versus human, and their stated reasons favored extra detail where I favored concision.
I tested three fixes by ablation; none was statistically distinguishable at n=30, and I
reported that instead of picking the best-looking number."

Likely questions:
- **Why use LLM judges?** Cost and speed, so every prompt or model change can be evaluated.
- **Why check against humans?** Judges have systematic biases; agreement with humans is the
  only ground truth for whether the judge measures what you care about.
- **Why kappa and not just accuracy?** Corrects for chance when labels are imbalanced.
- **Why a noise control?** Hosted models are not deterministic even at temperature 0.
- **Why did "both orders" lower agreement?** It converts inconsistent verdicts to ties, which
  count as disagreements with a human who rarely ties; precision on committed pairs rose.
- **Did you find verbosity bias?** Directionally: judges picked the longer answer 72-80% of the
  time versus my 57%, and their reasons cite extra detail and tables. Not significant at n=30,
  and the longer answer was the large model's in 26/30 pairs, so length and model quality are
  entangled. Filler padding had no effect. A same-model concise-versus-verbose test would isolate it.
- **Which fix helped most?** None demonstrably. Independent judge gave the highest raw number
  but near-zero kappa.
- **What would you do with more time?** Second grader, 100+ pairs, majority vote over repeated
  judge calls, a held-out set for testing fixes, and analyze the disagreements by hand.
- **Is it production ready?** For a batch evaluation tool, mostly (caching, retries, rate
  limiting, resumability, tests); not a deployed service.

Do not claim: "the fixes improved the judge", "the judge is biased toward long answers" or
"self-preference confirmed". The data supports none of these. Be ready to walk through
`consensus`, `cohen_kappa` and `TokenBucket` line by line.

## 14. Limitations and next steps
- One human grader; your own consistency is unmeasured, so the ceiling for agreement is unknown.
- 30 pairs, two topics, one run; intervals about 30 points wide.
- Fixes evaluated on the same pairs used to observe the problems; test on fresh pairs.
- Padding is a crude manipulation; try varied, natural longer answers.
- The large model is both an answerer and the baseline judge, and its answers are longer in
  26/30 pairs; model quality, length and self-preference are confounded.
- Nondeterminism: results can differ on a rerun against the live API. Keep the cache.

Next steps, in order of value (a same-model test first: have one model write a concise and a
verbose answer to each question, so length changes while quality source stays fixed, and judge
those pairs in both orders): review the high-confidence disagreements; regrade 10 pairs a
week later to measure your own consistency; majority vote over 3 judge calls; more pairs and a
second grader; add token counting and a small web page for grading.
