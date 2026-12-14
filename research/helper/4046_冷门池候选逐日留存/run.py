#!/usr/bin/env python3
"""4046 冷门池候选逐日留存: paper only.
冻结引擎=3071变体 (4010信号层+引擎逐字: 8槽等权+T+1收盘买+Hd=10+0.5%往返
+30种子+信号日候选>20爆发日不进槽); 先复现全期终值中位2.7307 assert再做本项.
本项只做留存审计: 逐信号日写各门顺序漏斗计数到 daily.csv.
口径: date=信号日T; 候选=mask[T] (elig内分位门); 入场复核=T+1日
traded&elig&非封涨停 (爆发日入场候选记0, 复核数仍单列).
daily.csv含2021-01-04起全部可核实信号日作基线回填 (冻结回测窗至2026-11-30,
其后至引擎末日为窗外留存), 以及引擎末日之后本地3y日线已有的交易日缺口行:
引擎面板止于2026-12-08, 3y日线虽含2026-12-14 OHLCV, 但新浪段isST为空,
elig的PIT isST门不可核实, 故缺口行计数留空、标未核实, 不造数、不以旧isST冒充.
formal_pass=0, 不报过线, 试验计数=0 (无新规则/无参数搜索).
可复跑: python3 run.py (在本目录, 生成 daily.csv 并打印 output 同款日志)
"""
import sys, os, time, pathlib, csv, gzip, warnings
warnings.filterwarnings('ignore', message='All-NaN slice encountered')
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
from collections import Counter, defaultdict
t0 = time.time()
HERE = pathlib.Path(__file__).resolve().parent
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} engine_last_day={days[-1]}")

# ---------- 冷门引擎信号层 (4010/3071 verbatim, 仅把三个pct矩阵留存) ----------
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
P_r20, P_amt, P_off = pct(r20), pct(amt20), pct(off60)
mask = elig & (P_r20 > 0.6) & (P_amt <= 0.2) & (P_off <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())}")
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} share={len(burst_sig)/len(sig):.4f}")

# ---------- 组合引擎 (4010 verbatim, Hd=10) ----------
def cand_lists(s_, e_, keep=None):
    out = {}
    for t in range(s_, e_):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        if keep is not None: mm = mm & keep
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, Hd=10):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost, cap_ent[j]))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    return eq, trades

def stats(seeds, cost, s_, e_, cands, Pmat):
    terms, dds, ntr = [], [], []
    for sd in seeds:
        eq, tr = run(sd, cost, s_, e_, cands, Pmat)
        terms.append(eq[-1]); ntr.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)))

seeds = list(range(30))
rep = stats(seeds, 0.005, s, e, cand_lists(s, e), P_coarse)
print(f"REPLICA FULL med={rep['med']:.4f} p10={rep['p10']:.4f} p90={rep['p90']:.4f} dd_med={rep['dd']:.4f} trades_med={rep['ntr']:.0f} target=2.7307")
assert abs(rep['med'] - 2.7307) < 0.00005, "replica failed, stop"
for cost in (0.001, 0.01):
    st = stats(seeds, cost, s, e, cand_lists(s, e), P_coarse)
    print(f"COST roundtrip={cost:.3f} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd']:.4f} trades_med={st['ntr']:.0f}")
for lab, a, b in [('2021-23', '2021-01-04', '2023-12-31'), ('2024-26', '2024-01-01', '2026-11-30')]:
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    st = stats(seeds, 0.005, ss, ee, cand_lists(ss, ee), P_coarse)
    print(f"SEGMENT {lab} {days[ss]}..{days[ee]} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd']:.4f} trades_med={st['ntr']:.0f}")

# ---------- 本地3y日线核查 (引擎末日之后的交易日/isST缺口) ----------
gap = {}   # date -> [rows, isST_blank]
p3 = W/"data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
with gzip.open(p3, "rt", encoding="utf-8") as f:
    rd = csv.DictReader(f)
    for row in rd:
        dt = row["date"]
        if dt > days[-1]:
            g = gap.setdefault(dt, [0, 0]); g[0] += 1
            if row["isST"] == "": g[1] += 1
for dt in sorted(gap):
    print(f"DATA3Y_AFTER_ENGINE date={dt} rows={gap[dt][0]} isST_blank={gap[dt][1]}")
ext_path = W/"helper942/bs_aligned_v3_ext.npz"
if ext_path.exists():
    ext = np.load(ext_path, allow_pickle=True)
    ed = [str(x)[:10] for x in ext['days']]
    print(f"EXT_ISST_CHECK file=helper942/bs_aligned_v3_ext.npz {ed[0]}..{ed[-1]} "
          + " ".join(f"{ed[i]}_isSTsum={np.nansum(ext['isST'][i]):.0f}" for i in range(-4, 0))
          + " verdict=zero_filled_after_engine_end_not_used")
