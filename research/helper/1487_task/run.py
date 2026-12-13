#!/usr/bin/env python3
"""1487 12-14 three-ledger audit false-positive boundary dry-run; synthetic only.
Reuses audit()/make()/baseline() logic verbatim from 1482_run.py (source noted);
legal scenarios must not false-positive. No real fetch, no orders.
real_fetch=0 pick_n=0 orders=0; real logs unverified."""
import copy, hashlib, json

LEDGERS = ("pick", "paper", "audit")

# --- verbatim logic from 1482_run.py ---
def h(entry):
    core = {k: entry[k] for k in ("ledger","seq","event_id","idem","ref","payload","prev_hash")}
    return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:16]

def make(ledger, seq, event_id, ref, payload, prev_hash):
    e = {"ledger":ledger,"seq":seq,"event_id":event_id,"idem":f"idem-{event_id}",
         "ref":ref,"payload":payload,"prev_hash":prev_hash}
    e["hash"] = h(e)
    return e

def baseline():
    logs = {}
    specs = [
        ("pick",1,"p1",None,"pick:A"), ("pick",2,"p2",["pick",1],"pick:B"),
        ("pick",3,"p3",["pick",2],"pick:C"),
        ("paper",1,"t1",["pick",1],"paper:A"), ("paper",2,"t2",["paper",1],"paper:B"),
        ("audit",1,"a1",["paper",2],"audit:A"), ("audit",2,"a2",["audit",1],"audit:B"),
    ]
    prev = {L:"GENESIS" for L in LEDGERS}
    for L,seq,eid,ref,pay in specs:
        e = make(L,seq,eid,ref,pay,prev[L]); prev[L]=e["hash"]
        logs.setdefault(L,[]).append(e)
    return logs

def audit(logs):
    """1482 audit rules, unchanged: seq/ref/hash/event+idem uniqueness."""
    v=set(); seen_event={}; seen_idem={}
    index={(L,e["seq"]) for L in logs for e in logs[L]}
    for L,entries in logs.items():
        if L not in LEDGERS: v.add("unknown_ledger")
        seqs=[e["seq"] for e in entries]
        if len(seqs)!=len(set(seqs)): v.add("seq_dup")
        if seqs!=sorted(seqs): v.add("seq_out_of_order")
        if seqs and seqs[0]!=1: v.add("seq_start_not_1")
        if sorted(set(seqs))!=list(range(1,len(set(seqs))+1)): v.add("seq_gap")
        prev="GENESIS"
        for e in entries:
            if e["prev_hash"]!=prev: v.add("hash_chain_break")
            if e["hash"]!=h(e): v.add("hash_mismatch")
            prev=e["hash"]
            if e["event_id"] in seen_event: v.add("duplicate_append_event")
            if e["idem"] in seen_idem: v.add("duplicate_append_idem")
            seen_event[e["event_id"]]=L; seen_idem[e["idem"]]=L
            ref=e["ref"]
            if ref is not None:
                rl,rs=ref
                if rl not in LEDGERS: v.add("ref_unknown_ledger")
                elif (rl,rs) not in index: v.add("ref_dangling")
                if rl==L and rs==e["seq"]: v.add("ref_self")
                if rl==L and rs>e["seq"]: v.add("ref_forward")
    return v

# --- helpers for legal appends ---
def append(logs, ledger, event_id, ref, payload, idem=None):
    entries = logs.setdefault(ledger, [])
    seq = (entries[-1]["seq"] + 1) if entries else 1
    prev = entries[-1]["hash"] if entries else "GENESIS"
    e = make(ledger, seq, event_id, ref, payload, prev)
    if idem is not None:
        e["idem"] = idem; e["hash"] = h(e)
    entries.append(e)
    return e

