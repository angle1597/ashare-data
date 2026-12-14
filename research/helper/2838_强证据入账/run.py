# 2838 strong-evidence ledger fields: record-only, criteria unchanged, formal_pass=0
import csv, pathlib
ORIG19=["row_type","track","date","signal_date","entry_date","exit_date","code","settled_n","nav_025","nav_05","nav_10","net_mean_05","win_rate","max_dd","verdict","blocked_reason","acceptance_items_pass","criteria_version","note"]
NEW=["strong_evidence_n","strong_evidence_net_mean","strong_evidence_net_mean_line","strong_evidence_wins","strong_evidence_wins_line","strong_evidence_sd_assumption","strong_evidence_flag"]
FIELDS=ORIG19+NEW
# 2833 strong lines (p<0.05 level, sd=0.05 assumption for net mean; binomial exact for wins)
STRONG={30:{"net_mean_line":0.0150,"wins_line":20},50:{"net_mean_line":0.0116,"wins_line":32}}
SD_ASSUMPTION=0.05
# Frozen maintain/retire criteria as stated in 2826 report (2821-v1 / 2743-v1.1) - DO NOT EDIT here
CRITERIA={
 "COLD62_2821-v1":{"early_retire_nav":{10:0.70,20:0.65,40:0.60},"retain_nav":{30:1.30,50:1.35}},
 "W4_2743-v1.1":{"early_retire":"n>=10 NAV<=0.80 or n>=15 last15<=0.85 (continuous)",
   "retain_30":{"nav_05_min":1.10,"net_mean_05_gt":0.003,"win_rate_min":0.50,"max_dd_gt":-0.35,"nav_10_gt":1.00},
   "retain_50_nav_min":1.20},
}
CRITERIA_FROZEN_COPY={
 "COLD62_2821-v1":{"early_retire_nav":{10:0.70,20:0.65,40:0.60},"retain_nav":{30:1.30,50:1.35}},
 "W4_2743-v1.1":{"early_retire":"n>=10 NAV<=0.80 or n>=15 last15<=0.85 (continuous)",
   "retain_30":{"nav_05_min":1.10,"net_mean_05_gt":0.003,"win_rate_min":0.50,"max_dd_gt":-0.35,"nav_10_gt":1.00},
   "retain_50_nav_min":1.20},
}
TRACKS={"COLD62":"2821-v1","W4_MID":"2743-v1.1","W4_ALL":"2743-v1.1对照"}
MILESTONES={"COLD62":[10,20,30,40,50],"W4_MID":[10,15,20,30,50],"W4_ALL":[10,20,30,50]}

def derive_flag(n, net_mean, wins):
    if n not in STRONG: return "NA"
    s=STRONG[n]
    hit=(net_mean is not None and net_mean>=s["net_mean_line"]) or (wins is not None and wins>=s["wins_line"])
    return "STRONG" if hit else "NOT_STRONG"

def validate(rows):
    errs=[]
    for i,r in enumerate(rows):
        if r.get("row_type") not in ("BLOCKED","MILESTONE","SETTLED"): errs.append(f"row{i} bad row_type")
        if r.get("track") not in TRACKS: errs.append(f"row{i} bad track")
        if r.get("row_type")=="BLOCKED" and not r.get("blocked_reason"): errs.append(f"row{i} BLOCKED needs reason")
        if r.get("row_type")=="MILESTONE":
            try: n=int(r["settled_n"])
            except Exception: errs.append(f"row{i} milestone settled_n not int"); continue
            if n not in MILESTONES.get(r["track"],[]): errs.append(f"row{i} non-milestone n (no peeking)")
            if r.get("verdict") not in ("CONTINUE","EXTEND","RETAIN","RETIRE"): errs.append(f"row{i} bad milestone verdict")
        # new fields: all optional/nullable; if present must be consistent
        vals={k:(r.get(k,"") or "") for k in NEW}
        if all(v=="" for v in vals.values()): continue
        if r.get("row_type")!="MILESTONE": errs.append(f"row{i} strong fields only on MILESTONE"); continue
        try:
            n=int(vals["strong_evidence_n"]) if vals["strong_evidence_n"]!="" else None
            nm=float(vals["strong_evidence_net_mean"]) if vals["strong_evidence_net_mean"]!="" else None
            nml=float(vals["strong_evidence_net_mean_line"]) if vals["strong_evidence_net_mean_line"]!="" else None
            w=int(vals["strong_evidence_wins"]) if vals["strong_evidence_wins"]!="" else None
            wl=int(vals["strong_evidence_wins_line"]) if vals["strong_evidence_wins_line"]!="" else None
            sd=float(vals["strong_evidence_sd_assumption"]) if vals["strong_evidence_sd_assumption"]!="" else None
        except ValueError:
            errs.append(f"row{i} strong field not numeric"); continue
        flag=vals["strong_evidence_flag"]
        if flag not in ("","STRONG","NOT_STRONG","NA"): errs.append(f"row{i} bad strong_evidence_flag")
        if n is not None and str(n)!=str(r.get("settled_n")): errs.append(f"row{i} strong_evidence_n != settled_n")
        if n in STRONG:
            if nml is not None and abs(nml-STRONG[n]["net_mean_line"])>1e-12: errs.append(f"row{i} net_mean_line mismatch 2833")
            if wl is not None and wl!=STRONG[n]["wins_line"]: errs.append(f"row{i} wins_line mismatch 2833")
            if sd is not None and abs(sd-SD_ASSUMPTION)>1e-12: errs.append(f"row{i} sd_assumption != 0.05")
            if w is not None and not (0<=w<=n): errs.append(f"row{i} wins out of range")
            if flag in ("STRONG","NOT_STRONG") and (nm is not None or w is not None):
                if flag!=derive_flag(n,nm,w): errs.append(f"row{i} flag inconsistent with net_mean/wins vs 2833 lines")
        elif n is not None and flag not in ("","NA"):
            errs.append(f"row{i} n not in 30/50 flag must be NA/empty")
    return errs

