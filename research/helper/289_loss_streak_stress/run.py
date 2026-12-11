#!/usr/bin/env python3
"""Item 289: longest consecutive losing weeks + equity-curve stress (62=D+gate lag1)
in 2022 and 2024-02 extremes. Engine/rules identical to item 240/62.
Continuous portfolio run 2021-01-04..2026-11-30 sliced at stress windows
(positions carried in, as live). Rules identical to item 62/10 v2:
main-board prefixes, real per-day isST excluded, incl delisted, listed>=120d,
price>=3, no |R|>25% in prior 60d; cold 3 conditions r20p>0.6, amtp<=0.2, offp<=0.2
(percentiles within eligible); T signal, T+1 close buy if entry-day eligible/traded/
not limit-up-sealed AND main-board EQW level above 20d MA (gate); 8 slots, hold 10d,
sell close, defer if limit-down-sealed/not traded; |R|>25% days zeroed (Rc).
Costs 0.25/0.5/1% round-trip per slot capital. Seeds 0..29.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)     # sealed limit-up: cannot buy at close
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)    # sealed limit-down: cannot sell
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
# market-wide sealed limit-up / limit-down counts (main board, non-ST)
lu_cnt = (main & ~ISST & luS).sum(1); dn_cnt = (main & ~ISST & dnS).sum(1)

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days)")

def run(mask_, gate=True, K=8, Hd=10, costs=(0.0025,0.005,0.01), nsim=30, start=S, end=E):
    cands = [None]*T
    for t in range(start, end):
        if gate and not above[t]: continue
        mm = mask_[t-1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim,nc)); mdd = np.zeros((nsim,nc)); ntr = np.zeros(nsim)
    curves = []; all_trades = []; occ = np.zeros((nsim, end-start+1))
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K,nc), 1.0/K); hold = [-1]*K; ent=[0]*K; exd=[0]*K
        eq = np.zeros((end-start+1,nc)); tl=[]
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t,i] and not dnS[t,i]) or t == end):
                    r = P[t,i]/P[ent[j],i]-1
                    cap[j] *= (1+r-np.array(costs)); hold[j]=-1; tl.append((ent[j],t,i,r))
            if t < end and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0); occ[k,t-start]=sum(1 for h in hold if h>=0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=len(tl)
        curves.append(eq); all_trades.append(tl)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),trades=all_trades,occ=occ,start=start,end=end)

def summ(o,ci=1):
    f=o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd_med=round(float(np.median(o["mdd"][:,ci])),3),
                ntr=int(np.median(o["ntr"])))

sel = run(mask, gate=True)
nogate = run(mask, gate=False)
rand = run(elig, gate=True)
for tag,o in (("D+gate lag1 (62 selected)",sel),("D no-gate lag1 (counterfactual)",nogate),("random-control gated",rand)):
    print(f"FULL {tag}: 0.25%={summ(o,0)} 0.5%={summ(o,1)} 1%={summ(o,2)}",flush=True)
# segments / yearly / weekly t (selected, 0.5%)
cur = sel["curves"][:,:,1]; dd=np.array(days[S:E+1])
yr={}
for y in range(2021,2027):
    idx=np.where([x[:4]==str(y) for x in dd])[0]
    i0=max(idx[0]-1,0); rr=cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
    yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
print(f"YEARLY 0.5% med/p10: {yr}")
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    o=run(mask,gate=True,start=s0,end=e0); print(f"SEGMENT {seg} standalone 0.5%: {summ(o,1)}")
med_curve=np.median(cur,axis=0)
lr=np.diff(np.log(med_curve)); br=mret[S+1:E+1]; wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]
    wk.setdefault(key,[0.0,0.0]); wk[key][0]+=lr[i]; wk[key][1]+=br[i]
a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)])
t,p=stats.ttest_rel(a,b)
print(f"WEEKLY paired t vs main-board EQW: n={len(a)} mean_excess={np.mean(a-b):.4f} t={t:.2f} p={p:.4f}")
lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
print(f"SELECTION contribution 0.5% (sel med - random med): {summ(sel,1)['med']-summ(rand,1)['med']:.3f}")
# fixed-param yearly (not true OOS: params chosen on full sample; labelled as such)
fy={}
for y in (2023,2024,2025,2026):
    s0=days.index(next(x for x in days if x>=f"{y}-01-01")); e0=max(i for i,x in enumerate(days) if x<=("2026-11-30" if y==2026 else f"{y}-12-31"))
    fy[y]=summ(run(mask,gate=True,start=s0,end=e0),1)["med"]
print(f"FIXED-PARAM yearly standalone med 0.5% (params full-sample-chosen, NOT rolling OOS): {fy} cum={np.prod(list(fy.values())):.3f}")

# ---------- item 289: losing-week streaks + equity stress ----------
# Weekly return: equity at last trading day of ISO week / equity at last
# trading day of prior ISO week - 1 (first week vs start equity 1.0 on day S).
# Losing week = return < 0 strictly; a 0.00% (empty/cash) week breaks a streak.
# Also report <=0 variant. Median curve = pointwise median across 30 seeds.
dd_all = [dt.date.fromisoformat(x) for x in dd]
week_keys = [d.isocalendar()[:2] for d in dd_all]
week_last = []  # (key, idx_in_dd)
for i, k in enumerate(week_keys):
    if i == len(dd) - 1 or week_keys[i + 1] != k:
        week_last.append((k, i))
print(f"\nWEEKS total={len(week_last)} first={week_last[0][0]} last_day={dd[week_last[0][1]]} "
      f"last={week_last[-1][0]} last_day={dd[week_last[-1][1]]}")

def weekly_rets(curves_ci):
    """curves_ci: (nsim, ndays) -> (nsim, nweeks), week labels/dates"""
    idx = [i for _, i in week_last]
    eq = curves_ci[:, idx]
    prev = np.concatenate([np.ones((curves_ci.shape[0], 1)), eq[:, :-1]], axis=1)
    return eq / prev - 1

def streaks(rets, strict=True):
    """list of (len, start_w, end_w, cum_ret) maximal losing runs for 1d rets"""
    bad = rets < 0 if strict else rets <= 0
    out, i, n = [], 0, len(rets)
    while i < n:
        if bad[i]:
            j = i
            while j + 1 < n and bad[j + 1]:
                j += 1
            out.append((j - i + 1, i, j, float(np.prod(1 + rets[i:j + 1]) - 1)))
            i = j + 1
        else:
            i += 1
    return out

def streak_summary(tag, curves_ci):
    wr = weekly_rets(curves_ci)
    for strict, lab in ((True, "ret<0"), (False, "ret<=0")):
        mx = np.array([max([s[0] for s in streaks(wr[k], strict)] or [0]) for k in range(wr.shape[0])])
        print(f"STREAK {tag} {lab}: per-seed longest med={np.median(mx):.1f} p10={np.percentile(mx,10):.1f} "
              f"p90={np.percentile(mx,90):.1f} min={mx.min()} max={mx.max()} "
              f"share_seeds_longest>=4={np.mean(mx>=4):.3f} >=5={np.mean(mx>=5):.3f} >=6={np.mean(mx>=6):.3f}")
    med_wr = weekly_rets(np.median(curves_ci, axis=0, keepdims=True))[0]
    ss = sorted(streaks(med_wr), reverse=True)
    print(f"STREAK {tag} median-curve: losing_weeks={int((med_wr<0).sum())}/{len(med_wr)} "
          f"zero_weeks={int((med_wr==0).sum())} win_weeks={int((med_wr>0).sum())} "
          f"worst_week={med_wr.min():.4f} best_week={med_wr.max():.4f}")
    for ln, a, b, cum in ss[:6]:
        print(f"  median-curve streak len={ln} {dd[week_last[a][1]]}..{dd[week_last[b][1]]} "
              f"(weeks {week_last[a][0]}..{week_last[b][0]}) cum={cum:.4f} "
              f"weekly={[round(float(x),4) for x in med_wr[a:b+1]]}")
    for ln, a, b, cum in sorted(streaks(med_wr, strict=False), reverse=True)[:3]:
        print(f"  median-curve non-winning (ret<=0) streak len={ln} {dd[week_last[a][1]]}..{dd[week_last[b][1]]} cum={cum:.4f}")
    cnt = {}
    for ln, a, b, cum in streaks(med_wr):
        cnt[ln] = cnt.get(ln, 0) + 1
    print(f"STREAK {tag} median-curve run-length counts: {dict(sorted(cnt.items()))}")
    worst = np.argsort(med_wr)[:10]
    print(f"WORST10 weeks {tag} median-curve: " +
          ", ".join(f"{dd[week_last[i][1]]}:{med_wr[i]:+.4f}" for i in worst))
    return wr, med_wr

print("\n=== LOSING-WEEK STREAKS (0.5% cost) ===")
wr_sel, med_wr = streak_summary("D+gate(62)", sel["curves"][:, :, 1])
streak_summary("D no-gate", nogate["curves"][:, :, 1])
streak_summary("random gated", rand["curves"][:, :, 1])
# benchmark weekly (single series, start lvl=1 at S-1 approx: use mret from S)
bench_curve = np.cumprod(1 + mret[S:E + 1])[None, :]
streak_summary("main-board EQW bench", bench_curve)
# cost sensitivity of streak (selected)
for ci, c in ((0, "0.25%"), (2, "1%")):
    wr = weekly_rets(sel["curves"][:, :, ci])
    mx = np.array([max([s[0] for s in streaks(wr[k])] or [0]) for k in range(30)])
    print(f"STREAK D+gate cost {c}: per-seed longest med={np.median(mx):.1f} max={mx.max()}")

def win_idx(a, b):
    return [t for t in range(T) if a <= days[t] <= b]

def curve_stats(o, idx, ci=1):
    c = o["curves"][:, :, ci]; i0 = idx[0] - o["start"] - 1
    seg = c[:, i0:idx[-1] - o["start"] + 1]
    ret = seg[:, -1] / seg[:, 0] - 1
    pk = np.maximum.accumulate(seg, axis=1); mdd = (seg / pk - 1).min(1)
    medseg = np.median(seg, axis=0)
    return dict(ret_med=round(float(np.median(ret)), 4), ret_p10=round(float(np.percentile(ret, 10)), 4),
                ret_p90=round(float(np.percentile(ret, 90)), 4), mdd_med=round(float(np.median(mdd)), 4),
                mdd_p10=round(float(np.percentile(mdd, 10)), 4),
                med_trough_day=days[idx[0] - 1 + int(np.argmin(medseg / np.maximum.accumulate(medseg)))],
                med_min_vs_pre=round(float(medseg.min() / medseg[0] - 1), 4))

def bench_win(idx):
    r = mret[idx[0]:idx[-1] + 1]; lv = np.cumprod(1 + r); seg = np.concatenate([[1.0], lv])
    pk = np.maximum.accumulate(seg)
    return dict(ret=round(float(lv[-1] - 1), 4), mdd=round(float((seg / pk - 1).min()), 4),
                worst_day=days[idx[int(np.argmin(r))]], worst_day_ret=round(float(r.min()), 4),
                best_day=days[idx[int(np.argmax(r))]], best_day_ret=round(float(r.max()), 4))

def funnel_light(idx):
    cn = np.array([int(mask[t].sum()) for t in idx])
    gate = np.array([bool(above[t]) for t in idx])
    occ = sel["occ"][:, idx[0] - S:idx[-1] - S + 1]
    ents = [sum(1 for en, ex, i, r in tl if idx[0] <= en <= idx[-1]) for tl in sel["trades"]]
    exits = [r - 0.005 for tl in sel["trades"] for en, ex, i, r in tl if idx[0] <= ex <= idx[-1]]
    return dict(days=len(idx), cand_med=float(np.median(cn)), cand_mean=round(float(cn.mean()), 2),
                zero_cand_days=int((cn == 0).sum()), gate_open_days=int(gate.sum()),
                occ_mean=round(float(occ.mean()), 2), empty_day_share=round(float(np.mean(occ == 0)), 3),
                entries_per_seed_med=float(np.median(ents)),
                exits_pooled_n=len(exits),
                exits_mean=round(float(np.mean(exits)), 4) if exits else None,
                exits_win=round(float(np.mean(np.array(exits) > 0)), 3) if exits else None,
                mkt_dn_max=int(dn_cnt[idx].max()), mkt_lu_max=int(lu_cnt[idx].max()))

# underwater / drawdown episodes on median curve + per seed
med_curve = np.median(sel["curves"][:, :, 1], axis=0)
def dd_episodes(eq, dates):
    pk = np.maximum.accumulate(eq); dd_ = eq / pk - 1
    eps, i, n = [], 0, len(eq)
    while i < n:
        if dd_[i] < 0:
            j = i
            while j + 1 < n and dd_[j + 1] < 0:
                j += 1
            trough = i + int(np.argmin(dd_[i:j + 1]))
            eps.append(dict(peak_day=dates[i - 1] if i > 0 else dates[0], start=dates[i],
                            trough_day=dates[trough], depth=round(float(dd_[trough]), 4),
                            recovery_day=dates[j + 1] if j + 1 < n else None,
                            underwater_td=j - i + 1))
            i = j + 1
        else:
            i += 1
    return eps, dd_
eps, dd_med = dd_episodes(med_curve, dd)
print(f"\nUNDERWATER median-curve: share_days_below_peak={np.mean(dd_med<0):.3f} "
      f"max_dd={dd_med.min():.4f} n_episodes={len(eps)}")
for e in sorted(eps, key=lambda x: x["depth"])[:5]:
    print(f"  DD episode deepest: {e}")
for e in sorted(eps, key=lambda x: -x["underwater_td"])[:5]:
    print(f"  DD episode longest: {e}")
uw_seed = []
for k in range(30):
    e_k, _ = dd_episodes(sel["curves"][k, :, 1], dd)
    uw_seed.append(max([x["underwater_td"] for x in e_k] or [0]))
print(f"UNDERWATER per-seed longest episode td: med={np.median(uw_seed):.0f} p90={np.percentile(uw_seed,90):.0f} max={max(uw_seed)}")

for name, a, b in (("2022 full year", "2022-01-01", "2022-12-31"),
                   ("2022Q1", "2022-01-01", "2022-03-31"), ("2022Q2", "2022-04-01", "2022-06-30"),
                   ("2022Q3", "2022-07-01", "2022-09-30"), ("2022Q4", "2022-10-01", "2022-12-31"),
                   ("2024-02", "2024-02-01", "2024-02-29"),
                   ("2024-01-22..02-08 crash-leg", "2024-01-22", "2024-02-08"),
                   ("2024-02-09..03-29 rebound-after", "2024-02-09", "2024-03-29")):
    idx = win_idx(a, b)
    print(f"\n=== STRESS {name} {days[idx[0]]}..{days[idx[-1]]} ({len(idx)} td) ===")
    print(f"BENCH EQW: {bench_win(idx)}")
    print(f"FUNNEL/OCC D+gate: {funnel_light(idx)}")
    for tag, o in (("D+gate", sel), ("D no-gate", nogate), ("random gated", rand)):
        print(f"{tag} 0.25%={curve_stats(o,idx,0)} 0.5%={curve_stats(o,idx,1)} 1%={curve_stats(o,idx,2)}")
    # losing weeks whose week-end falls in window (median curve + per seed)
    wsel = [wi for wi, (k, i) in enumerate(week_last) if a <= dd[i] <= b]
    if wsel:
        sub = med_wr[wsel]
        print(f"WEEKS in {name}: n={len(wsel)} median-curve losing={int((sub<0).sum())} zero={int((sub==0).sum())} "
              f"weekly={[round(float(x),4) for x in sub]}")
        # longest streak intersecting window, per seed (full-sample streaks)
        inter = []
        for k in range(30):
            cand = [s[0] for s in streaks(wr_sel[k]) if s[1] <= wsel[-1] and s[2] >= wsel[0]]
            inter.append(max(cand) if cand else 0)
        print(f"WEEKS in {name}: per-seed longest streak intersecting window med={np.median(inter):.1f} max={max(inter)}")

# monthly returns 2022 + around 2024-02 (median curve, 0.5%)
print("\nMONTHLY median-curve 0.5% (vs prior month-end; 2021-12 vs start):")
prev_eq, prev_m = 1.0, None
months = []
for i, x in enumerate(dd):
    if i == len(dd) - 1 or dd[i + 1][:7] != x[:7]:
        months.append((x[:7], med_curve[i] / prev_eq - 1)); prev_eq = med_curve[i]
print(" ".join(f"{m}:{r:+.3f}" for m, r in months if m.startswith("2022") or "2023-12" <= m <= "2024-04"))
mm = [r for _, r in months]
print(f"MONTHLY full: n={len(mm)} losing={sum(1 for r in mm if r<0)} zero={sum(1 for r in mm if r==0)} "
      f"worst={min(mm):.4f} ({months[int(np.argmin(mm))][0]}) best={max(mm):.4f} ({months[int(np.argmax(mm))][0]})")
mstreak = streaks(np.array(mm))
print(f"MONTHLY longest losing streak median-curve: {max(mstreak) if mstreak else None} "
      f"months={[months[s[1]][0]+'..'+months[s[2]][0] for s in sorted(mstreak,reverse=True)[:3]]}")
print("NOTE: 2024-02 zero-return weeks break <0 streaks by definition; <=0 variant reported above. "
      "Slippage/intraday close-fill: 未核实. Streaks on overlapping 10d holds are path stats, not independent trials.")
