#!/usr/bin/env python3
"""2150: freeze leg/data_status/state/verdict enums + 48-field type/requiredness
spec for the 2142/2146 merged shadow ledger, upgrade validator with type checks,
dry-run incl. type-blindness negative tests. Constructed rows only, no market
data, no orders, no rule change. Enum values not present in 2129/2142 source
text are marked UNVERIFIED in report; freezing here is a spec decision, not
proof of alignment with the 2129 generator."""
import copy, math, re
from datetime import date

F2129 = ["check_month","check_date","ind_through","leg","sel126","sel252","f_act126",
 "prev_state","state","w_full","w_half","w_nostop","counted","shadow_month_factor",
 "nav_leg_full","nav_leg_half","nav_leg_nostop","nav_combo_full","nav_combo_half",
 "nav_combo_nostop","episode_id","episode_shadow_factor","verdict","forgone_full",
 "forgone_half","exec_executable","exec_filled","exec_slippage","half_lot_feasible",
 "data_status","notes"]
F2135 = ["trade_seq","exit_date","net_ret","nav","peak_nav","consec_loss","dd_from_peak",
 "trigger_k3","trigger_k4","trigger_k5","trigger_k6","trigger_dd10","trigger_dd15",
 "trigger_dd20","first_trigger_any","action"]
MERGED = ["row_kind"] + F2129 + F2135
SHARED = {"row_kind","leg","data_status","notes"}
MONTH_ONLY = [f for f in F2129 if f not in SHARED]
TRADE_ONLY = list(F2135)

# ---- frozen enums (定版) ----
ENUMS = {
 "row_kind": {"MONTH_CHECK","TRADE_EXIT"},
 # 62/W4 in 2129/2142 source; PANIC was 2142 placeholder, source code UNVERIFIED
 "leg": {"62","W4","PANIC"},
 # only CONSTRUCTED_DRYRUN seen in 2142; rest are new frozen values, UNVERIFIED vs generator
 "data_status": {"CONSTRUCTED_DRYRUN","PENDING","VERIFIED","UNVERIFIED"},
 "prev_state": {"CONTINUE","REDUCE","STOP","RECOVER"},
 "state": {"CONTINUE","REDUCE","STOP","RECOVER","PENDING"},
 # 2129 verdict semantics 误杀/躲亏/删失; English codes new-frozen, UNVERIFIED
 "verdict": {"FALSE_STOP","AVOIDED_LOSS","CENSORED"},
 "action": {"RECORD_ONLY"},
}
ENUM_SOURCE = {
 "leg": "62/W4原文;PANC占位未核实".replace("PANC","PANIC"),
 "data_status": "仅CONSTRUCTED_DRYRUN见2142;余新定版未核实",
 "state/prev_state": "2129/2142原文档位",
 "verdict": "2129误杀/躲亏/删失语义;英文码新定版未核实",
 "action": "2135/2142原文",
 "row_kind": "2142新增判别",
}

