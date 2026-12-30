# Round notes

Use the parts that change a decision. A plain note is enough. Respect an existing assignment format. Keep evidence in the authorized workspace and record only the identifiers needed to retrieve it.

## Before the intervention

| Record | Include |
| --- | --- |
| Scope | Requested result, permitted actions, run, round, owner and rollback point |
| Baseline | Version, configuration, inputs by source, reproduction steps, evaluator, repetitions and spread |
| Decision | Primary metric, unit, direction, aggregation, minimum gain, hard limits and behavior to preserve |
| Evaluation | Known good and bad controls, public cases, held-out source count and who keeps them isolated |
| Confirmation | Claim ID, primary outcome, minimum useful gain, decision rule, allowed checks, checks used across runs and remaining allowance |
| Budget | Time, cost, concurrency, retry and stall limits, resources reserved for review |
| Recall | Evidence IDs and revisions, applicability, contradictions, withdrawals and work in progress |
| People | Proposer, challenger, implementers and a separate final judge |
| Reservation | Project, baseline configuration, input and evaluator revisions, method, parameters, active owner, replication reason |

For each hypothesis record a predicted range, disproof, cheapest distinguishing test, side effects and cost. Capture the original first choice, the order after recall, and any change after challenge. Record the frozen plan version before the first intervention. If the criteria must change, preserve the original result and start a separate comparison.

## Recheck a recalled claim

Before an old finding changes the plan, match its scope, input set, artifact and evaluator to the current question. A recovered link locates a record. Verify that the raw observations support the claim.

1. List the required sources, runs and variants from the frozen plan. Match observations by identity. Count a replay once only if identity and content both agree. Resolve conflicts, missing rows, unexpected substitutions and failed measurements before drawing a conclusion.
2. Convert units explicitly. Recompute the agreed statistic with its original denominator and precision. Check outputs, invariants and individual limits as well as the total. Keep a record of any demonstrated breach even if other evidence is missing.
3. Mark a supported claim reusable within scope. Reject a disproved claim. Keep insufficient evidence pending and specify what would resolve it. Never turn a missing measurement into a failed method or silently drop it from the denominator.

For example, two batches each took 100 ms. The candidate takes 40 ms and 120 ms. The total drops by 20%, yet the second batch breaks a rule that no batch may slow down. If the second time is missing instead, the first batch alone cannot establish the total.

## Choose a test batch

For each plausible combination, write down which result would change the next action. Compare the expected value of those changes after costs against one test and doing nothing. Count shared evidence once. Include setup and review in the budget. If uncertain, check whether plausible costs or outcomes reverse the choice. Never trade away permissions or hard limits.

Suppose two services independently run either of two equally likely versions. Reconcile them only if they differ. Reading one version leaves the odds of a mismatch unchanged. Reading the same source twice still leaves that question open. Reading both at the same snapshot settles it. Run the pair if that decision is worth the combined cost. When many workers are available, check likely overlaps and complementary pairs first. Leave seats idle if no useful batch fits.

## Decide when to stop testing

For a noisy outcome, define the claim before screening. One simple plan is to compare candidates on development data, lock a single candidate and its evaluator by digest, then check it once on independent data. Preserve the result even if no version qualifies. Keep hard constraints separate.

If the same claim can win on several attempts, choose a rule that covers all opportunities before seeing the results. For a fixed maximum number of valid statistical tests, one conservative option is to divide the overall false-positive allowance among them. Tighter thresholds can miss useful gains. If the assumptions or number of opportunities are unknown, label the findings exploratory.

Log each check with its claim, candidate, independent sources, rule, result and cost. Count checks across teams and restarts. Replacing a failed candidate or collecting fresh cases does not erase earlier checks. When confirmation is exhausted, report the unresolved claim and stop using additional trials as proof. Deterministic correctness checks and diagnostic work can continue within scope.

## Handoff and recovery

Copy these fields when sending a job or returning a result. Keep the expected answers in the custody of the evaluator.

```text
Assignment
  run / round / job / attempt / owner
  role / hypothesis / permitted change / dependencies
  baseline / plan version / input and evaluator revisions / exclusive output area
  pinned evidence IDs / permitted inputs / upstream artifact digests
  for writes, scoped operation ID / destination / canonical request digest
  capability / chosen skill and version / selection reason
  output and next input contracts / conversion / expected boundary result
  acceptance check / deadline / cost limit

Receipt
  run / round / job / attempt / owner / actor / event ID
  baseline / plan version / input and evaluator revisions
  status / verified progress / blockers / remaining work
  skills actually read / checks actually run / missing capabilities
  boundary input / observed output at each step / first divergence
  destination receipt / observed effect / unresolved write and retry safety
  artifact and digest / raw evidence / measurements / failures
  elapsed time / cost / remaining budget / next action
```

When resuming, match the receipt to the active assignment and the artifact to its digest. A missing acknowledgment leaves ownership uncertain. Seek evidence of the previous writer's state before attempting another assignment. Preserve obsolete receipts for diagnosis and exclude them from scoring. Reuse a verified output only when the plan, inputs and evaluator still match and no supporting evidence was withdrawn.

