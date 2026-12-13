"""2118: 62-leg single-ticket risk budget under paper 10000 CNY, 100-share lot.
K10 rejected in 2111; this supplies adjudication material only, changes no rule,
reports no pass, scans no threshold for rescue. Engine/candidates/gate/mask/
hold10/limit-up pend/limit-down defer/rng(k,t) frozen verbatim from 2111
(62 engine via 2102/2086 from 1844); only addition: record each K1 trade
(entry raw price RAW, gross return, net=gross-cost, engine cap*=(1+gross-cost)).
Headline cost flat 0.5%. 30 seeds pooled trades overlap across seeds (same
candidate days, different shuffle) -> pooled distribution is descriptive,
not 30x independent samples. Bootstrap: iid resample of pooled net returns
(rng 2118, 20000 seqs), ignores serial/regime dependence -> labelled approx.
Fixed grids declared here before running: position fraction of 10000
f=[1,.75,.5,.35,.25] (all shown, none picked as optimum); consecutive-loss
k=[3,4,5,6]; cumulative-from-peak triggers=[-10,-15,-20]%.
Risk-budget criteria (arithmetic material, not a rule): f such that
 (A) single-trade p1 net loss * f <= 5% of account;
 (B) median cum loss of 4 consecutive losses * f <= 10%;
 (C) p10 cum loss of 4 consecutive losses * f <= 15%;
 (D) worst observed single net loss * f <= 10%.
Anchor: FULL K1 0.5% terminal median 2.3442, mdd_med -0.4215, trades_med 98.
"""
import os, warnings, hashlib
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
           os.path.expanduser("~/workspace/2111_task/run.py")]:
    _h = hashlib.sha256()
    with open(_p, "rb") as _f:
        for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
    print(f"MANIFEST2118 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")

_iso = pd.to_datetime(dts).isocalendar(); _key = [f"{y}-{w:02d}" for y, w in zip(_iso.year, _iso.week)]
GROUPS = []; _cur = [0]
for _i in range(1, len(dts)):
    if _key[_i] == _key[_i-1]: _cur.append(_i)
    else: GROUPS.append(_cur); _cur = [_i]
