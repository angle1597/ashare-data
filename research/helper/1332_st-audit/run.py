#!/usr/bin/env python3
"""1332 ST-exclusion audit: PIT isST timing/caliber, flip events, 30-case
equidistant sample, limit-amplitude proxy for mislabelled ST, and cold-pool
terminal value if ST were NOT excluded (paper only, no orders).

Panel/engine reused verbatim from ~/workspace/helper981/run.py (Panel,
run_cold); data ~/workspace/helper942/cache_full5_v3_ext.npz +
bs_aligned_v3_ext.npz (2020-09-28..2026-12-11; 2026-12-09..11 isST
placeholder False, unverified per 942 -> flip/proxy stats end 2026-12-08,
placeholder-window flips counted separately as suspected artefacts).
Audit window 2021-01-04..2026-12-08 for flips (state at window start is
left-censored, not a flip); yearly ST counts 2021..2026 (2026 to 12-08).
No external ST list available: mislabel check is a price-limit-amplitude
PROXY only (ST main-board limit +-5%, non-ST +-10%), unverified.
Effective-date vs announcement-date of isST flips is unverified; judged
only by same-day price behaviour (a -5% sealed day on the flip day is
consistent with flip day = first ST trading day).
Cold incl-ST variant: elig rebuilt without the ~ISST condition and the
r20/amt20/off60 percentiles recomputed on that wider universe (declared
caliber; original pct is NaN for ST names so thresholds cannot be reused
as-is); gate above/mret unchanged (mret never excluded ST). 30 seeds,
costs 0.25/0.5/1%, baseline 0.5% must reproduce 1.9978. Trials=1 audit,
0 new parameters. Offline: reads local npz only."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, mdd, stats, weekly_log = h.Panel, h.run_cold, h.mdd, h.stats, h.weekly_log

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v, ps=(10, 50, 90)):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return " ".join(f"p{p}={np.percentile(v,p):.4f}" for p in ps) if len(v) else "nan"

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    b8 = p.di["2026-12-08"]                     # last verified-isST day
    dates = p.days[a:b+1]
    print(f"WINDOW audit={p.days[a]}..{p.days[b8]} baseline={dates[0]}..{dates[-1]} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())}")
    print("CONV1332 flips t in [2021-01-04,2026-12-08], main-board, ISST[t]!=ISST[t-1]; "
          "2026-12-09..11 placeholder excluded (counted apart); R=Cf[t]/Cf[t-1]-1 raw close; "
          "sealed5up=R in[0.045,0.055]&Cf>=Hf*0.999, sealed5dn=R in[-0.055,-0.045]&Cf<=Lf*1.001; "
          "proxy unverified, no external ST list; cold incl-ST=elig minus ~ISST with pct recomputed "
          "on wider universe, gate unchanged; 30 seeds costs 0.25/0.5/1%")

    # ---------- yearly ST stock-days / stocks (main board) ----------
    yrs = np.array([int(d[:4]) for d in p.days])
    for y in range(2021, 2027):
        m = (yrs == y) & (np.arange(p.T) <= b8)
        st = p.ISST[m][:, p.main]; tr = p.traded[m][:, p.main]
        print(f"YEARST1332 {y} ndays={int(m.sum())} st_stockdays={int(st.sum())} "
              f"st_traded_stockdays={int((st&tr).sum())} st_stocks={int((st.sum(0)>0).sum())} "
              f"st_per_day_mean={st.sum(1).mean():.1f} st_per_day_min={int(st.sum(1).min())} "
              f"st_per_day_max={int(st.sum(1).max())} share_of_main_stockdays={st.mean():.4f}")
    m_all = (np.arange(p.T) >= a) & (np.arange(p.T) <= b8)
    print(f"ALLST1332 window_stockdays={int(p.ISST[m_all][:,p.main].sum())} "
          f"ever_st_stocks={int((p.ISST[m_all][:,p.main].sum(0)>0).sum())} "
          f"st_at_window_start={int(p.ISST[a,p.main].sum())} st_at_2026-12-08={int(p.ISST[b8,p.main].sum())}")

    # ---------- flip events ----------
    flips = []   # (t, i, kind) kind=+1 wear(戴帽 F->T), -1 remove(摘帽 T->F)
    for t in range(a, b8 + 1):
        ch = np.where(p.main & (p.ISST[t] != p.ISST[t-1]))[0]
        for i in ch:
            flips.append((t, int(i), 1 if p.ISST[t, i] else -1))
    flips.sort(key=lambda x: (x[0], p.syms[x[1]]))
    wear = [f for f in flips if f[2] == 1]; rem = [f for f in flips if f[2] == -1]
    ph = [(t, int(i)) for t in range(b8 + 1, b + 1)
          for i in np.where(p.main & (p.ISST[t] != p.ISST[t-1]))[0]]
    print(f"FLIP1332 total={len(flips)} wear={len(wear)} remove={len(rem)} "
          f"wear_stocks={len({i for _,i,_ in wear})} remove_stocks={len({i for _,i,_ in rem})} "
          f"placeholder_window_flips_1209_1211={len(ph)} (suspected artefact, excluded)")
    for y in range(2021, 2027):
        w = sum(1 for t, _, _ in wear if yrs[t] == y); r = sum(1 for t, _, _ in rem if yrs[t] == y)
        print(f"FLIPYEAR1332 {y} wear={w} remove={r}")
    mon = np.array([int(p.days[t][5:7]) for t, _, _ in flips])
    print("FLIPMONTH1332 pooled_by_calendar_month " +
          " ".join(f"m{mm:02d}={int((mon==mm).sum())}" for mm in range(1, 13)))
    print("FLIPMONTH1332 wear_by_month " + " ".join(
        f"m{mm:02d}={sum(1 for t,_,_ in wear if int(p.days[t][5:7])==mm)}" for mm in range(1, 13)))
    print("FLIPMONTH1332 remove_by_month " + " ".join(
        f"m{mm:02d}={sum(1 for t,_,_ in rem if int(p.days[t][5:7])==mm)}" for mm in range(1, 13)))
    # completed ST spell lengths (wear->next remove, same stock, in window)
    spells = []
    last_wear = {}
    for t, i, k in flips:
        if k == 1: last_wear[i] = t
        elif i in last_wear: spells.append(t - last_wear.pop(i))
    print(f"SPELL1332 completed_spells={len(spells)} spell_trading_days {q(spells)} "
          f"mean={np.mean(spells):.1f} open_spells_at_end={len(last_wear)}")

    # ---------- flip-day price behaviour ----------
    Hf = np.where(np.isfinite(p.H), p.H, p.Cf); Lf = np.where(np.isfinite(p.L), p.L, p.Cf)
    def band(r, lo, hi): return float(np.mean((r >= lo) & (r <= hi))) if len(r) else float('nan')
    for name, ev in (("wear", wear), ("remove", rem)):
        t0 = np.array([t for t, _, _ in ev]); i0 = np.array([i for _, i, _ in ev])
        ok = p.traded[t0, i0] & ~p.bad[t0, i0]
        t0, i0 = t0[ok], i0[ok]
        r0, rm1, rp1 = p.R[t0, i0], p.R[t0-1, i0], p.R[t0+1, i0]
        pre5 = p.Cf[t0-1, i0] / p.Cf[t0-6, i0] - 1
        post5 = p.Cf[np.minimum(t0+5, p.T-1), i0] / p.Cf[t0, i0] - 1
        sealed_dn = (r0 >= -0.055) & (r0 <= -0.045) & (p.Cf[t0, i0] <= Lf[t0, i0] * 1.001)
        sealed_up5 = (r0 >= 0.045) & (r0 <= 0.055) & (p.Cf[t0, i0] >= Hf[t0, i0] * 0.999)
        print(f"FLIPRET1332 {name} n={len(r0)} of={len(ev)} traded_ok_share={len(r0)/len(ev):.4f} "
              f"R_t {q(r0)} mean={r0.mean():.4f} share_m5band={band(r0,-0.055,-0.045):.4f} "
              f"share_sealed_m5={sealed_dn.mean():.4f} share_le_m095={float(np.mean(r0<=-0.095)):.4f} "
              f"share_p5band={band(r0,0.045,0.055):.4f} share_sealed_p5={sealed_up5.mean():.4f} "
              f"share_ge_p095={float(np.mean(r0>=0.095)):.4f} share_abs_lt_001={float(np.mean(np.abs(r0)<0.01)):.4f}")
        print(f"FLIPRET1332 {name} R_tm1 {q(rm1)} share_m5band={band(rm1,-0.055,-0.045):.4f} "
              f"share_le_m095={float(np.mean(rm1<=-0.095)):.4f} share_ge_p095={float(np.mean(rm1>=0.095)):.4f} | "
              f"R_tp1 {q(rp1)} share_m5band={band(rp1,-0.055,-0.045):.4f} share_p5band={band(rp1,0.045,0.055):.4f} | "
              f"pre5 {q(pre5)} post5 {q(post5)}")

    # ---------- 30 equidistant cases ----------
    idx = np.linspace(0, len(flips) - 1, 30).round().astype(int)
    assert len(set(idx.tolist())) == 30
    verdicts = {}
    for n, k in enumerate(idx, 1):
        t, i, kind = flips[k]
        r0, rm1 = p.R[t, i], p.R[t-1, i]
        pre5 = p.Cf[t-1, i] / p.Cf[t-6, i] - 1
        post5 = p.Cf[min(t+5, p.T-1), i] / p.Cf[t, i] - 1
        seq = "".join("1" if x else "0" for x in p.ISST[t-3:t+4, i])
        if p.bad[t, i]: v = "bad_absR_gt25pct_resumption_or_adj_unverified"
        elif kind == 1:
            if -0.055 <= r0 <= -0.045: v = "same_day_-5pct_board_consistent"
            elif r0 <= -0.095 and p.days[t] >= "2026-07-01": v = "same_day_-10pct_post2026-07_amplitude_regime"
            elif r0 <= -0.095: v = "same_day_-10pct_suspect_isST_lag1d"
            elif -0.055 <= rm1 <= -0.045: v = "prev_day_-5pct_suspect_lag"
            elif not p.traded[t, i]: v = "not_traded_flip_day"
            else: v = "no_same_day_board_unverified"
        else:
            if r0 >= 0.095: v = "same_day_+10pct_board_consistent"
            elif 0.045 <= r0 <= 0.055: v = "same_day_+5pct_suspect_isST_early1d"
            elif r0 <= -0.045: v = "same_day_down_no_board_unverified"
            elif not p.traded[t, i]: v = "not_traded_flip_day"
            else: v = "no_same_day_board_unverified"
        verdicts[v] = verdicts.get(v, 0) + 1
        print(f"CASE1332 {n:02d} sym={p.syms[i]} flip={p.days[t]} kind={'wear' if kind==1 else 'remove'} "
              f"isST_t-3..t+3={seq} R_tm1={rm1:.4f} R_t={r0:.4f} R_tp1={p.R[t+1,i]:.4f} "
              f"pre5={pre5:.4f} post5={post5:.4f} traded_t={int(p.traded[t,i])} verdict={v}")
    print("CASESUM1332 " + " ".join(f"{k}={v}" for k, v in sorted(verdicts.items())))

    # flip timing: traded share t-1 (suspension day?) / t, by kind and year
    for name, ev in (("wear", wear), ("remove", rem)):
        print(f"FLIPTRADE1332 {name} traded_tm1_share={np.mean([p.traded[t-1,i] for t,i,_ in ev]):.4f} "
              f"traded_t_share={np.mean([p.traded[t,i] for t,i,_ in ev]):.4f} n={len(ev)}")
        for y in range(2021, 2027):
            evy = [(t, i) for t, i, _ in ev if yrs[t] == y and p.traded[t, i] and not p.bad[t, i]]
            if not evy: continue
            r = np.array([p.R[t, i] for t, i in evy])
            print(f"FLIPRETYEAR1332 {name} {y} n={len(r)} R_t_med={np.median(r):.4f} "
                  f"share_m5band={band(r,-0.055,-0.045):.4f} share_le_m095={float(np.mean(r<=-0.095)):.4f} "
                  f"share_ge_p095={float(np.mean(r>=0.095)):.4f} share_p5band={band(r,0.045,0.055):.4f}")

    # ---------- limit-amplitude proxy (unverified) ----------
    sl = slice(a, b8 + 1)
    st_day = p.ISST[sl] & p.main & p.traded[sl] & ~p.bad[sl]
    big = st_day & (np.abs(p.R[sl]) >= 0.095)
    mid = st_day & (np.abs(p.R[sl]) > 0.055) & (np.abs(p.R[sl]) < 0.095)
    print(f"PROXY1332 ST_but_10pct_board stockdays={int(big.sum())} stocks={int((big.sum(0)>0).sum())} "
          f"share_of_ST_traded_days={big.sum()/max(st_day.sum(),1):.4f} "
          f"ST_absR_5.5-9.5pct stockdays={int(mid.sum())} stocks={int((mid.sum(0)>0).sum())} "
          f"ST_traded_stockdays={int(st_day.sum())}")
    for y in range(2021, 2027):
        m = (yrs[sl] == y)
        print(f"PROXYYEAR1332 {y} ST10pct_stockdays={int(big[m].sum())} ST_mid_stockdays={int(mid[m].sum())}")
    # worst offenders
    cnt = big.sum(0); top = np.argsort(-cnt)[:10]
    print("PROXYTOP1332 " + " ".join(f"{p.syms[i]}:{int(cnt[i])}" for i in top if cnt[i] > 0))
    mon = np.array([d[:7] for d in p.days])
    for m in sorted(set(mon[sl])):
        if m >= "2026-01":
            mm = mon[sl] == m
            print(f"PROXYMON1332 {m} ST_traded={int(st_day[mm].sum())} ST10pct={int(big[mm].sum())} ST_mid={int(mid[mm].sum())}")
    cut = p.di["2026-07-01"] - a
    print(f"PROXYREGIME1332 pre2026-07 ST10pct={int(big[:cut].sum())} ST_mid={int(mid[:cut].sum())} "
          f"ST_traded={int(st_day[:cut].sum())} | from2026-07 ST10pct={int(big[cut:].sum())} "
          f"ST_mid={int(mid[cut:].sum())} ST_traded={int(st_day[cut:].sum())} "
          f"share10_pre={big[:cut].sum()/max(st_day[:cut].sum(),1):.4f} share10_post={big[cut:].sum()/max(st_day[cut:].sum(),1):.4f}")
    tt, ii = np.where(big & (np.arange(b8-a+1)[:, None] >= p.di["2026-06-01"] - a))
    print("PROXYFIRST1332 first_ST10pct_from2026-06 " +
          " ".join(f"{p.days[a+t]}:{p.syms[i]}:{p.R[a+t,i]:.4f}" for t, i in list(zip(tt, ii))[:8]))
    # how many ST-10% days are within +-2d of a flip (transition explanation)
    flip_mask = np.zeros_like(p.ISST)
    for t, i, _ in flips: flip_mask[t, i] = True
    near = np.zeros_like(p.ISST)
    for s in range(-2, 3):
        if s > 0: near[s:] |= flip_mask[:-s]
        elif s < 0: near[:s] |= flip_mask[-s:]
        else: near |= flip_mask
    print(f"PROXY1332 ST10pct_near_flip_pm2d={int((big & near[sl]).sum())} "
          f"ST10pct_not_near_flip={int((big & ~near[sl]).sum())}")
    # non-ST continuous sealed 5% runs
    up5 = p.traded & (p.R >= 0.045) & (p.R <= 0.055) & (p.Cf >= Hf * 0.999) & ~p.ISST & p.main
    dn5 = p.traded & (p.R <= -0.045) & (p.R >= -0.055) & (p.Cf <= Lf * 1.001) & ~p.ISST & p.main
    for name, M in (("up5", up5), ("dn5", dn5)):
        runs = []
        for i in np.where(p.main)[0]:
            col = M[a:b8+1, i]; d = np.diff(np.concatenate([[0], col.view(np.int8), [0]]))
            starts = np.where(d == 1)[0]; ends = np.where(d == -1)[0]
            for s0, e0 in zip(starts, ends):
                if e0 - s0 >= 2:
                    runs.append((a + s0, int(i), int(e0 - s0)))
        r3 = [r for r in runs if r[2] >= 3]
        near_r3 = sum(1 for t, i, L in r3 if near[t:t+L, i].any())
        print(f"PROXY1332 nonST_sealed{name}_runs_ge2={len(runs)} runs_ge3={len(r3)} "
              f"stocks_ge3={len({i for _,i,_ in r3})} maxlen={max([L for _,_,L in r3], default=0)} "
              f"runs_ge3_near_flip_pm2d={near_r3} runs_ge3_not_near={len(r3)-near_r3}")
        for t, i, L in sorted(r3, key=lambda x: -x[2])[:5]:
            print(f"PROXYRUN1332 {name} sym={p.syms[i]} start={p.days[t]} len={L} "
                  f"isST_seq={''.join('1' if x else '0' for x in p.ISST[t-2:t+L+2,i])}")

    # ---------- cold baseline + incl-ST variant ----------
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1332 term={ew[-1]:.4f} mdd={mdd(ew):.4f}")
    ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    def run_variant(label):
        store = {}
        for cost in (0.0025, 0.005, 0.01):
            eqs, trs = [], []
            for sd in range(30):
                eq, tr = run_cold(p, a, b, cost, sd)
                eqs.append(eq); trs.append(tr)
            eqs = np.array(eqs); store[cost] = (eqs, trs)
            tm, t10, t90 = stats(eqs[:, -1])
            rets = eqs[:, 1:] / eqs[:, :-1] - 1
            seg = {nm: float(np.median([np.prod(1 + rets[k, m]) for k in range(30)]))
                   for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
            yrs_ = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(30)]))
                    for y in range(2021, 2027)}
            ts_, te_ = [], []
            for k in range(30):
                lw = weekly_log(eqs[k], dates)
                ts_.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
                df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
                diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
                te_.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
            ntr = np.array([len(t) for t in trs], float)
            st_entries = sum(1 for t in trs for (en, x, i, r, c0) in t if p.ISST[en-1, i])
            tot_entries = sum(len(t) for t in trs)
            print(f"COLD1332 {label} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
                  + " ".join(f"yr{y}={yrs_[y]:.4f}" for y in range(2021, 2027))
                  + f" weekly_t_self_med={np.median(ts_):.2f} vsEW_t_med={np.median(te_):.2f} "
                    f"ntr_med={np.median(ntr):.1f} st_entries_pooled={st_entries}/{tot_entries}")
        return store
    base = run_variant("exclST_baseline")
    print(f"BASELINE1332 cost=0.500% term_med={np.median(base[0.005][0][:,-1]):.4f} expected~1.9978 "
          f"diff={np.median(base[0.005][0][:,-1])-1.9978:+.4f}")

    # rebuild elig/maskA without ST exclusion, pct recomputed on wider universe
    C, O, H, L, V = p.C, p.O, p.H, p.L, p.V
    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
    bad60 = rsum(p.bad, 61)
    AMTc = np.where(p.traded, p.Cf * np.nan_to_num(V), 0.0)
    amt20 = rsum(AMTc, 20) / 20
    from numpy.lib.stride_tricks import sliding_window_view as sw
    hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
    off60 = p.Cf / hi60 - 1; nhist = np.cumsum(p.traded, 0)
    elig2 = p.main & p.traded & (nhist >= 120) & (p.Cf >= 3) & (bad60 == 0) \
        & np.isfinite(p.r20) & np.isfinite(off60) & (amt20 > 0)
    def pct(x, el):
        P_ = np.full_like(x, np.nan)
        for t in range(p.T):
            idx_ = np.where(el[t])[0]
            if len(idx_) < 300: continue
            o = np.argsort(np.argsort(x[t, idx_])); P_[t, idx_] = (o + 0.5) / len(idx_)
        return P_
    pr, pa, po = pct(p.r20, elig2), pct(amt20, elig2), pct(off60, elig2)
    maskA2 = elig2 & (pr > 0.6) & (po <= 0.2) & (pa <= 0.2)
    wsl = slice(a, b + 1)
    print(f"FUNNEL1332 elig_stockdays={int(p.elig[wsl].sum())} elig_inclST_stockdays={int(elig2[wsl].sum())} "
          f"maskA_stockdays={int(p.maskA[wsl].sum())} maskA_inclST_stockdays={int(maskA2[wsl].sum())} "
          f"maskA_inclST_ST_stockdays={int((maskA2[wsl]&p.ISST[wsl]).sum())} "
          f"maskA_inclST_ST_share={(maskA2[wsl]&p.ISST[wsl]).sum()/max(maskA2[wsl].sum(),1):.4f} "
          f"elig_per_day={p.elig[wsl].sum(1).mean():.1f}->{elig2[wsl].sum(1).mean():.1f} "
          f"maskA_per_day={p.maskA[wsl].sum(1).mean():.1f}->{maskA2[wsl].sum(1).mean():.1f}")
    orig_maskA = p.maskA
    p.maskA = maskA2
    incl = run_variant("inclST")
    p.maskA = orig_maskA
    for cost in (0.0025, 0.005, 0.01):
        bm = float(np.median(base[cost][0][:, -1])); im = float(np.median(incl[cost][0][:, -1]))
        paired = incl[cost][0][:, -1] / base[cost][0][:, -1]
        print(f"DELTA1332 cost={cost:.3%} exclST_med={bm:.4f} inclST_med={im:.4f} ratio_med={im/bm:.4f} "
              f"paired_ratio_med={np.median(paired):.4f} paired_p10={np.percentile(paired,10):.4f} "
              f"paired_p90={np.percentile(paired,90):.4f} seeds_incl_gt_excl={int((paired>1).sum())}/30")
    print("TRIALS1332 trials=1 audit; 0 new parameters, 0 search; incl-ST is a caliber counterfactual, not a candidate")
    print("NOTE1332 announcement-vs-effective date unverified (price behaviour only); proxy mislabel unverified "
          "(resumption/ex-rights/adjustment can mimic); 2026-12-09..11 isST placeholder False unverified, excluded from flip/proxy; "
          "delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; "
          "pseudo-OOS (rule chosen on full sample, hist ~15000 param sets, predecessor count unverified); "
          "8-slot book conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1332")

if __name__ == "__main__":
    main()
