# 2165: 2159修订稿49字段 占位->None生成器后续处置与首日校验顺序干跑 (只清单,不改生成器)
# 核心裁定: 转换点在生成器侧、校验器之前; 校验器本身恒拒残留占位串,绝不静默转换.
import copy, datetime
PLACEHOLDER="UNVERIFIED"
DATE_FIELDS=("check_date","ind_through")
ORDER=[
 ("S0","原始行冻结留档(不原地改,转换产生新行+转换日志)"),
 ("S1","占位扫描:仅check_date/ind_through两日期字段查=='UNVERIFIED';data_status=='UNVERIFIED'是合法四值之一,禁止转换"),
 ("S2","生成器侧转换点(校验前唯一转换点):两日期字段占位->None,逐处记日志;其余字段一律不转;转换幂等"),
 ("S3","字段集:49字段齐(含新增censored),缺/多字段先拒,不进入枚举判定"),
 ("S4","枚举:state/prev含HALVE不含REDUCE;verdict=MISSED_GAIN/AVOIDED_LOSS/None,死值FALSE_STOP/CENSORED/简写拒"),
 ("S5","censored正交:int{0,1}或None,bool禁;与verdict任意组合合法"),
 ("S6","data_status:月检O(None=月末未填,填须四值);逐笔R(None拒,未核实沿2159)"),
 ("S7","日期条件:残留占位串恒拒BAD_FORMAT;PENDING双None可;counted=0落点check_date可None但ind_through须合法日期;counted=1非PENDING任一None=MISSING;非None须合法YYYY-MM-DD"),
 ("S8","处置唯一:按S3->S7首个错误定唯一REJECT码;全过=PASS(可带转换日志);不叠加多处置、不事后改码"),
]
# 49 = 42个沿2150未变更字段(干跑以f*占位) + 7关键字段
FIELDS49=[f"f{i}" for i in range(42)]+["prev_state","state","verdict","censored","data_status","check_date","ind_through"]
assert len(FIELDS49)==49
def base(**kw):
    r={f:0 for f in FIELDS49}
    r.update(prev_state="CONTINUE",state="HALVE",verdict="MISSED_GAIN",censored=1,
             data_status=None,check_date="2026-12-14",ind_through="2026-12-11",
             row_kind="MONTHLY",counted=1)
    r.update(kw); return r
def convert(row):
    r=copy.deepcopy(row); log=[]
    for f in DATE_FIELDS:
        if r.get(f)==PLACEHOLDER: r[f]=None; log.append(f"{f}:UNVERIFIED->None")
    return r,log
def validate(row):
    # S3
    keys={k for k in row if k in FIELDS49}
    if keys!=set(FIELDS49): return "REJECT:FIELD_SET"
    # S4
    if row["state"] not in ("CONTINUE","HALVE","STOP","RECOVER","PENDING"): return "REJECT:BAD_ENUM:state"
    if row["prev_state"] not in ("CONTINUE","HALVE","STOP","RECOVER"): return "REJECT:BAD_ENUM:prev_state"
    if row["verdict"] not in ("MISSED_GAIN","AVOIDED_LOSS",None): return "REJECT:BAD_ENUM:verdict"
    # S5
    c=row["censored"]
    if c is not None and (isinstance(c,bool) or c not in (0,1)): return "REJECT:BAD_CENSORED"
    # S6
    ds=row["data_status"]
    if ds is not None and ds not in ("CONSTRUCTED_DRYRUN","PENDING","VERIFIED","UNVERIFIED"): return "REJECT:BAD_ENUM:data_status"
    if row.get("row_kind")!="MONTHLY" and ds is None: return "REJECT:MISSING:data_status"
    # S7 恒拒优先于条件放行
    for f in DATE_FIELDS:
        if row[f]==PLACEHOLDER: return f"REJECT:BAD_FORMAT:{f}"
    if row["state"]!="PENDING":
        if row["check_date"] is None and row.get("counted")!=0: return "REJECT:MISSING:check_date"
        if row["ind_through"] is None: return "REJECT:MISSING:ind_through"
    for f in DATE_FIELDS:
        if row[f] is not None:
            try: datetime.date.fromisoformat(row[f])
            except Exception: return f"REJECT:BAD_FORMAT:{f}"
    return "PASS"
