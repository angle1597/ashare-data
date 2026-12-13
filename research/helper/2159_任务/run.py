#!/usr/bin/env python3
"""2159: 2155四类不一致处置入2150定版修订稿+升级校验器干跑174行复现(合成结构复现,非真实账本;不联网)"""
import copy, math, re
from datetime import date

# ---- 修订后枚举(2150 -> 修订稿) ----
ENUM_NEW={
 "row_kind":{"MONTH_CHECK","TRADE_EXIT"},
 "leg":{"62","W4","PANIC"},                                   # 不变(2155已对齐)
 "data_status":{"CONSTRUCTED_DRYRUN","PENDING","VERIFIED","UNVERIFIED"}, # 值域不变,月检必填R->O
 "prev_state":{"CONTINUE","HALVE","STOP","RECOVER"},           # REDUCE->HALVE
 "state":{"CONTINUE","HALVE","STOP","RECOVER","PENDING"},      # REDUCE->HALVE
 "verdict":{"MISSED_GAIN","AVOIDED_LOSS"},                     # FALSE_STOP->MISSED_GAIN;删CENSORED(正交字段censored)
 "action":{"RECORD_ONLY"},
}
ENUM_OLD={k:set(v) for k,v in ENUM_NEW.items()}
ENUM_OLD["prev_state"]={"CONTINUE","REDUCE","STOP","RECOVER"}
ENUM_OLD["state"]={"CONTINUE","REDUCE","STOP","RECOVER","PENDING"}
ENUM_OLD["verdict"]={"FALSE_STOP","AVOIDED_LOSS","CENSORED"}

# 49字段=2150的48 + censored(int{0,1},月检O/逐笔F,与verdict正交)
FIELDS_49="row_kind check_month check_date ind_through leg sel126 sel252 f_act126 prev_state state w_full w_half w_nostop counted shadow_month_factor nav_leg_full nav_leg_half nav_leg_nostop nav_combo_full nav_combo_half nav_combo_nostop episode_id episode_shadow_factor verdict censored forgone_full forgone_half exec_executable exec_filled exec_slippage half_lot_feasible data_status notes trade_seq exit_date net_ret nav peak_nav consec_loss dd_from_peak trigger_k3 trigger_k4 trigger_k5 trigger_k6 trigger_dd10 trigger_dd15 trigger_dd20 first_trigger_any action".split()
MONTH_ONLY=set(FIELDS_49)-{"row_kind","leg","data_status","notes","trade_seq","exit_date","net_ret","nav","peak_nav","consec_loss","dd_from_peak","trigger_k3","trigger_k4","trigger_k5","trigger_k6","trigger_dd10","trigger_dd15","trigger_dd20","first_trigger_any","action"}
TRADE_ONLY=set(FIELDS_49)-MONTH_ONLY-{"row_kind","leg","data_status","notes"}

