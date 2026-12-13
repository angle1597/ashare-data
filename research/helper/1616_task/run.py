#!/usr/bin/env python3
"""1596: 62 cold x W4 correlation / drawdown sync / 5:5,7:3,3:7 combos.
Rules (frozen text): cold D+gate lag1 (62): main, real isST excl, price>=3,
hist>=120, no |r|>25% in 61d; mask r20 pct>0.6 & amt20 pct<=0.2 & off60
pct<=0.2 within eligible; gate main-EQW>MA20 on entry day; signal t-1,
buy t close (excl sealed LU), 8 slots random, hold 10d close sell, defer
limit-down/halt. W4 (task def): prev day LU>=9.5%, prior 2 days no LU,
rp60<=0.5, main nonST price>=3; buy next open in [0.96,0.97]*prevclose,
sell next close (defer LD/halt), single stock 1w lot fraction, same-day
multi random 1. Canonical variant (only 1 prior day no LU) reported as
sensitivity. Seeds 0-29 both legs, paired k-k. Combo = daily rebalanced
fixed weights on daily simple returns. Costs roundtrip per trade."""
import os
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
       & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}")

valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60b)/(H60b-L60b)
def w4_signals(prior2=True):
    sig = {}
    for t in range(3, T):
        c = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
            & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
        if prior2: c &= ~LU[t-3]
        cand = np.where(c)[0]
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
            if len(keep): sig[t] = [int(i) for i in keep]
    return sig
def exit_day(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def w4_trades(s, e, seed, sig):
    rng = np.random.default_rng(seed); tl = []; free = s
    for en in sorted(sig):
        if en < s or en >= e or en < free: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    taken = []; free2 = s
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/O[en, i]-1))); free2 = x+1
    return taken
def w4_curve(trades, s, e, cost):
    eq = np.ones(e-s+1); cur = 1.0; ti = 0
    trades = [t for t in trades if s <= t["en"] < e]
    for t in range(s, e+1):
        while ti < len(trades) and trades[ti]["ex"] < t: ti += 1
        if ti < len(trades) and trades[ti]["en"] <= t <= trades[ti]["ex"]:
            tr = trades[ti]
            if t == tr["ex"]:
                cur = cur*(1+tr["f"]*(tr["r"]-cost)); eq[t-s] = cur; ti += 1
            else: eq[t-s] = cur*((1-tr["f"]) + tr["f"]*Cf[t, tr["i"]]/O[tr["en"], tr["i"]])
        else: eq[t-s] = cur
    return eq

def cold_run(mask_, K=8, Hd=10, costs=(0.0025, 0.005, 0.01), nsim=30):
    s = days.index("2021-01-04"); e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nc = len(costs); curves = []; ntr = np.zeros(nsim); trades_all=[]
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0; trk=[]
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(costs)); trk.append((t,ent[j],int(i),float(r))); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum(0)
        curves.append(eq); ntr[k] = ntl; trades_all.append(sorted(trk))
    return dict(curves=np.array(curves), ntr=ntr, s=s, e=e, trades=trades_all)

s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]; COSTS = (0.0025, 0.005, 0.01)
cold = cold_run(mask)
sig1 = w4_signals(False)  # frozen canon: only prior 1 day no LU (anchor 3.7996)
sig2 = w4_signals(True)
w4tr = [w4_trades(s0, e0, k, sig1) for k in range(30)]
w4tr_strict = [w4_trades(s0, e0, k, sig2) for k in range(30)]
print(f"window {days[s0]}..{days[e0]} ndays={e0-s0+1} cold_trades_med={int(np.median(cold['ntr']))} "
      f"W4canon_trades_med={int(np.median([len(t) for t in w4tr]))} W4strict_trades_med={int(np.median([len(t) for t in w4tr_strict]))}")
def rets(curves):
    r = np.empty_like(curves); r[:, 0] = curves[:, 0]-1; r[:, 1:] = curves[:, 1:]/curves[:, :-1]-1; return r
