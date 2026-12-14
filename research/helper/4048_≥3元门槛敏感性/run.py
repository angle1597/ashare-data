#!/usr/bin/env python3
"""4048 >=3元门槛敏感性: paper only.
冻结引擎=3071变体 (4010信号层+引擎逐字: 8槽等权+T+1收盘买+Hd=10+0.5%往返
+30种子+信号日候选>20爆发日不进槽); 先复现3元基线全期终值中位2.7307 assert.
只变一格: elig 价格门 Cf>=thr, thr in {2.5,3,4,5} 元四档全报不挑优、不扫更多阈值,
试验计数=4. 分位 pct 在各档 elig 宇宙内重算 (价格门改变分位池本身, 与354同口径,
故档间差含分位池重定义成分, 非纯剔股效应). 其余全冻结.
机制: 低价股 *ST/退市与流动性风险 (放宽到2.5引入) vs 候选枯竭 (收紧到4/5).
周t: 30种子日净值均值曲线, 按ISO周末取对数周收益, plain t=mean/(sd/sqrt(n)),
报绝对(vs0)与对3元基线同周配对差两口径; 持仓重叠致自相关未校正, 仅描述.
两段=2021-23/2024-26独立重启; 逐年=全期曲线逐种子年内净值比中位;
滚动窗=2年窗独立重启描述稳定性 (阈值预先指定无选参, 非真OOS).
敏感性诊断, 即使某档更好也不报候选, formal_pass=0.
"""
import sys, os, time, pathlib, datetime
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
print(f"DATA_KEYS cache={list(d.files)} bs={list(bs.files)}")
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 信号层基础量 (4010 verbatim, 价格门抽出) ----------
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
elig_noprice = main & traded & (nhist >= 120) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, elig):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
P_coarse = np.cumprod(1+Rc, axis=0)

def build(thr):
    elig = elig_noprice & (Cf >= thr)
    mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
    return elig, mask

# ---------- 组合引擎 (4010 verbatim, Hd=10) ----------
def cand_lists(mask, elig, s_, e_):
    out = {}
    for t in range(s_, e_):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Hd=10):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e_-s_+1); ntr = 0
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1; ntr += 1
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P_coarse[t, hold[j]]/P_coarse[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    return eq, ntr

def stats(seeds, cost, s_, e_, cands):
    terms, dds, ntr, eqs = [], [], [], []
    for sd in seeds:
        eq, n = run(sd, cost, s_, e_, cands)
        terms.append(eq[-1]); ntr.append(n); eqs.append(eq)
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms); eqs = np.array(eqs)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                dd_worst=float(np.min(dds)), ntr=float(np.median(ntr)),
                eq_mean=eqs.mean(axis=0), eqs=eqs)

def weekly_logret(eq_mean, s_, e_):
    # ISO周末点 (含起点), 周对数收益
    pts = [0]
    seen = {}
    for k in range(e_-s_+1):
        dt = datetime.date.fromisoformat(days[s_+k])
        seen[dt.isocalendar()[:2]] = k
    pts += [k for k in sorted(seen.values()) if k > 0]
    vals = np.log(eq_mean[pts])
    return np.diff(vals)

def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 3 or np.std(x, ddof=1) == 0: return float('nan'), len(x), float(np.mean(x)) if len(x) else float('nan')
    return float(np.mean(x)/(np.std(x, ddof=1)/np.sqrt(len(x)))), len(x), float(np.mean(x))

seeds = list(range(30))
WINDOWS = [('FULL', '2021-01-04', '2026-11-30'),
           ('2021-23', '2021-01-04', '2023-12-31'),
           ('2024-26', '2024-01-01', '2026-11-30')]
ROLL = [('2021-22', '2021-01-04', '2022-12-31'), ('2022-23', '2022-01-01', '2023-12-31'),
        ('2023-24', '2023-01-01', '2024-12-31'), ('2024-25', '2024-01-01', '2025-12-31'),
        ('2025-26', '2025-01-01', '2026-11-30')]
def widx(a, b):
    ss = days.index(next(x for x in days if x >= a))
    ee = max(i for i, x in enumerate(days) if x <= b)
    return ss, ee
win_idx = {lab: widx(a, b) for lab, a, b in WINDOWS}
for lab, a, b in WINDOWS:
    ss, ee = win_idx[lab]; print(f"WINDOW {lab} {days[ss]}..{days[ee]} days={ee-ss+1}")

