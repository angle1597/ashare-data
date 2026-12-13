#!/usr/bin/env python3
"""2169 formal/panic probe-v0 gap list: field diff vs 48-v2150 + first-day recordable boundary dry-run.
Sources (PAT 2026-12-14): 2164 matrix formal/panic=probe-v0, shadow48=48-v2150;
2154 probe5=signal_id/date/code/leg/terminal (identity probe, not spec);
2150 48 fields; 2159 revision 49 fields (censored) not yet in 2164 matrix.
Only list gaps, do not expand spec: unknown terminal enum / denominator / fill rules stay unverified.
"""
F48="row_kind check_month check_date ind_through leg sel126 sel252 f_act126 prev_state state w_full w_half w_nostop counted shadow_month_factor nav_leg_full nav_leg_half nav_leg_nostop nav_combo_full nav_combo_half nav_combo_nostop episode_id episode_shadow_factor verdict forgone_full forgone_half exec_executable exec_filled exec_slippage half_lot_feasible data_status notes trade_seq exit_date net_ret nav peak_nav consec_loss dd_from_peak trigger_k3 trigger_k4 trigger_k5 trigger_k6 trigger_dd10 trigger_dd15 trigger_dd20 first_trigger_any action".split()
PROBE=["signal_id","date","code","leg","terminal"]
MATRIX={"shadow48":"48-v2150","w4":"2145-v1","formal":"probe-v0","panic":"probe-v0"}
# gap dimensions: (dimension, formal, panic, in48?) status all unverified unless noted
GAPS=[
 ("signal生成规则/触发时点","未核实(09:32腿名义)","未核实(恐慌触发阈值未列)","无对应字段"),
 ("universe/ST/退市口径","未核实","未核实","无"),
 ("入场价/离场价/持有期","未核实","未核实","48逐笔有exit_date/net_ret但属62"),
 ("成本口径","未核实","未核实","48无成本字段"),
 ("filled判定/未填充处置","未核实","未核实","48有exec_filled属月检"),
 ("terminal枚举取值域","未核实","未核实","48无terminal"),
 ("判停分母/counting规则","未核实","未核实","48 counted属月检不可借"),
 ("收益/nav/回撤字段","缺","缺","48 net_ret/nav属62"),
 ("data_status/notes","缺(探针无)","缺(探针无)","48共享字段探针未含"),
 ("row_kind/spec_version行内字段","缺(版本只在账级矩阵)","缺","48有row_kind无spec_version"),
 ("回填规则(v1定版后)","未核实(2164要求明示)","未核实","不适用"),
 ("49字段修订(censored)入矩阵","矩阵仍48-v2150未更新","同左","2159已49字段,2164矩阵未跟"),
]
def validate_probe(row, leg_expect, version):
    if version!="probe-v0": return "R1_VERSION_MISMATCH"
    extra=set(row)-set(PROBE)
    if extra: return f"EXTRA_FIELD:{sorted(extra)}"
    missing=[f for f in PROBE if row.get(f) in (None,"")]
    if missing: return f"MISSING:{missing}"
    if row["leg"]!=leg_expect: return "LEG_MISMATCH"
    return "RECORDABLE_IDENTITY_ONLY"  # terminal value unchecked: enum unverified, flagged
def main():
    checks=[]
    def ck(name,cond): checks.append((name,bool(cond))); print(f"{'PASS' if cond else 'FAIL'} {name}")
    print(f"F48 n={len(F48)} probe={PROBE} matrix={MATRIX}")
    inter=sorted(set(F48)&set(PROBE)); print(f"intersection={inter} probe_only={sorted(set(PROBE)-set(F48))} f48_only_n={len(set(F48)-set(PROBE))}")
    ck("48 fields",len(F48)==48); ck("probe5",len(PROBE)==5); ck("intersection leg only",inter==["leg"])
    ck("probe_only 4",len(set(PROBE)-set(F48))==4); ck("f48_only 47",len(set(F48)-set(PROBE))==47)
    for g in GAPS: print("GAP",g)
    ck("gaps>=10",len(GAPS)>=10)
    base={"signal_id":"s1","date":"2026-12-14","code":"000001","leg":"FORMAL","terminal":"FILLED"}
    # leg code itself unverified: FORMAL/PANIC assumed labels only for dry-run, flagged
    print("NOTE leg codes FORMAL/PANIC unverified labels for dry-run only")
    cases=[
     ("formal identity recordable",validate_probe(base,"FORMAL","probe-v0"),"RECORDABLE_IDENTITY_ONLY"),
     ("panic identity recordable",validate_probe({**base,"signal_id":"s2","leg":"PANIC"},"PANIC","probe-v0"),"RECORDABLE_IDENTITY_ONLY"),
     ("return field rejected",validate_probe({**base,"net_ret":0.01},"FORMAL","probe-v0").split(":")[0],"EXTRA_FIELD"),
     ("counted denominator rejected",validate_probe({**base,"counted":1},"FORMAL","probe-v0").split(":")[0],"EXTRA_FIELD"),
     ("data_status rejected(not in probe)",validate_probe({**base,"data_status":"VERIFIED"},"FORMAL","probe-v0").split(":")[0],"EXTRA_FIELD"),
     ("missing terminal rejected",validate_probe({**base,"terminal":None},"FORMAL","probe-v0").split(":")[0],"MISSING"),
     ("missing code rejected",validate_probe({**base,"code":""},"FORMAL","probe-v0").split(":")[0],"MISSING"),
     ("leg mismatch rejected",validate_probe(base,"PANIC","probe-v0"),"LEG_MISMATCH"),
     ("premature v1 rejected",validate_probe(base,"FORMAL","formal-v1"),"R1_VERSION_MISMATCH"),
     ("unknown terminal value passes unchecked(enum gap)",validate_probe({**base,"terminal":"WHATEVER"},"FORMAL","probe-v0"),"RECORDABLE_IDENTITY_ONLY"),
    ]
    for name,got,exp in cases: print(name,got); ck(name,got==exp)
    print("BOUNDARY recordable=identity5+terminal-presence only; NOT recordable=return/nav/counted-denominator/verdict/data_status/any extra; terminal enum & leg code & denominator unverified => no judging, no denominator contribution")
    print(f"SUMMARY checks={len(checks)} pass={sum(v for _,v in checks)} fail={sum(not v for _,v in checks)}")
if __name__=="__main__": main()