def combo(cc, wc, w=0.5):
    return np.cumprod(1+w*rets(cc)+(1-w)*rets(wc), axis=1)

def dd_stats(eq):
    """eq 1d starting ~1. Return dict maxdd, peak_idx, trough_idx, longest underwater episode."""
    pk = np.maximum.accumulate(eq); dd = eq/pk-1
    ti = int(np.argmin(dd)); mdd = float(dd[ti])
    pi = int(np.argmax(eq[:ti+1])) if ti>0 else 0
    # underwater episodes: peak idx -> first recovery >= peak value
    longest=0; lp=lr=None; censored=False
    i=0; n=len(eq)
    # iterate distinct peaks
    cur_peak_idx=0; cur_peak_val=eq[0]
    for t in range(1,n):
        if eq[t] >= cur_peak_val:
            dur = t - cur_peak_idx
            if dur>longest: longest,lp,lr,censored = dur,cur_peak_idx,t,False
            cur_peak_idx,cur_peak_val = t,eq[t]
    dur_end = (n-1)-cur_peak_idx
    if dur_end>longest: longest,lp,lr,censored = dur_end,cur_peak_idx,None,True
    # max consecutive days below running peak (strict)
    below = eq < pk
    mx=cur=0
    for b in below:
        cur = cur+1 if b else 0; mx=max(mx,cur)
    # current underwater
    cur_dd=float(dd[-1]); cur_uw=int((n-1)-cur_peak_idx) if eq[-1]<cur_peak_val else 0
    return dict(mdd=mdd, peak_idx=pi, trough_idx=ti, peak_val=float(eq[pi]), trough_val=float(eq[ti]),
                longest_uw=int(longest), uw_peak=lp, uw_rec=lr, uw_censored=censored,
                max_below_run=int(mx), fin=float(eq[-1]), cur_dd=cur_dd, cur_uw=cur_uw)
def max_loss_streak(net):
    mx=cur=0
    for x in net:
        cur = cur+1 if x<0 else 0; mx=max(mx,cur)
    return mx
def q(x): return f"med={np.median(x):.4f} p10={np.percentile(x,10):.4f} p90={np.percentile(x,90):.4f} min={np.min(x):.4f} max={np.max(x):.4f}"
def qi(x): return f"med={np.median(x):.1f} p10={np.percentile(x,10):.1f} p90={np.percentile(x,90):.1f} min={np.min(x)} max={np.max(x)}"

for ci,cost in enumerate(COSTS):
    cc = cold["curves"][:,:,ci]
    wc = np.array([w4_curve(w4tr[k],s0,e0,cost) for k in range(30)])
    cb = combo(cc,wc)
    for lab,cur in [("62cold",cc),("W4canon",wc),("combo55",cb)]:
        S=[dd_stats(cur[k]) for k in range(30)]
        print(f"COST {cost} {lab} fin {q([s['fin'] for s in S])} mdd {q([s['mdd'] for s in S])} "
              f"longestUW_td {qi([s['longest_uw'] for s in S])} belowRun {qi([s['max_below_run'] for s in S])} "
              f"finYuan10k_med={10000*np.median([s['fin'] for s in S]):.0f} "
              f"mddYuanPeakTrough_med={np.median([10000*(s['peak_val']-s['trough_val']) for s in S]):.0f} "
              f"mddYuan10kNominal_med={10000*abs(np.median([s['mdd'] for s in S])):.0f}")
    # loss streaks
    cold_streaks=[]; w4_streaks=[]; cold_loss_share=[]; w4_loss_share=[]
    for k in range(30):
        cn=[r-cost for (ex,en,i,r) in cold["trades"][k]]  # exit-date order, 8 slots interleaved
        cold_streaks.append(max_loss_streak(cn)); cold_loss_share.append(np.mean(np.array(cn)<0))
        wn=[t["f"]*(t["r"]-cost) for t in w4tr[k]]  # sign = sign(r-cost), f>0
        w4_streaks.append(max_loss_streak(wn)); w4_loss_share.append(np.mean(np.array(wn)<0))
    # combo daily down streak (not trades)
    cb_down=[max_loss_streak(rets(cb)[k]) for k in range(30)]
    print(f"COST {cost} STREAK 62cold_trades {qi(cold_streaks)} loss_share_med={np.median(cold_loss_share):.4f} | "
          f"W4_trades {qi(w4_streaks)} loss_share_med={np.median(w4_loss_share):.4f} | combo55_dailyDownDays {qi(cb_down)}")

