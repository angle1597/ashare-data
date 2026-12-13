#!/usr/bin/env python3
"""1482 12-14 three-ledger audit-log integrity dry-run; synthetic only, real_fetch=0.
Audits seq/ref chain breaks and duplicate appends. No real fetch, no orders."""
import copy, hashlib, json

LEDGERS = ("pick", "paper", "audit")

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
    # pick seq1-3, paper refs pick, audit refs paper/pick; ref=[ledger,seq] or None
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
    """Return set of violation codes."""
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

def rehash_chain(entries):
    prev="GENESIS"
    for e in entries:
        e["prev_hash"]=prev; e["hash"]=h(e); prev=e["hash"]

# --- mutations: each (name, mutator, expected_code) ---
def muts():
    def m_seq_gap(logs):
        logs["pick"]=[e for e in logs["pick"] if e["seq"]!=2]  # 1,3 ; also dangling refs
    def m_seq_dup(logs):
        e=copy.deepcopy(logs["pick"][1]); e["event_id"]="p2x"; e["idem"]="idem-p2x"
        logs["pick"].insert(2,e); rehash_chain(logs["pick"])
    def m_seq_order(logs):
        logs["pick"][1],logs["pick"][2]=logs["pick"][2],logs["pick"][1]
    def m_seq_start(logs):
        for e in logs["audit"]: e["seq"]+=1
        logs["audit"][1]["ref"]=["audit",2]; rehash_chain(logs["audit"])
    def m_ref_dangling(logs):
        logs["paper"][0]["ref"]=["pick",99]; rehash_chain(logs["paper"])
    def m_ref_forward(logs):
        logs["pick"][0]["ref"]=["pick",3]; rehash_chain(logs["pick"])
    def m_ref_self(logs):
        logs["pick"][1]["ref"]=["pick",2]; rehash_chain(logs["pick"])
    def m_ref_unknown(logs):
        logs["audit"][0]["ref"]=["ghost",1]; rehash_chain(logs["audit"])
    def m_dup_exact(logs):  # exact re-append at tail (retry without idem check)
        logs["paper"].append(copy.deepcopy(logs["paper"][-1]))
    def m_dup_new_seq(logs):  # same event/idem, new seq, valid hash chain
        e=make("paper",3,"t2",["paper",2],"paper:B",logs["paper"][-1]["hash"])
        logs["paper"].append(e)
    def m_dup_cross(logs):  # same event_id appended to another ledger
        e=make("audit",3,"t1",["audit",2],"audit:C",logs["audit"][-1]["hash"])
        logs["audit"].append(e)
    def m_hash_tamper(logs):
        logs["pick"][1]["payload"]="pick:TAMPERED"  # hash not recomputed
    def m_hash_chain(logs):
        logs["audit"][1]["prev_hash"]="deadbeefdeadbeef"; logs["audit"][1]["hash"]=h(logs["audit"][1])
    return [
        ("seq_gap",m_seq_gap,"seq_gap"),
        ("seq_dup",m_seq_dup,"seq_dup"),
        ("seq_out_of_order",m_seq_order,"seq_out_of_order"),
        ("seq_start_not_1",m_seq_start,"seq_start_not_1"),
        ("ref_dangling",m_ref_dangling,"ref_dangling"),
        ("ref_forward",m_ref_forward,"ref_forward"),
        ("ref_self",m_ref_self,"ref_self"),
        ("ref_unknown_ledger",m_ref_unknown,"ref_unknown_ledger"),
        ("duplicate_append_exact",m_dup_exact,"duplicate_append_event"),
        ("duplicate_append_new_seq",m_dup_new_seq,"duplicate_append_idem"),
        ("duplicate_append_cross_ledger",m_dup_cross,"duplicate_append_event"),
        ("hash_tamper",m_hash_tamper,"hash_mismatch"),
        ("hash_chain_break",m_hash_chain,"hash_chain_break"),
    ]

base=baseline()
base_v=audit(base)
total_entries=sum(len(x) for x in base.values())
print(f"BASELINE1482 ledgers={len(base)} entries={total_entries} violations={sorted(base_v)} ok={int(not base_v)}")
caught=0; trials=0
for name,fn,expected in muts():
    logs=copy.deepcopy(base); fn(logs); v=audit(logs); trials+=1
    ok = expected in v
    caught+=int(ok)
    print(f"MUT1482 {name} expected={expected} caught={int(ok)} violations={','.join(sorted(v))}")
rate=caught/trials if trials else 0
print(f"SUMMARY1482 baseline_ok={int(not base_v)} mutations_caught={caught}/{trials} detection_rate={rate:.3f} false_positive={len(base_v)} real_fetch=0 pick_n=0 orders=0")
print("NOTE1482 dry-run synthetic only; no real 12-14 logs fetched, real-log integrity unverified, no pass candidate.")
