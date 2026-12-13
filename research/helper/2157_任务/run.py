# 2157: 2151 11 branch reason codes -> 2153 template notes enum + validation; 26-case dry fill. No fetch.
FIELDS=["date","leg","day_kind","heartbeat_evidence","issued","precheck_fail","attempts","filled","not_issued","executable_rate","fill_rate","cum_issued","cum_attempts","cum_executable_success","cum_fill_success","stop_check_executable","stop_check_fill","zero_days","missing_days","slippage_p95","notes"]
# branch: (reason_code, terminal_2147, terminal_2144, rate_hit, day_kind)
# F3c in 2151 reason is "—"; FILLED_CLEAN is a new enum label for that empty slot, pending ratification (unverified).
ENUM={
 "G0":("GATE_CLOSED",None,"NOT_ISSUED","none","NORMAL"),
 "F0a":("ZERO_DAY_EVIDENCED","A","A(day)","none","A"),
 "F0b":("NO_SIGNAL_NO_EVIDENCE","C1","C1(day)","none","C1"),
 "F1":("ISSUED_UNKNOWN","C1","C1(day)","none","C1"),
 "F2":("PRECHECK_PROVEN","B","PRECHECK_FAIL","executable","B"),
 "F3a":("SLIP_SAMPLE_MISSING","C2b_slip_only","FILLED","slip_only","NORMAL"),
 "F3b":("WARN_ONLY","VALID_WARN","FILLED","none","NORMAL"),
 "F3c":("FILLED_CLEAN","VALID","FILLED","none","NORMAL"),
 "F4":("MARKET_UNFILLED","GENUINE_UNFILLED","ATTEMPT_UNFILLED","fill","NORMAL"),
 "F5":("RECORDER_C2B","C2b","ATTEMPT_UNFILLED","fill","C2b"),
 "F6":("RECORDER_C2A","C2a","PRECHECK_FAIL","executable","C2a"),
}
checks=[]
def chk(n,c): checks.append((n,bool(c))); print(f"CHECK {n} {'PASS' if c else 'FAIL'}")

def parse_notes(s):
    d={}
    for part in s.split(";"):
        if not part: continue
        k,v=part.split("=",1)
        if k in d: raise ValueError("double_key:"+k)  # double-count guard
        d[k]=v
    return d

def validate(row):
    errs=[]
    if list(row.keys())!=FIELDS: errs.append("fields")
    try: n=parse_notes(row["notes"])
    except Exception as e: return [str(e)]
    if set(n)!={"branch","reason","rate_hit"}: errs.append("notes_keys")
    b=n.get("branch")
    if b not in ENUM: return errs+["branch_unknown"]
    code,t47,t44,rh,dk=ENUM[b]
    if n.get("reason")!=code: errs.append("reason_mismatch")
    if n.get("rate_hit")!=rh: errs.append("rate_hit_mismatch")
    if row["day_kind"]!=dk: errs.append("day_kind_mismatch")
    iss,pre,att,fil=row["issued"],row["precheck_fail"],row["attempts"],row["filled"]
    if b in ("F0b","F1"):
        if iss is not None: errs.append("C1_issued_must_null")
    elif b=="F0a":
        if not (iss==0 and row["heartbeat_evidence"] and row["zero_days"]==1): errs.append("A_evidence")
    elif b=="G0":
        if not (iss==0 and row["not_issued"]==1): errs.append("G0_not_issued")
    else:
        if iss!=pre+att: errs.append("issued!=precheck+attempts")
    if fil>att: errs.append("filled>attempts")
    if t44=="FILLED" and fil!=1: errs.append("FILLED_needs_filled1")
    if t44=="ATTEMPT_UNFILLED" and not (att==1 and fil==0): errs.append("unfilled_shape")
    if t44=="PRECHECK_FAIL" and not (pre==1 and att==0): errs.append("precheck_shape")
    if b=="F3a" and row["slippage_p95"] is not None: errs.append("slip_only_p95_must_NA")
    # rates NA never 0% on 0/0
    er = None if not iss else att/iss
    fr = None if att==0 else fil/att
    if row["executable_rate"]!=er or row["fill_rate"]!=fr: errs.append("rate_value")
    return errs

def make(branch):
    code,t47,t44,rh,dk=ENUM[branch]
    iss,pre,att,fil,zero,miss,notiss=1,0,0,0,0,0,0
    if branch=="F0a": iss,zero=0,1
    elif branch in ("F0b","F1"): iss,miss=None,1
    elif branch=="G0": iss,notiss=0,1
    elif t44=="PRECHECK_FAIL": pre=1
    elif t44=="ATTEMPT_UNFILLED": att=1
    elif t44=="FILLED": att,fil=1,1
    row=dict(zip(FIELDS,[None]*21))
    row.update(date="2026-12-14",leg="DRY",day_kind=dk,heartbeat_evidence=(branch=="F0a"),
      issued=iss,precheck_fail=pre,attempts=att,filled=fil,not_issued=notiss,
      executable_rate=(None if not iss else att/iss),fill_rate=(None if att==0 else fil/att),
      cum_issued=iss or 0,cum_attempts=att,cum_executable_success=att,cum_fill_success=fil,
      stop_check_executable="未达里程碑",stop_check_fill="未达里程碑",
      zero_days=zero,missing_days=miss,slippage_p95=None,
      notes=f"branch={branch};reason={code};rate_hit={rh}")
    return row