Treat a replay as a duplicate only when both identity and content match. Keep conflicting observations through restarts. Recompute dependent decisions when a source is withdrawn, even if the withdrawal arrived first. Resolve the conflict against original evidence before making a new assignment. The [offline checker](handoff.md) can test a trusted snapshot of these conditions.

## Verify linked tools

Before testing, state what must survive the handoff. Compare types, units, allowed ranges, precision, ordering and duplicate handling. If conversion is needed, name the adapter and verify its output against the downstream contract. Use a case that would expose a plausible mistake. Keep independent evaluation inputs separate.

For example, a producer emits distances in meters and a consumer expects centimeters. Zero yields zero with or without conversion. For a known input of 1.25 meters, require 125 centimeters at the consumer. Trace the actual values through the pair and any adapter. Both processes can exit successfully even when the consumer received 1.25. Record the first incorrect value and hold dependent decisions until rechecked.

Record the selected revision, the read receipt, the invocation and exit status, and the measured result separately. The offline receipt checker cannot validate units or detect silent data loss.

## Worked example with synthetic inputs

Suppose a dictionary returns `1` for `a`, `2` for `b` and `3` for `A`. The dictionary stays fixed during each batch. Start every batch with an empty cache. Count calls to the source dictionary. Require at least 25% fewer calls on each listed batch and an exact output sequence for every input.

These are predictions derived from the example. All rows are public.

| Input | Required output | Unchanged | Reuse previous key | Cache exact keys |
| --- | --- | ---: | ---: | ---: |
| `a a b b` | `1 1 2 2` | 4 | 2 | 2 |
| `a b a b` | `1 2 1 2` | 4 | 4 | 2 |
| `a A a A` | `1 3 1 3` | 4 | 4 | 2 |

The first batch cannot distinguish the two changes. Test the second batch first if there is time for only one diagnostic comparison. It can disprove the claim that reusing the previous key suffices. A cache that lowercases keys would need just one read on the third batch, yet fail at output position two. Keep that variant as a negative control for the evaluator.

The exact-key cache is a proposal until measured. Lock the implementation after public checks and run the same criteria on independently sourced, previously unseen batches. If no such inputs are available, report the public result and leave generalization unknown.

## Score a lead's forecasts and choices

Before dispatch, define success, the observation window, the budget and the tie rule. Save the probability for each option, the selected option and its reason. Keep a qualitative forecast qualitative. Score only predictions made before the result was available.

| Question | What to report |
| --- | --- |
| Did the choices pay off? | First-choice successes, failures, unknowns and total opportunities. Compare decisions on matched sources. Count identical choices and ties broken by policy. |
| How accurate were the probabilities? | For a binary target, use the Brier score. Average `(p - y)²` over matched predictions, with probability `p` from 0 to 1 and outcome `y` equal to 0 or 1. Lower is better. State the weighting and coverage. |
| What cannot be inferred? | A history of chosen actions measures only those actions. An untried option has no observed result. Leave it unknown. With 5 known wins and 2 missing outcomes in 10 choices, the observed evidence allows 5–7 wins. |

Two leads can pick the same failing option with probabilities 0.9 and 0.6. Both have one failed choice. Their squared errors are 0.81 and 0.36. A better forecast score alone does not show that a lead selected better experiments.

When an alternative policy would choose different work, log where the outcomes are missing. If justified and authorized, reserve a separate audit budget to run alternatives on a preselected set of fresh sources. Keep predictions frozen. Compare policies on the same measured options, report audit cost separately and group retries by source. Never give an untested option a failure label to fill the table.

### Which decisions should you replay?

For a fixed set of tasks, compare the total weight of successes under two policies. Fix each positive weight and the success rule in advance. Suppose all old outcomes are known. An identical choice counts as a tie only when the starting state and all subsequent behavior are identical and deterministic. Otherwise keep the new outcome unknown until measured.

Start with the measured difference in points (new minus old). For each unresolved task worth `w`, subtract `w` from the lower bound if the old policy succeeded, or add `w` to the upper bound if it failed. For example, a measured gain of 1, an unresolved old win worth 3 and an unresolved old loss worth 2 leave the difference between −2 and +3. A range containing zero cannot establish a strict winner.

If each replay resolves one outcome at a known cost, the narrowest range comes from the affordable combination with the greatest total unresolved weight. Compare combinations when the set is small. Choosing the cheapest cases first can leave a costly uncertainty. A narrower range can still leave the decision open. Report the range for this set separately from claims about future work.

## Comparing two ways to work

Choose one change such as showing verified failure summaries before ranking experiments. Allocate different fresh tasks to independent pairs. Within each pair use the same input, evaluator, budget and comparable workers. Give one arm the summaries and keep the other free of that information. Prevent either arm from seeing its counterpart's results before both finish.

Predeclare a useful reduction in repeated errors and limits on review misses and time. Record error counts and opportunities, cost, waiting time, integration time and missing outcomes for each arm. Include runs with no useful result. Group retries by original source. Report the paired differences and unresolved cases.

Store the proposed lesson with its scope, source references, counterexamples and a condition for withdrawal. If a later verified result contradicts it, append a withdrawal that names the old entry and the new evidence. Recheck decisions that relied on it before reuse.
