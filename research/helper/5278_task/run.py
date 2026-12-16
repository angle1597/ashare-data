#!/usr/bin/env python3
"""5278 财报亏损过滤时点审计: 三主线一切财报/亏损/eps过滤字段是否用公告日(pubDate)后可得值,
有无报告期(statDate)值提前使用的未来函数. 只审计不改冻结定义, formal_pass=0, 不重跑收益.
证据: 代码行关键词扫描(62沿5200引擎链+5194前身 / 548 / 632) + fin_bs字段日期分布
+ 548事件链原样复刻(pubDate->买入日间隔, eps_prev上一期pubDate时点, 重述去重keep-first)
+ 误用statDate反事实(提前天数/多纳事件). 依赖 18w-work/data/fin_bs.csv.gz + cache_full5_v2.npz."""
import bisect, datetime as dt, os, re
from collections import Counter
import numpy as np, pandas as pd
W = os.path.expanduser("~/workspace/18w-work"); DATA = W + "/data"

# ---------- 1. 代码行证据: 财报/亏损/eps 字段关键词扫描 ----------
print("== CODE EVIDENCE (financial-field keyword scan) ==")
KEYS = r"eps|netProfit|roeAvg|npMargin|gpMargin|MBRevenue|totalShare|pubDate|statDate|fin_bs|亏损|净利|财报"
for path in [os.path.expanduser("~/workspace/5200_task/run.py"),
             os.path.expanduser("~/workspace/5194_task/run.py"),
             f"{W}/548_qturn_lowcold.py",
             f"{W}/632_bidincseq_lowcold.py"]:
    lines = open(path).read().splitlines()
    hits = [(i, ln.strip()) for i, ln in enumerate(lines, 1) if re.search(KEYS, ln, re.I)]
    print(f"-- {path} ({len(lines)} lines) fin_keyword_hits={len(hits)}")
    for i, ln in hits:
        print(f"   L{i}: {ln[:130]}")

# ---------- 2. fin_bs 字段与日期分布 ----------
fin_raw = pd.read_csv(f"{DATA}/fin_bs.csv.gz", dtype={"code": str})
print(f"\n== FIN_BS == rows={len(fin_raw)} cols={list(fin_raw.columns)} codes={fin_raw.code.nunique()}")
fin = fin_raw.dropna(subset=["epsTTM", "pubDate", "statDate"]).copy()
print(f"funnel: raw={len(fin_raw)} dropna(epsTTM,pubDate,statDate)={len(fin)} "
      f"dropped={len(fin_raw)-len(fin)} epsTTM_missing={int(fin_raw.epsTTM.isna().sum())}")
fin["statDate"] = pd.to_datetime(fin.statDate); fin["pubDate"] = pd.to_datetime(fin.pubDate)
print(f"statDate {fin.statDate.min().date()}..{fin.statDate.max().date()} "
      f"pubDate {fin.pubDate.min().date()}..{fin.pubDate.max().date()}")
lag = (fin.pubDate - fin.statDate).dt.days
print(f"pub-stat lag days: min={lag.min()} p10={lag.quantile(.1):.0f} median={lag.median():.0f} "
      f"p90={lag.quantile(.9):.0f} max={lag.max()} pub<stat={(lag<0).sum()} pub==stat={(lag==0).sum()}")
for mo in (3, 6, 9, 12):
    sub = lag[fin.statDate.dt.month == mo]
    print(f"  stat_month={mo:02d} n={len(sub)} lag median={sub.median():.0f} p10={sub.quantile(.1):.0f} "
          f"p90={sub.quantile(.9):.0f} max={sub.max()}")
print(f"stat_month dist={dict(sorted(Counter(fin.statDate.dt.month).items()))}")
dup = fin.groupby(["code", "statDate"]).size()
print(f"dup (code,statDate) groups>1: {int((dup>1).sum())} extra_rows={int((dup-1).clip(lower=0).sum())} max_group={int(dup.max())}")
print(f"epsTTM<=0 share={float((fin.epsTTM<=0).mean()):.4f} netProfit<=0 share="
      f"{float((fin.netProfit<=0).mean()):.4f} (netProfit nonnull={int(fin.netProfit.notna().sum())})")

