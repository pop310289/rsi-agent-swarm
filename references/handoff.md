# Verifying a handoff

## Running a team

Use the host's authorized dispatcher, identity controls and event log. A managed worker stays in its assigned workspace. Use the approved skill reader there if one exists. Report a missing dependency before relying on it.

For native Herdr, read `herdr --skill` in the intended installation. Confirm the authorized session and pane with `herdr pane current --current`. Check `herdr agent list` and `herdr agent get "$NAME"` against the assigned roster. Use the approved session's own command and event formats. Send a job once to a verified idle seat. For example, with variables already validated by the Lead, `herdr agent prompt "$NAME" "$BRIEF" --wait --timeout 120000` submits a brief and waits for a state change. Confirm the acknowledgment and the artifact separately. Never infer execution from a successful submission or answer a permission dialog on another person's behalf.

Keep names, paths, commands and credentials out of reusable findings. If the host has no dispatcher, perform the checks manually and label the evidence accordingly. Do not report an independent review unless one took place.

Suppose two workers implement separate options and review one another's outputs. Their handoffs can have full receipts. Neither worker is an independent final judge. Record the proposer, challenger, implementers and judge in the round notes. Keep final acceptance pending until someone outside the first three groups checks the frozen artifact against raw observations.

## Share a hard budget

Before dispatch, compute available capacity as the limit minus protected review funds, final charges and all outstanding reservations. In one transaction check capacity, claim the assignment and reserve its enforceable upper cost. If the host lacks a transaction, use one authorized coordinator with a durable ledger and no competing writers. Defer work that cannot be bounded or covered.

For example, two workers each see 10 units available and each requests 7. Separate job locks still let both start. A shared reservation leaves only 3 for the second request.

Keep an uncertain reservation through timeouts and restarts. On authoritative final accounting, replace it with the actual charge exactly once, releasing any remainder. Preserve conflicting records and reconcile them before spending the disputed balance. A retry may incur a separate charge even if it cannot duplicate the intended effect. Reserve for that attempt too. The offline checker does not manage costs.

## Recover a missing receipt

An interrupted worker may already have committed a change. First stop or fence the old writer. Reconcile the destination before issuing another write. Distinguish three identities.

| Identity | When it changes |
| --- | --- |
| Experiment | The scientific question, method, configuration or inputs change. |
| Operation | Each intended effect has its own key, scoped to the project, experiment, authorized replicate and step. Distinguish multiple effects within a step. Preserve the key on retry. |
| Attempt | Each authorized retry receives a fresh attempt ID, even if the worker stays the same. |

Before submission, persist the operation key, target and digest of the canonical request. Keep any returned receipt. A different request under an existing key is a conflict. Hold it for reconciliation. Never mint a fresh key just to bypass that conflict.

- **Confirmed committed.** Verify the target and content against the original request. Record the existing result without writing again.
- **Confirmed absent.** Check for outstanding delivery, stale reads and authorization before retrying. Reuse the operation key.
- **Unknown.** Retry only if the destination can still atomically deduplicate this exact request with its effect. Check scope and retention. Otherwise keep the action pending and report the missing evidence. Independent branches can continue.

For example, a worker appends one observation and disappears before confirming it. Seeing no reply cannot distinguish an empty log from a successful append. An operation key stored only in the planner's notes cannot protect a second append at the destination. The offline checker below cannot query or guarantee external effects.

## Optional offline check

The [Python checker](../scripts/check_handoff.py) works offline with Python 3.9 or later. From the skill directory try these commands.

```sh
python3 -IB scripts/check_handoff.py --example | python3 -IB scripts/check_handoff.py
python3 -IB scripts/check_handoff.py < snapshot.json
```

The first command should report `sample` under `supported`. The second expects a caller-supplied snapshot. No command changes shared state. Exit 0 means every handoff has supporting receipts. Exit 1 means some jobs are held. Exit 2 means the snapshot is invalid. Inspect `ignored` for stale or misdirected events.

**Trust boundary.** A trusted coordinator supplies the current assignments, independently observed file digests, complete event history, actor identities and withdrawals. Recompute digests from the actual bytes. Bind all relevant criteria to immutable revisions. The checker cannot authenticate a sender, discover omitted events, infer aliases or establish product quality. A supported handoff still needs the release checks in [the main skill](../SKILL.md).