# ---- 48-field spec: field -> (type, month_req, trade_req, constraint) ----
# req codes: R=required non-None, O=optional None allowed (timing), F=forced None,
# C=conditional (see validator: PENDING vs non-PENDING)
SPEC = {
 "row_kind": ("enum","R","R","row_kind枚举"),
 "check_month": ("str:YYYY-MM","R","F","合法年月"),
 "check_date": ("str:YYYY-MM-DD","C","F","PENDING可None;余必填合法日期"),
 "ind_through": ("str:YYYY-MM-DD","C","F","PENDING可None;余必填;<=check_date"),
 "leg": ("enum","R","R","leg枚举;逐笔恒62"),
 "sel126": ("float","C","F","PENDING须None;余必填>0有限"),
 "sel252": ("float","C","F","同sel126"),
 "f_act126": ("float","O","F","可None(未核实);PENDING须None;>0有限"),
 "prev_state": ("enum","R","F","prev_state枚举(无PENDING)"),
 "state": ("enum","R","F","state枚举"),
 "w_full": ("float","C","F","PENDING须None;余必填∈{0,0.5,1}"),
 "w_half": ("float","C","F","同w_full"),
 "w_nostop": ("float","C","F","同w_full"),
 "counted": ("int","R","F","∈{0,1},bool禁;2026-12须0"),
 "shadow_month_factor": ("float","O","F","月末填;>0有限"),
 "nav_leg_full": ("float","O","F","月末填;>0有限"),
 "nav_leg_half": ("float","O","F","同上"),
 "nav_leg_nostop": ("float","O","F","同上"),
 "nav_combo_full": ("float","O","F","同上"),
 "nav_combo_half": ("float","O","F","同上"),
 "nav_combo_nostop": ("float","O","F","同上"),
 "episode_id": ("str","O","F","非空串或None(类型新定版,原文未列)"),
 "episode_shadow_factor": ("float","O","F",">0有限或None"),
 "verdict": ("enum","O","F","verdict枚举或None"),
 "forgone_full": ("float","O","F",">0有限或None"),
 "forgone_half": ("float","O","F",">0有限或None"),
 "exec_executable": ("int","O","F","∈{0,1}或None,bool禁"),
 "exec_filled": ("int","O","F","∈{0,1}或None,bool禁"),
 "exec_slippage": ("float","O","F","有限或None"),
 "half_lot_feasible": ("int","O","F","∈{0,1}或None,bool禁"),
 "data_status": ("enum","R","R","data_status枚举"),
 "notes": ("str","R","R","可空串,禁None"),
 "trade_seq": ("int","F","R",">=1,bool/float禁"),
 "exit_date": ("str:YYYY-MM-DD","F","R","合法日期"),
 "net_ret": ("float","F","R",">-1有限,字符串禁"),
 "nav": ("float","F","R",">0有限,NaN/inf禁"),
 "peak_nav": ("float","F","R",">0有限"),
 "consec_loss": ("int","F","R",">=0,bool禁"),
 "dd_from_peak": ("float","F","R","∈[-1,0]有限"),
 "trigger_k3": ("int","F","R","∈{0,1},bool禁"),
 "trigger_k4": ("int","F","R","同上"),
 "trigger_k5": ("int","F","R","同上"),
 "trigger_k6": ("int","F","R","同上"),
 "trigger_dd10": ("int","F","R","同上"),
 "trigger_dd15": ("int","F","R","同上"),
 "trigger_dd20": ("int","F","R","同上"),
 "first_trigger_any": ("int","F","O",">=1或None(首触发前)"),
 "action": ("enum","F","R","恒RECORD_ONLY"),
}
POS_FLOAT = {"sel126","sel252","f_act126","shadow_month_factor","nav_leg_full","nav_leg_half",
 "nav_leg_nostop","nav_combo_full","nav_combo_half","nav_combo_nostop",
 "episode_shadow_factor","forgone_full","forgone_half","nav","peak_nav"}
BIN_INT = {"counted","exec_executable","exec_filled","half_lot_feasible",
 "trigger_k3","trigger_k4","trigger_k5","trigger_k6","trigger_dd10","trigger_dd15","trigger_dd20"}
PENDING_NULL = ["sel126","sel252","f_act126","w_full","w_half","w_nostop"]

def is_num(v): return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
def is_int(v): return isinstance(v,int) and not isinstance(v,bool)
def valid_date(s):
    if not isinstance(s,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",s): return False
    try: date.fromisoformat(s); return True
    except ValueError: return False
def valid_month(s):
    if not isinstance(s,str) or not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])",s): return False
    return True