def valid_date(s):
    if not isinstance(s,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",s): return False
    try: date.fromisoformat(s); return True
    except ValueError: return False

def validate(row, revised=True):
    """revised=True:2159修订稿;False:2150原版(仅四类差异点,其余同)"""
    errs=[]; E=ENUM_NEW if revised else ENUM_OLD
    if set(row)!=set(FIELDS_49 if revised else [f for f in FIELDS_49 if f!="censored"]):
        errs.append("BAD_FIELD_SET")
    kind=row.get("row_kind")
    if kind not in E["row_kind"]: return errs+["BAD_ENUM:row_kind"]
    for f in (TRADE_ONLY if kind=="MONTH_CHECK" else MONTH_ONLY):
        if row.get(f) is not None: errs.append(f"串填:{f}")
    if row.get("leg") not in E["leg"]: errs.append("BAD_ENUM:leg")
    if kind=="TRADE_EXIT" and row.get("leg")!="62": errs.append("BAD_RANGE:逐笔leg恒62")
    # data_status: 月检修订O(None=月末未填)/原版R;逐笔维持R(未核实)
    ds=row.get("data_status")
    if ds is None:
        if not revised or kind=="TRADE_EXIT": errs.append("MISSING:data_status")
    elif ds not in E["data_status"]: errs.append("BAD_ENUM:data_status")
    if not isinstance(row.get("notes"),str): errs.append("BAD_TYPE:notes")
    if kind=="MONTH_CHECK":
        if not (isinstance(row.get("check_month"),str) and re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])",row["check_month"])): errs.append("BAD_FORMAT:check_month")
        for f in ("prev_state","state"):
            if row.get(f) not in E[f]: errs.append(f"BAD_ENUM:{f}")
        v=row.get("verdict")
        if v is not None and v not in E["verdict"]: errs.append("BAD_ENUM:verdict")
        if revised:  # censored正交:与verdict任意组合合法,仅查类型/值域
            c=row.get("censored")
            if c is not None and (isinstance(c,bool) or c not in (0,1) or not isinstance(c,int)): errs.append("BAD_RANGE:censored")
        cnt=row.get("counted")
        if isinstance(cnt,bool) or cnt not in (0,1): errs.append("BAD_RANGE:counted")
        if row.get("check_month")=="2026-12" and cnt!=0: errs.append("BAD_RANGE:2026-12须counted=0")
        pend=row.get("state")=="PENDING"
        # 日期:PENDING可None;修订新增 counted=0落点行check_date可None;占位串"UNVERIFIED"恒拒
        for f in ("check_date","ind_through"):
            val=row.get(f)
            if val is None:
                if pend: pass
                elif revised and f=="check_date" and cnt==0: pass
                else: errs.append(f"MISSING:{f}")
            elif not valid_date(val): errs.append(f"BAD_FORMAT:{f}")
        if valid_date(row.get("check_date")) and valid_date(row.get("ind_through")) and row["ind_through"]>row["check_date"]:
            errs.append("BAD_RANGE:ind_through>check_date")
        for f in ("sel126","sel252","w_full","w_half","w_nostop"):
            val=row.get(f)
            if pend:
                if val is not None: errs.append(f"PENDING禁数值:{f}")
            elif not isinstance(val,(int,float)) or isinstance(val,bool) or not math.isfinite(val): errs.append(f"BAD_TYPE:{f}")
        for f in ("w_full","w_half","w_nostop"):
            if not pend and row.get(f) not in (0,0.5,1): errs.append(f"BAD_RANGE:{f}")
    else:
        if not valid_date(row.get("exit_date")): errs.append("BAD_FORMAT:exit_date")
        if row.get("action") not in E["action"]: errs.append("BAD_ENUM:action")
    return errs

def month_row(month,leg,state="CONTINUE",counted=1,check_date="2025-01-31",ind="2025-01-31"):
    r={f:None for f in FIELDS_49}
    r.update(row_kind="MONTH_CHECK",check_month=month,check_date=check_date,ind_through=ind,leg=leg,
             sel126=1.0,sel252=1.0,prev_state="CONTINUE",state=state,w_full=1.0,w_half=0.5,w_nostop=1.0,
             counted=counted,verdict=None,censored=0,data_status=None,notes="dryrun")
    if state=="PENDING": r.update(sel126=None,sel252=None,w_full=None,w_half=None,w_nostop=None,check_date=None,ind_through=None)
    return r

# ---- 174行结构复现:58月x3腿;HALVE月数按2155(62:3/W4:11/PANIC:13=27),其余档位分布未核实以CONTINUE合成;data_status恒None ----
months=[f"{2021+(i)//12:04d}-{i%12+1:02d}" for i in range(58)]
halve_n={"62":3,"W4":11,"PANIC":13}; rows174=[]
for leg in ("62","W4","PANIC"):
    for i,m in enumerate(months):
        rows174.append(month_row(m,leg,state="HALVE" if i<halve_n[leg] else "CONTINUE"))
landing=[month_row("2026-12",leg,state="STOP",counted=0,check_date=None,ind="2026-12-11") for leg in ("62","W4","PANIC")]
template=[month_row("2027-01",leg,state="PENDING",counted=1) for leg in ("62","W4","PANIC")]