# ---------- 3. 548 事件链原样复刻 (548 L36-61 口径) ----------
d = np.load(f"{DATA}/cache_full5_v2.npz", allow_pickle=False)
C = d["C"].astype(float); days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
code_idx = {}
for i, s in enumerate(syms): code_idx.setdefault(s[-6:], i)
s_idx, e_idx = days.index("2021-01-04"), days.index("2026-11-30")

f = fin.sort_values(["code", "statDate", "pubDate"]).drop_duplicates(subset=["code", "statDate"], keep="first").copy()
print(f"\n== 548 REPLICA == funnel: dropna={len(fin)} dedup(code,statDate)keep-first-pubDate={len(f)}")
f["eps_prev"] = f.groupby("code").epsTTM.shift(1)
f["stat_prev"] = f.groupby("code").statDate.shift(1)
f["pub_prev"] = f.groupby("code").pubDate.shift(1)
m = f[(f.statDate.dt.month.isin([3, 6, 9])) & (f.epsTTM > 0) & (f.eps_prev < 0)].copy()
m = m.sort_values("pubDate").drop_duplicates(subset=["code", "statDate"], keep="first")
print(f"qturn_raw(non-annual epsTTM neg->pos)={len(m)} (frozen json qturn_raw=837)")
m["code6"] = m.code.str[-6:]
allr = m.sort_values(["code6", "pubDate"])
keep, last = [], {}
for _, r in allr.iterrows():
    dd = r.pubDate.date()
    if r.code6 not in last or (dd - last[r.code6]).days > 180:
        keep.append(r); last[r.code6] = dd
ev = pd.DataFrame(keep)
print(f"after 180d dedup={len(ev)} (frozen dedup=835)")
ev["buy_idx"] = [bisect.bisect_right(days, x.strftime("%Y-%m-%d")) for x in ev.pubDate]
ev["mapped"] = (ev.buy_idx < T) & ev.code6.isin(code_idx)
cells = len(set(zip(ev.buy_idx[ev.mapped], ev.code6[ev.mapped])))
print(f"mapped(buy day exists & code in panel)={int(ev.mapped.sum())} distinct(buy_day,code)cells={cells} "
      f"(frozen mapped=827 counts inc-matrix cells; {int(ev.mapped.sum())-cells} events collide same code+buy day) "
      f"unmapped_no_buyday={int((ev.buy_idx>=T).sum())} unmapped_code_not_panel={int((~ev.code6.isin(code_idx)).sum())}")
inwin = ev[ev.mapped & (ev.buy_idx >= s_idx) & (ev.buy_idx <= e_idx)].copy()
print(f"buy day in window 2021-01-04..2026-11-30={len(inwin)} (frozen signal_before_lowcold=637)")

# 信号日/买入日 与 pubDate / statDate 间隔
for tag, sub in [("all_dedup_events", ev), ("in_window_events", inwin)]:
    lg = (sub.pubDate - sub.statDate).dt.days
    print(f"[{tag}] n={len(sub)} pub-stat lag days median={lg.median():.0f} p10={lg.quantile(.1):.0f} "
          f"p90={lg.quantile(.9):.0f} min={lg.min()} max={lg.max()}")
    print(f"[{tag}] stat_month={dict(sorted(Counter(sub.statDate.dt.month).items()))} "
          f"pub_year={dict(sorted(Counter(sub.pubDate.dt.year).items()))}")
buy_dates = pd.to_datetime([days[i] for i in inwin.buy_idx])
gap_pub = (buy_dates - inwin.pubDate.reset_index(drop=True)).dt.days
print(f"buy_day - pubDate calendar days: min={gap_pub.min()} median={gap_pub.median():.0f} "
      f"p90={gap_pub.quantile(.9):.0f} max={gap_pub.max()} violations(buy<=pub)={int((gap_pub<=0).sum())} "
      f"dist={dict(sorted(Counter(gap_pub).items())[:8])}")
# eps_prev 时点: 上一期报告的 pubDate 是否 <= 本期 pubDate (信号日已知性)
pp = inwin.dropna(subset=["pub_prev"])
print(f"eps_prev: n={len(pp)} prev_pub>curr_pub violations={int((pp.pub_prev>pp.pubDate).sum())} "
      f"prev_pub==curr_pub={int((pp.pub_prev==pp.pubDate).sum())} "
      f"curr_pub-prev_pub days median={(pp.pubDate-pp.pub_prev).dt.days.median():.0f} "
      f"min={(pp.pubDate-pp.pub_prev).dt.days.min()}")
