# 2144 首日(2026-12-14)单日入账合并生成器干跑
# 合并: 2139 isST留空=事前失败 / 2143 三空账 A/B/C1/C2a/C2b / 2137 分区+判停表
# 纯本地构造, 不联网不真抓取不下单. 每信号唯一终类归属验收.
import math
from collections import Counter, defaultdict

# ---------- 2137 判停表 ----------
MILESTONES=[30,43,97,385]
STOP_MAX={30:23,43:34,97:81,385:334}      # Wilson95上界<90%
PASS_MIN={30:None,43:43,97:94,385:359}   # Wilson95下界>=90%
def wilson(s,n,z=1.959964):
    if n==0: return (None,None)
    p=s/n; d=1+z*z/n; c=(p+z*z/(2*n))/d
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return (max(0,c-h),min(1,c+h))
def judge(s,n):
    """各率自身分母; 未达里程碑不判停; 0/0=NA"""
    if n==0: return "NA"
    if n not in MILESTONES: return "未达里程碑"
    if s<=STOP_MAX[n]: return "判停"
    if PASS_MIN[n] is not None and s>=PASS_MIN[n]: return "达标"
    return "未判定"

# ---------- 生成器: 每条记录唯一终类 ----------
# 终类: NOT_ISSUED / PRECHECK_FAIL(不可执行) / ATTEMPT_UNFILLED / FILLED
# 日级: A零发出(须心跳+评估证据, 否则C1) / C1缺失日(issued未知不编分母)
def classify(sig):
    """sig字段: issued(bool), isst_blank_1209_1211, precheck_fail_reasons[],
       recorder: None|'C2a'|'C2b', fill: 'filled'|'sealed'|'suspended'|None,
       post_info(事后信息, 不回改)"""
    if not sig.get("issued",True):
        return ("NOT_ISSUED",["GATE_CLOSED"])          # 2139 C08: 不计分母
    reasons=[]
    if sig.get("isst_blank_1209_1211"): reasons.append("ISST_BLANK_1209_1211")  # 2139唯一处置
    reasons+=sig.get("precheck_fail_reasons",[])
    if sig.get("recorder")=="C2a": reasons.append("RECORDER_C2A")  # 2143: 已知issued核查缺失
    if reasons:  # 双失败事前优先单计: 封死等填充类原因只并列记录, 不另计尝试
        extra=[sig["fill"]] if sig.get("fill") in ("sealed","suspended") else []
        return ("PRECHECK_FAIL",reasons+extra)
    # 已证可执行 -> attempts
    if sig.get("recorder")=="C2b":
        return ("ATTEMPT_UNFILLED",["RECORDER_C2B"])   # 2143: 填充缺失保守未填充
    if sig.get("fill")=="filled": return ("FILLED",[])
    return ("ATTEMPT_UNFILLED",[sig.get("fill") or "UNFILLED"])

def gen_day(leg_days):
    """leg_days: [{leg, heartbeat, evaluated, recorder_day:None|'C1', signals:[...]}]
       返回每腿账 + 全局唯一归属计数"""
    ledger={}
    all_ids=[]
    for ld in leg_days:
        leg=ld["leg"]; sigs=ld.get("signals",[])
        # 日级空账判定 (2143)
        if ld.get("recorder_day")=="C1" or (not sigs and not (ld.get("heartbeat") and ld.get("evaluated"))):
            kind="C1"   # 无证据的没信号改记C1; issued未知不编分母
            ledger[leg]=dict(kind=kind,issued=0,precheck_fail=0,attempts=0,filled=0,
                             zero_days=0,missing_days=1,terminal=Counter(),ids=[])
            continue
        if not sigs:
            ledger[leg]=dict(kind="A",issued=0,precheck_fail=0,attempts=0,filled=0,
                             zero_days=1,missing_days=0,terminal=Counter(),ids=[])
            continue
        term=Counter(); ids=[]
        for s in sigs:
            cls,reasons=classify(s); term[cls]+=1; ids.append(s["id"]); all_ids.append(s["id"])
            s["_terminal"]=cls; s["_reasons"]=reasons
        issued=term["PRECHECK_FAIL"]+term["ATTEMPT_UNFILLED"]+term["FILLED"]
        attempts=term["ATTEMPT_UNFILLED"]+term["FILLED"]
        kind="B" if issued>0 and attempts==0 else "NORMAL"
        ledger[leg]=dict(kind=kind,issued=issued,precheck_fail=term["PRECHECK_FAIL"],
                         attempts=attempts,filled=term["FILLED"],zero_days=0,missing_days=0,
                         terminal=term,ids=ids,not_issued=term["NOT_ISSUED"])
    return ledger,all_ids

