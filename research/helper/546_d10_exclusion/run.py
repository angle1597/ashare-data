"""546 D10高换手排除格预注册复核: 冷门基线仅加 turn20十分位D10排除一格.
预注册判定(跑前冻结): 进定稿 iff 双窗(2021-26 与 2018-20) 0.5%成本下
EXCL终值中位>BASE 且 配对周t(EXCL-BASE, 种子均值曲线周对数收益差)>=2;
任一窗不满足(增量不显著或样本外不成立) -> 永久不进定稿. 只测排除D10一格,
不扫阈值/不测D9等其它档.
口径复用537(2021-26, v2面板+turn_v2, BASE应复现1.9264)与538(2018-20,
9y面板, BASE应复现0.8831): elig=主板&traded&nhist>=120&Cf>=3&~PIT isST&
bad60==0&有限r20/off60&amt20>0; BASE=elig&r20分位>0.6&off60分位<=0.2&
amt20分位<=0.2(分位在elig内); turn20=20日均(>=15有效日), pt=turn20分位
(宇宙elig&turn20有限); EXCL=BASE&~(pt>0.9) (pt缺失=未证D10, 保留, 计数单报);
门above[s]=主板等权水平[s]>MA20[s]; s=t-1信号, t收盘买(跳封涨停/停牌),
持10日收盘卖(封跌停/停牌顺延, 窗末强制), 8槽等权种子0..29.
2018-20 turn: 无turn_9y对齐文件, 由 daily_bs.parquet 的 turn 列按
date/code 对齐到9y面板 days/syms; 与 turn_v2 在重叠段逐格比对校验同字段.
对照: 472 PIT主板等权(毛+月换手成本) + 随机elig(种子1000..1029).
事件层: BASE/EXCL/REMOVED(=BASE&D10) 干净候选10日净收益(0.5%)+入场日聚类CR t.
纸面研究, 不下单."""
import os, sys, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
try:
    import pyarrow  # noqa
except ImportError:
    sys.path.insert(0, "/tmp/pylibs")

def manifest(f):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)

# ---------- turn 2018-20: daily_bs.parquet -> 9y 对齐 + 与 turn_v2 重叠校验 ----------
d9 = np.load(f"{W}/data/cache_full5_9y.npz", allow_pickle=False)
days9 = [str(x)[:10] for x in d9["days"]]; syms9 = [str(s) for s in d9["syms"]]
tn2 = np.load(f"{W}/turn_aligned_v2.npz", allow_pickle=False)
days2 = [str(x)[:10] for x in tn2["days"]]; syms2 = [str(s) for s in tn2["syms"]]
assert syms9 == syms2
manifest(f"{W}/data/daily_bs.parquet")
bs_df = pd.read_parquet(f"{W}/data/daily_bs.parquet", columns=["date", "code", "turn"])
print(f"DAILY_BS rows={len(bs_df)} codes={bs_df.code.nunique()} {bs_df.date.min()}..{bs_df.date.max()}", flush=True)
di9 = {x: i for i, x in enumerate(days9)}
si9 = {s[:2] + "." + s[2:]: i for i, s in enumerate(syms9)}
TURN9 = np.full((len(days9), len(syms9)), np.nan, dtype=float)
ti = bs_df.date.map(di9); ci_ = bs_df.code.map(si9)
ok = ti.notna() & ci_.notna()
print(f"TURN_ALIGN mapped={int(ok.sum())}/{len(bs_df)} unmapped_code_rows={int(ci_.isna().sum())} "
      f"unmapped_date_rows={int(ti.isna().sum())} panel_syms_without_bs_code={len(syms9)-bs_df.code[ci_.notna()].nunique()}")
TURN9[ti[ok].astype(int).values, ci_[ok].astype(int).values] = bs_df.turn[ok].astype(float).values
del bs_df
# 重叠校验: TURN9 在 days2 段 vs turn_v2
r0 = di9[days2[0]]; r1 = di9[days2[-1]]
a = TURN9[r0:r1 + 1]; b = tn2["turn"].astype(float)
both = np.isfinite(a) & np.isfinite(b)
print(f"TURN_XCHECK overlap {days2[0]}..{days2[-1]} both_finite={int(both.sum())} "
      f"a_only={int((np.isfinite(a)&~np.isfinite(b)).sum())} b_only={int((~np.isfinite(a)&np.isfinite(b)).sum())} "
      f"max_abs_diff={np.abs(a[both]-b[both]).max():.6g} frac_exact={float((a[both]==b[both]).mean()):.6f} "
      f"frac_diff_gt_0.01={float((np.abs(a[both]-b[both])>0.01).mean()):.6f}")
