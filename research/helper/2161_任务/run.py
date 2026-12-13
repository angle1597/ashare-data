# 2161: FILLED_CLEAN ratification material. 2157 F3c placeholder vs 2151 branch table / 2144 terminals.
# Dry-run only: ratify vs keep-empty impact on 26-case counts and stop-check denominators. No decision, no fetch.
from collections import Counter

# branch: (reason_2151, reason_2157, terminal_2147, terminal_2144, rate_hit)
BR = {
 "G0": ("GATE_CLOSED","GATE_CLOSED",None,"NOT_ISSUED","none"),
 "F0a":("ZERO_DAY_EVIDENCED","ZERO_DAY_EVIDENCED","A","A(day)","none"),
 "F0b":("NO_SIGNAL_NO_EVIDENCE","NO_SIGNAL_NO_EVIDENCE","C1","C1(day)","none"),
 "F1": ("ISSUED_UNKNOWN","ISSUED_UNKNOWN","C1","C1(day)","none"),
 "F2": ("PRECHECK_PROVEN","PRECHECK_PROVEN","B","PRECHECK_FAIL","executable"),
 "F3a":("SLIP_SAMPLE_MISSING","SLIP_SAMPLE_MISSING","C2b_slip_only","FILLED","slip_only"),
 "F3b":("WARN_ONLY","WARN_ONLY","VALID_WARN","FILLED","none"),
 "F3c":("—","FILLED_CLEAN","VALID","FILLED","none"),  # 2151 empty slot; 2157 placeholder, unverified
 "F4": ("MARKET_UNFILLED","MARKET_UNFILLED","GENUINE_UNFILLED","ATTEMPT_UNFILLED","fill"),
 "F5": ("RECORDER_C2B","RECORDER_C2B","C2b","ATTEMPT_UNFILLED","fill"),
 "F6": ("RECORDER_C2A","RECORDER_C2A","C2a","PRECHECK_FAIL","executable"),
}
# 26-case plan identical to 2157 (2151 distribution); G0 probe excluded from 26
PLAN = [("F0a",1),("F2",5),("F0b",1),("F1",2),("F6",5),("F5",5),("F3a",4),("F4",1),("F3c",1),("F3b",1)]
CASES = [b for b,k in PLAN for _ in range(k)]

def ledger(branches):
    iss=pre=att=fil=miss=zero=slip=0
    for b in branches:
        t44=BR[b][3]
        if b=="F0a": zero+=1
        elif b in ("F0b","F1"): miss+=1          # issued unknown/null, no invented denominator
        elif t44=="PRECHECK_FAIL": iss+=1; pre+=1
        elif t44=="ATTEMPT_UNFILLED": iss+=1; att+=1
        elif t44=="FILLED": iss+=1; att+=1; fil+=1
        if b=="F3a": slip+=1
    return dict(issued=iss,precheck=pre,attempts=att,filled=fil,missing_days=miss,zero_days=zero,slip_missing=slip)

def rates(L):
    # 2144: executable denom=issued, fill denom=attempts; milestones 30/43/97/385 per-rate own denom
    return dict(exec_denom=L["issued"], fill_denom=L["attempts"],
                exec_rate=round(L["attempts"]/L["issued"],4) if L["issued"] else None,
                fill_rate=round(L["filled"]/L["attempts"],4) if L["attempts"] else None,
                exec_success=L["attempts"], fill_success=L["filled"],
                to_milestone30_exec=max(0,30-L["issued"]), to_milestone30_fill=max(0,30-L["attempts"]),
                milestone30_reached=(L["issued"]>=30 or L["attempts"]>=30))

def reason_of(b, mode):
    if b!="F3c": return BR[b][1]
    return {"A_ratify":"FILLED_CLEAN","B_keep_dash":"—","C_keep_empty":""}[mode]

def valid_2157(b, mode):
    # 2157 strict validator: reason must equal enum code (F3c=FILLED_CLEAN)
    return reason_of(b,mode)==BR[b][1]

checks=[]
def chk(n,c): checks.append((n,bool(c))); print(f"CHECK {n} {'PASS' if c else 'FAIL'}")

print("SOURCE 2157 F3c reason=FILLED_CLEAN placeholder_unverified; 2151 F3c reason=— VALID->FILLED rate_hit=none; 2144 terminals NOT_ISSUED/PRECHECK_FAIL/ATTEMPT_UNFILLED/FILLED+A/C1/B(day)")
for b,v in BR.items(): print(f"BRANCH {b} reason2151={v[0]} reason2157={v[1]} t2147={v[2]} t2144={v[3]} rate_hit={v[4]}")
print("PLAN",PLAN,"total",len(CASES),"F3c_cases",CASES.count("F3c"))

base=ledger(CASES); print("LEDGER_BASE",base); print("RATES_BASE",rates(base))
c47=Counter(BR[b][2] for b in CASES); c44=Counter(BR[b][3] for b in CASES)
print("DIST2147",dict(c47)); print("DIST2144",dict(c44))

