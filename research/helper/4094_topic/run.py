#!/usr/bin/env python3
"""4094 62冷门池候选数逐日时序与门状态漂移记录(12-14起).
口径同4089/4046: 3079冻结规格, 引擎cache止2026-12-08, data-3y至2026-12-14,
isST 12-09后缺失fail-closed, 影子候选(代理isST)标未核实.
3079冻结: 主板elig(PIT isST<0.5,价>=3,nhist>=120,近61日无|单日|>25%),
候选 pct(r20)>0.6 & pct(amt20)<=0.2 & pct(off60)<=0.2 (分位仅elig内),
爆发日候选>20不进槽, 8槽字典序, 持10日T+1.
只描述漂移, 不改规则不下单不动真钱, formal_pass=0, 纸面0/30.
试验计数=1次时序记录, 无参数搜索/无阈值扫描.
输出: stdout(->output.txt) + 同目录 daily.csv
"""
import sys, os, pathlib, datetime, warnings, csv
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
import pandas as pd
W = pathlib.Path.home() / "workspace"
HERE = pathlib.Path(__file__).resolve().parent
TODAY = "2026-12-15"
START = "2026-12-14"   # 12-14起逐日列; 此前近10个面板日对照
now_cst = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
hm = now_cst.hour*60+now_cst.minute
phase = "pre_open" if hm < 570 else ("intraday" if hm <= 900 else "post_close")
print(f"RUN_AT_CST {now_cst.strftime('%Y-%m-%d %H:%M:%S')} today={TODAY} phase={phase} start={START}")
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

df = pd.read_csv(W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz",
                 usecols=['date', 'symbol', 'open', 'high', 'low', 'close', 'volume', 'isST', 'source'])
print(f"DATA3Y max_date={df.date.max()} rows={len(df)} days={df.date.nunique()} syms={df.symbol.nunique()} today_rows={int((df.date==TODAY).sum())}")
# isST逐日状态(data-3y口径)
isst_day = {}
for dt, g in df[df.date >= '2026-11-25'].groupby('date'):
    nn = int(g.isST.notna().sum())
    isst_day[dt] = (len(g), nn, int((g.isST >= 0.5).sum()), ','.join(sorted(set(g.source.astype(str)))))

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

# 窗口: 12-14起 + 此前近10个面板日对照
si = all_days.index(START)
win = list(range(si - 10, T))          # 10对照日 + 12-14起全部可用日
rows = []
prev_elig = prev_cand = None
for t in win:
    dt = all_days[t]
    ne, n = int(elig[t].sum()), int(mask[t].sum())
    cands = sorted(syms[j] for j in np.where(mask[t])[0])
    engine_day = dt <= days[-1]
    drows, nn, nst, src = isst_day.get(dt, (0, 0, 0, 'NA'))
    isst_status = "complete" if (engine_day and nn > 0) else ("missing_fail_closed" if nn == 0 else "UNVERIFIED")
    burst = n > 20
    # 正式信号: isST完整且爆发门未触发才计候选数; 缺失/爆发=0(fail-closed/不进槽)
    formal = n if (isst_status == "complete" and not burst) else 0
    seg = "from_1214" if dt >= START else "prior10"
    tag = "ENGINE" if engine_day else "SHADOW_UNVERIFIED"
    de = ne - prev_elig if prev_elig is not None else 0
    dc = n - prev_cand if prev_cand is not None else 0
    rows.append(dict(date=dt, segment=seg, tag=tag, main=int(main.sum()), traded=int(traded[t].sum()),
                     elig=ne, d_elig=de, cand=n, d_cand=dc,
                     cand_pct_elig=round(100*n/ne, 4) if ne else 0,
                     burst_gt20=burst, burst_margin=20-n,
                     isST_status=isst_status, isST_nonnull=f"{nn}/{drows}", src=src,
                     formal_signal=formal, cands=';'.join(cands)))
    print(f"DAILY {dt} {seg} {tag} traded={int(traded[t].sum())} elig={ne} d_elig={de:+d} cand={n} d_cand={dc:+d} "
          f"cand_pct_elig={100*n/ne:.4f}% burst_gt20={burst} burst_margin={20-n} "
          f"isST={isst_status}({nn}/{drows},src={src}) formal_signal={formal} cands={cands}")
    prev_elig, prev_cand = ne, n

# 12-15: 无行情行, 仅门状态(fail-closed延续)
today_rows = int((df.date == TODAY).sum())
print(f"DAILY {TODAY} from_1214 NO_DATA today_rows={today_rows} elig=NA cand=NA burst_gt20=NA "
      f"isST=missing_fail_closed(prev {all_days[-1]} {isst_day[all_days[-1]][1]}/{isst_day[all_days[-1]][0]}) formal_signal=0 verdict=NO_GO_FAIL_CLOSED")

prior = [r for r in rows if r['segment'] == 'prior10']
cur = [r for r in rows if r['segment'] == 'from_1214']
def stats(rs, k):
    v = [r[k] for r in rs]
    return f"min={min(v)} max={max(v)} mean={sum(v)/len(v):.2f} last={v[-1]}"
print(f"DRIFT prior10({prior[0]['date']}..{prior[-1]['date']},n={len(prior)}) elig {stats(prior,'elig')} cand {stats(prior,'cand')}")
print(f"DRIFT from1214({cur[0]['date']}..{cur[-1]['date']},n={len(cur)}) elig {stats(cur,'elig')} cand {stats(cur,'cand')}")
print(f"DRIFT elig_1214_vs_prior10mean={cur[-1]['elig']-sum(r['elig'] for r in prior)/len(prior):+.2f} "
      f"cand_1214_vs_prior10mean={cur[-1]['cand']-sum(r['cand'] for r in prior)/len(prior):+.2f} "
      f"cand_1214_vs_prior_day={cur[-1]['d_cand']:+d} elig_1214_vs_prior_day={cur[-1]['d_elig']:+d}")
print(f"DRIFT burst_days_in_window={sum(r['burst_gt20'] for r in rows)}/{len(rows)} burst_margin_min={min(r['burst_margin'] for r in rows)} "
      f"formal_signal_days={sum(1 for r in rows if r['formal_signal']>0)}/{len(rows)} "
      f"isst_missing_days_in_window={[r['date'] for r in rows if r['isST_status']=='missing_fail_closed']}")
# 候选名单漂移(相邻日重叠)
for a, b in zip(rows, rows[1:]):
    sa, sb = set(a['cands'].split(';')) - {''}, set(b['cands'].split(';')) - {''}
    print(f"OVERLAP {a['date']}->{b['date']} kept={sorted(sa & sb)} new={sorted(sb - sa)} dropped={sorted(sa - sb)}")
print("PAPER 0/30 nav=1.000000 cash_slots=8/8 orders=0 real_money=0 formal_pass=0")
print(f"CONCLUSION 12-14 elig={cur[-1]['elig']} 影子候选{cur[-1]['cand']}只未核实 爆发门未触发(margin={cur[-1]['burst_margin']}) "
      f"isST缺失fail-closed正式信号0 12-15无数据正式信号0 纸面0/30不下单 formal_pass=0")

with open(HERE / "daily.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
print(f"WROTE daily.csv rows={len(rows)}")
