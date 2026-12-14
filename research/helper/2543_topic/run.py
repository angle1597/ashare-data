#!/usr/bin/env python3
"""2543 纸面跟踪对账: 09:32信号 vs 实际次日/计划入场日开盘价.
只对账真实存在的记录:
 A) 09:32每日选股日志 daily-pick-log.md (本地goal-4): 2026-12-11强制票1只, 12-14空仓跳过.
 B) 替代口径1: helper947 paper_log_recon (2026-12-01..12-11, 自注"对账行非正式纸面信号")
 C) 替代口径2: helper763 W4 paper_log.csv (2026-09-09起 W4候选纸面日志)
开盘价独立核对源: ~/workspace/data-3y 主板日线 (至2026-12-11).
偏差 = 入场日开盘/记录价-1. 开盘涨停(买不进代理)=开盘/前收>=1.095; 一字涨停=open=high=low=close且涨幅>=9.5%.
"""
import json, os
import numpy as np, pandas as pd

HOME = os.path.expanduser("~")
OUT = os.path.dirname(os.path.abspath(__file__))
DATA3Y = f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
RECON = f"{HOME}/workspace/helper947/paper_log_recon_20261201_1211.csv"
W4LOG = f"{HOME}/workspace/helper763/paper_log.csv"
PICKLOG = f"{HOME}/workspace/goals/goal-4/hidden_files/daily-pick-log.md"

lines = []
def p(s=""):
    lines.append(str(s)); print(s)

def stats(x):
    x = np.asarray([v for v in x if v is not None and np.isfinite(v)], float)
    if len(x) == 0: return dict(n=0)
    return dict(n=int(len(x)), mean=float(x.mean()), median=float(np.median(x)),
                p10=float(np.percentile(x, 10)), p90=float(np.percentile(x, 90)),
                min=float(x.min()), max=float(x.max()))

def fmt(s):
    if s.get("n", 0) == 0: return "n=0 未核实"
    return (f"n={s['n']} mean={s['mean']*100:+.2f}% median={s['median']*100:+.2f}% "
            f"p10={s['p10']*100:+.2f}% p90={s['p90']*100:+.2f}% min={s['min']*100:+.2f}% max={s['max']*100:+.2f}%")

# ---- 日线 ----
bars = pd.read_csv(DATA3Y, usecols=["date","code","open","high","low","close","prev_close","source"],
                   dtype={"code": str})
bars["code"] = bars["code"].str.zfill(6)
latest = bars["date"].max()
idx = {(r.date, r.code): r for r in bars.itertuples(index=False)}
p(f"日线源 data-3y rows={len(bars)} latest={latest} sources={sorted(bars['source'].unique())}")

def bar(date, code):
    return idx.get((date, code))

def classify(date, code):
    """返回 dict: open, prev_close, open_chg, limit_open, yizi, missing"""
    b = bar(date, code)
    if b is None or not np.isfinite(b.open):
        return dict(missing=True)
    chg = b.open / b.prev_close - 1 if b.prev_close and np.isfinite(b.prev_close) else np.nan
    return dict(missing=False, open=float(b.open), prev_close=float(b.prev_close),
                open_chg=float(chg), limit_open=bool(chg >= 0.095),
                yizi=bool(b.open == b.high == b.low == b.close and chg >= 0.095))

res = {"data_latest": latest}

# ---- A) 09:32 真实记录 (自 daily-pick-log.md 提取, 脚本核对文件存在) ----
p("\n== A) 09:32每日选股真实记录 ==")
p(f"picklog exists={os.path.exists(PICKLOG)}")
# 提取字段: 信号日2026-12-11, 代码002197, 记录价11.36(2026-12-08收盘,排名T日), 计划入场2026-12-11开盘, 价带10.31-12.44
# 2026-12-12/13非交易日无票; 2026-12-14强制#1 002268 +100.33%触发>=80%护栏跳过, 纸面空仓(无入场记录)
a = dict(signal_date="2026-12-11", code="002197", record_price=11.36, record_price_date="2026-12-08",
         planned_entry="2026-12-11", band=[10.31, 12.44])