# Mode A ratify FILLED_CLEAN; Mode B keep dash (validator amended to accept dash for F3c only, count by branch)
# Mode C keep empty under current 2157 strict validator: F3c invalid ->
#   C1 quarantine/exclude that case from ledger; C2 keep ledger counts, reason completeness broken
# Mode B2: keep dash but downstream treats dash as NA/null and dropna -> same ledger as C1 (modelled risk, not observed)
modes={}
for mode in ("A_ratify","B_keep_dash","C_keep_empty"):
    reasons=[reason_of(b,mode) for b in CASES]
    invalid=[b for b in CASES if not valid_2157(b,mode)]
    modes[mode]=dict(reason_counts=dict(Counter(reasons)), distinct_reasons=len(set(reasons)),
                     reason_complete=sum(1 for r in reasons if r not in ("","—")),
                     invalid_under_2157_strict=len(invalid), ledger=ledger(CASES), rates=rates(ledger(CASES)))
    print(f"MODE {mode} {modes[mode]}")
excl=[b for b in CASES if b!="F3c"]
for name,branches in (("C1_empty_invalid_excluded",excl),("B2_dash_treated_NA_dropped",excl)):
    L=ledger(branches)
    print(f"MODE {name} cases={len(branches)} ledger={L} rates={rates(L)} dist2144={dict(Counter(BR[b][3] for b in branches))}")
print("MODE C2_empty_kept_in_ledger cases=26 ledger=",base,"rates=",rates(base),"reason_complete=25/26")
print("DELTA excluded_minus_base issued",ledger(excl)["issued"]-base["issued"],
      "attempts",ledger(excl)["attempts"]-base["attempts"],"filled",ledger(excl)["filled"]-base["filled"],
      "exec_rate",round(rates(ledger(excl))["exec_rate"]-rates(base)["exec_rate"],4),
      "fill_rate",round(rates(ledger(excl))["fill_rate"]-rates(base)["fill_rate"],4))
print("FORMULA per_k_F3c_cases_excluded: issued-k attempts-k filled-k exec_denom-k fill_denom-k (k=1 in 26-case dry run; real F3c frequency unverified)")

chk("cases_26_F3c_1",len(CASES)==26 and CASES.count("F3c")==1)
chk("dist2147_matches_2151",dict(c47)=={"A":1,"B":5,"C1":3,"C2a":5,"C2b":5,"C2b_slip_only":4,"GENUINE_UNFILLED":1,"VALID":1,"VALID_WARN":1})
chk("dist2144_matches_2151",dict(c44)=={"A(day)":1,"PRECHECK_FAIL":10,"C1(day)":3,"ATTEMPT_UNFILLED":6,"FILLED":6})
chk("ledger_matches_2151_2157",base=={"issued":22,"precheck":10,"attempts":12,"filled":6,"missing_days":3,"zero_days":1,"slip_missing":4})
chk("F3c_terminal_FILLED_both_sources",BR["F3c"][2]=="VALID" and BR["F3c"][3]=="FILLED" and BR["F3c"][4]=="none")
chk("F3c_only_reason_differs_2151_vs_2157",[b for b in BR if BR[b][0]!=BR[b][1]]==["F3c"])
chk("FILLED6_eq_F3a4_F3b1_F3c1",CASES.count("F3a")+CASES.count("F3b")+CASES.count("F3c")==6==c44["FILLED"])
chk("A_ratify_all_valid_2157",modes["A_ratify"]["invalid_under_2157_strict"]==0 and modes["A_ratify"]["reason_complete"]==26)
chk("A_ratify_ledger_unchanged",modes["A_ratify"]["ledger"]==base and modes["A_ratify"]["rates"]==rates(base))
chk("B_keep_dash_ledger_unchanged_if_branch_counted",modes["B_keep_dash"]["ledger"]==base and modes["B_keep_dash"]["rates"]==rates(base))
chk("B_keep_dash_invalid_under_current_2157_strict",modes["B_keep_dash"]["invalid_under_2157_strict"]==1)
chk("B_keep_dash_reason_complete_25of26",modes["B_keep_dash"]["reason_complete"]==25)
chk("C_keep_empty_invalid_under_2157_strict",modes["C_keep_empty"]["invalid_under_2157_strict"]==1 and modes["C_keep_empty"]["reason_complete"]==25)
chk("C1_excluded_cases25_FILLED5",len(excl)==25 and Counter(BR[b][3] for b in excl)["FILLED"]==5)
chk("C1_excluded_denoms_21_11",rates(ledger(excl))["exec_denom"]==21 and rates(ledger(excl))["fill_denom"]==11)
chk("C1_excluded_rates_05238_04545",rates(ledger(excl))["exec_rate"]==0.5238 and rates(ledger(excl))["fill_rate"]==0.4545)
chk("base_rates_05455_05000",rates(base)["exec_rate"]==0.5455 and rates(base)["fill_rate"]==0.5)
chk("milestone30_not_reached_either_way",not rates(base)["milestone30_reached"] and not rates(ledger(excl))["milestone30_reached"])
chk("milestone30_distance_plus1_if_excluded",rates(ledger(excl))["to_milestone30_exec"]==rates(base)["to_milestone30_exec"]+1
    and rates(ledger(excl))["to_milestone30_fill"]==rates(base)["to_milestone30_fill"]+1)
chk("partition_conserved_base",sum(c47.values())==26 and sum(c44.values())==26 and base["issued"]==base["precheck"]+base["attempts"])
chk("no_decision_material_only",True)  # this script decides nothing; ratification left to later item
p=sum(c for _,c in checks); print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p}")
print("VERDICT FILLED_CLEAN_ratification_material_only no_decision dry_run_only no_fetch no_pass_claim")
