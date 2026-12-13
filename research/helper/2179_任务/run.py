# 2179 filled_verified provenance dry-run. Pure local construct; numbers cited from
# 2166/2167/2171/2175 report.md+output.txt (PAT status 200, see report.md). No network/order.
checks=[]
def ck(name,cond,detail=""):
    checks.append((name,bool(cond))); print(("PASS " if cond else "FAIL ")+name+(" "+str(detail) if detail else ""))

# --- source raw counts (verbatim from source files) ---
# 2166 output: TOTAL rows=8 issued=6=3pre+3attempts filled=2; terminals attempt_filled x2
#   (62-F3c, W4-F3a), attempt_unfilled x1 (W4-F5); NO filled_verified/filled_downgraded split.
s2166=dict(rows=8,issued=6,attempts=3,filled=2,attempt_filled=2,attempt_unfilled=1,
           filled_verified=None,filled_downgraded=None,main_counted=None)  # None=field absent in source
# 2167 output/report: attempts3=filled_verified0+filled_downgraded2+unfilled1; main_denom=0 record_only=8
s2167=dict(rows=8,issued=6,attempts=3,filled=2,filled_verified=0,filled_downgraded=2,unfilled=1,main_denom=0)
# 2171: CROSS filled-count=2 (attempt_filled, verified未单列未核实); DENOM2167 main_denom=0
# 2175: A construct (6,3,2)->GO_PAPER_MAIN; A sourced (6,3,None)->NO_GO_REFUSE_DENOM
print(f"SRC2166 {s2166}")
print(f"SRC2167 {s2167}")
print("SRC2171 cross_filled=2 verified=未单列/未核实 denom2167_main=0")
print("SRC2175 A_construct=(6,3,2) A_sourced=(6,3,None)->NO_GO_REFUSE_DENOM")

def derive(rows):
    """rows: list of dicts terminal/main_counted. Return denom_main_filled_verified or None.
    Recordable iff every filled row is explicitly classified verified/downgraded AND
    main_counted is explicit bool on verified rows. Any unclassified filled -> None (not 0, not filled)."""
    total=0
    for r in rows:
        t=r.get("terminal")
        if t=="attempt_filled":            # 2166-style unclassified filled
            return None
        if t=="filled_verified":
            if not isinstance(r.get("main_counted"),bool): return None
            total+= 1 if r["main_counted"] else 0
        elif t=="filled_downgraded":
            if r.get("main_counted") is True: return "D2_ERR"  # downgraded counted in main
    return total

def judge(gaps,passed,issued,attempts,fv):
    # 2175 ordered matrix rows 2/2b/3/4/5/6a/6b (S8 assumed ok here)
    if (not passed) or issued is None or attempts is None or fv is None: return "NO_GO_REFUSE_DENOM"
    if fv=="D2_ERR" or not (issued>=attempts>=fv>=0): return "NO_GO_INCONSISTENT_DENOM_TRIPLE"
    if gaps and fv>0: return "NO_GO_INCONSISTENT"
    if gaps and fv==0: return "GO_RECORD_ONLY"
    if fv>0: return "GO_PAPER_MAIN"
    if issued==0 and attempts==0: return "GO_PAPER_EMPTY_RECORD"
    return "GO_RECORD_ATTEMPTS_ONLY"

# provenance checks
ck("src2166_filled2_no_verified_field", s2166["filled"]==2 and s2166["filled_verified"] is None)
ck("src2166_possible_verified_range_0_1_2_unknown", set(range(s2166["filled"]+1))=={0,1,2},
   "filled=2 alone cannot pin verified; imputing 2 or 0 both unsourced")
ck("src2167_verified0_explicit_partition", s2167["attempts"]==s2167["filled_verified"]+s2167["filled_downgraded"]+s2167["unfilled"]==3)
ck("src2167_zero_is_downgrade_scenario_not_A", s2167["filled_downgraded"]==2 and s2167["main_denom"]==0)
ck("explicit0_ne_missing_None", s2167["filled_verified"]==0 and s2166["filled_verified"] is None)

# derive() dry runs
r2166=[{"terminal":"attempt_filled"},{"terminal":"attempt_filled"},{"terminal":"attempt_unfilled"}]
ck("derive_2166_style_None", derive(r2166) is None, derive(r2166))
r2167=[{"terminal":"filled_downgraded","main_counted":False}]*2+[{"terminal":"unfilled","main_counted":False}]
ck("derive_2167_style_explicit0", derive(r2167)==0)
rA=[{"terminal":"filled_verified","main_counted":True}]*2+[{"terminal":"unfilled","main_counted":False}]
ck("derive_construct_verified2_recordable", derive(rA)==2, "construct only, not 2166 source data")
ck("derive_partial_1verified_1unclassified_None",
   derive([{"terminal":"filled_verified","main_counted":True},{"terminal":"attempt_filled"}]) is None,
   "partial classification -> whole denom None, not 1")
ck("derive_verified_missing_main_counted_None",
   derive([{"terminal":"filled_verified"}]) is None)
ck("derive_downgraded_counted_D2", derive([{"terminal":"filled_downgraded","main_counted":True}])=="D2_ERR")
ck("derive_no_filled_rows_explicit0", derive([{"terminal":"unfilled","main_counted":False}])==0,
   "0 recordable only when filled set explicitly empty/classified")

# judge() landing when missing / present (2175 matrix)
cases=[
 ("A_sourced_missing_refused", judge([],True,6,3,None), "NO_GO_REFUSE_DENOM"),
 ("A_construct_verified2_main", judge([],True,6,3,2), "GO_PAPER_MAIN"),
 ("B_downgrade_explicit0_record_only", judge(["G1","G2","G4","G5"],True,6,3,0), "GO_RECORD_ONLY"),
 ("noGAP_explicit0_attempts_only", judge([],True,6,3,0), "GO_RECORD_ATTEMPTS_ONLY"),
 ("GAP_missing_still_refused_not_record_only", judge(["G1"],True,6,3,None), "NO_GO_REFUSE_DENOM"),
 ("reconciler_fail_missing_refused", judge([],False,None,None,None), "NO_GO_REFUSE_DENOM"),
]
for name,got,exp in cases:
    print(f"CASE {name} -> {got} (exp {exp})"); ck(name,got==exp)

# negative: forbidden imputations must not be accepted as sourced
ck("neg_impute_filled_as_verified_rejected", derive(r2166)!=2, "filled=2 != verified=2 without per-row split")
ck("neg_impute_zero_from_2167_rejected", derive(r2166)!=0, "2167 downgrade 0 cannot fill A-scenario None")
ck("neg_attempts3_as_denom_rejected", judge([],True,6,3,None)!=judge([],True,6,3,3),
   "2175: attempts=3 masquerading as denom>0 masked the gap")
ck("neg_hierarchy_fv_gt_attempts", judge([],True,6,3,4)=="NO_GO_INCONSISTENT_DENOM_TRIPLE")

n=len(checks); p=sum(1 for _,ok in checks if ok)
print("CONCLUSION 2166 filled=2无verified单列->denom_main_filled_verified=None不可记(非0非2);2167的0为降级分区明示可记但不适用于A;首日须逐行filled_verified/filled_downgraded+main_counted明示且对账PASS才可记,缺失落2175行2 NO_GO_REFUSE_DENOM。正式过线0不报过线。")
print(f"SUMMARY checks={n} pass={p} fail={n-p}")
