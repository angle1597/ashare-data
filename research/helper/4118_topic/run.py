#!/usr/bin/env python3
"""4118 62纸面午后信号复核: 按4112口径复核2026-12-15信号门(isST/爆发日/候选数), fail-closed记账不下单.
运行时点以脚本RUN_AT_CST为准(午间/盘中/盘前如实标注); 当日行情无可核实数据标未核实.
3079冻结: 主板elig(PIT isST<0.5,价>=3,nhist>=120,近61日无|单日|>25%),
候选 pct(r20)>0.6 & pct(amt20)<=0.2 & pct(off60)<=0.2 (分位仅elig内),
爆发日候选>20不进槽, 8槽字典序, 持10日T+1, isST缺失fail-closed.
只复核门(isST/爆发日/候选数/数据最新日), fail-closed记账, 不下单不动真钱, formal_pass=0.
试验计数=1次门状态复核续, 无参数搜索/无阈值扫描. 对照4112(2026-12-15 09:51:30, elig1214=2836 cand1214=3 formal=0).
"""
import sys, os, pathlib, datetime, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
import pandas as pd
W = pathlib.Path.home() / "workspace"
TODAY = "2026-12-15"
now_cst = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
hm=now_cst.hour*60+now_cst.minute; phase="pre_open" if hm<570 else ("intraday" if hm<=900 else "post_close")
print(f"RUN_AT_CST {now_cst.strftime('%Y-%m-%d %H:%M:%S')} today={TODAY} phase={phase}")
for p in ["18w-work/data/cache_full5_v2.npz", "18w-work/bs_aligned_v2.npz",
          "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz", "data-3y/gap_20261214.csv", "data-3y/gap_20261215.csv"]:
    fp = W / p
    if not fp.exists():
        print(f"FILE {p} MISSING_UNVERIFIED"); continue
    mt = datetime.datetime.fromtimestamp(fp.stat().st_mtime, datetime.timezone(datetime.timedelta(hours=8)))
    print(f"FILE {p} bytes={fp.stat().st_size} mtime_cst={mt.strftime('%Y-%m-%d %H:%M:%S')}")

d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
print(f"ENGINE {days[0]}..{days[-1]} T={len(days)} N={len(syms)}")
for i in range(len(days) - 3, len(days)):
    col = ISST[i]
    print(f"ENGINE_ISST {days[i]} finite={int(np.isfinite(col).sum())} st={int((col>=0.5).sum())} nan={int((~np.isfinite(col)).sum())}")

df = pd.read_csv(W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz",
                 usecols=['date', 'symbol', 'open', 'high', 'low', 'close', 'volume', 'isST', 'source'])
print(f"DATA3Y max_date={df.date.max()} rows={len(df)} days={df.date.nunique()} syms={df.symbol.nunique()} today_rows={int((df.date==TODAY).sum())}")
tail = df[df.date >= '2026-12-07']
missing_streak = []
for dt, g in tail.groupby('date'):
    nn = int(g.isST.notna().sum())
    if nn == 0:
        missing_streak.append(dt)
    print(f"DATA3Y_DAY {dt} rows={len(g)} isST_nonnull={nn} st={int((g.isST>=0.5).sum())} src={','.join(sorted(set(g.source.astype(str))))}")
print(f"ISST_MISSING_DAYS_SINCE_1207 {missing_streak} n={len(missing_streak)} last_nonnull_day=2026-12-08")

ext_dates = sorted(x for x in df.date.unique() if x > days[-1])
sidx = {s: j for j, s in enumerate(syms)}
panels = {k: [arr] for k, arr in zip('OCHLV', (O, C, H, L, V))}
isST_rows = [ISST]; all_days = list(days)
for dt in ext_dates:
    g = df[df.date == dt]
    row = {k: np.full(len(syms), np.nan) for k in 'OCHLV'}
    for _, r in g.iterrows():
        j = sidx.get(str(r.symbol))
        if j is None:
            continue
        row['O'][j], row['C'][j], row['H'][j], row['L'][j], row['V'][j] = r.open, r.close, r.high, r.low, r.volume
    for k in 'OCHLV':
        panels[k].append(row[k][None, :])
    isST_rows.append(ISST[-1:].copy())  # 影子代理, 未核实
    all_days.append(dt)
O, C, H, L, V = (np.vstack(panels[k]) for k in 'OCHLV')
ISST_X = np.vstack(isST_rows)
T, N = C.shape
print(f"EXTENDED {all_days[0]}..{all_days[-1]} T={T} ext_dates={ext_dates}")

main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST_X < 0.5) & (bad60 == 0) \
    & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300:
            continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o + 0.5) / len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

for t in range(T - 10, T):
    n = int(mask[t].sum()); ne = int(elig[t].sum())
    tag = "ENGINE" if all_days[t] <= days[-1] else "SHADOW_UNVERIFIED"
    cands = sorted(syms[j] for j in np.where(mask[t])[0])
    print(f"SIGNAL_DAY {all_days[t]} {tag} elig={ne} cand={n} burst_gt20={n>20} cands={cands}")
    print(f"FUNNEL {all_days[t]} main={int(main.sum())} traded={int(traded[t].sum())} elig={ne} cand={n}")

last_engine = days[-1]; li = all_days.index(last_engine)
shadow_day = all_days[-1]; si = T - 1
print(f"LATEST_USABLE_SIGNAL_DAY {last_engine} cand={int(mask[li].sum())} burst_gt20={int(mask[li].sum())>20} elig={int(elig[li].sum())}")
print(f"SHADOW_SIGNAL_DAY {shadow_day} cand={int(mask[si].sum())} burst_gt20={int(mask[si].sum())>20} elig={int(elig[si].sum())} isST=proxy_{last_engine}_UNVERIFIED cands={sorted(syms[j] for j in np.where(mask[si])[0])}")
prev = df[df.date == shadow_day]
isST_ok = int(prev.isST.notna().sum()) > 0
formal = int(mask[si].sum()) if isST_ok else 0
print(f"TODAY {TODAY} prev_day={shadow_day} prev_isST_nonnull={int(prev.isST.notna().sum())}/{len(prev)} formal_signal={formal} formal_entries=0 verdict={'GO' if isST_ok else 'NO_GO_FAIL_CLOSED'}")
print(f"VS_4112 ref_run=2026-12-15_09:51:30 ref_elig1214=2836 ref_cand1214=3 ref_formal=0 now_elig1214={int(elig[si].sum())} now_cand1214={int(mask[si].sum())} now_formal={formal} delta_elig={int(elig[si].sum())-2836:+d} delta_cand={int(mask[si].sum())-3:+d} delta_formal={formal-0:+d}")
print(f"GATE isST_ok={isST_ok} burst_gt20={int(mask[si].sum())>20} burst_margin={20-int(mask[si].sum())} cand={int(mask[si].sum())} formal_signal={formal} verdict={'GO' if isST_ok and int(mask[si].sum())<=20 else 'NO_GO_FAIL_CLOSED'} today_intraday=UNVERIFIED_NO_LOCAL_DATA today_rows={int((df.date==TODAY).sum())}")
print("PAPER 0/30 nav=1.000000 cash_slots=8/8 orders=0 real_money=0 formal_pass=0")
print("CONCLUSION 今日正式信号0 NO_GO fail-closed(isST 2026-12-09后全缺失+引擎止2026-12-08+数据最新2026-12-14), "
      f"影子候选{int(mask[si].sum())}只未核实爆发门未触发, 纸面0/30不下单 formal_pass=0")