sgap = (pp.statDate - pp.stat_prev).dt.days
print(f"eps_prev stat gap days: median={sgap.median():.0f} dist_top={Counter(sgap).most_common(5)} "
      f"gap>120d(not immediate prior quarter)={int((sgap>120).sum())} gap<=0={int((sgap<=0).sum())}")
# 重述: 事件行在原始 fin 中是否有更晚 pubDate 的同 (code,statDate) 行, eps 符号是否翻转
raw_key = fin.set_index(["code", "statDate"])
n_later = n_signflip = n_valdiff = 0
for _, r in inwin.iterrows():
    try: rows = raw_key.loc[(r.code, r.statDate)]
    except KeyError: continue
    if isinstance(rows, pd.Series): continue
    later = rows[rows.pubDate > r.pubDate]
    if len(later):
        n_later += 1
        if (later.epsTTM != r.epsTTM).any(): n_valdiff += 1
        if (later.epsTTM <= 0).any(): n_signflip += 1
print(f"restatement check in_window n={len(inwin)}: with later-pubDate dup row={n_later} "
      f"later epsTTM differs={n_valdiff} later epsTTM<=0(sign would flip)={n_signflip} "
      f"(keep-first takes earliest pubDate version)")

# ---------- 4. 反事实: 误用 statDate 作信号日 ----------
print("\n== COUNTERFACTUAL statDate-as-signal (548 events) ==")
ev2 = ev.copy()
ev2["buy_idx_stat"] = [bisect.bisect_right(days, x.strftime("%Y-%m-%d")) for x in ev2.statDate]
both = ev2[(ev2.buy_idx >= s_idx) & (ev2.buy_idx <= e_idx)]  # in-window only; pre-panel events clamp to idx0
adv_cal = np.array([(dt.date.fromisoformat(days[a]) - dt.date.fromisoformat(days[b])).days
                    for a, b in zip(both.buy_idx, both.buy_idx_stat)])
adv_td = (both.buy_idx - both.buy_idx_stat).to_numpy()
print(f"same dedup events n={len(both)} buy advance if statDate used: calendar days median={np.median(adv_cal):.0f} "
      f"p10={np.percentile(adv_cal,10):.0f} p90={np.percentile(adv_cal,90):.0f} max={adv_cal.max()}; "
      f"trading days median={np.median(adv_td):.0f} p90={np.percentile(adv_td,90):.0f} max={adv_td.max()}")
in_pub = set(zip(ev2.code6[(ev2.buy_idx>=s_idx)&(ev2.buy_idx<=e_idx)], ev2.statDate[(ev2.buy_idx>=s_idx)&(ev2.buy_idx<=e_idx)]))
in_stat = set(zip(ev2.code6[(ev2.buy_idx_stat>=s_idx)&(ev2.buy_idx_stat<=e_idx)], ev2.statDate[(ev2.buy_idx_stat>=s_idx)&(ev2.buy_idx_stat<=e_idx)]))
print(f"window membership same events: pubDate-buy in window={len(in_pub)} statDate-buy in window={len(in_stat)} "
      f"extra_under_statDate={len(in_stat-in_pub)} lost_under_statDate={len(in_pub-in_stat)}")
# 180d dedup 也按 statDate 重做 (误用全链)
keep2, last2 = [], {}
for _, r in m.sort_values(["code6", "statDate"]).iterrows():
    dd = r.statDate.date()
    if r.code6 not in last2 or (dd - last2[r.code6]).days > 180:
        keep2.append(r); last2[r.code6] = dd
ev3 = pd.DataFrame(keep2)
ev3["buy_idx"] = [bisect.bisect_right(days, x.strftime("%Y-%m-%d")) for x in ev3.statDate]
n_stat_win = int(((ev3.buy_idx>=s_idx)&(ev3.buy_idx<=e_idx)&ev3.code6.isin(code_idx)).sum())
print(f"full-chain statDate misuse: dedup={len(ev3)} buy-in-window={n_stat_win} vs pubDate chain {len(inwin)} "
      f"diff={n_stat_win-len(inwin):+d}")
print(f"fin_bs latest pubDate={fin.pubDate.max().date()} events pub in 2026={int((ev.pubDate.dt.year==2026).sum())} "
      f"in_window buy in 2026={int((buy_dates.year==2026).sum())}")
print("\nformal_pass=0 (financial-filter timing audit only; no frozen definition changed; no return rerun)")