# detailed 0.5% per-seed + worst/median seed dates
ci=1; cost=0.005
cc = cold["curves"][:,:,ci]; wc=np.array([w4_curve(w4tr[k],s0,e0,cost) for k in range(30)]); cb=combo(cc,wc)
for lab,cur in [("62cold",cc),("W4canon",wc),("combo55",cb)]:
    S=[dd_stats(cur[k]) for k in range(30)]
    worst=int(np.argmin([s['mdd'] for s in S]))
    med_seed=int(np.argsort([s['mdd'] for s in S])[15])  # upper-median mdd seed
    for tag,k in [("worstMDD",worst),("medianMDDseed",med_seed)]:
        s=S[k]
        print(f"DETAIL {lab} {tag} seed={k} mdd={s['mdd']:.4f} peak={dts[s['peak_idx']]}({s['peak_val']:.4f}) trough={dts[s['trough_idx']]}({s['trough_val']:.4f}) "
              f"peakTroughYuan10k={10000*(s['peak_val']-s['trough_val']):.0f} longestUW={s['longest_uw']}td uwPeak={dts[s['uw_peak']]} uwRec={dts[s['uw_rec']] if s['uw_rec'] is not None else 'unrecovered'} "
              f"fin={s['fin']:.4f} finYuan={10000*s['fin']:.0f} curDD={s['cur_dd']:.4f} curUW={s['cur_uw']}td")
    print(f"PERSEED {lab} mdd=" + ",".join(f"{s['mdd']:.3f}" for s in S))
    print(f"PERSEED {lab} longestUW=" + ",".join(str(s['longest_uw']) for s in S))
    print(f"PERSEED {lab} troughDates=" + ",".join(dts[s['trough_idx']] for s in S))
# streak per seed 0.5%
print("PERSEED 62cold lossStreak=" + ",".join(str(max_loss_streak([r-cost for (ex,en,i,r) in cold['trades'][k]])) for k in range(30)))
print("PERSEED W4 lossStreak=" + ",".join(str(max_loss_streak([t['f']*(t['r']-cost) for t in w4tr[k]])) for k in range(30)))
# sensitivity: cold streak by entry order
ent_streaks=[]
for k in range(30):
    tr=sorted(cold["trades"][k], key=lambda x:(x[1],x[0]))
    ent_streaks.append(max_loss_streak([r-cost for (ex,en,i,r) in tr]))
print(f"SENS 62cold streak entryOrder {qi(ent_streaks)}")
# segments / yearly / EQW for P2 (0.5%)
def seg(cur,y0,y1):
    idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
    base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(len(cur))
    return cur[:,idx[-1]]/base
for lab,cur in [("62cold",cc),("W4canon",wc),("combo55",cb)]:
    print(f"SEG {lab} 2021-23 med={np.median(seg(cur,2021,2023)):.4f} 2024-26 med={np.median(seg(cur,2024,2026)):.4f} yearly=" +
          ",".join(f"{y}:{np.median(seg(cur,y,y)):.4f}" for y in range(2021,2027)))
print(f"EQW terminal={np.prod(1+mret[s0:e0+1]):.4f}")
# strict W4 anchor check
wc_strict=np.array([w4_curve(w4tr_strict[k],s0,e0,0.005) for k in range(30)])
print(f"ANCHOR 62 fin_med={np.median(cc[:,-1]):.4f} (expect2.5349) W4canon fin_med={np.median(wc[:,-1]):.4f} (expect3.7996) W4strict fin_med={np.median(wc_strict[:,-1]):.4f} combo55canon fin_med={np.median(cb[:,-1]):.4f}")
print("DONE")