THRS = [2.5, 3.0, 4.0, 5.0]
built = {}
# 先建3元并复现 assert, 再建其余三档
for thr in [3.0, 2.5, 4.0, 5.0]:
    built[thr] = build(thr)
    if thr == 3.0:
        ss, ee = win_idx['FULL']
        rep = stats(seeds, 0.005, ss, ee, cand_lists(built[thr][1], built[thr][0], ss, ee))
        print(f"REPLICA thr=3 FULL med={rep['med']:.4f} p10={rep['p10']:.4f} p90={rep['p90']:.4f} dd_med={rep['dd']:.4f} trades_med={rep['ntr']:.0f} target=2.7307")
        assert abs(rep['med'] - 2.7307) < 0.00005, "replica failed, stop"

sF, eF = win_idx['FULL']
sig = list(range(sF, eF))
results = {}   # (thr, lab) -> stats dict + weekly
for thr in THRS:
    elig, mask = built[thr]
    cn = np.array([int(mask[t].sum()) for t in sig])
    burst = int((cn > 20).sum())
    cand_full = cand_lists(mask, elig, sF, eF)
    entry_sd = sum(len(v) for v in cand_full.values())
    # 候选价格构成 (入场候选股日, 入场日Cf)
    prices = np.concatenate([Cf[t, ii] for t, ii in cand_full.items()]) if cand_full else np.array([])
    bands = [('<3', prices < 3), ('3-4', (prices >= 3) & (prices < 4)),
             ('4-5', (prices >= 4) & (prices < 5)), ('>=5', prices >= 5)]
    band_str = " ".join(f"{k}={v.mean():.4f}" for k, v in bands)
    print(f"FUNNEL thr={thr} elig_day_med={np.median([int(elig[t].sum()) for t in sig]):.0f} "
          f"cand_day_med={np.median(cn):.1f} cand_day_mean={cn.mean():.2f} cand_total={int(cn.sum())} "
          f"zero_days={int((cn==0).sum())}/{len(cn)} burst_days={burst} burst_share={burst/len(cn):.4f} "
          f"entry_cand_stockdays={entry_sd} entry_days={len(cand_full)} price_bands {band_str}")
    for lab, a, b in WINDOWS:
        ss, ee = win_idx[lab]
        st = rep if (thr == 3.0 and lab == 'FULL') else stats(seeds, 0.005, ss, ee, cand_lists(mask, elig, ss, ee))
        wk = weekly_logret(st['eq_mean'], ss, ee)
        results[(thr, lab)] = (st, wk)
    for lab, a, b in ROLL:
        ss, ee = widx(a, b)
        st = stats(seeds, 0.005, ss, ee, cand_lists(mask, elig, ss, ee))
        results[(thr, lab)] = (st, None)
    # 成本三档 (全期)
    for cost in [0.0025, 0.01]:
        st = stats(seeds, cost, sF, eF, cand_full)
        print(f"COST thr={thr} cost={cost:.4f} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd']:.4f}")

for thr in THRS:
    for lab, a, b in WINDOWS:
        st, wk = results[(thr, lab)]
        t_abs, nw, mw = tstat(wk)
        if thr == 3.0:
            print(f"ARM thr={thr} {lab} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} "
                  f"dd_med={st['dd']:.4f} dd_worst={st['dd_worst']:.4f} trades_med={st['ntr']:.0f} "
                  f"week_t_abs={t_abs:.4f} week_mean_log={mw:.6f} n_weeks={nw} week_t_vs3=NA_baseline")
        else:
            wk3 = results[(3.0, lab)][1]
            assert len(wk) == len(wk3)
            t_d, _, md = tstat(wk - wk3)
            print(f"ARM thr={thr} {lab} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} "
                  f"dd_med={st['dd']:.4f} dd_worst={st['dd_worst']:.4f} trades_med={st['ntr']:.0f} "
                  f"week_t_abs={t_abs:.4f} week_mean_log={mw:.6f} n_weeks={nw} "
                  f"week_t_vs3={t_d:.4f} week_diff_mean_log={md:.6f} med_ratio_vs3={st['med']/results[(3.0,lab)][0]['med']:.4f}")

# 逐年 (全期曲线, 逐种子年内比中位)
for thr in THRS:
    st, _ = results[(thr, 'FULL')]
    eqs = st['eqs']
    out = []
    for y in range(2021, 2027):
        idx = [k for k in range(eF-sF+1) if days[sF+k][:4] == str(y)]
        if not idx: continue
        start = idx[0]-1 if idx[0] > 0 else idx[0]
        ratio = eqs[:, idx[-1]]/eqs[:, start]
        out.append(f"{y}={np.median(ratio):.4f}")
    print(f"YEARLY thr={thr} " + " ".join(out))

for thr in THRS:
    out = []
    for lab, a, b in ROLL:
        st, _ = results[(thr, lab)]
        out.append(f"{lab}={st['med']:.4f}(dd{st['dd']:.4f})")
    print(f"ROLL2Y thr={thr} " + " ".join(out))

print("TRIALS configs=4 price thresholds {2.5,3,4,5} one parameter only, all reported, no extra threshold scan")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