def pipeline(row):
    r,log=convert(row); return validate(r),log

checks=[]
def ck(name,cond,detail=""):
    checks.append(cond); print(f"{'PASS' if cond else 'FAIL'} {name} {detail}")
print("ORDER清单:")
for s,d in ORDER: print(f"  {s} {d}")
# 干跑正例
cases=[
 ("落点counted0占位转None后过",base(counted=0,check_date=PLACEHOLDER),"PASS",1),
 ("模板PENDING双占位转None后过",base(state="PENDING",counted=0,check_date=PLACEHOLDER,ind_through=PLACEHOLDER),"PASS",2),
 ("HALVE+MISSED_GAIN+censored1+data_statusNone月检过",base(),"PASS",0),
 ("data_status=UNVERIFIED合法值不转换过",base(data_status="UNVERIFIED"),"PASS",0),
 ("AVOIDED_LOSS+censored1共现过",base(verdict="AVOIDED_LOSS"),"PASS",0),
]
for name,row,exp,nlog in cases:
    got,log=pipeline(row); ck(name,got==exp and len(log)==nlog,f"got={got} log={log}")
# 恒拒/条件拒
neg=[
 ("漏转:占位直入校验器恒拒",lambda r:validate(r),base(counted=0,check_date=PLACEHOLDER),"REJECT:BAD_FORMAT:check_date"),
 ("counted1占位转None后仍MISSING不放行",lambda r:pipeline(r)[0],base(counted=1,check_date=PLACEHOLDER),"REJECT:MISSING:check_date"),
 ("counted0但ind_through占位转None后MISSING",lambda r:pipeline(r)[0],base(counted=0,check_date=None,ind_through=PLACEHOLDER),"REJECT:MISSING:ind_through"),
 ("逐笔data_statusNone拒",lambda r:pipeline(r)[0],base(row_kind="TRADE"),"REJECT:MISSING:data_status"),
 ("REDUCE死值拒",lambda r:pipeline(r)[0],base(state="REDUCE"),"REJECT:BAD_ENUM:state"),
 ("FALSE_STOP死值拒",lambda r:pipeline(r)[0],base(verdict="FALSE_STOP"),"REJECT:BAD_ENUM:verdict"),
 ("CENSORED作verdict拒",lambda r:pipeline(r)[0],base(verdict="CENSORED"),"REJECT:BAD_ENUM:verdict"),
 ("censored=True拒",lambda r:pipeline(r)[0],base(censored=True),"REJECT:BAD_CENSORED"),
]
for name,fn,row,exp in neg:
    got=fn(row); ck(name,got==exp,f"got={got} exp={exp}")
# 负测试:乱序/误转捕获
# 乱序1 校验先于转换 -> 落点行被误拒BAD_FORMAT(证明顺序不可换)
r=base(counted=0,check_date=PLACEHOLDER)
ck("乱序捕获:校验先于转换误拒落点行",validate(r)=="REJECT:BAD_FORMAT:check_date" and pipeline(r)[0]=="PASS")
# 乱序2 全字段转换把data_status合法UNVERIFIED转None -> 逐笔行由PASS变MISSING/信息丢失,须禁
r=base(row_kind="TRADE",data_status="UNVERIFIED")
wrong=copy.deepcopy(r)
for k in wrong:
    if wrong[k]==PLACEHOLDER: wrong[k]=None
ck("误转捕获:全字段转换毁data_status合法值",validate(r)=="PASS" and validate(wrong)=="REJECT:MISSING:data_status" and pipeline(r)[1]==[])
# 漏转捕获:转换日志为空但残留占位 -> 恒拒已覆盖; 幂等
r1,log1=convert(base(counted=0,check_date=PLACEHOLDER)); r2,log2=convert(r1)
ck("转换幂等:二次转换无日志结果不变",log2==[] and r1==r2)
# 处置唯一:多错行只给首错码(S4先于S7)
got,_=pipeline(base(state="REDUCE",counted=1,check_date=PLACEHOLDER))
ck("处置唯一:多错按序只报首错",got=="REJECT:BAD_ENUM:state",got)
# 原始行不被改
r=base(counted=0,check_date=PLACEHOLDER); pipeline(r)
ck("原始行冻结:转换不原地改",r["check_date"]==PLACEHOLDER)
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
assert all(checks)