# 26 cases matching 2151 distribution: A1 B5 C1 3 C2a5 C2b5 slip4 GENUINE1 VALID1 VALID_WARN1
plan=[("F0a",1),("F2",5),("F0b",1),("F1",2),("F6",5),("F5",5),("F3a",4),("F4",1),("F3c",1),("F3b",1)]
rows=[]
for b,k in plan:
    for i in range(k): rows.append((b,make(b)))
for b,r in rows: print(f"CASE branch={b} notes={r['notes']} day_kind={r['day_kind']} issued={r['issued']} pre={r['precheck_fail']} att={r['attempts']} filled={r['filled']}")
for b in ENUM: print(f"ENUM {b} {ENUM[b]}")

chk("fields_21_unchanged",len(FIELDS)==21 and FIELDS[-1]=="notes")
chk("enum_11_branches",len(ENUM)==11)
chk("reason_codes_unique",len({v[0] for v in ENUM.values()})==11)
chk("cases_26",len(rows)==26)
chk("all_26_validate",all(validate(r)==[] for _,r in rows))
from collections import Counter
c47=Counter(ENUM[b][1] for b,_ in rows); c44=Counter(ENUM[b][2] for b,_ in rows)
print("DIST2147",dict(c47)); print("DIST2144",dict(c44))
chk("dist2147_matches_2151",dict(c47)=={"A":1,"B":5,"C1":3,"C2a":5,"C2b":5,"C2b_slip_only":4,"GENUINE_UNFILLED":1,"VALID":1,"VALID_WARN":1})
chk("dist2144_matches_2151",dict(c44)=={"A(day)":1,"PRECHECK_FAIL":10,"C1(day)":3,"ATTEMPT_UNFILLED":6,"FILLED":6})
chk("partition_no_double_no_漏",sum(c47.values())==26 and sum(c44.values())==26)
agg=dict(issued=sum(r["issued"] or 0 for _,r in rows),precheck=sum(r["precheck_fail"] for _,r in rows),
 attempts=sum(r["attempts"] for _,r in rows),filled=sum(r["filled"] for _,r in rows),
 missing_days=sum(r["missing_days"] for _,r in rows),zero_days=sum(r["zero_days"] for _,r in rows),
 slip_missing=sum(1 for b,_ in rows if b=="F3a"))
print("LEDGER_AGG",agg)
chk("ledger_matches_2151",agg=={"issued":22,"precheck":10,"attempts":12,"filled":6,"missing_days":3,"zero_days":1,"slip_missing":4})
chk("issued_eq_precheck_plus_attempts",agg["issued"]==agg["precheck"]+agg["attempts"])
chk("branches_covered_except_G0",{b for b,_ in rows}==set(ENUM)-{"G0"})
chk("G0_probe_validates_not_counted",validate(make("G0"))==[] and "G0" not in [b for b,_ in rows])
# negative tests
def neg(mut):
    r=make("F2"); mut(r); return validate(r)!=[]
chk("neg_unknown_branch",neg(lambda r:r.update(notes="branch=F9;reason=X;rate_hit=none")))
chk("neg_reason_mismatch",neg(lambda r:r.update(notes="branch=F2;reason=RECORDER_C2A;rate_hit=executable")))
chk("neg_rate_hit_mismatch",neg(lambda r:r.update(notes="branch=F2;reason=PRECHECK_PROVEN;rate_hit=fill")))
chk("neg_double_branch",neg(lambda r:r.update(notes="branch=F2;branch=F6;reason=PRECHECK_PROVEN;rate_hit=executable")))
chk("neg_missing_notes_keys",neg(lambda r:r.update(notes="branch=F2")))
chk("neg_day_kind_mismatch",neg(lambda r:r.update(day_kind="C2a")))  # B vs C2a same terminal, must not mix
r=make("F3a"); r["slippage_p95"]=0.001; chk("neg_slip_only_with_p95",validate(r)!=[])
r=make("F1"); r["issued"]=1; chk("neg_C1_invented_denominator",validate(r)!=[])
p=sum(c for _,c in checks); print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p}")
print("VERDICT 2151_11branch_codes_in_2153_notes_enum 26cases_filled_template no_double_no_漏 dry_run_only no_fetch no_pass_claim")