checks=[]
def ck(name,cond,detail=""):
    checks.append(cond); print(f"{'PASS' if cond else 'FAIL'} {name} {detail}")

old_errs=[validate({k:v for k,v in r.items() if k!="censored"},revised=False) for r in rows174]
new_errs=[validate(r) for r in rows174]
ck("174行修订稿全过",all(not e for e in new_errs),f"rows={len(rows174)} errs={sum(len(e) for e in new_errs)}")
ck("174行原2150误报复现",sum(1 for e in old_errs if e)==174 and sum(len(e) for e in old_errs)==201,
   f"误报行={sum(1 for e in old_errs if e)} 错误实例={sum(len(e) for e in old_errs)}(data_status174+HALVE27)")
ck("HALVE分布复现",{l:sum(1 for r in rows174 if r['leg']==l and r['state']=='HALVE') for l in halve_n}==halve_n,str(halve_n))
ck("落点3行counted=0日期None过",all(not validate(r) for r in landing))
ck("模板3行PENDING日期None过",all(not validate(r) for r in template))

base=copy.deepcopy(rows174[0])
def mut(**kw):
    r=copy.deepcopy(base); r.update(kw); return validate(r)
neg=[
 ("REDUCE被拒(state)",mut(state="REDUCE")),("REDUCE被拒(prev)",mut(prev_state="REDUCE")),
 ("FALSE_STOP被拒",mut(verdict="FALSE_STOP")),("CENSORED作verdict被拒",mut(verdict="CENSORED")),
 ("简写MISSED被拒",mut(verdict="MISSED")),("censored=2被拒",mut(censored=2)),
 ("censored=True被拒",mut(censored=True)),("data_status=OK被拒",mut(data_status="OK")),
 ("check_date=UNVERIFIED被拒",mut(check_date="UNVERIFIED")),("ind_through=UNVERIFIED被拒",mut(ind_through="UNVERIFIED")),
 ("counted=1非PENDING日期None被拒",mut(check_date=None)),("2026-12 counted=1被拒",mut(check_month="2026-12",counted=1)),
 ("小写panic被拒",mut(leg="panic")),("state=HOLD被拒",mut(state="HOLD")),
]
for name,e in neg: ck(name,bool(e),str(e))
pos=[
 ("HALVE state+prev过",mut(state="HALVE",prev_state="HALVE")),
 ("MISSED_GAIN+censored=1正交过",mut(verdict="MISSED_GAIN",censored=1)),
 ("AVOIDED_LOSS+censored=1共现过(2155实证2段)",mut(verdict="AVOIDED_LOSS",censored=1)),
 ("verdict=None+censored=1过",mut(verdict=None,censored=1)),
 ("data_status月检None过",mut(data_status=None)),
 ("data_status月末填VERIFIED过",mut(data_status="VERIFIED")),
]
for name,e in pos: ck(name,not e,str(e))
# 逐笔data_status维持R
tr={f:None for f in FIELDS_49}
tr.update(row_kind="TRADE_EXIT",leg="62",data_status=None,notes="",trade_seq=1,exit_date="2027-02-01",net_ret=0.01,nav=1.01,peak_nav=1.01,consec_loss=0,dd_from_peak=0.0,trigger_k3=0,trigger_k4=0,trigger_k5=0,trigger_k6=0,trigger_dd10=0,trigger_dd15=0,trigger_dd20=0,action="RECORD_ONLY")
ck("逐笔data_status=None仍拒(维持R未核实)",bool(validate(tr)),str(validate(tr)))
tr["data_status"]="VERIFIED"; ck("逐笔data_status填值过",not validate(tr))
print(f"checks {sum(checks)}/{len(checks)} PASS" if all(checks) else f"checks {sum(checks)}/{len(checks)} FAIL")
print("边界:174行为按2155计数合成的结构复现(HALVE分布/data_status恒None),非真实账本逐行数据,其余档位分布未核实;不改2129生成器,生成器占位UNVERIFIED->None仍待后续执行;不报过线")
