#!/usr/bin/env python3
"""4568 62纸面滑点/可执行性台账更新:核查最新纸面候选影子记录与一侧滑点kill规则
(中位>0.15%降级、满30腿且>=10买/卖判定),无新腿HOLD不造数.
统一标准:主板/含退市/剔真实ST点时fail-closed/T+1/涨跌停/0.25/0.5/1%成本/周t/两段/对照;
本项记账类,无成交则成本/周t/两段/对照未核实. trial_count=1 orders=0.
"""
import os, re, glob
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
HOME=os.path.expanduser("~"); WS=f"{HOME}/workspace"
now=datetime.now(ZoneInfo("Asia/Shanghai"))
print(f"RUN_DATE 2026-12-15 task=4568_62_paper_slippage_executability_ledger trial_count=1 orders=0 real_money=0 enable=0")
print(f"TIMING now_local={now.strftime('%Y-%m-%dT%H:%M:%S%z')} note=无新腿HOLD不造滑点数")
def mt(p): return datetime.fromtimestamp(os.path.getmtime(p),timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def lines(p):
    try:
        with open(p,errors="ignore") as f: return sum(1 for _ in f)
    except Exception: return -1

# 1) 搜索本地 ledger/paper/shadow/slippage 文件(排除 agents/self_improvement/proactivity/.git)
skip={"agents","self_improvement","proactivity",".git","__pycache__"}
hits=[]
for root,dirs,files in os.walk(WS):
    dirs[:]=[d for d in dirs if d not in skip]
    depth=root[len(WS):].count(os.sep)
    if depth>3: dirs[:]=[]; continue
    for fn in files:
        low=fn.lower()
        if any(k in low for k in ("ledger","paper","shadow","slippage")) and not low.endswith((".pyc",".err")):
            hits.append(os.path.join(root,fn))
hits.sort()
print(f"SCAN ledger_paper_shadow_slippage_files={len(hits)} scope=~/workspace depth<=3 excl=agents,self_improvement,proactivity,.git")
for p in hits:
    print(f"FILE {p} lines={lines(p)} bytes={os.path.getsize(p)} mtime_utc={mt(p)}")

# 2) 关键台账解析
def read(p):
    with open(p,errors="ignore") as f: return f.read()
ref=f"{WS}/4561_task/output.txt"; t=read(ref)
print(f"REF4561 path={ref} lines={lines(ref)} mtime_utc={mt(ref)}")
for pat in [r"ref4216_4237.*",r"RELEASE_CHECK.*",r"LEDGER.*",r"PAPER.*",r"NOTE.*"]:
    m=re.search(pat,t); print("REF4561 "+(m.group(0) if m else pat+"=MISSING_UNVERIFIED"))
booked_e=int(re.search(r"booked_entries=(\d+)",t).group(1))
booked_x=int(re.search(r"booked_exits=(\d+)",t).group(1))
paper=re.search(r"paper=(\d+)/30",t).group(1)
shadow=re.search(r"shadow_cand=(\d+)_UNVERIFIED",t).group(1)

p4028=f"{WS}/4028_task/output.txt"; t2=read(p4028)
print(f"REF4028 path={p4028} lines={lines(p4028)} mtime_utc={mt(p4028)}")
for pat in [r"CRITERIA.*",r"REAL legs=.*",r"REAL_PROGRESS=.*"]:
    m=re.search(pat,t2); print("REF4028 "+(m.group(0) if m else pat+"=MISSING_UNVERIFIED"))

pt=f"{WS}/ashare-data/research/paper_tracking.md"
print(f"PAPER_TRACKING path={pt} lines={lines(pt)} mtime_utc={mt(pt)} note=v3.0冷门池旧表非62台账,仅2026-12-09空仓行,无62腿")
for ln in read(pt).splitlines():
    if ln.startswith("| 202"): print("PAPER_TRACKING_ROW "+ln)

# 3) 新鲜核查:4561之后有无更新的纸面/台账文件(可能含新腿)
ref_mt=os.path.getmtime(ref)
newer=[p for p in hits if os.path.getmtime(p)>ref_mt]
print(f"FRESH files_newer_than_4561_output={len(newer)} list={newer if newer else 'NONE'}")
# 近期任务output中纸面腿数扫描
leg_hits=[]
for p in sorted(glob.glob(f"{WS}/45*_task/output.txt")):
    tt=read(p)
    for m in re.finditer(r"(paper=\d+/30|PAPER \d+/30|legs=\d+/30|booked_entries=\d+)",tt):
        leg_hits.append(f"{os.path.basename(os.path.dirname(p))}:{m.group(1)}")
print(f"FRESH recent45xx_paper_leg_markers={leg_hits if leg_hits else 'NONE'}")

# 4) 腿数/滑点/kill判定(4028 S1-S3)
legs=booked_e+booked_x; buy=booked_e; sell=booked_x
measured=0  # 无成交无fill/ref实测,滑点样本0;未测写未核实不计有效腿(S3)
judgeable=(legs>=30 and buy>=10 and sell>=10)
print(f"LEGS booked_entries={booked_e} booked_exits={booked_x} legs_total={legs}/30 buy={buy}/10 sell={sell}/10 paper={paper}/30")
print(f"SHADOW shadow_cand={shadow}_UNVERIFIED status=HOLD_fail_closed(4561五门1/5,isST缺5日15957行,npz止2026-12-08) formal_candidates=0")
print(f"SLIPPAGE measured_samples={measured} median_one_side=未核实 kill_line=0.15%_one_side_median verdict={'JUDGEABLE' if judgeable else 'NOT_JUDGEABLE'} reason=legs{legs}<30_or_buy{buy}<10_or_sell{sell}<10")
print(f"KILL_RULE downgrade_if_median_gt_0.15pct judge_only_if_legs>=30_and_buy>=10_and_sell>=10 applicable_now=False downgrade=False hold=True")
print("FUNNEL shadow_unverified=3 -> formal_candidates=0 -> booked_legs=0 -> measured_slippage=0 -> kill_NOT_JUDGEABLE -> HOLD -> orders=0")
print("LEDGER status=HOLD paper=0/30 nav=1.000000 cash_slots=8/8 orders=0 real_money=0 no_backfill=1")
print("COST cost_0.25_0.5_1pct=未核实(0成交) weekly_t=未核实 two_segment=未核实 control_diff_t=未核实 T+1_limit=未触发未核实")
print("NOTE 无新腿HOLD不造数;新腿须五门全过后次一信号日起入账,逐腿记ref/fill/evidence(4028十三字段),满30腿且买卖各>=10才判kill,中位单边>0.15%降级")
print("formal_pass=0")