def try_append_idem(logs, ledger, event_id, ref, payload, idem):
    """Idempotent append: blocked (not written) if idem already present."""
    seen = {e["idem"] for entries in logs.values() for e in entries}
    if idem in seen:
        return 0  # blocked, state unchanged
    append(logs, ledger, event_id, ref, payload, idem=idem)
    return 1

def readonly_replay(logs):
    """Read-only replay: walk all entries, return count, mutate nothing."""
    return sum(1 for entries in logs.values() for _ in entries)

# --- core legal scenarios: each returns (logs, note) ; expect violations == empty ---
def legal_scenarios():
    def l01():  # late append, new seq, ref points to old entry
        logs = baseline(); append(logs, "pick", "p4", ["pick",1], "pick:D-late")
        append(logs, "paper", "t3", ["pick",4], "paper:C"); return logs, "pick4 ref pick1"
    def l02():  # one ledger empty
        logs = baseline(); logs["audit"] = []; return logs, "audit=0 entries"
    def l03():  # all ledgers empty
        return {L: [] for L in LEDGERS}, "all 0 entries"
    def l04():  # read-only replay twice, no mutation
        logs = baseline(); before = copy.deepcopy(logs)
        n1, n2 = readonly_replay(logs), readonly_replay(logs)
        assert logs == before and n1 == n2 == 7
        return logs, f"replayed={n1}+{n2} unchanged=1"
    def l05():  # idempotent retry blocked, not appended
        logs = baseline()
        wrote = try_append_idem(logs, "paper", "t2", ["paper",1], "paper:B", "idem-t2")
        assert wrote == 0 and len(logs["paper"]) == 2
        return logs, "retry_blocked=1 appended=0"
    def l06():  # late but seq-continuous cross-ledger refs to old entries
        logs = baseline()
        append(logs, "audit", "a3", ["pick",1], "audit:C-late-cross")
        append(logs, "paper", "t3", ["audit",1], "paper:C-late-cross")
        return logs, "audit3->pick1 paper3->audit1"
    def l07():  # append annotation: late marker in payload, structure legal
        logs = baseline(); append(logs, "pick", "p4", ["pick",3], "pick:D|late=1|reason=retry_window")
        return logs, "payload late marker"
    def l08():  # first entry after empty ledger (late start, seq=1)
        logs = baseline(); logs["audit"] = []
        append(logs, "audit", "a1", ["paper",2], "audit:A-late-start")
        return logs, "audit empty->seq1 ref paper2"
    def l09():  # same payload, distinct event/idem (legit repeat trade)
        logs = baseline(); append(logs, "paper", "t3", ["paper",2], "paper:B")
        return logs, "payload dup, event distinct"
    def l10():  # compensating/correction entry, new event, ref old
        logs = baseline()
        append(logs, "pick", "p4", ["pick",2], "pick:correction-of-p2")
        append(logs, "paper", "t3", ["pick",4], "paper:C")
        return logs, "correction entry ref pick2"
    def l11():  # replay recorded as marker with new event_id
        logs = baseline(); append(logs, "audit", "a3", ["paper",2], "audit:replay-of-paper2")
        return logs, "replay marker new event"
    def l12():  # standalone late entry, ref=None
        logs = baseline(); append(logs, "audit", "a3", None, "audit:standalone-late")
        return logs, "ref=None"
    def l13():  # missing ledger key == empty ledger
        logs = baseline(); del logs["audit"]; return logs, "audit key absent"
    def l14():  # multiple idempotent retries, all blocked
        logs = baseline(); blocked = 0
        for _ in range(3):
            blocked += 1 - try_append_idem(logs, "paper", "t2", ["paper",1], "paper:B", "idem-t2")
        assert blocked == 3 and len(logs["paper"]) == 2
        return logs, "retries_blocked=3 appended=0"
    return [
        ("L01_late_append_new_seq_ref_old", l01),
        ("L02_empty_one_ledger", l02),
        ("L03_empty_all_ledgers", l03),
        ("L04_readonly_replay", l04),
        ("L05_idempotent_retry_blocked", l05),
        ("L06_late_seq_continuous_cross_ref", l06),
        ("L07_late_marker_payload", l07),
        ("L08_first_entry_after_empty", l08),
        ("L09_dup_payload_distinct_event", l09),
        ("L10_correction_entry", l10),
        ("L11_replay_marker_new_event", l11),
        ("L12_standalone_ref_none", l12),
        ("L13_missing_ledger_key", l13),
        ("L14_multi_retry_blocked", l14),
    ]

