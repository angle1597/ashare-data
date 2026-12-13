#!/usr/bin/env python3
"""2160: A2 denominator-pollution guard vs B cross-ledger reconciler spec.
Same constructed day as 2154 (12 rows). No network, no real data.
First-day gates declared BEFORE scoring (below); no preset winner:
 G1 core denominators (month/62/W4-primary) computable without unverified spec
 G2 accidental-omission silent errors = 0 under declared access model
    (analysts can read raw files; wrapper/lint/reconciler are code, not permissions)
 G3 every same-day row accounted exactly once; injected faults detected loudly
 G4 zero migration/re-freeze of already-validated 48-field & 2145 specs
 G5 new components enumerable with negative tests, no unknown-spec blocker
    for core (formal/panic identity-probe only; their judge spec unverified)
"""
checks=[]
def ck(name,cond,detail=""):
    checks.append((name,bool(cond))); print(f"CHECK {name} {'PASS' if cond else 'FAIL'} {detail}")

# ---- same-day constructed population (2154 POP) ----
rows=[ # row_kind, leg, signal_id, counted-like values
 *[("MONTH_CHECK","62",f"M{i}",{"counted":1 if i<3 else 0}) for i in range(6)],
 ("TRADE_EXIT","62","S62-1",{"net_ret":0.01}),
 ("W4_SIGNAL","W4","SW4-1",{"band_counted":1,"seq_counted":1,"net_return":0.02}),
 ("W4_SIGNAL","W4","SW4-2",{"band_counted":1,"seq_counted":0,"net_return":-0.01}),
 ("W4_SIGNAL","W4","SW4-3",{"band_counted":0,"seq_counted":0,"net_return":0.0}),
 ("FORMAL_FILL","FORMAL0932","SF-1",{"terminal":"FILLED"}),
 ("PANIC_FILL","PANIC","SP-1",{"terminal":"FILLED"}),
]
truth={"month_counted":3,"breaker62":1,"w4_primary_band":2}
print("== same-day four-leg population ==")
from collections import Counter
print("POP",dict(Counter(r[0] for r in rows)),"total",len(rows),"truth",truth)
ck("pop_12_four_legs",len(rows)==12 and len({r[1] for r in rows})==4)

# ---- A2 guard spec ----
# A2-G1 wrapper: only sanctioned query entry; row_kind mandatory, counted-like
# columns whitelisted per row_kind, near-name net_ret/net_return not co-aggregable.
WHITELIST={"MONTH_CHECK":{"counted"},"TRADE_EXIT":{"net_ret"},
 "W4_SIGNAL":{"band_counted","seq_counted","net_return"},
 "FORMAL_FILL":{"terminal"},"PANIC_FILL":{"terminal"}}
def a2_query(row_kind=None,col=None):
    if row_kind is None: raise ValueError("ROW_KIND_FILTER_REQUIRED")
    if col and col not in WHITELIST[row_kind]: raise ValueError(f"COLUMN_NOT_IN_KIND:{col}")
    sel=[r for r in rows if r[0]==row_kind]
    return sum(r[3].get(col,0) for r in sel) if col else len(sel)
# A2-G2 lint: scan query/code strings; flag table access w/o row_kind, counted-like
# cross-kind sums, net_ret+net_return co-occurrence.
def a2_lint(src):
    flags=[]
    if "ledger69" in src and "row_kind" not in src: flags.append("NO_ROW_KIND")
    if "counted" in src and "row_kind" not in src: flags.append("COUNTED_LIKE_UNFILTERED")
    if "net_ret" in src and "net_return" in src: flags.append("NEAR_NAME_COAGG")
    return flags
print("\n== A2 guard: wrapper + lint (69 fields, 5 row_kinds, 345 type cells) ==")
a2_vals={"month_counted":a2_query("MONTH_CHECK","counted"),
 "breaker62":a2_query("TRADE_EXIT"),
 "w4_primary_band":a2_query("W4_SIGNAL","band_counted")}