## Check a proposed final judge

Run this optional check once receipts are ready, before relying on a final judge. Use one trusted roster for the entire evaluation. Recheck whenever a participant, identity, assignment or receipt changes.

```sh
python3 -IB scripts/check_handoff.py --judge-example | python3 -IB scripts/check_handoff.py --judge
python3 -IB scripts/check_handoff.py --judge < nomination.json
```

The example is synthetic. For a real nomination supply exactly these fields, using the identifier rules below and the same byte limit for the whole input.

| Field | Required content |
| --- | --- |
| `snapshot` | The complete ordinary snapshot described below |
| `judge` | Proposed final reviewer’s seat ID |
| `proposers`, `challengers`, `contributors` | Three lists of seat IDs, unique within each list. Include past participants and all additional implementers. An empty list asserts none. Job owners are included automatically. |
| `principals` | Map every relevant seat, including job reviewers, to an opaque identity ID from a trusted roster. Use the same value for aliases. Values are exact, case-sensitive IDs, never links to other seats. |

Exit 0 and `eligible: true` mean the declared prerequisites for review passed. The judge still has to check the raw evidence. Exit 1 lists all applicable reasons. Exit 2 means invalid input.

| Reason | Follow-up |
| --- | --- |
| `handoff-held` | Check the nested `snapshot` without `--judge`, keeping the same timing flags. Inspect the held jobs and resolve their causes. |
| `identity-missing` | Fill the missing identity from trusted records. Do not guess from seat names. |
| `self-review` | A job owner and its reviewer share an identity. Arrange a fresh review under a corrected assignment. |
| `judge-conflict` | Choose someone outside every proposal, challenge and implementation role in this evaluation. A job reviewer who took none of those roles can qualify. |

## Bind decisions to evidence

Before issuing an assignment, include the records the decision relied on, even when no file changed. Keep a separate search log for incidental matches. For each record revision list the evidence it used. Mark a confirmed primary source with an empty list. Never mark an unknown history as empty.

The optional Python helper in the checker expands these dependencies. From the skill directory this example prepares a source list for a job whose plan relied on a summary.

```python
import runpy

checker = runpy.run_path("scripts/check_handoff.py")
lineage = {
    "timings-v1": [],
    "summary-v2": ["timings-v1"],
    "config-v3": [],
    "unused-v1": [],
}
roots = ["config-v3", "summary-v2"]
expand_sources = checker["expand_sources"]
sources = expand_sources(roots, lineage)
assert sources == ["config-v3", "summary-v2", "timings-v1"]
```

Use unique ID lists and immutable revision IDs. The helper inspects only reachable records. A missing record, cycle or malformed dependency raises `ValueError`. Hold affected work until resolved. Set the assignment's `sources` to the returned list **before** computing contexts. Keep job prerequisites in `after`. The command line checks the supplied snapshot and cannot infer omitted dependencies.

Withdrawing `timings-v1` now holds that job and its downstream work. Withdrawing `unused-v1` leaves them alone. If the summary caused a test to be skipped, record the skipped alternative and its basis in the decision log. Reopen that decision on withdrawal. No job receipt can reveal work that was never assigned.

## Snapshot contract

Use `--example` for a complete synthetic input. Each snapshot covers one evaluation with 1–256 jobs and at most 2,000,000 UTF-8 bytes. Use distinct keys. Identifiers are 1–128 ASCII letters, digits, underscores, dots or hyphens, starting with a letter or digit. Digests are 64 lower-case hexadecimal characters.

**Counter compatibility.** Use JSON integers from 1 through 9007199254740991 for `round`, `attempt` and `issued`. Larger counters that older versions accepted now invalidate the snapshot. A numeric relay can merge neighboring attempts and make an old receipt look current. Validate the original bytes before any relay. A later check cannot recover discarded digits or duplicate keys.

If a host uses wider counters, keep its original records intact. For new work, allocate bounded counters at issuance and persist an exact mapping to native IDs within each run. Preserve order, scope and retries. Never truncate, wrap or renumber existing receipts. Leave incompatible history pending for native verification.