def rate(num,den): return "NA" if den==0 else f"{num}/{den}={num/den:.4f}"

# ---------- 混合情形构造 (12-14单日) ----------
S=lambda id,**kw: dict(id=id,**kw)
mixed=[
 dict(leg="62",heartbeat=True,evaluated=True,signals=[
   S("62-1",fill="filled"),                                            # 正常填充
   S("62-2",isst_blank_1209_1211=True,fill="sealed",post_info="事后非ST"), # 2139双失败+不回改
   S("62-3",fill="sealed"),                                            # 尝试未填充
 ]),
 dict(leg="W4",heartbeat=True,evaluated=True,signals=[
   S("W4-1",isst_blank_1209_1211=True),                                # isST事前失败
   S("W4-2",recorder="C2b"),                                           # C2b打填充
   S("W4-3",issued=False),                                             # gate关未发出
 ]),
 dict(leg="恐慌",heartbeat=True,evaluated=True,signals=[]),              # A零发出(有证据)
 dict(leg="正式09:32",heartbeat=True,evaluated=True,signals=[
   S("0932-1",recorder="C2a"),                                         # C2a打可执行
   S("0932-2",fill="filled"),
 ]),
]
# 探针腿(同生成器, 独立验收空账归属, 不并入上面四腿分母)
probes=[
 dict(leg="探针B全事前失败",heartbeat=True,evaluated=True,signals=[
   S("PB-1",isst_blank_1209_1211=True),S("PB-2",precheck_fail_reasons=["PRICE_LT_3"])]),
 dict(leg="探针A无证据",heartbeat=False,evaluated=False,signals=[]),    # ->C1
 dict(leg="探针C1",recorder_day="C1",signals=[]),
]

ledger,ids=gen_day(mixed)
pledger,pids=gen_day(probes)
checks=[]
def ck(name,cond): checks.append((name,bool(cond))); print(f"{'PASS' if cond else 'FAIL'} {name}")

for leg in ["62","W4","恐慌","正式09:32"]:
    L=ledger[leg]
    print(f"LEG {leg} kind={L['kind']} issued={L['issued']} precheck_fail={L['precheck_fail']} "
          f"attempts={L['attempts']} filled={L['filled']} zero_days={L['zero_days']} missing_days={L['missing_days']} "
          f"可执行率={rate(L['attempts'],L['issued'])} 填充率={rate(L['filled'],L['attempts'])}")
for leg,L in pledger.items():
    print(f"PROBE {leg} kind={L['kind']} issued={L['issued']} attempts={L['attempts']} filled={L['filled']} "
          f"zero_days={L['zero_days']} missing_days={L['missing_days']} "
          f"可执行率={rate(L['attempts'],L['issued'])} 填充率={rate(L['filled'],L['attempts'])}")
tot={k:sum(ledger[l][k] for l in ledger) for k in ["issued","precheck_fail","attempts","filled"]}
print(f"TOTAL(四腿合并仅描述) issued={tot['issued']} precheck_fail={tot['precheck_fail']} attempts={tot['attempts']} filled={tot['filled']} "
      f"可执行率={rate(tot['attempts'],tot['issued'])} 填充率={rate(tot['filled'],tot['attempts'])}")