print(f"DATA3Y has_2026-12-14={str('2026-12-14' in gap).lower()} gap_dates={','.join(sorted(gap))}")

# ---------- 逐日漏斗留存 ----------
# 顺序门: panel->main->traded->nhist>=120->Cf>=3->isST<0.5->bad60==0
#         ->finite(r20,off60)&amt20>0 (=elig) ->pct(r20)>0.6 ->pct(amt20)<=0.2
#         ->pct(off60)<=0.2 (=cand)
fields = ["date","status","panel_n","main_n","traded_n","nhist120_n","price3_n",
          "nonst_n","bad60clean_n","elig_n","gate_r20_n","gate_amt20_n","cand_n",
          "burst_gt20","entry_date","entry_recheck_n","entry_cand_n","note"]
rows = []
for t in range(s, T):
    g1 = main
    g2 = g1 & traded[t]
    g3 = g2 & (nhist[t] >= 120)
    g4 = g3 & (Cf[t] >= 3)
    g5 = g4 & (ISST[t] < 0.5)
    g6 = g5 & (bad60[t] == 0)
    g7 = g6 & np.isfinite(r20[t]) & np.isfinite(off60[t]) & (amt20[t] > 0)
    assert int(g7.sum()) == int(elig[t].sum()), days[t]
    h1 = elig[t] & (P_r20[t] > 0.6)
    h2 = h1 & (P_amt[t] <= 0.2)
    h3 = h2 & (P_off[t] <= 0.2)
    assert int(h3.sum()) == int(mask[t].sum()), days[t]
    burst = int(mask[t].sum()) > 20
    if t + 1 < T:
        recheck = int((mask[t] & traded[t+1] & elig[t+1] & ~luS[t+1]).sum())
        entry_date, entry_cand = days[t+1], (0 if burst else recheck)
    else:
        recheck, entry_date, entry_cand = "", "", ""
    rows.append(dict(date=days[t], status="verified",
                     panel_n=N, main_n=int(g1.sum()), traded_n=int(g2.sum()),
                     nhist120_n=int(g3.sum()), price3_n=int(g4.sum()),
                     nonst_n=int(g5.sum()), bad60clean_n=int(g6.sum()),
                     elig_n=int(g7.sum()), gate_r20_n=int(h1.sum()),
                     gate_amt20_n=int(h2.sum()), cand_n=int(h3.sum()),
                     burst_gt20=int(burst), entry_date=entry_date,
                     entry_recheck_n=recheck, entry_cand_n=entry_cand,
                     note=("post_window_retention" if t > e else "")
                          + (";entry_day_beyond_engine_unverified" if t + 1 >= T else "")))
for dt in sorted(gap):
    rows.append(dict(date=dt, status="unverified_engine_gap",
                     **{k: "" for k in fields[2:-1]},
                     note=f"engine_panel_ends_{days[-1]};data3y_rows={gap[dt][0]};"
                          f"isST_blank={gap[dt][1]};elig_ST_gate_unverified_counts_blank"))
with open(HERE/"daily.csv", "w", newline="", encoding="utf-8") as f:
    wr = csv.DictWriter(f, fieldnames=fields); wr.writeheader(); wr.writerows(rows)
ver = [r for r in rows if r["status"] == "verified"]
print(f"DAILY rows={len(rows)} verified={len(ver)} {ver[0]['date']}..{ver[-1]['date']} "
      f"unverified={len(rows)-len(ver)} {','.join(r['date'] for r in rows if r['status']!='verified')}")
by_year = defaultdict(list)
for r in ver: by_year[r["date"][:4]].append(r)
for y in sorted(by_year):
    rr = by_year[y]
    print(f"YEAR {y} signal_days={len(rr)} cand_total={sum(r['cand_n'] for r in rr)} "
          f"cand_median={np.median([r['cand_n'] for r in rr]):.1f} "
          f"zero_days={sum(1 for r in rr if r['cand_n']==0)} "
          f"burst_days={sum(r['burst_gt20'] for r in rr)} "
          f"elig_median={np.median([r['elig_n'] for r in rr]):.0f}")
print("TAIL last15_verified_plus_gap:")
for r in rows[-15-len(gap):]:
    print(f"DAY {r['date']} status={r['status']} elig={r['elig_n']} gate_r20={r['gate_r20_n']} "
          f"gate_amt20={r['gate_amt20_n']} cand={r['cand_n']} burst={r['burst_gt20']} "
          f"entry_date={r['entry_date']} entry_recheck={r['entry_recheck_n']} entry_cand={r['entry_cand_n']}")
print("TRIALS configs=0 retention audit only, no rule change, no parameter search")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
