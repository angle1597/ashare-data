#!/usr/bin/env python3
"""4307 评分板<60台账近5日连续性与换手重叠度审计: 只审计本地可核实源, 无台账fail-closed不造数."""
import os, re
from datetime import datetime
from zoneinfo import ZoneInfo
HOME=os.path.expanduser("~"); HW=os.path.join(HOME,"workspace/helper-work")
now=datetime.now(ZoneInfo("Asia/Shanghai"))
print("4307 评分板<60台账近5日连续性与换手重叠度审计 (formal_pass=0, fail-closed)")
print(f"now_cst={now:%Y-%m-%d %H:%M:%S} CST today_cst={now:%Y-%m-%d} weekday={now:%A}")
print("trial_count=1 audit_only=1 backtest_run=0 browser_opened=0 backfill_attempted=0")
# 1) parse prior outputs
keys=["structured_ledger_files","ledger_rows","collect_days","collect_days_accumulated",
"judgement_sample_excluded_lt60","judgement_sample_control_ge60","named_files",
"single_day_snapshots","other_docs","rows_collected_today"]
for n in (4254,4259,4283):
    p=os.path.join(HW,f"{n}_topic/output.txt"); rp=os.path.join(HW,f"{n}_topic/report.md")
    print(f"src_{n}_output_exists={int(os.path.exists(p))} src_{n}_report_exists={int(os.path.exists(rp))}")
    txt=open(p,encoding="utf-8",errors="ignore").read() if os.path.exists(p) else ""
    for k in keys:
        m=re.findall(rf"(?m)^{re.escape(k)}=([^\s]+)",txt)
        if m: print(f"src_{n}_{k}={m[-1]}")
    m=re.findall(r"(?m)^verdict=(\S+)",txt)
    if m: print(f"src_{n}_verdict={m[-1]}")
    print(f"src_{n}_formal_pass_0={'formal_pass=0' in txt}")
# 2) bounded re-search same calibre as 4254/4259/4283
roots=[(os.path.join(HOME,"workspace"),1),(HW,2),
(os.path.join(HOME,"workspace/goals/goal-4/hidden_files"),1),
(os.path.join(HOME,"workspace/18w-work"),1)]
pat=re.compile(r"score[-_]?board|评分|workbuddy",re.I)
named=[]; ledgers=[]
need={"collect_date","t_date","code","score","is_first_board"}
for root,depth in roots:
    print(f"search_root={root} max_depth={depth} exists={os.path.isdir(root)}")
    if not os.path.isdir(root): continue
    for cur,dirs,files in os.walk(root):
        rel=os.path.relpath(cur,root); d=0 if rel=="." else rel.count(os.sep)+1
        if d>=depth: dirs[:]=[]
        for f in files:
            if not pat.search(f): continue
            path=os.path.join(cur,f); named.append(path)
            if os.path.splitext(f)[1].lower() in {".csv",".tsv",".json",".ndjson",".parquet"}:
                try:
                    head=open(path,encoding="utf-8",errors="ignore").read(8192).lower()
                except OSError: head=""
                if all(k in head for k in need): ledgers.append(path)
named=sorted(set(named)); ledgers=sorted(set(ledgers))
snap=[p for p in named if re.fullmatch(r"score-board-\d{8}\.md",os.path.basename(p))]
print(f"scoreboard_named_files={len(named)}")
for p in sorted(named):
    tag="SNAPSHOT(single-day, not ledger)" if p in snap else "OTHER(replication/prereg/doc, not ledger)"
    print(tag, os.path.relpath(p,HOME))
print("== 漏斗(fail-closed) ==")
print(f"named_files={len(named)}")
print(f"single_day_snapshots={len(snap)}")
print(f"other_docs={len(named)-len(snap)}")
print(f"structured_ledger_files={len(ledgers)}")
# ledger rows only countable if ledger exists; else 0 per prior calibre
ledger_rows=0; collect_days=0
if ledgers:
    # generic count would need schema validation; do not fabricate parsing here
    print("ledger_present_unparsed=1 note=须按4254字段逐行校验后才可计行,本审计不猜解析")
else:
    print("ledger_present_unparsed=0")
print(f"ledger_rows={ledger_rows}")
print(f"collect_days={collect_days}")
print("judgement_sample_excluded_lt60=0")
print("judgement_sample_control_ge60=0")
print("== 近5日连续性(定义写死, 无数据不可算) ==")
print("continuity_def=近5个交易日中collect_date去重天数/5; 另报相邻采集日间隔与missing/stale_rejected计数; 交易日历须窗前核对")
print("recent5_collect_days=未核实(collect_days=0,无collect_date可数,分母近5交易日亦未核实)")
print("recent5_continuity_rate=未核实(无数据不可算,不记0冒充连续性=0的实测,亦不回填)")
print("adjacent_gap_days=未核实 missing_days_recent5=未核实 stale_rejected_recent5=未核实")
print("== 换手重叠度(定义写死, 无数据不可算) ==")
print("overlap_def=相邻两采集日<60排除组code集合Jaccard=|A∩B|/|A∪B|; 换手=1-Jaccard; 另报新进/退出/留存只数; 对照组>=60同口径")
print("lt60_jaccard_adjacent=未核实(无逐日code集合) lt60_turnover_adjacent=未核实")
print("lt60_new_exit_retained=未核实 control_ge60_jaccard=未核实 control_ge60_turnover=未核实")
print("note=单日快照score-board-20261214.md不构成逐日集合,不得与空集算重叠; 421代理分集合不得冒充原榜<60集合")
print("== 三档成本/两段/对照组 ==")
print("cost_tiers=未核实(无判定样本与收益,0.1%/0.5%/1.0%等任何三档成本净值均不可算,不造数)")
print("two_segments=未核实(无采集日序列,前后两半/奇偶分半均不可分,不跑五线)")
print("control_group=未核实(judgement_sample_control_ge60=0,无对照组收益差/t值可算)")
print("first_collect_window=2026-12-16 09:00-09:25 Asia/Shanghai(4259/4283口径,交易日历未核实,窗未到不提前采)")
print("verdict=FAIL_CLOSED_NO_LEDGER_CONTINUITY_OVERLAP_UNVERIFIED")
print("formal_pass=0")