def validate(rows):
    errs, keys = [], set()
    for i,r in enumerate(rows):
        if not isinstance(r,dict): errs.append(f"row{i} NOT_DICT"); continue
        if set(r)!=set(MERGED):
            errs.append(f"row{i} SCHEMA missing={sorted(set(MERGED)-set(r))} extra={sorted(set(r)-set(MERGED))}"); continue
        kind=r["row_kind"]
        if kind not in ENUMS["row_kind"]: errs.append(f"row{i} BAD_ENUM row_kind={kind!r}"); continue
        side = 1 if kind=="MONTH_CHECK" else 2  # SPEC req index
        for f,(typ,mreq,treq,_) in SPEC.items():
            req = mreq if kind=="MONTH_CHECK" else treq
            v=r[f]
            if req=="F":
                if v is not None: errs.append(f"row{i} CROSS_FILL {f}={v!r}")
                continue
            if v is None:
                if req=="R": errs.append(f"row{i} MISSING_REQUIRED {f}")
                elif req=="C" and kind=="MONTH_CHECK" and r.get("state")!="PENDING" \
                        and f not in ("f_act126",):
                    errs.append(f"row{i} MISSING_REQUIRED(cond) {f}")
                continue
            # non-None: type check (the 2146 blind spot)
            if typ=="float" and not is_num(v): errs.append(f"row{i} BAD_TYPE {f}={v!r} want float")
            elif typ=="int" and not is_int(v): errs.append(f"row{i} BAD_TYPE {f}={v!r} want int")
            elif typ=="str" and not isinstance(v,str): errs.append(f"row{i} BAD_TYPE {f}={v!r} want str")
            elif typ=="enum":
                if not isinstance(v,str) or v not in ENUMS[f]:
                    errs.append(f"row{i} BAD_ENUM {f}={v!r}")
            elif typ=="str:YYYY-MM" and not valid_month(v):
                errs.append(f"row{i} BAD_FORMAT {f}={v!r}")
            elif typ=="str:YYYY-MM-DD" and not valid_date(v):
                errs.append(f"row{i} BAD_FORMAT {f}={v!r}")
            # range checks (only if type ok)
            if f in POS_FLOAT and is_num(v) and v<=0: errs.append(f"row{i} BAD_RANGE {f}={v}")
            if f in BIN_INT and is_int(v) and v not in (0,1): errs.append(f"row{i} BAD_RANGE {f}={v}")
            if f in ("w_full","w_half","w_nostop") and is_num(v) and v not in (0,0.5,1):
                errs.append(f"row{i} BAD_RANGE {f}={v}")
            if f=="trade_seq" and is_int(v) and v<1: errs.append(f"row{i} BAD_RANGE trade_seq={v}")
            if f=="consec_loss" and is_int(v) and v<0: errs.append(f"row{i} BAD_RANGE consec_loss={v}")
            if f=="first_trigger_any" and is_int(v) and v<1: errs.append(f"row{i} BAD_RANGE first_trigger_any={v}")
            if f=="net_ret" and is_num(v) and v<=-1: errs.append(f"row{i} BAD_RANGE net_ret={v}")
            if f=="dd_from_peak" and is_num(v) and not (-1<=v<=0): errs.append(f"row{i} BAD_RANGE dd_from_peak={v}")
            if f=="episode_id" and isinstance(v,str) and v=="": errs.append(f"row{i} BAD_RANGE episode_id empty")
        # semantic / conditional (retained from 2142/2146)
        if kind=="MONTH_CHECK":
            key=("M",r["check_month"],r["leg"])
            if r["state"]=="PENDING":
                bad=[f for f in PENDING_NULL if r[f] is not None]
                if bad: errs.append(f"row{i} PENDING_NUMERIC {bad}")
            if r["check_month"]=="2026-12" and r["counted"]!=0:
                errs.append(f"row{i} DEC2026_COUNTED")
            if r["state"]=="STOP" and (r["w_full"],r["w_half"],r["w_nostop"])!=(0.0,0.5,1.0) \
               and all(is_num(r[f]) for f in ("w_full","w_half","w_nostop")):
                errs.append(f"row{i} STOP_WEIGHTS")
            if valid_date(r["check_date"]) and valid_date(r["ind_through"]) \
               and r["ind_through"]>r["check_date"]:
                errs.append(f"row{i} IND_THROUGH_AFTER_CHECK")
        else:
            key=("T",r["trade_seq"])
            if r["leg"]!="62": errs.append(f"row{i} BREAKER_LEG {r['leg']!r}")
        if key in keys: errs.append(f"row{i} DUPLICATE_KEY {key}")
        keys.add(key)
    return errs

def blank(kind):
    r={f:None for f in MERGED}; r["row_kind"]=kind; return r

def constructed():
    m1=blank("MONTH_CHECK"); m1.update(check_month="2026-12",check_date="2026-12-01",
      ind_through="2026-11-30",leg="62",sel126=0.9678,sel252=0.8752,f_act126=None,
      prev_state="RECOVER",state="STOP",w_full=0.0,w_half=0.5,w_nostop=1.0,counted=0,
      data_status="CONSTRUCTED_DRYRUN",notes="constructed")
    m2=blank("MONTH_CHECK"); m2.update(check_month="2027-01",leg="PANIC",
      prev_state="STOP",state="PENDING",counted=1,data_status="PENDING",notes="")
    t1=blank("TRADE_EXIT"); t1.update(leg="62",trade_seq=1,exit_date="2027-01-15",
      net_ret=-0.05,nav=0.95,peak_nav=1.0,consec_loss=1,dd_from_peak=-0.05,
      trigger_k3=0,trigger_k4=0,trigger_k5=0,trigger_k6=0,trigger_dd10=0,
      trigger_dd15=0,trigger_dd20=0,first_trigger_any=None,action="RECORD_ONLY",
      data_status="CONSTRUCTED_DRYRUN",notes="constructed")
    t2=copy.deepcopy(t1); t2.update(trade_seq=2,exit_date="2027-01-22",net_ret=0.02,
      nav=0.969,consec_loss=0,dd_from_peak=-0.031)
    return [m1,m2,t1,t2]

