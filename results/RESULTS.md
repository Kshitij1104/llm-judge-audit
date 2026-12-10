# Results

Note: 5/350 judge calls needed one format-reminder retry.

You graded 2 of 30 pairs as a tie.

## Agreement with your grades (ties allowed)

| Setup | Agreement | 95% CI | Kappa | Judge ties or inconsistent | Both committed |
|---|---|---|---|---|---|
| Baseline (one order) | 11/30 | 22% to 54% | 0.11 | 15 | 9/15 |
| Fix 1 only: both orders | 8/30 | 14% to 44% | 0.09 | 22 | 6/8 |
| Fix 2 only: length rule | 9/30 | 17% to 48% | 0.03 | 16 | 8/13 |
| Fix 3 only: independent judge | 15/30 | 33% to 67% | -0.02 | 1 | 15/27 |
| All three fixes | 12/30 | 25% to 58% | 0.05 | 12 | 11/17 |

## Agreement with a no-tie judge

| Setup | Agreement | 95% CI | Kappa | Judge ties or inconsistent | Both committed |
|---|---|---|---|---|---|
| Forced choice, one order | 15/30 | 33% to 67% | -0.00 | 0 | 15/28 |
| Forced choice, both orders | 13/30 | 27% to 61% | 0.00 | 7 | 13/21 |
| Forced + independent judge + length rule, one order | 14/30 | 30% to 64% | -0.13 | 0 | 14/28 |
| Forced + independent judge + length rule, both orders | 10/30 | 19% to 51% | -0.15 | 9 | 10/19 |

The two no-tie judges agree with each other on 23/30 pairs (kappa 0.47), one order.

## Bias tests

- Position: 15/30 verdicts changed on swapping order; 3 were true winner reversals, the rest involved a tie.
- Noise control: 9/30 changed on an identical re-run.
- Position, independent judge before consensus: 11/30.
- Position, no-tie judges (every change is a true reversal): 7/30 baseline judge, 9/30 independent judge.
- Length (baseline): padding helped 3/10, hurt 3/10.
- Length (with length rule): padding helped 2/10, hurt 2/10.
- Self-preference (ties allowed, judge is the large model): picked itself 6/8 pairs where both orders agreed; you picked it 18/30.
- Self-preference (no-tie, judge is the large model): picked itself 18/23 pairs where both orders agreed; you picked it 18/30.

## High-confidence disagreements (10 pairs to review by hand)

The no-tie baseline judge picked the same model in both orders, and you picked differently. Read both answers: the judge missed something, you did, or it is taste. (A and B in a reason refer to the order that call showed.)

- q01: What is the difference between a list and a tuple in Python, and when would you use each? You: **small**, judge: **large**. Reason 1: Both answers are correct, but B adds extra details about hashability and typical methods, making it more complete while remaining clear. Reason 2: Answer A is more complete, covering additional details like typical methods and hashability conditions while remaining correct and clear.
- q15: What is the difference between asyncio and threading? You: **small**, judge: **large**. Reason 1: Answer B is factually correct while A incorrectly claims asyncio has no shared memory Reason 2: Both answers are factually correct, but Answer A covers more aspects (model, parallelism, overhead, safety, use case, API style, debugging) making it more complete while still clear.
- q17: Explain INNER, LEFT and FULL OUTER JOIN. You: **large**, judge: **small**. Reason 1: Both answers are correct and complete; B adds numeric examples and a visual that make the explanation clearer. Reason 2: Both answers are correct and cover all join types, but Answer A adds illustrative numeric examples and a visual diagram that make the concepts clearer and slightly more complete.
- q19: What is the difference between RANK, DENSE_RANK and ROW_NUMBER? You: **small**, judge: **large**. Reason 1: Both answers are correct, but A includes extra relevant details (OVER clause, partitioning) and presents the information in a clear comparative table, making it more complete. Reason 2: Both answers are correct and clear, but B adds the detail about the required OVER clause and partitioning, making it slightly more complete.
- q21: How does NULL behave in comparisons and in COUNT? You: **small**, judge: **large**. Reason 1: Both answers are factually correct, but B provides a more complete coverage, adding details on three-valued logic, logical operator propagation, and COUNT(1) alongside the core points. Reason 2: Answer A is fully correct and more complete, covering three-valued logic details, logical operator behavior, and all common COUNT variants including COUNT(1). Answer B is correct but less complete.
- q23: What is a CTE, and how does it differ from a subquery? You: **tie**, judge: **large**. Reason 1: Answer A is fully correct and more complete, covering additional aspects such as optimization and modifiability while remaining clear. Reason 2: Both answers are correct, but B includes additional relevant details (syntax example and modifiability) making it more complete while remaining clear.
- q24: Write a SQL query that finds duplicate emails in a users table. You: **tie**, judge: **large**. Reason 1: Both answers are correct and complete; answer A's bullet-point explanation and clear ordering make it marginally clearer. Reason 2: Both answers are correct and complete, but B adds a concise explanation and clear bullet points, making it slightly clearer.
- q25: Why might NOT IN return no rows when the subquery contains NULL? You: **large**, judge: **small**. Reason 1: Both answers are correct, but B adds an extra fix (coalesce) making it slightly more complete while remaining clear. Reason 2: Answer A gives a more complete explanation of the three‑valued logic (including the NOT of UNKNOWN) and lists additional mitigation options, while both are correct and clear.
- q27: What is the difference between DELETE, TRUNCATE and DROP? You: **large**, judge: **small**. Reason 1: Both answers are correct and cover the key differences, but Answer A presents the information more clearly with a concise comparison table and organized bullet points. Reason 2: Both answers are correct and cover the key differences, but B adds a concise comparison table that makes the distinctions clearer.
- q28: Write a query for a running total of sales per customer by date. You: **small**, judge: **large**. Reason 1: Both answers are correct, but Answer A is more complete, offering optional date filtering and a version that aggregates daily totals before computing the running sum, while still being clear. Reason 2: Both answers are correct, but B provides additional optional filtering and an alternative aggregation for daily totals, making it more complete while remaining clear.

## Flipped verdicts (real examples)

### q06: Write a decorator that logs how long a function takes.
- You: **large**
- Original order: **tie**. Both answers are correct, complete, and clear with no discernible advantage of one over the other.
- Swapped order: **large**. Both decorators are correct and complete; answer A is clearer with more explanation and usage details.

### q07: What is the GIL, and how does it affect CPU-bound versus I/O-bound threads?
- You: **large**
- Original order: **tie**. Both answers correctly define the GIL, accurately describe its impact on CPU‑bound and I/O‑bound threads, cover all aspects of the question, and present the information clearly; neither is superior.
- Swapped order: **large**. Both answers are factually correct, but Answer A provides more complete coverage (adds details on why the GIL matters, suggestions like multiprocessing and C extensions) while remaining clear. Answer B is correct but less detailed.


## README line

Judge agreed with me on 11/30; swapping answer order changed 15 verdicts; judging in both orders lowered agreement to 8/30.
