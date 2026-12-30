"""Recompute handoff eligibility from a trusted snapshot, without modifying state.

Python 3.9+. Use --example for a receipt snapshot. Use --judge-example for
the --judge preflight, which also checks declared roles and identity conflicts.
Add --ordered to require trusted per-assignment issuance numbers.
Add --gated with --ordered only for globally sequenced, approval-gated work.
Use integers 1 through 9007199254740991 for round, attempt and issued.
Exit 0 means the requested check passed, 1 means held, 2 means invalid input.
This tool does not authenticate actors, read artifacts, run tests or authorize deployment.
"""
import hashlib
import json
import re
import sys

FIELDS = "run round attempt owner reviewer baseline plan inputs evaluator sources after".split()
ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}")
SHA = re.compile(r"[a-f0-9]{64}")
MAX_COUNTER = 2**53 - 1


def check(ok, message):
    if not ok:
        raise ValueError(message)


def identifier(value):
    check(isinstance(value, str) and ID.fullmatch(value), "invalid identifier")


def counter(record, field):
    # Adjacent revisions can otherwise collapse during a JSON round trip.
    value = record.get(field)
    check(type(value) is int and 1 <= value <= MAX_COUNTER,
          f"{field} must be an integer from 1 to {MAX_COUNTER}")


def digest(value):
    check(isinstance(value, str) and SHA.fullmatch(value), "invalid digest")