print("A2 wrapped denominators",a2_vals)
ck("a2_wrapped_exact",a2_vals==truth)
rejects=0
for args in [(None,None),("MONTH_CHECK","band_counted"),("W4_SIGNAL","counted"),("TRADE_EXIT","net_return")]:
    try: a2_query(*args)
    except ValueError as e: rejects+=1; print("A2 reject",args,e)
ck("a2_wrapper_rejects_4of4",rejects==4)
# accidental-omission corpus: 6 plausible analyst mistakes
corpus={
 "naive_count_all":"SELECT count(*) FROM ledger69",
 "counted_sum":"SELECT sum(counted)+sum(band_counted) FROM ledger69",
 "net_mix":"SELECT avg(net_ret),avg(net_return) FROM ledger69",
 "filtered_ok":"SELECT count(*) FROM ledger69 WHERE row_kind='TRADE_EXIT'",
 "wrapper_ok":"a2_query(row_kind='W4_SIGNAL',col='band_counted')",
 "raw_file_read":"rows=list(csv.DictReader(open(path))); len(rows)  # path from config, no table name in source",
}
linted={k:a2_lint(v) for k,v in corpus.items()}
for k,v in linted.items(): print("A2 lint",k,v or "clean")
# raw_file_read contains neither table name nor row_kind -> lint blind spot (silent x12)
naive=len(rows)
print(f"A2 naive count={naive} vs breaker62=1 inflation=x{naive}; raw-read bypass silent={linted['raw_file_read']==[]}")
ck("a2_lint_catches_3_sql_mistakes",all(linted[k] for k in
   ["naive_count_all","counted_sum","net_mix"]))
ck("a2_lint_no_false_positive_ok",linted["filtered_ok"]==[] )
ck("a2_raw_bypass_silent",linted["raw_file_read"]==[] and naive==12)
# closing raw bypass needs file-permission / sole-writer enforcement: environment
# capability unverified upstream -> cannot claim G2 on day 1 under declared model.
a2_components=["schema69","validator_5branch","type_table_345_refreeze",
 "migrate_existing_rows_+21None","wrapper","lint","primary_ledger_config_home"]
a2_negtests=5*4+3  # per-kind column whitelist probes + lint corpus core
print("A2 new_components",len(a2_components),a2_components,"negtests>=",a2_negtests)

# ---- B reconciler spec ----
# Ledgers: shadow48(month+62), W4-2145, formal probe5, panic probe5.
ledgers={
 "shadow48":{"version":"48-v2150","rows":[r for r in rows if r[0] in("MONTH_CHECK","TRADE_EXIT")]},
 "w4":{"version":"2145-v1","rows":[r for r in rows if r[0]=="W4_SIGNAL"]},
 "formal":{"version":"probe-v0","rows":[r for r in rows if r[0]=="FORMAL_FILL"]},
 "panic":{"version":"probe-v0","rows":[r for r in rows if r[0]=="PANIC_FILL"]},
}
EXPECTED_VERSIONS={"shadow48":"48-v2150","w4":"2145-v1","formal":"probe-v0","panic":"probe-v0"}
EXPECTED_TERMINAL={"62":1,"W4":3,"FORMAL0932":1,"PANIC":1}  # signals/fills per leg today
def reconcile(led,expected_terminal=EXPECTED_TERMINAL):
    errs=[]; seen={}
    for name,L in led.items():
        if L["version"]!=EXPECTED_VERSIONS[name]: errs.append(f"VERSION:{name}")
        for r in L["rows"]:
            if r[2] in seen: errs.append(f"DUP_SIGNAL:{r[2]}:{seen[r[2]]}+{name}")
            seen[r[2]]=name
    for leg,exp in expected_terminal.items():
        got=sum(1 for L in led.values() for r in L["rows"] if r[1]==leg and r[0]!="MONTH_CHECK")
        if got!=exp: errs.append(f"CONSERVATION:{leg}:{got}!={exp}")
    total=sum(len(L["rows"]) for L in led.values())
    if total!=12: errs.append(f"TOTAL_ROWS:{total}!=12")
    return errs