GROUPS.append(_cur)
def weekly(curves):
    ext = np.hstack([np.ones((len(curves),1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
m_ew = main & traded & ~bad & (np.arange(T)[:,None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
EW = np.cumprod(1+mret[s0:e0+1])
print(f"EW2118 term={EW[-1]:.4f} nweeks={len(GROUPS)}")

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
mask = elig_b & (pct_within(r20, elig_b) > 0.6) & (pct_within(amt_raw, elig_b) <= 0.2) & (pct_within(off60, elig_b) <= 0.2)
cands = [None]*T
for t in range(s0, e0):
    if not above[t-1]: continue
    idx = np.where(mask[t-1] & traded[t] & elig_b[t])[0]
    if len(idx): cands[t] = idx
names = set()
for t in range(s0, e0):
    if cands[t] is not None: names.update(int(i) for i in cands[t])
print(f"FUNNEL2118 gate_days={int(above[s0:e0].sum())}/{e0-s0} cand_days={sum(1 for c in cands[s0:e0] if c is not None)} "
      f"cand_pool={sum(len(c) for c in cands[s0:e0] if c is not None)} distinct_names={len(names)}")

def run62K1(k, cost, Hd=10):
    """2111 run62K with K=1, plus trade recording."""
    cap = 1.0; hold = -1; ent = 0; exd = 0; pend = -1
    eq = np.zeros(e0-s0+1); trades = []; occ = 0.0
    for t in range(s0, e0+1):
        if hold >= 0 and t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e0):
            r = P[t, hold]/P[ent, hold]-1; cap *= (1+r-cost)
            trades.append((k, ent, t, hold, float(RAW[ent, hold]), float(r), float(r-cost)))
            hold = -1
        if t < e0:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                hold = pend; ent = t; exd = t+Hd; pend = -1
            if cands[t] is not None and hold < 0 and pend < 0:
                cl = [int(i) for i in cands[t]]
                rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                i = cl[0]
                if luS[t, i]:
                    rest = [j for j in cl[1:] if not luS[t, j]]
                    if rest: pend = rest[0]
                else:
                    hold = i; ent = t; exd = t+Hd
        eq[t-s0] = cap*(P[t, hold]/P[ent, hold]) if hold >= 0 else cap
        occ += 1.0 if hold >= 0 else 0.0
    return eq, trades, occ/len(eq)

COSTS = [0.0025, 0.005, 0.01]
curves = {}; all_trades = []
for cost in COSTS:
    cs = []
    for k in range(30):
        eq, tr, oc = run62K1(k, cost); cs.append(eq)
        if cost == 0.005: all_trades += tr
    curves[cost] = np.array(cs)
    print(f"COSTS2118 K1 med_{cost}={np.median(curves[cost][:,-1]):.4f}")
cur = curves[0.005]; fin = cur[:, -1]
ext = np.hstack([np.ones((30,1)), cur]); mdd = (ext/np.maximum.accumulate(ext,1)-1).min(1)
we = weekly(EW[None,:])[0]; w = weekly(cur)
t0 = [stats.ttest_1samp(w[k],0).statistic for k in range(30)]
te = [stats.ttest_rel(w[k],we).statistic for k in range(30)]
segs=[]; yrs=[]
for y0,y1 in [(2021,2023),(2024,2026)]:
    idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
    base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(30); segs.append(float(np.median(cur[:,idx[-1]]/base)))
for y in range(2021,2027):
    idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
    base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(30); yrs.append(float(np.median(cur[:,idx[-1]]/base)))
roll_med=[];roll_p10=[];roll_gt1=[]
for k in range(30):
    f=ext[k,504:]/ext[k,:-504]; roll_med.append(np.median(f));roll_p10.append(np.percentile(f,10));roll_gt1.append((f>1).mean())
ntr_seed = [sum(1 for tr in all_trades if tr[0]==k) for k in range(30)]
print(f"CELL FULL_K1 med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
      f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} seg21_23={segs[0]:.4f} seg24_26={segs[1]:.4f} "
      f"yrs="+" ".join(f"{2021+i}={y:.4f}" for i,y in enumerate(yrs))+
      f" wk_t0_med={np.median(t0):.3f} wk_tEW_med={np.median(te):.3f} roll504_med={np.median(roll_med):.4f} "
      f"roll504_p10={np.median(roll_p10):.4f} roll504_gt1={np.median(roll_gt1):.4f} "
      f"trades_med={np.median(ntr_seed):.0f} trades_min={min(ntr_seed)} trades_max={max(ntr_seed)}")
anchor_ok = abs(np.median(fin)-2.3442)<5e-5 and abs(np.median(mdd)+0.4215)<5e-5 and np.median(ntr_seed)==98
print(f"ANCHOR2118 replicates_2111_FULL_K1={anchor_ok}")

# ---- per-trade distribution (pooled 30 seeds, descriptive) ----
net = np.array([tr[6] for tr in all_trades]); gross = np.array([tr[5] for tr in all_trades])
price = np.array([tr[4] for tr in all_trades])
win = net > 0; loss = net <= 0; q = float(loss.mean())
qs = [1,5,10,25,50,75,90,95,99]
print(f"TRADE2118 n_pooled={len(net)} n_per_seed_med={np.median(ntr_seed):.0f} win_rate={win.mean():.4f} loss_rate={q:.4f} "
      f"mean={net.mean():.4f} median={np.median(net):.4f} std={net.std(ddof=1):.4f} worst={net.min():.4f} best={net.max():.4f} "
      f"mean_win={net[win].mean():.4f} mean_loss={net[loss].mean():.4f} median_loss={np.median(net[loss]):.4f} "
      f"payoff={net[win].mean()/abs(net[loss].mean()):.4f} gross_mean={gross.mean():.4f}")
print("TRADE2118 quantiles " + " ".join(f"p{p}={np.percentile(net,p):.4f}" for p in qs))
for c in COSTS:
    n_c = gross - c
    print(f"TRADE2118 cost={c} win_rate={(n_c>0).mean():.4f} mean={n_c.mean():.4f} median={np.median(n_c):.4f} worst={n_c.min():.4f}")
# per-seed max consecutive losses (historical sequences)
def max_run_loss(seq):
    best=cur_r=0
    for x in seq:
        cur_r = cur_r+1 if x<=0 else 0; best=max(best,cur_r)
    return best
seed_seq = {k: np.array([tr[6] for tr in all_trades if tr[0]==k]) for k in range(30)}
runs_hist = np.array([max_run_loss(seed_seq[k]) for k in range(30)])
print(f"HIST2118 max_consec_loss_per_seed median={np.median(runs_hist):.1f} p90={np.percentile(runs_hist,90):.1f} "
      f"max={runs_hist.max()} dist=" + ",".join(f"{v}:{int((runs_hist==v).sum())}" for v in sorted(set(runs_hist.tolist()))))

# ---- lot constraint, 10000 CNY ----
print("PRICE2118 quantiles " + " ".join(f"p{p}={np.percentile(price,p):.2f}" for p in [5,10,25,50,75,90,95,99]) +
      f" min={price.min():.2f} max={price.max():.2f} share_gt100={(price>100).mean():.4f} share_gt50={(price>50).mean():.4f}")
FS = [1.0,0.75,0.5,0.35,0.25]
lot_rows = {}
for f in FS:
    budget = 10000*f; lots = np.floor(budget/(100*price)); feas = lots>=1
    invested = lots*100*price
    lot_rows[f] = dict(feas=float(feas.mean()), lots_med=float(np.median(lots[feas])) if feas.any() else 0,
                       util_budget_med=float(np.median(invested[feas]/budget)) if feas.any() else 0,
                       util_acct_med=float(np.median(invested[feas]/10000)) if feas.any() else 0,
                       gran_med=float(np.median(100*price/10000)), gran_p90=float(np.percentile(100*price/10000,90)))
    r = lot_rows[f]
    print(f"LOT2118 f={f} budget={budget:.0f} feas_share={r['feas']:.4f} lots_med={r['lots_med']:.0f} "
          f"util_of_budget_med={r['util_budget_med']:.4f} util_of_acct_med={r['util_acct_med']:.4f} "
          f"one_lot_acct_med={r['gran_med']:.4f} one_lot_acct_p90={r['gran_p90']:.4f}")

# ---- position fraction on trade sequences (approx: idle cash earns 0, timing gaps ignored) ----
frac_rows = {}
for f in FS:
    terms=[]; mdds=[]
    for k in range(30):
        eqs = np.cumprod(1+f*seed_seq[k]); e2 = np.hstack([[1.0],eqs])
        terms.append(eqs[-1]); mdds.append((e2/np.maximum.accumulate(e2)-1).min())
    frac_rows[f]=(float(np.median(terms)),float(np.percentile(terms,10)),float(np.median(mdds)),float(np.min(mdds)))
    print(f"FRAC2118 f={f} term_med={frac_rows[f][0]:.4f} term_p10={frac_rows[f][1]:.4f} "
          f"mdd_med={frac_rows[f][2]:.4f} mdd_worst={frac_rows[f][3]:.4f} (trade-seq approx)")

# ---- consecutive-loss probability + conditional cum loss (bootstrap) ----
rng = np.random.default_rng(2118); B=20000; L=int(np.median(ntr_seed))
boot = rng.choice(net, size=(B,L), replace=True)
loss_pool = net[loss]
cond = {}
for k in [3,4,5,6]:
    # P(at least one run>=k in L) via convolution of loss indicator
    ind = (boot<=0).astype(int)
    csum = np.hstack([np.zeros((B,1),int), np.cumsum(ind,1)])
    has = ((csum[:,k:]-csum[:,:-k])==k).any(1)
    draws = rng.choice(loss_pool, size=(B,k), replace=True)
    cum = np.prod(1+draws,1)-1; cond[k]=cum
    wait = (1-q**k)/((1-q)*q**k) if q>0 else np.inf
    print(f"RUN2118 k={k} q_pow_k={q**k:.4f} boot_P_run_in_{L}={has.mean():.4f} "
          f"expected_wait_trades={wait:.1f} cond_cum_med={np.median(cum):.4f} cond_cum_p10={np.percentile(cum,10):.4f} "
          f"cond_cum_p90={np.percentile(cum,90):.4f} acct_impact_f1_med={np.median(cum):.4f} acct_impact_f0.5_med={0.5*np.median(cum):.4f}")
# horizon 20 trades
boot20 = boot[:,:20]
for k in [3,4,5]:
    ind=(boot20<=0).astype(int); csum=np.hstack([np.zeros((B,1),int),np.cumsum(ind,1)])
    print(f"RUN2118 horizon20 k={k} boot_P_run={((csum[:,k:]-csum[:,:-k])==k).any(1).mean():.4f}")
# cumulative-from-peak triggers on bootstrap trade-seq equity (f=1 and f=0.5)
for f in [1.0,0.5]:
    eqb = np.cumprod(1+f*boot,1); e2=np.hstack([np.ones((B,1)),eqb])
    dd = e2/np.maximum.accumulate(e2,1)-1; mindd = dd.min(1)
    for thr in [-0.10,-0.15,-0.20]:
        hit = mindd<=thr
        first = np.argmax(dd<=thr,1)[hit] if hit.any() else np.array([])
        print(f"TRIG2118 f={f} thr={thr} boot_P_hit_in_{L}={hit.mean():.4f} "
              f"median_trade_at_hit={np.median(first) if len(first) else float('nan'):.1f}")
    print(f"BOOT2118 f={f} term_med={np.median(eqb[:,-1]):.4f} term_p10={np.percentile(eqb[:,-1],10):.4f} "
          f"mdd_med={np.median(mindd):.4f} mdd_p10={np.percentile(mindd,10):.4f}")

# ---- risk-budget criteria arithmetic ----
p1 = float(np.percentile(net,1)); worst=float(net.min())
crit = [("A_p1_loss_le5pct", 0.05/abs(p1)), ("B_4loss_med_le10pct", 0.10/abs(float(np.median(cond[4])))),
        ("C_4loss_p10_le15pct", 0.15/abs(float(np.percentile(cond[4],10)))),
        ("D_worst_loss_le10pct", 0.10/abs(worst))]
for nm,fmax in crit: print(f"BUDGET2118 {nm} f_max={fmax:.4f} budget_cny={10000*fmax:.0f}")
f_bind = min(v for _,v in crit)
print(f"BUDGET2118 binding_f_max={f_bind:.4f} binding_budget_cny={10000*f_bind:.0f} "
      f"lot_feas_at_binding={float((np.floor(10000*f_bind/(100*price))>=1).mean()):.4f}")

checks = [("anchor_2111", bool(anchor_ok)),
          ("pooled_eq_sum_seeds", len(net)==sum(ntr_seed)),
          ("win_loss_partition", bool(win.sum()+loss.sum()==len(net))),
          ("price_positive", bool((price>0).all())),
          ("lot_f1_feas_ge_f025", lot_rows[1.0]['feas']>=lot_rows[0.25]['feas']),
          ("frac_mdd_monotone", bool(all(frac_rows[FS[i]][2]<=frac_rows[FS[i+1]][2]+1e-9 for i in range(len(FS)-1)))),
          ("run_prob_monotone_k", bool(q**3>q**4>q**5>q**6)),
          ("all_finite", bool(np.isfinite(net).all() and np.isfinite(price).all()))]
for nm,ok in checks: print(f"CHECK {nm} {'PASS' if ok else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _,o in checks)} n={len(checks)} trials=0 new strategy comparisons "
      f"(fixed f/k/trigger grids shown in full, none selected)")