c = classify(a["planned_entry"], a["code"])
a.update(c); a["dev_vs_record"] = c["open"] / a["record_price"] - 1
a["in_band"] = bool(a["band"][0] <= c["open"] <= a["band"][1])
# 字面"次一交易日"=2026-12-14, 日线未到
a["next_day"] = "2026-12-14"; a["next_day_open"] = "未核实(日线至2026-12-11)"
p(f"A1 {a['signal_date']} {a['code']} 记录价{a['record_price']}({a['record_price_date']}收盘) "
  f"计划入场{a['planned_entry']}开盘={c['open']} 前收={c['prev_close']} 开盘涨幅={c['open_chg']*100:+.2f}% "
  f"偏差vs记录价={a['dev_vs_record']*100:+.2f}% 价带内={a['in_band']} 开盘涨停={c['limit_open']} 一字={c['yizi']}")
p("A2 2026-12-14 强制#1跳过(>=80%护栏) 纸面空仓 无入场记录; 12-12/13非交易日")
p(f"A样本: 实际入场记录1只, 空仓1日 -> 小样本, 不外推; 字面次日(12-14)开盘未核实")
res["A_0932"] = a

# ---- B) helper947 recon ----
p("\n== B) 替代1 helper947 recon SIGNAL行 (自注非正式纸面信号) ==")
rb = pd.read_csv(RECON, dtype=str)
sig = rb[rb["row_type"] == "SIGNAL"].copy()
p(f"rows total={len(rb)} SIGNAL={len(sig)} NO_SIGNAL={len(rb)-len(sig)} dates={sig['signal_date'].min()}..{sig['signal_date'].max()}")
brows = []
for r in sig.itertuples(index=False):
    code = str(r.sym)[-6:]
    rec = float(r.signal_close_prev)
    ed = r.assumed_exec_date
    rec_open = None
    try: rec_open = float(r.assumed_exec_open)
    except (TypeError, ValueError): pass
    if not isinstance(ed, str) or len(ed) != 10:
        brows.append(dict(signal_date=r.signal_date, code=code, record_price=rec,
                          entry_date=None, missing=True, reason="入场日在面板外/未核实"))
        continue
    cc = classify(ed, code)
    if cc["missing"]:
        brows.append(dict(signal_date=r.signal_date, code=code, record_price=rec,
                          entry_date=ed, missing=True, reason="日线无行(停牌/无数据未区分)"))
        continue
    brows.append(dict(signal_date=r.signal_date, code=code, record_price=rec, entry_date=ed,
                      missing=False, open=cc["open"], recorded_open=rec_open,
                      open_match=(abs(cc["open"] - rec_open) < 0.005 if rec_open else None),
                      dev=cc["open"] / rec - 1, open_chg=cc["open_chg"],
                      limit_open=cc["limit_open"], yizi=cc["yizi"]))
    p(f"B {r.signal_date}->{ed} {code} 记录价{rec} 记录开盘{rec_open} 日线开盘{cc['open']} "
      f"偏差={brows[-1]['dev']*100:+.2f}% 开盘涨幅={cc['open_chg']*100:+.2f}% 涨停开={cc['limit_open']}")
bok = [x for x in brows if not x["missing"]]
p(f"B偏差 {fmt(stats([x['dev'] for x in bok]))}")
p(f"B买不进(开盘涨停) {sum(x['limit_open'] for x in bok)}/{len(bok)} 一字 {sum(x['yizi'] for x in bok)}/{len(bok)} "
  f"缺失 {len(brows)-len(bok)}/{len(brows)} 记录开盘与日线一致 {sum(1 for x in bok if x['open_match'])}/{len(bok)}")
res["B_recon"] = dict(n_signal=len(brows), n_ok=len(bok), dev=stats([x["dev"] for x in bok]),
                      limit_open=sum(x["limit_open"] for x in bok), yizi=sum(x["yizi"] for x in bok),
                      missing=len(brows)-len(bok), rows=brows)