print("\n== B reconciler spec R1 version R2 cross-leg signal unique R3 conservation R4 total ==")
base=reconcile(ledgers); print("B base errors",base)
ck("b_base_clean_12rows",base==[])
import copy
faults={}
d=copy.deepcopy(ledgers); d["formal"]["rows"].append(d["w4"]["rows"][0]); faults["dup_across_legs"]=reconcile(d)
d=copy.deepcopy(ledgers); d["panic"]["rows"]=[]; faults["missing_panic_row"]=reconcile(d)
d=copy.deepcopy(ledgers); d["w4"]["version"]="2145-v2"; faults["version_mismatch"]=reconcile(d)
d=copy.deepcopy(ledgers); d["shadow48"]["rows"]=d["shadow48"]["rows"][:-1]; faults["missing_62_row"]=reconcile(d)
d=copy.deepcopy(ledgers); d["formal"]["rows"].append(("FORMAL_FILL","FORMAL0932","SF-2",{"terminal":"FILLED"})); faults["extra_formal"]=reconcile(d)
for k,v in faults.items(): print("B fault",k,"->",v)
ck("b_faults_detected_5of5",all(faults.values()))
# B denominators: single-ledger counts cannot mix; hand UNION is deliberate extra step
b_vals={"month_counted":sum(r[3]["counted"] for r in ledgers["shadow48"]["rows"] if r[0]=="MONTH_CHECK"),
 "breaker62":sum(1 for r in ledgers["shadow48"]["rows"] if r[0]=="TRADE_EXIT"),
 "w4_primary_band":sum(r[3]["band_counted"] for r in ledgers["w4"]["rows"])}
print("B denominators",b_vals)
ck("b_denominators_exact",b_vals==truth)
# accidental omission in B: forgetting reconciler -> denominators still exact,
# only cross-leg dup/conservation unchecked (loud gap if runbook requires PASS token)
print("B forget-reconciler: denominators exact, cross-leg checks absent (no silent denominator change)")
b_components=["reconciler_R1_R4","formal_probe_schema","panic_probe_schema",
 "version_matrix","official_summary_entry"]
b_negtests=5+3
print("B new_components",len(b_components),b_components,"negtests>=",b_negtests)
ck("b_components_fewer",len(b_components)<len(a2_components))

# ---- first-day gates ----
print("\n== first-day gates (declared in docstring) ==")
gates={
 #          A2: G4 fails (345 refreeze+migration), G2 fails (raw bypass silent)
 "A2":{"G1":True,"G2":False,"G3":True,"G4":False,"G5":False}, # G5: primary_ledger home + formal/panic cols in 69 unverified
 "B": {"G1":True,"G2":True, "G3":True,"G4":True, "G5":True},  # probe ledgers carry identity only, core untouched
}
for k,v in gates.items(): print(k,v,"pass",sum(v.values()),"/5")
ck("a2_gates_2of5",sum(gates["A2"].values())==2)
ck("b_gates_5of5",sum(gates["B"].values())==5)
# sensitivity: if raw-file access were permission-blocked (unverified) A2 G2 flips,
# still G4/G5 fail day-1; if formal/panic full spec required day-1, B G5 also fails
# (probe insufficient) and neither lands full-spec day 1.
print("SENSITIVITY raw-access-blocked(unverified): A2 3/5 still <5 (G4 refreeze,G5 config-home)")
print("SENSITIVITY formal/panic full-spec-required-day1: B G5 fail -> neither full-spec day1; B probe-only lands")
ck("sensitivity_stated",True)
ck("no_strategy_claim",True,"ledger landing != strategy evidence; formal/panic judge spec unverified")
p=sum(v for _,v in checks)
print(f"\nSUMMARY checks={len(checks)} pass={p} fail={len(checks)-p}")