# --- boundary probes: legal ONLY under alternative semantics (unverified);
#     flagged here = false-positive boundary to register, rules NOT changed ---
def boundary_probes():
    def b01():  # seq reserved at event time, written late: physical order 1,3,2
        logs = baseline()
        pick = logs["pick"]  # chain in physical append order: 3 after 1, 2 after 3
        e3 = make("pick", 3, "p3", ["pick",2], "pick:C", pick[0]["hash"])
        e2 = make("pick", 2, "p2", ["pick",1], "pick:B", e3["hash"])
        logs["pick"] = [pick[0], e3, e2]
        return logs, "reserved-seq late write, physical 1,3,2"
    def b02():  # rotated/archived ledger segment starting at seq101
        logs = baseline()
        e1 = make("audit", 101, "a101", None, "audit:rotated", "GENESIS")
        e2 = make("audit", 102, "a102", ["audit",101], "audit:rotated2", e1["hash"])
        logs["audit"] = [e1, e2]
        return logs, "rotation segment seq101-102"
    def b03():  # retry attempt itself logged, same idem, new event_id
        logs = baseline()
        append(logs, "paper", "t2-retry1", ["paper",1], "paper:B|attempt=2", idem="idem-t2")
        return logs, "attempt logged same idem"
    def b04():  # GENESIS sentinel entry seq0 in otherwise empty ledger
        logs = baseline()
        logs["audit"] = [make("audit", 0, "a0", None, "GENESIS", "GENESIS")]
        return logs, "sentinel seq0"
    return [
        ("B01_reserved_seq_late_write", b01),
        ("B02_rotated_segment_seq101", b02),
        ("B03_retry_attempt_logged_same_idem", b03),
        ("B04_genesis_sentinel_seq0", b04),
    ]

base = baseline(); base_v = audit(base)
print(f"BASELINE1487 entries={sum(len(x) for x in base.values())} violations={sorted(base_v)} ok={int(not base_v)}")
legal_fp_scenarios = 0; legal_fp_codes = 0; legal_n = 0
for name, fn in legal_scenarios():
    logs, note = fn(); v = audit(logs); legal_n += 1
    fp = int(bool(v)); legal_fp_scenarios += fp; legal_fp_codes += len(v)
    print(f"LEGAL1487 {name} entries={sum(len(x) for x in logs.values())} violations={','.join(sorted(v)) or '-'} false_positive={fp} note={note}")
boundary_flagged = 0; boundary_n = 0
for name, fn in boundary_probes():
    logs, note = fn(); v = audit(logs); boundary_n += 1
    flagged = int(bool(v)); boundary_flagged += flagged
    print(f"BOUNDARY1487 {name} entries={sum(len(x) for x in logs.values())} violations={','.join(sorted(v)) or '-'} flagged={flagged} note={note} semantics=unverified")
print(f"SUMMARY1487 baseline_ok={int(not base_v)} legal_scenarios={legal_n} legal_false_positive_scenarios={legal_fp_scenarios} legal_false_positive_codes={legal_fp_codes} boundary_probes={boundary_n} boundary_flagged={boundary_flagged} real_fetch=0 pick_n=0 orders=0")
print("NOTE1487 dry-run synthetic only; audit rules reused unchanged from 1482; boundary probes legal only under unverified alternative semantics, registered not fixed; no real 12-14 logs fetched, real-log integrity unverified, no pass candidate.")
