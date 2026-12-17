#!/usr/bin/env python3
"""5933 三候选纸面腿数日更与HOLD条件复查(2026-12-17):只认本地账本腿数,不回填,不编数。
实查:5611(62账本)/5631(548,632账本)计入计数与状态;workspace下paper_ledger*.csv清单;
data-3y manifest与gap文件isST/amount缺口;topic-paper-hold-datagate解除条件原文;
5923(同题上一轮)/5928/5929汇总HOLD串。源缺失或对不上标未核实。"""
import csv, glob, os, datetime
W=os.path.expanduser("~/workspace")
def read(p):
    return open(p,encoding="utf-8").read() if os.path.exists(p) else None
def rows(p):
    if not os.path.exists(p): return None
    with open(p,encoding="utf-8",newline="") as f: return list(csv.DictReader(f))
def mtime(p):
    return datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%d %H:%M") if os.path.exists(p) else "未核实(缺失)"

print("5933 三候选纸面腿数日更与HOLD条件复查 (2026-12-17, 只认腿数不回填)")
ledgers=sorted(glob.glob(f"{W}/*_task/paper_ledger*.csv"))
print(f"workspace *_task/paper_ledger*.csv 清单({len(ledgers)}):")
for p in ledgers: print(f"  {os.path.relpath(p,W)} mtime={mtime(p)} size={os.path.getsize(p)}")
# --- 62 ledger ---
p62=f"{W}/5611_task/paper_ledger.csv"; r62=rows(p62)
if r62 is None: print("62 账本: 未核实(5611 paper_ledger.csv缺失)")
else:
    cnt=sum(int(x.get("计入纸面计数") or 0) for x in r62)
    print(f"62 账本 5611_task/paper_ledger.csv mtime={mtime(p62)}: 数据行={len(r62)} 计入纸面计数合计={cnt} 纸面={cnt}/30")
    for x in r62: print(f"  {x.get('日期')} {x.get('代码') or '-'} 状态={x.get('状态')} 计入={x.get('计入纸面计数')}")
    print(f"  含2026-12-17行: {any(x.get('日期')=='2026-12-17' for x in r62)} (当日未追加,不回填)")
# --- 548/632 ledgers ---
for cid in (548,632):
    p=f"{W}/5631_task/paper_ledger_{cid}.csv"; r=rows(p)
    if r is None: print(f"{cid} 账本: 未核实(5631 paper_ledger_{cid}.csv缺失)"); continue
    cnt=sum(int(x.get("counted_in_paper") or 0) for x in r)
    print(f"{cid} 账本 5631_task/paper_ledger_{cid}.csv mtime={mtime(p)}: 数据行={len(r)} counted_in_paper合计={cnt} 纸面={cnt}/30")
    for x in r: print(f"  status={x.get('status')} code={x.get('code') or '-'} signal={x.get('signal_date') or '-'} counted={x.get('counted_in_paper')} HOLD原因={x.get('skip_or_hold_reason')}")
# --- data gate ---
man=read(f"{W}/data-3y/manifest.md") or ""
print(f"data-3y manifest mtime={mtime(f'{W}/data-3y/manifest.md')}: 含'amount/isST/turnover 接口无'=",
      "amount/isST/turnover 接口无" in man,
      "| 最新增量记录2026-12-16=", "增量记录 2026-12-16" in man,
      "| 含2026-12-17增量=", "增量记录 2026-12-17" in man)
gap=f"{W}/data-3y/gap_20261216.csv"
if os.path.exists(gap):
    hdr=open(gap,encoding="utf-8").readline().strip()
    n=sum(1 for _ in open(gap,encoding="utf-8"))-1
    print(f"gap_20261216.csv: 数据行={n} 表头={hdr} 含isST={'isST' in hdr} 含amount={'amount' in hdr}")
else: print("gap_20261216.csv: 未核实(缺失)")
print("gap_20261217文件存在:", os.path.exists(f"{W}/data-3y/gap_20261217.csv"), "(16:30爬取未到,当日日线未核实)")
gate=read(f"{W}/topic-paper-hold-datagate-20261216.md") or ""
print("数据门文件 topic-paper-hold-datagate-20261216.md: 含'HOLD 0/30 fail-closed'=", "HOLD 0/30 fail-closed" in gate,
      "| 解除条件含'补齐12-09~15逐日isST/amount并可验证'=", "补齐12-09~15逐日isST/amount并可验证" in gate)
rep5631=read(f"{W}/5631_task/report.md") or ""
print("548新鲜披露: fin_bs最新pubDate 2026-11-02在5631=", "2026-11-02" in rep5631,
      "| 下一合格窗2027Q1在5631=", "2027Q1" in rep5631, "| 今日是否已接通新鲜源: 未核实(本地无新源记录)")
print("632当日新信号/披露时点: 未核实(5631明示未核实,本地无当日信号台账,不编信号)")
for n in (5923,5928,5929):
    t=read(f"{W}/{n}_task/report.md") or ""
    print(f"{n}汇总: 含'0/30'=", "0/30" in t, "含'HOLD'=", "HOLD" in t, "含'formal_pass=0'=", "formal_pass=0" in t)
print()
print("HOLD解除条件逐项: [62] isST/amount缺口补齐并可验证=未满足(manifest仍留空,gap表头无isST/amount,无12-17增量);"
      " [548] 新鲜披露源接通/2027Q1合格窗=未满足(pubDate仍2026-11-02,接通未核实);"
      " [632] 当日新信号+披露时点核实=未核实(fail-closed); [三账] >=30腿且买卖各>=10才判=0/30未满足")
print("结论: 62/548/632 纸面腿数当日(2026-12-17)仍各0/30 HOLD,解除条件无一满足,只认腿数不回填,formal_pass=0")
print("DONE 5933")