# 唯一归属: 每构造信号恰一终类, id不重复, 分区守恒
all_sigs=[s for ld in mixed+probes for s in ld.get("signals",[])]
term_all=Counter(s["_terminal"] for s in all_sigs if "_terminal" in s)
print(f"TERMINAL {dict(term_all)} constructed_signals={len(all_sigs)} classified={sum(term_all.values())}")
ck("每信号唯一终类: classified==constructed", sum(term_all.values())==len(all_sigs))
ck("id无重复", len(ids+pids)==len(set(ids+pids))==len(all_sigs))
for name,L in list(ledger.items())+list(pledger.items()):
    ck(f"{name} 分区 filled<=attempts=executable<=issued 且 issued=precheck+attempts",
       L["filled"]<=L["attempts"]<=L["issued"] and L["issued"]==L["precheck_fail"]+L["attempts"])
ck("62账 issued=3 precheck=1 attempts=2 filled=1", (ledger["62"]["issued"],ledger["62"]["precheck_fail"],ledger["62"]["attempts"],ledger["62"]["filled"])==(3,1,2,1))
ck("2139双失败62-2只记PRECHECK_FAIL一次且原因并列", mixed[0]["signals"][1]["_terminal"]=="PRECHECK_FAIL" and mixed[0]["signals"][1]["_reasons"]==["ISST_BLANK_1209_1211","sealed"])
ck("2139事后非ST不回改62-2", mixed[0]["signals"][1]["_terminal"]=="PRECHECK_FAIL")
ck("W4账 issued=2(未发出不计) precheck=1 attempts=1 filled=0", (ledger["W4"]["issued"],ledger["W4"]["precheck_fail"],ledger["W4"]["attempts"],ledger["W4"]["filled"])==(2,1,1,0))
ck("C2b只打填充(W4 attempts含之, precheck不含)", mixed[1]["signals"][1]["_terminal"]=="ATTEMPT_UNFILLED")
ck("恐慌A零发出 zero_days=1 两率NA不推进", ledger["恐慌"]["kind"]=="A" and ledger["恐慌"]["zero_days"]==1 and rate(0,0)=="NA")
ck("C2a只打可执行(0932 precheck=1不入填充分母)", ledger["正式09:32"]["precheck_fail"]==1 and ledger["正式09:32"]["attempts"]==1)
ck("B全事前失败 可执行0/2 填充NA非0%", pledger["探针B全事前失败"]["kind"]=="B" and rate(pledger["探针B全事前失败"]["filled"],pledger["探针B全事前失败"]["attempts"])=="NA")
ck("A无证据改记C1 missing_days=1不编分母", pledger["探针A无证据"]["kind"]=="C1" and pledger["探针A无证据"]["issued"]==0 and pledger["探针A无证据"]["missing_days"]==1)
ck("C1 missing_days=1 issued=0两率NA", pledger["探针C1"]["missing_days"]==1 and pledger["探针C1"]["issued"]==0)
ck("四腿合并 issued=7 precheck=3 attempts=4 filled=2", (tot["issued"],tot["precheck_fail"],tot["attempts"],tot["filled"])==(7,3,4,2))
# 2137判停表机检 + 首日小n不判停
for n in MILESTONES:
    lo,hi=wilson(STOP_MAX[n],n); lo2,hi2=wilson(STOP_MAX[n]+1,n)
    ck(f"里程碑{n} 判停界{STOP_MAX[n]} Wilson上界<0.90且+1不判停", hi<0.90<=hi2)
    if PASS_MIN[n] is not None:
        ck(f"里程碑{n} 达标界{PASS_MIN[n]} Wilson下界>=0.90且-1不达标",
           wilson(PASS_MIN[n],n)[0]>=0.90>wilson(PASS_MIN[n]-1,n)[0])
ck("首日各腿n<30不判停(只审计线另查)", all(judge(ledger[l]["attempts"],ledger[l]["issued"]) in ("NA","未达里程碑") for l in ledger))
ck("0/0判NA不判停", judge(0,0)=="NA")
print(f"SUMMARY checks={len(checks)} pass={sum(c for _,c in checks)} fail={sum(not c for _,c in checks)}")