def main():
    checks=[]
    def chk(name,ok,detail=""):
        checks.append((name,bool(ok))); print(f"CHECK {name}: {'PASS' if ok else 'FAIL'} {detail}")
    print("== frozen enums ==")
    for k,v in ENUMS.items(): print(f"ENUM {k}={sorted(v)} source={ENUM_SOURCE.get(k,'')}")
    print("\n== 48-field spec (field|type|month|trade|constraint) ==")
    for f in MERGED: print(f"SPEC {f}|{SPEC[f][0]}|{SPEC[f][1]}|{SPEC[f][2]}|{SPEC[f][3]}")
    chk("spec_covers_48_exact", set(SPEC)==set(MERGED) and len(SPEC)==48, f"spec={len(SPEC)} merged={len(MERGED)}")
    chk("partition_4_28_16", len(SHARED)==4 and len(MONTH_ONLY)==28 and len(TRADE_ONLY)==16)
    chk("spec_req_codes_valid", all(SPEC[f][1] in "ROFC" and SPEC[f][2] in "ROFC" for f in MERGED))
    chk("cross_fill_spec_consistent",
        all(SPEC[f][2]=="F" for f in MONTH_ONLY) and all(SPEC[f][1]=="F" for f in TRADE_ONLY)
        and all(SPEC[f][1]!="F" and SPEC[f][2]!="F" for f in SHARED))
    chk("enums_closed_nonempty", all(v and all(isinstance(x,str) for x in v) for v in ENUMS.values()))
    rows=constructed(); errs=validate(rows)
    print("\n== positive dry-run =="); print(f"rows={len(rows)} errs={errs}")
    chk("positive_4rows_clean", errs==[])
    chk("empty_table_clean", validate([])==[])
    # type-blindness negative tests: each mutation must be captured
    negs=[
      ("neg_sel126_string",0,{"sel126":"0.9678"}),
      ("neg_counted_bool",0,{"counted":True}),
      ("neg_w_half_string",0,{"w_half":"0.5"}),
      ("neg_w_half_range",0,{"w_half":0.7}),
      ("neg_check_date_slash",0,{"check_date":"2026/12/01"}),
      ("neg_check_date_invalid_day",0,{"check_date":"2026-02-30","ind_through":"2026-02-01"}),
      ("neg_check_month_bad",0,{"check_month":"2026-13"}),
      ("neg_leg_lowercase_panic",1,{"leg":"panic"}),
      ("neg_leg_chinese",1,{"leg":"恐慌"}),
      ("neg_data_status_unknown",0,{"data_status":"OK"}),
      ("neg_state_unknown",0,{"state":"HOLD"}),
      ("neg_prev_state_pending",0,{"prev_state":"PENDING"}),
      ("neg_verdict_unknown",0,{"verdict":"误杀"}),
      ("neg_episode_id_int",0,{"episode_id":123}),
      ("neg_exec_filled_2",0,{"exec_filled":2}),
      ("neg_exec_filled_bool",0,{"exec_filled":True}),
      ("neg_notes_none",0,{"notes":None}),
      ("neg_sel126_missing_stop",0,{"sel126":None}),
      ("neg_sel126_negative",0,{"sel126":-0.5}),
      ("neg_f_act126_string",0,{"f_act126":"0.9"}),
      ("neg_trade_seq_float",2,{"trade_seq":1.0}),
      ("neg_trade_seq_bool",2,{"trade_seq":True}),
      ("neg_trigger_bool",2,{"trigger_k3":True}),
      ("neg_net_ret_string",2,{"net_ret":"-0.05"}),
      ("neg_nav_nan",2,{"nav":float("nan")}),
      ("neg_nav_inf",2,{"nav":float("inf")}),
      ("neg_nav_negative",2,{"nav":-0.95}),
      ("neg_dd_positive",2,{"dd_from_peak":0.01}),
      ("neg_first_trigger_zero",2,{"first_trigger_any":0}),
      ("neg_exit_date_none",2,{"exit_date":None}),
      ("neg_action_lowercase",2,{"action":"record_only"}),
      ("neg_consec_loss_float",2,{"consec_loss":1.5}),
      ("neg_ind_through_after_check",0,{"ind_through":"2026-12-02"}),
      ("neg_pending_with_sel",1,{"sel126":0.9}),
      ("neg_cross_fill_type_ok_but_wrong_row",2,{"w_half":0.5}),
    ]
    print("\n== type-blindness negative tests ==")
    for name,idx,mut in negs:
        bad=copy.deepcopy(rows); bad[idx].update(mut); e=validate(bad)
        chk(name,len(e)>0,f"errs={e[:1]}")
    n=sum(1 for _,ok in checks if ok)
    print(f"\nCHECKS {n}/{len(checks)} {'PASS' if n==len(checks) else 'FAIL'}")
    print("CONCLUSION type/requiredness spec frozen for 48 fields and upgraded validator "
          "captures type-blindness mutations in dry-run; leg PANIC / data_status / verdict "
          "enum alignment with 2129 generator UNVERIFIED, so conditional-format "
          "prerequisites NOT fully cleared; no pass claim.")
    assert n==len(checks)

if __name__=="__main__":
    main()