def unique(values):
    result = {}
    for key, value in values:
        check(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def keys(obj, expected):
    check(isinstance(obj, dict) and obj.keys() == set(expected), "unexpected or missing fields")


def names(values):
    check(isinstance(values, list), "expected list")
    for value in values:
        identifier(value)
    check(len(set(values)) == len(values), "duplicate identifier")


def expand_sources(roots, lineage):
    """Before issuance, include every record that supports the supplied roots.

    Give explicit leaves empty lists. Unrelated records stay out of scope.
    """
    names(roots)
    check(isinstance(lineage, dict), "expected evidence mapping")
    active, done = set(), set()
    stack = [(source, False) for source in roots]
    while stack:
        source, leaving = stack.pop()
        if leaving:
            active.remove(source)
            done.add(source)
        elif source not in done:
            check(source not in active, "evidence cycle")
            check(source in lineage, "missing evidence record")
            parents = lineage[source]
            names(parents)
            active.add(source)
            stack.append((source, True))
            stack.extend((parent, False) for parent in parents)
    return sorted(done)


def context(job, spec, parents=None):
    """Bind the entire upstream plan even when a retry produces identical bytes."""
    counter(spec, "round")
    counter(spec, "attempt")
    parents = {} if parents is None else parents
    keys(parents, spec["after"])
    for stamp in parents.values():
        digest(stamp)
    payload = [job, spec, parents] if parents else [job, spec]
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def contexts(jobs):
    """Return fingerprints in topological order, rejecting missing parents and cycles."""
    stamps = {}
    pending = set(jobs)
    while pending:
        layer = sorted(j for j in pending if stamps.keys() >= jobs[j]["after"].keys())
        check(layer, "dependency cycle or missing parent")
        for j in layer:
            parents = {p: stamps[p] for p in jobs[j]["after"]}
            stamps[j] = context(j, jobs[j], parents)
            pending.remove(j)
    return stamps


def example():
    artifact = hashlib.sha256(b"sample").hexdigest()
    spec = dict(run="demo", round=1, attempt=1, owner="maker", reviewer="judge",
                baseline="b1", plan="p1", inputs="i1", evaluator="e1",
                sources=["observation-1"], after={})
    events = []
    for kind in ("ack", "delivery", "pass"):
        events.append(dict(job="sample", id=kind, kind=kind, context=context("sample", spec),
                           actor=spec["reviewer" if kind == "pass" else "owner"],
                           artifact=None if kind == "ack" else artifact))
    return dict(jobs={"sample": spec}, observed={"sample": artifact}, withdrawn=[], events=events)


def gated_example():
    """Two independently approved inputs followed by their concatenation."""
    payloads = {"left": b"a", "right": b"b", "join": b"ab"}
    observed = {j: hashlib.sha256(raw).hexdigest() for j, raw in payloads.items()}
    jobs = {}
    for job, owner in zip(payloads, ("maker", "partner", "editor")):
        parents = {p: observed[p] for p in ("left", "right")} if job == "join" else {}
        jobs[job] = dict(run="demo", round=1, attempt=1, owner=owner, reviewer="judge",
                         baseline="b1", plan="p1", inputs="i1", evaluator="e1",
                         sources=["observation-1"], after=parents)
    stamps = contexts(jobs)
    events = []
    for group in (("left", "right"), ("join",)):
        for kind in ("ack", "delivery", "pass"):
            for job in group:
                actor = jobs[job]["reviewer" if kind == "pass" else "owner"]
                events.append(dict(job=job, id=kind, kind=kind, actor=actor,
                                   context=stamps[job], issued=10 * (len(events) + 1),
                                   artifact=None if kind == "ack" else observed[job]))
    return dict(jobs=jobs, observed=observed, withdrawn=[], events=events)


def evaluate(data, *, ordered=False, gated=False):
    check(not gated or ordered, "--gated requires --ordered")
    keys(data, ("jobs", "observed", "withdrawn", "events"))
    jobs, observed = data["jobs"], data["observed"]
    check(isinstance(jobs, dict) and 1 <= len(jobs) <= 256, "expected 1 to 256 jobs")
    keys(observed, jobs)
    names(data["withdrawn"])
    withdrawn = set(data["withdrawn"])
    reasons = {j: set() for j in jobs}
    for job, spec in jobs.items():
        identifier(job)
        keys(spec, FIELDS)
        for key in ("run", "owner", "reviewer", "baseline", "plan", "inputs", "evaluator"):
            identifier(spec[key])
        check(spec["owner"] != spec["reviewer"], "reviewer cannot own the work")
        names(spec["sources"])
        if withdrawn.intersection(spec["sources"]):
            reasons[job].add("withdrawn")
        if observed[job] is None:
            reasons[job].add("missing-artifact")
        else:
            digest(observed[job])
        check(isinstance(spec["after"], dict), "expected upstream job to digest mapping")
        for parent, expected in spec["after"].items():
            check(parent in jobs, "unknown dependency")
            digest(expected)
            if observed[parent] != expected:
                reasons[job].add("upstream-changed")

    stamps = contexts(jobs)  # Validates all round and attempt counters before matching events.
    seen, kinds, ignored = {}, {j: set() for j in jobs}, 0
    event_fields = {"job", "context", "actor", "id", "kind", "artifact"}
    if ordered:
        event_fields.add("issued")
        positions = {}
        earliest = {j: {} for j in jobs}
    check(isinstance(data["events"], list), "expected event list")
    for e in data["events"]:
        keys(e, event_fields)
        if ordered:
            counter(e, "issued")
        for key in ("job", "actor", "id"):
            identifier(e[key])
        j, kind = e["job"], e["kind"]
        digest(e["context"])
        check(kind in ("ack", "delivery", "pass", "fail"), "unknown event")
        if kind == "ack":
            check(e["artifact"] is None, "ack cannot attest an artifact")
        else:
            digest(e["artifact"])
        if e["context"] != stamps.get(j):
            ignored += 1
            continue
        expected = jobs[j]["reviewer" if kind in ("pass", "fail") else "owner"]
        if e["actor"] != expected:
            ignored += 1
            continue
        key = (j, e["context"], e["id"])
        if seen.setdefault(key, e) != e:
            reasons[j].add("id-conflict")
        if ordered:
            # Only current, correctly attributed events reach this point.
            seq = e["issued"]
            # In gated mode the sequence is global. Mark every participant
            # before propagating holds, independent of receipt arrival order.
            slot = seq if gated else (j, seq)
            previous = positions.setdefault(slot, key)
            if previous != key:
                reasons[previous[0]].add("issuance-conflict")
                reasons[j].add("issuance-conflict")
            first = earliest[j]
            first[kind] = min(first.get(kind, seq), seq)
        if kind != "ack" and e["artifact"] != observed[j]:
            reasons[j].add("artifact-changed")
        if kind == "fail":
            reasons[j].add("failed-review")
        kinds[j].add(kind)

    for j in stamps:
        if ordered:
            first = earliest[j]
            for left, right in (("ack", "delivery"), ("delivery", "pass")):
                if left in first and right in first and first[left] >= first[right]:
                    reasons[j].add("issuance-order")
            if gated and "ack" in first:
                for parent in jobs[j]["after"]:
                    approval = earliest[parent].get("pass")
                    if approval is not None and approval >= first["ack"]:
                        reasons[j].add("premature-start")
        if any(reasons[p] for p in jobs[j]["after"]):
            reasons[j].add("upstream-held")
        for required in {"ack", "delivery", "pass"} - kinds[j]:
            reasons[j].add("missing-" + required)
    return dict(supported=sorted(j for j in jobs if not reasons[j]),
                held={j: sorted(why) for j, why in reasons.items() if why},
                ignored=ignored)


def judge_example():
    return dict(snapshot=example(), judge="final", proposers=["lead"],
                challengers=["critic"], contributors=[],
                principals=dict(maker="p1", judge="p2", final="p3", lead="p4", critic="p5"))


def judge_eligibility(data, *, ordered=False, gated=False):
    """Check a proposed final judge against one trusted evaluation roster."""
    roles = ("proposers", "challengers", "contributors")
    keys(data, ("snapshot", "principals", "judge", *roles))
    roster, judge = data["principals"], data["judge"]
    identifier(judge)
    check(isinstance(roster, dict), "invalid principal map")
    for seat, principal in roster.items():
        identifier(seat)
        identifier(principal)

    excluded = set()
    for role in roles:
        names(data[role])
        excluded.update(data[role])

    reasons = set()
    if evaluate(data["snapshot"], ordered=ordered, gated=gated)["held"]:
        reasons.add("handoff-held")
    required = {judge}
    for job in data["snapshot"]["jobs"].values():
        owner, reviewer = job["owner"], job["reviewer"]
        excluded.add(owner)
        required.add(reviewer)
        if owner in roster and roster[owner] == roster.get(reviewer):
            reasons.add("self-review")
    if not (required | excluded) <= roster.keys():
        reasons.add("identity-missing")
    # Values are opaque principal IDs, never another seat to resolve.
    if judge in excluded or (judge in roster and any(
            roster[judge] == roster.get(seat) for seat in excluded)):
        reasons.add("judge-conflict")
    return dict(eligible=not reasons, reasons=sorted(reasons))


def main():
    args = sys.argv[1:]
    ordered = "--ordered" in args
    if ordered:
        args.remove("--ordered")
    gated = "--gated" in args
    if gated:
        if not ordered:
            print("--gated requires --ordered", file=sys.stderr)
            return 2
        args.remove("--gated")
    if args in (["--example"], ["--judge-example"]):
        if gated:
            sample = gated_example()
            if args == ["--judge-example"]:
                sample = dict(judge_example(), snapshot=sample)
                sample["principals"].update(partner="p6", editor="p7")
        else:
            sample = example() if args == ["--example"] else judge_example()
        if ordered and not gated:
            snapshot = sample.get("snapshot", sample)
            for seq, event in enumerate(snapshot["events"], start=1):
                event["issued"] = seq
        print(json.dumps(sample, indent=2))
        return 0
    try:
        nomination = args == ["--judge"]
        check(not args or nomination, "expected a snapshot or --judge with a roster")
        raw = sys.stdin.buffer.read(2_000_001)
        check(len(raw) <= 2_000_000, "snapshot exceeds 2 MB")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
        checker = judge_eligibility if nomination else evaluate
        result = checker(data, ordered=ordered, gated=gated)
    except (ValueError, TypeError, RecursionError) as error:
        print("Invalid snapshot:", error, file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return int(not result["eligible"]) if nomination else int(bool(result["held"]))


if __name__ == "__main__":
    sys.exit(main())