for y in (2018, 2019, 2020):
    sel = np.array([x.startswith(str(y)) for x in days9])
    print(f"TURN_COVER y={y} finite_frac={np.isfinite(TURN9[sel]).mean():.4f} pos_frac={np.nanmean(TURN9[sel]>0):.4f}")

COSTS = ["0%", "0.25%", "0.5%", "1%"]

def run_window(label, panel_f, bs_f, TURN, S_date, E_date, segs, years):
    print(f"\n===== WINDOW {label} =====", flush=True)
    for f in (panel_f, bs_f):
        manifest(f)
    d = np.load(panel_f, allow_pickle=False)
    O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
    days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
    T, N = C.shape
    bs = np.load(bs_f, allow_pickle=False)
    assert list(bs["days"]) == days and list(bs["syms"]) == syms
    ISST = bs["isST"].astype(bool)
    assert TURN.shape == (T, N)
    main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
    print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} "
          f"turn_finite_frac={np.isfinite(TURN).mean():.4f} (unit pct presumed, unverified)")
    traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
    Cf = C.copy()
    for t in range(1, T):
        Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
    R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
    bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
    Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
    luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
    dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
    bad60 = rsum(bad, 61)
    AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
    tv = np.where(np.isfinite(TURN) & (TURN > 0), TURN, 0.0)
    tc = np.isfinite(TURN) & (TURN > 0)
    turn20 = np.where(rsum(tc, 20) >= 15, rsum(tv, 20) / np.maximum(rsum(tc, 20), 1), np.nan)
    r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
    from numpy.lib.stride_tricks import sliding_window_view as sw
    hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
    off60 = Cf / hi60 - 1; nhist = np.cumsum(traded, 0)
    elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
    def pct(x, el):
        P_ = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(el[t])[0]
            if len(idx) < 300:
                continue
            o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o + 0.5) / len(idx)
        return P_
    elig_t = elig & np.isfinite(turn20)
    pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
    pt = pct(turn20, elig_t)
    BASE = elig & (pr > 0.6) & (po <= 0.2) & (pa <= 0.2)
    D10 = elig & (pt > 0.9)
    EXCL = BASE & ~(pt > 0.9)
    REMOVED = BASE & (pt > 0.9)
    P = np.cumprod(1 + Rc, axis=0)
    m_ = main & traded & ~bad & (np.arange(T)[:, None] > 0)
    mret = np.array([Rc[t, m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
    lvl = np.cumprod(1 + mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
    di = {x: i for i, x in enumerate(days)}
    S = di[S_date]; E = max(i for i, x in enumerate(days) if x <= E_date)
    print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_signal_days={int(above[S-1:E-1].sum()) if S>=1 else int(above[S:E-1].sum())}")
    sig = slice(max(S - 1, 0), E - 1)  # 信号日 s=t-1, t in [S,E)
    print(f"FUNNEL elig_signal_stockdays={int(elig[sig].sum())} elig_t_share={elig_t[sig].sum()/max(elig[sig].sum(),1):.4f}")
    for k, mask in (("BASE", BASE), ("EXCL", EXCL), ("REMOVED_BASE&D10", REMOVED), ("D10_all_elig", D10)):
        print(f"FUNNEL cell={k} mask={int(mask[sig].sum())} per_day={mask[sig].sum()/max(E-S-1,1):.3f} "
              f"zero_days={int((mask[sig].sum(1)==0).sum())}/{E-S-1}")
    print(f"FUNNEL BASE_pt_missing={int((BASE[sig]&~np.isfinite(pt[sig])).sum())} "
          f"removed_share_of_BASE={int(REMOVED[sig].sum())/max(int(BASE[sig].sum()),1):.6f} "
          f"gate_open_REMOVED={int((REMOVED[sig]&above[sig][:,None]).sum())}")
    last_tr = np.where(traded.any(0), T - 1 - np.argmax(traded[::-1], 0), -1)
    gone = main & (last_tr < E - 20)
    print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())} of {int(main.sum())} (unverified)")

    def make_cand(mask):
        cand = [None] * T; skip = 0; denom = 0
        for t in range(max(S, 1), E):
            if above[t - 1]:
                bb = mask[t - 1] & traded[t]; denom += int(bb.sum())
                idx = np.where(bb & ~luS[t])[0]; skip += int(bb.sum() - len(idx))
                if len(idx):
                    cand[t] = idx
        return cand, denom, skip

    def run_port(cand_, seeds, start, end, K=8, Hd=10, costs=(0.0, 0.0025, 0.005, 0.01)):
        costs = np.array(costs); nc = len(costs)
        fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
        curves = []; occ = np.zeros((len(seeds), end - start + 1))
        for si, seed in enumerate(seeds):
            rng = np.random.default_rng(seed)
            cap = np.full((K, nc), 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
            eq = np.zeros((end - start + 1, nc)); tl = 0
            for t in range(start, end + 1):
                for j in range(K):
                    i = hold[j]
                    if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                        cap[j] *= (P[t, i] / P[ent[j], i] - costs); tl += 1; hold[j] = -1
                if t < end and t >= 1 and above[t - 1] and cand_[t] is not None and len(cand_[t]):
                    free = [j for j in range(K) if hold[j] < 0]
                    if free:
                        held = set(h for h in hold if h >= 0)
                        cl = [int(i) for i in cand_[t] if i not in held]
                        if cl:
                            pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                            for j, i in zip(free, pick):
                                hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
                occ[si, t - start] = sum(1 for h in hold if h >= 0)
                v = cap.copy()
                for j in range(K):
                    if hold[j] >= 0:
                        v[j] = cap[j] * P[t, hold[j]] / P[ent[j], hold[j]]
                eq[t - start] = v.sum(0)
            fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq / pk - 1).min(0)
            curves.append(eq); ntr[si] = tl
        return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ)

    def summ(o, ci):
        f = o["fin"][:, ci]
        return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
                f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
    def seg_bounds(a, b):
        return di[next(x for x in days if x >= a)], max(i for i, x in enumerate(days) if x <= b)
    # 472 基线
    valid = np.isfinite(C) & (np.abs(R) <= 0.25)
    elig_b = np.zeros_like(valid); elig_b[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
    cnt = elig_b.sum(1)
    r_b = np.where(cnt > 0, np.where(elig_b, R, 0).sum(1) / np.maximum(cnt, 1), 0.0)
    def base_curve(rate, start=S, end=E):
        months = {}
        for t in range(start, end):
            idx = np.where(elig_b[t])[0]; nxt = np.where(elig_b[t + 1])[0]
            if len(idx) == 0 or len(nxt) == 0:
                continue
            w = np.zeros(N); w[idx] = (1.0 / len(idx)) * (1 + R[t, idx]) / (1 + r_b[t])
            tgt = np.zeros(N); tgt[nxt] = 1.0 / len(nxt)
            months[days[t][:7]] = months.get(days[t][:7], 0.0) + 0.5 * np.abs(w - tgt).sum()
        eq = np.ones(end - start + 1); v = 1.0
        for i, t in enumerate(range(start, end + 1)):
            v *= (1 + r_b[t])
            if t == end or days[t + 1][:7] != days[t][:7]:
                v *= (1 - rate * months.get(days[t][:7], 0.0))
            eq[i] = v
        return eq
    yrs = np.array([int(x[:4]) for x in days])
    for rate, lab in ((0.0, "gross"), (0.0025, "0.25%"), (0.005, "0.5%"), (0.01, "1%")):
        eq = base_curve(rate); pk = np.maximum.accumulate(eq)
        print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f}")
    def weekly(dates, lr):
        out = {}
        for x, v in zip(dates, lr):
            kk = dt.date.fromisoformat(x).isocalendar()[:2]; out[kk] = out.get(kk, 0.0) + v
        return out
    dd = days[S + 1:E + 1]
    def wk_seedmean(curves_ci):
        lr = np.diff(np.log(np.maximum(curves_ci, 1e-12)), axis=1)
        wk = np.array([list(weekly(dd, lr[i]).values()) for i in range(lr.shape[0])])
        return wk.mean(0)
    wb_g = np.array(list(weekly(dd, np.diff(np.log(base_curve(0.0)))).values()))
    def tline(label_, ex):
        if len(ex) < 2 or np.all(ex == ex[0]):
            print(f"{label_}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% IDENTICAL_OR_DEGENERATE t=nan")
            return np.nan, np.nan
        tt, pp = stats.ttest_1samp(ex, 0)
        print(f"{label_}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% "
              f"t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
        return tt, pp
    cand_rand = [None] * T
    for t in range(max(S, 1), E):
        if above[t - 1]:
            ridx = np.where(elig[t - 1] & traded[t] & ~luS[t])[0]
            if len(ridx):
                cand_rand[t] = ridx
    rand = run_port(cand_rand, range(1000, 1030), S, E)
    for ci, c in enumerate(COSTS):
        print(f"FULL RANDOM_ELIG cost={c}: {summ(rand,ci)} occ_mean={rand['occ'].mean():.2f}", flush=True)
    wk_rand = wk_seedmean(rand["curves"][:, :, 2])
    out = {}
    for name, mask in (("BASE", BASE), ("EXCL", EXCL)):
        cand, denom, skip = make_cand(mask)
        tot = sum(len(c) for c in cand if c is not None)
        print(f"CELL {name} clean_cand={tot} denom={denom} skip={skip} skip_rate={skip/max(denom,1):.4f} "
              f"cand_from_gone={sum(int(gone[c].sum()) for c in cand if c is not None)}", flush=True)
        full = run_port(cand, range(30), S, E)
        for ci, c in enumerate(COSTS):
            print(f"FULL cell={name} cost={c}: {summ(full,ci)} occ_mean={full['occ'].mean():.2f}", flush=True)
        wk = {ci: wk_seedmean(full["curves"][:, :, ci]) for ci in range(4)}
        tline(f"WEEKLY cell={name}@0.5% vs BASE472_gross", wk[2] - wb_g)
        tline(f"WEEKLY cell={name}@0.5% vs RANDOM_0.5%", wk[2] - wk_rand)
        for seg, a, b in segs:
            s0, e0 = seg_bounds(a, b); o = run_port(cand, range(30), s0, e0)
            print(f"SEGMENT cell={name} {seg} {days[s0]}..{days[e0]} standalone: " +
                  " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)) + f" occ={o['occ'].mean():.2f}", flush=True)
        for y in years:
            s0, e0 = seg_bounds(f"{y}-01-01", f"{y}-12-31"); s0 = max(s0, S); e0 = min(e0, E)
            o = run_port(cand, range(30), s0, e0)
            print(f"YEAR cell={name} {y} standalone 0.5%: {summ(o,2)} occ={o['occ'].mean():.2f}", flush=True)
        out[name] = dict(full=full, wk=wk, cand=cand)
    # 配对增量 EXCL-BASE: 周t 三档成本 + 种子配对终值差
    verdict = {}
    for ci, c in enumerate(COSTS):
        tt, pp = tline(f"PAIRED_WEEKLY EXCL-BASE cost={c}", out["EXCL"]["wk"][ci] - out["BASE"]["wk"][ci])
        dfin = out["EXCL"]["full"]["fin"][:, ci] - out["BASE"]["full"]["fin"][:, ci]
        print(f"PAIRED_SEED_FINAL EXCL-BASE cost={c}: med_diff={np.median(dfin):.4f} mean_diff={dfin.mean():.4f} "
              f"seeds_excl_gt_base={int((dfin>0).sum())}/30 seeds_equal={int((dfin==0).sum())}/30 "
              f"med_EXCL={np.median(out['EXCL']['full']['fin'][:,ci]):.4f} med_BASE={np.median(out['BASE']['full']['fin'][:,ci]):.4f}")
        verdict[c] = (tt, pp)
    # 事件层 BASE/EXCL/REMOVED
    cand_removed, _, _ = make_cand(REMOVED)
    for name, cand in (("BASE", out["BASE"]["cand"]), ("EXCL", out["EXCL"]["cand"]), ("REMOVED", cand_removed)):
        ev_r, ev_t = [], []
        for t in range(max(S, 1), E):
            if cand[t] is None:
                continue
            for i in cand[t]:
                ex = min(t + 10, E)
                while ex < E and not (traded[ex, i] and not dnS[ex, i]):
                    ex += 1
                ev_r.append(P[ex, i] / P[t, i] - 1); ev_t.append(t)
        ev_r = np.array(ev_r); ev_t = np.array(ev_t)
        if len(ev_r) == 0:
            print(f"EVENT cell={name} n=0 (no clean candidates)")
            continue
        for cst, lab in ((0.0025, "0.25%"), (0.005, "0.5%"), (0.01, "1%")):
            net = ev_r - cst
            print(f"EVENT cell={name} cost={lab} n={len(net)} net_mean={net.mean()*100:.4f}% "
                  f"net_med={np.median(net)*100:.4f}% gross_mean={ev_r.mean()*100:.4f}% win={float((net>0).mean()):.4f}", flush=True)
        net05 = ev_r - 0.005
        ud, inv = np.unique(ev_t, return_inverse=True)
        if len(ud) >= 2:
            mu = net05.mean()
            sc = np.array([(net05[inv == k] - mu).sum() for k in range(len(ud))])
            G = len(ud); se = np.sqrt((G / (G - 1)) * np.sum(sc ** 2)) / len(net05)
            cr_t = mu / se if se > 0 else np.nan
            cr_p = 2 * stats.t.sf(abs(cr_t), G - 1) if se > 0 else np.nan
            print(f"EVENT_CR cell={name} cost=0.5% n={len(net05)} entry_days={G} net_mean={mu*100:.4f}% "
                  f"cr_se={se*100:.4f}% cr_t={cr_t:.2f} cr_p={cr_p:.4g}")
        else:
            print(f"EVENT_CR cell={name} entry_days={len(ud)} too few for CR t")
    return dict(med_base05=float(np.median(out["BASE"]["full"]["fin"][:, 2])),
                med_excl05=float(np.median(out["EXCL"]["full"]["fin"][:, 2])),
                paired_t05=verdict["0.5%"][0], paired_p05=verdict["0.5%"][1])

# 2021-26: v2 面板 + turn_v2 (537 原口径)
res21 = run_window("2021-26", f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
                   tn2["turn"].astype(float), "2021-01-04", "2026-11-30",
                   segs=(("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")),
                   years=range(2021, 2027))
# 2018-20: 9y 面板 + daily_bs turn 对齐 (538 窗口逻辑)
res18 = run_window("2018-20", f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz",
                   TURN9, "2018-01-02", "2020-12-31",
                   segs=(("2018-19", "2018-01-02", "2019-12-31"), ("2020", "2020-01-01", "2020-12-31")),
                   years=range(2018, 2021))
print("\n===== VERDICT (pre-registered) =====")
for lab, r, base_expect in (("2021-26", res21, 1.9264), ("2018-20", res18, 0.8831)):
    ok = (r["med_excl05"] > r["med_base05"]) and np.isfinite(r["paired_t05"]) and r["paired_t05"] >= 2
    print(f"VERDICT {lab}: BASE_med05={r['med_base05']:.4f} (expect {base_expect}) EXCL_med05={r['med_excl05']:.4f} "
          f"paired_weekly_t05={r['paired_t05']:.2f} p={r['paired_p05']:.4f} window_pass={ok}")
both = all((r["med_excl05"] > r["med_base05"]) and np.isfinite(r["paired_t05"]) and r["paired_t05"] >= 2
           for r in (res21, res18))
print(f"VERDICT_FINAL {'PASS_ENTER_FINAL' if both else 'FAIL_PERMANENTLY_EXCLUDE_FROM_FINAL'}")
print("TRIALS 1 exclusion cell (EXCL=BASE&~(pt>0.9)) x2 windows x3 costs(+gross) + paired weekly t x4 costs/window "
      "+ segments/years standalone + event layer BASE/EXCL/REMOVED + random/472 controls; no threshold scan, "
      "no other decile tested; D10 hypothesis itself from 537 full-sample decile scan (10 cells, Holm-surviving negative) "
      "so 2021-26 leg is in-sample for the hypothesis, 2018-20 is the cleaner pseudo-OOS leg; rule family ~15000 sets unverified")
print("NOTE windows use different panels (v2 warmup from 2020-09 vs 9y from 2018-01) to reproduce frozen baselines; "
      "within-window BASE vs EXCL paired on identical panel/seeds. 2018-20 universe is later list backfilled, "
      "delisted coverage unverified; turn unit/coverage unverified; slippage beyond cost unverified; "
      "Cf split-adjusted only, dividend unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