| Field | Meaning |
| --- | --- |
| `jobs` | Maps each unique job ID to a frozen assignment. Use positive integers for `round` and `attempt`. Record the run, distinct owner and reviewer, baseline, plan, inputs and evaluator revisions. |
| `sources` inside an assignment | List of required evidence IDs, unique across revisions. Include any required external dependencies. Use new IDs for corrected evidence. |
| `after` inside an assignment | Map of upstream job IDs to the exact SHA-256 digests used as inputs. Cycles invalidate the snapshot. |
| `observed` | Same keys as jobs, with current artifact digests or `null` for missing observations. |
| `withdrawn` | All withdrawn source IDs in scope, including withdrawals arriving before their sources. |
| `events` | All relevant events, including conflicting ones. Each contains job, id, actor, context, kind and artifact. Owner events are `ack` (null artifact) and `delivery`. Reviewer events are `pass` or `fail`. Delivery and review require the exact artifact digest. |

Compute event contexts once from the approved assignments in dependency order. Use the script's `contexts(jobs)` function. For a root job, hash the UTF-8 JSON array `[job_id, assignment]`. For every other job, hash `[job_id, assignment, parent_contexts]`, where the third element maps each immediate upstream ID to its context digest. Use SHA-256 hex digests, sorted object keys, no whitespace and unchanged list order.

Stamp the context at issuance. Never relabel old receipts with a new digest. If a parent changes plan or attempt and produces identical bytes, its descendants still need renewed evidence. The ordinary check compares owner and reviewer labels within each job. The coordinator must verify real identities and role history even when using `--judge`.

Incomplete, contradictory or revoked evidence holds the affected jobs and their downstream work. Preserve the event history when recomputing. Issue a new authorized attempt once a conflict has been resolved, with fresh verification and a new context. Never drop an earlier failure to make a later success pass.

## Verify issuance order

The ordinary check establishes receipt coverage only. When the host records trusted sequence numbers at issuance and requires acknowledgment before delivery, add `--ordered`. Use it on the entire input, including with `--judge`. If required evidence is missing, leave review pending. Never assign numbers from network arrival, unsynchronized clocks or an agent's account.

```sh
python3 -IB scripts/check_handoff.py --ordered --example | python3 -IB scripts/check_handoff.py --ordered
python3 -IB scripts/check_handoff.py --ordered --judge-example | python3 -IB scripts/check_handoff.py --ordered --judge
```

In this mode every event needs one additional field, `issued`, a positive integer. Sequence numbers can have gaps. Keep the original number on every retransmission. The ordinary schema rejects this extra field. For each current assignment and expected actor, the checker compares the first acknowledgment, first delivery and first approval across the owner and reviewer on a shared sequence.

- A pass numbered 30 may arrive before the delivery numbered 20 and acknowledgment numbered 10. It still passes the order check.
- A pass numbered 15 in that example precedes delivery. It triggers `issuance-order` even if a later pass arrives. Preserve the conflict and obtain fresh evidence under a new authorized attempt.
- Within one assignment, distinct event IDs using the same number trigger `issuance-conflict`. The same event ID with a changed number triggers `id-conflict`.

`--ordered` alone checks each assignment separately. The host must verify authenticity and what the reviewer actually examined. The tool does not reserve work or consult a clock.

## Require approval before dependent work starts

Add `--gated` to `--ordered` only when the host requires every parent to pass before a child acknowledges its assignment, and all jobs share one trusted sequence. If workers can start speculatively or each job has its own counter, this rule does not apply. If the rule is mandatory but the evidence is unavailable, leave review pending.

```sh
python3 -IB scripts/check_handoff.py --ordered --gated --example | python3 -IB scripts/check_handoff.py --ordered --gated
python3 -IB scripts/check_handoff.py --ordered --gated --judge-example | python3 -IB scripts/check_handoff.py --ordered --gated --judge
```

The example joins two byte strings. The assignment for `join` records both input digests in `after`. Its event context also binds both upstream assignments. The inputs pass at 50 and 60. The join acknowledges at 70. Changing its first acknowledgment to 55 holds the join with `premature-start` even if another acknowledgment arrives later. Missing approvals hold the parent and its dependents.

If distinct current events share a number, `issuance-conflict` holds every job involved. Holds propagate to dependents. Exact retransmissions count once. Only records matching the current context and expected actor participate. Inspect ignored records separately. These checks verify reported acknowledgments, not when a worker actually began computing.