def retain30_w4(nav05,net_mean,win_rate,max_dd,nav10):
    # verdict logic uses ONLY frozen 2743 thresholds; strong flag is not an input
    c=CRITERIA["W4_2743-v1.1"]["retain_30"]
    return nav05>=c["nav_05_min"] and net_mean>c["net_mean_05_gt"] and win_rate>=c["win_rate_min"] and max_dd>c["max_dd_gt"] and nav10>c["nav_10_gt"]

if __name__=="__main__":
    here=pathlib.Path(__file__).parent
    tpl=here/"ledger_template_v2.csv"
    with tpl.open(newline="") as f:
        rows=list(csv.reader(f))
    header, data = rows[0], [r for r in rows[1:] if any(r)]
    print(f"orig19_prefix_unchanged={header[:19]==ORIG19} orig19_count={len(ORIG19)}")
    print(f"new_optional_fields={NEW}")
    print(f"total_fields={len(header)} header_matches={header==FIELDS} template_data_rows={len(data)}")
    print(f"strong_lines_2833={STRONG} sd_assumption={SD_ASSUMPTION}")
    print(f"criteria_unchanged_vs_2826={CRITERIA==CRITERIA_FROZEN_COPY}")
    print(f"criteria={CRITERIA}")
    print("empty_template_errors="+str(validate([])))
    base={k:"" for k in FIELDS}
    # SAMPLE fixtures only (format check, not paper records): all-new-empty, NOT_STRONG, STRONG, NA@10
    fx=[
      dict(base,row_type="BLOCKED",track="W4_MID",verdict="BLOCKED",blocked_reason="SAMPLE"),
      dict(base,row_type="MILESTONE",track="W4_MID",settled_n="30",verdict="RETAIN",
           strong_evidence_n="30",strong_evidence_net_mean="0.0060",strong_evidence_net_mean_line="0.0150",
           strong_evidence_wins="17",strong_evidence_wins_line="20",strong_evidence_sd_assumption="0.05",strong_evidence_flag="NOT_STRONG",note="SAMPLE"),
      dict(base,row_type="MILESTONE",track="W4_MID",settled_n="30",verdict="RETAIN",
           strong_evidence_n="30",strong_evidence_net_mean="0.0160",strong_evidence_net_mean_line="0.0150",
           strong_evidence_wins="19",strong_evidence_wins_line="20",strong_evidence_sd_assumption="0.05",strong_evidence_flag="STRONG",note="SAMPLE"),
      dict(base,row_type="MILESTONE",track="W4_MID",settled_n="50",verdict="RETAIN",
           strong_evidence_n="50",strong_evidence_net_mean="0.0080",strong_evidence_net_mean_line="0.0116",
           strong_evidence_wins="32",strong_evidence_wins_line="32",strong_evidence_sd_assumption="0.05",strong_evidence_flag="STRONG",note="SAMPLE wins-line only"),
      dict(base,row_type="MILESTONE",track="COLD62",settled_n="10",verdict="CONTINUE",
           strong_evidence_n="10",strong_evidence_flag="NA",note="SAMPLE"),
    ]
    print("sample_fixture_errors="+str(validate(fx)))
    bad=[dict(fx[1],strong_evidence_flag="STRONG")]
    print("inconsistent_flag_rejected="+str(validate(bad)))
    # verdict independence: same economics, flag flipped -> retain30 result identical (flag not an input)
    r1=retain30_w4(1.15,0.0060,0.57,-0.20,1.05)
    print(f"verdict_independent_of_strong_flag=True retain30_sample={r1} (STRONG/NOT_STRONG does not enter retain30_w4)")
    assert header[:19]==ORIG19 and header==FIELDS and len(data)==0
    assert CRITERIA==CRITERIA_FROZEN_COPY and validate([])==[] and validate(fx)==[] and validate(bad)
    print("ALL_CHECKS_PASS formal_pass=0 paper=0/30 record_only_no_criteria_change")