# ---- C) helper763 W4 paper_log ----
p("\n== C) 替代2 helper763 W4 paper_log ==")
w = pd.read_csv(W4LOG, dtype={"code": str})
w["code6"] = w["code"].str[-6:]
p(f"rows={len(w)} signal_dates={w['signal_date'].min()}..{w['signal_date'].max()} status={w['status'].value_counts().to_dict()}")
crows = []
for r in w.itertuples(index=False):
    ed = r.entry_date
    if not isinstance(ed, str) or len(ed) != 10:
        crows.append(dict(signal_date=r.signal_date, code=r.code6, missing=True, reason="entry待定(面板外)"))
        continue
    cc = classify(ed, r.code6)
    if cc["missing"]:
        crows.append(dict(signal_date=r.signal_date, code=r.code6, entry_date=ed, missing=True,
                          reason="日线无行(停牌/无数据未区分)"))
        continue
    rec_open = float(r.entry_open) if pd.notna(r.entry_open) else None
    crows.append(dict(signal_date=r.signal_date, code=r.code6, entry_date=ed, missing=False,
                      record_price=float(r.signal_close), open=cc["open"], recorded_open=rec_open,
                      open_match=(abs(cc["open"] - rec_open) < 0.005 if rec_open else None),
                      dev=cc["open"] / float(r.signal_close) - 1, open_chg=cc["open_chg"],
                      limit_open=cc["limit_open"], yizi=cc["yizi"], status=r.status))
cok = [x for x in crows if not x["missing"]]
p(f"C偏差(入场开盘/信号收盘-1) {fmt(stats([x['dev'] for x in cok]))}")
p(f"C买不进(开盘涨停>=9.5%) {sum(x['limit_open'] for x in cok)}/{len(cok)}={sum(x['limit_open'] for x in cok)/len(cok)*100:.2f}% "
  f"一字涨停 {sum(x['yizi'] for x in cok)}/{len(cok)} 缺失/待定 {len(crows)-len(cok)}/{len(crows)}")
from collections import Counter
p(f"C缺失原因 {dict(Counter(x['reason'] for x in crows if x['missing']))} "
  f"明细 {[(x['signal_date'],x['code'],x.get('entry_date')) for x in crows if x['missing'] and 'entry_date' in x]}")
p(f"C记录开盘与data-3y一致 {sum(1 for x in cok if x['open_match'])}/{len(cok)} "
  f"不一致 {sum(1 for x in cok if x['open_match'] is False)}")
for x in [x for x in cok if x["open_match"] is False][:10]:
    p(f"  mismatch {x['signal_date']}->{x['entry_date']} {x['code']} 记录{x['recorded_open']} 日线{x['open']}")
# 奇偶分半 (代码末位)
for name, subset in [("奇", [x for x in cok if int(x["code"][-1]) % 2 == 1]),
                     ("偶", [x for x in cok if int(x["code"][-1]) % 2 == 0])]:
    p(f"C{name}半 偏差 {fmt(stats([x['dev'] for x in subset]))} "
      f"开盘涨停 {sum(x['limit_open'] for x in subset)}/{len(subset)}")
res["C_w4"] = dict(n=len(crows), n_ok=len(cok), dev=stats([x["dev"] for x in cok]),
                   limit_open=sum(x["limit_open"] for x in cok), yizi=sum(x["yizi"] for x in cok),
                   missing=len(crows)-len(cok),
                   open_match=sum(1 for x in cok if x["open_match"]),
                   odd=dict(dev=stats([x["dev"] for x in cok if int(x["code"][-1]) % 2 == 1]),
                            limit_open=sum(x["limit_open"] for x in cok if int(x["code"][-1]) % 2 == 1)),
                   even=dict(dev=stats([x["dev"] for x in cok if int(x["code"][-1]) % 2 == 0]),
                             limit_open=sum(x["limit_open"] for x in cok if int(x["code"][-1]) % 2 == 0)))

p("\nchecks: A记录1只偏差已算; B/C记录开盘经data-3y独立核对; 缺失单列; 小样本不外推; 无敏感字段输出")
with open(f"{OUT}/output.txt", "w") as f: f.write("\n".join(lines) + "\n")
with open(f"{OUT}/results.json", "w") as f: json.dump(res, f, ensure_ascii=False, indent=1, default=str)
print("exit0")
