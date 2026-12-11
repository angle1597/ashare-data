#!/usr/bin/env python3
"""Item 309: adjustment-caliber impact on strategy 62 (cold+gate, 8 slots, hold 10d).
Crude panel = cache_full5_v2 (item 250: only large ex-div crudely adjusted, small
cash dividends missed). Precise panel rebuilt from daily_bs.parquet preclose:
f_t = preclose_t / prev_close, qfq price = raw * prod_{s>t} f_s (latest = raw),
volume scaled by 1/factor so price*volume (amount) is preserved; price>=3 filter
uses RAW close (level filter must not use adjusted price, item 250).
Arms: CRUDE62 (replication), PRECISE62 (full rerun: signals+gate+returns all
precise), PRECISE_PXONLY (sensitivity: precise prices but raw volume, so amt20
ranking distorted), plus same-trade repricing of CRUDE62 trades at precise
prices (pure measurement effect, selection held fixed).
Engine identical to helper-292 (item 62): main board, point-in-time isST,
T signal / T+1 close buy, hold 10d, sealed limit-up no buy / limit-down defer
sell, costs 0.25/0.5/1% round-trip, 30 seeds paired across arms.
No parameter search: 1 rule x 2 calibers (+1 sensitivity). Paper only.
"""
import os, sys, datetime as dt
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))  # pyarrow (item 250)
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O0, C0, H0, L0, V0 = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C0.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"DATA T={T} N={N} days {days[0]}..{days[-1]} main={int(main.sum())}")

# ---------- rebuild precise qfq panel from daily_bs preclose ----------
df = pd.read_parquet(f"{W}/data/daily_bs.parquet",
    columns=['date','code','open','high','low','close','preclose','volume','amount','tradestatus','isST'])
df['date'] = df['date'].astype(str).str[:10]
df['code'] = df['code'].str.replace('.', '', regex=False)
df = df[df['date'].isin(set(days)) & df['code'].isin(set(syms))].copy()
df = df.sort_values(['code','date']).reset_index(drop=True)
g = df.groupby('code', sort=False)
df['prevclose'] = g['close'].shift()
tr = (df.tradestatus == 1) & (df.close > 0) & (df.prevclose > 0) & (df.preclose > 0)
df['f'] = np.where(tr, df.preclose / df.prevclose, 1.0)
bad_f = int(((df.f <= 0) | (df.f > 1.5)).sum())
df.loc[(df.f <= 0) | (df.f > 1.5), 'f'] = 1.0
print(f"BS rows={len(df)} codes={df.code.nunique()} f>1={int((df.f>1).sum())} f==1={int((df.f==1).sum())} bad_f_reset={bad_f}")
# future factor: prod of f over strictly future rows of same code
df['logf'] = np.log(df['f'])
cum = df.groupby('code', sort=False)['logf'].cumsum()
tot = df.groupby('code', sort=False)['logf'].transform('sum')
df['factor'] = np.exp(tot - cum)          # prod_{s>t} f_s ; last row factor=1
didx = {x:i for i,x in enumerate(days)}; sidx = {s:i for i,s in enumerate(syms)}
df['ti'] = df['date'].map(didx).astype(int); df['si'] = df['code'].map(sidx).astype(int)
tdf = df[(df.tradestatus == 1) & (df.close > 0)].copy()
print(f"TRADED rows={len(tdf)}")
def mat(col, scale=None):
    M = np.full((T, N), np.nan)
    v = tdf[col].to_numpy(float)
    if scale is not None: v = v * scale
    M[tdf.ti.to_numpy(), tdf.si.to_numpy()] = v
    return M
fac = tdf.factor.to_numpy(float)
O1, C1, H1, L1 = mat('open', fac), mat('close', fac), mat('high', fac), mat('low', fac)
V1 = mat('volume', 1.0/fac)               # amount-preserving adjusted volume
V1raw = mat('volume')                     # raw volume (px-only sensitivity)
rawC = mat('close')
F = np.ones((T, N)); F[tdf.ti.to_numpy(), tdf.si.to_numpy()] = tdf.f.to_numpy(float)
# validation: precise return vs close/preclose-1 on traded rows with prev traded close
chk = tdf[tdf.prevclose > 0]
r_true = chk.close/chk.preclose - 1
# precise day return needs prev traded precise close: factor_prev = f_t*factor_t only if no
# intervening ex rows; use identity r_precise = (close*factor)/(prevclose*f_t*factor)-1
r_prec = (chk.close*chk.factor)/(chk.prevclose*chk.f*chk.factor) - 1
print(f"VALID max|r_precise-r_true|={float((r_prec-r_true).abs().max()):.3e} "
      f"precise_last/raw_last_dev_max={float(np.nanmax(np.abs(C1[-1]/rawC[-1]-1))):.3e} "
      f"amount_preserve_dev_med={float(np.nanmedian(np.abs(C1*V1-rawC*V1raw)/np.maximum(rawC*V1raw,1))):.3e}")
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
meta['c'] = meta['code'].str.replace('.', '', regex=False)
name = dict(zip(meta.c, meta.name))

# ex-div event ledger (main board, traded, |f-1|>0.002 as item 250)
ev = tdf[(tdf.f-1).abs() > 0.002].copy()
ev_main = ev[ev.code.map(lambda c: c[-6:][:3] in ("600","601","603","605","000","001","002","003"))]
print(f"EVENTS all={len(ev)} main={len(ev_main)} small_cash(0.895<=f<0.998)={int(((ev_main.f>=0.895)&(ev_main.f<0.998)).sum())} "
      f"large(f<0.895)={int((ev_main.f<0.895).sum())} stocks_main_with_ev={ev_main.code.nunique()}")
per = ev_main.groupby('code').agg(n=('f','size'), prodf=('f','prod'))
print(f"EVENTS_PER_STOCK main: med={per.n.median():.0f} p90={per.n.quantile(.9):.0f} max={per.n.max():.0f} "
      f"prodf med={per.prodf.median():.4f} p10={per.prodf.quantile(.1):.4f} min={per.prodf.min():.4f}")
for c, r in per.sort_values(['n','prodf'], ascending=[False,True]).head(10).iterrows():
    print(f"DENSE {c} {name.get(c,'?')} n_ev={int(r.n)} prod_f={r.prodf:.4f}")

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days)")

# ---------- engine (helper-292, panel-parameterised) ----------
def build(O, C, H, L, V, price_filter):
    traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
    Cf = C.copy()
    for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
    pf = price_filter.copy()
    for t in range(1, T): pf[t] = np.where(np.isfinite(pf[t]), pf[t], pf[t-1])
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
    off60 = Cf/hi60 - 1
    nhist = np.cumsum(traded, 0)
    elig = main & traded & (nhist >= 120) & (pf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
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
    return dict(traded=traded, Cf=Cf, R=R, bad=bad, luS=luS, dnS=dnS, elig=elig, mask=mask,
                P=P, mret=mret, above=above)

def run(pn, K=8, Hd=10, costs=(0.0025,0.005,0.01), nsim=30, start=S, end=E):
    traded, luS, dnS, elig, mask, P, above = (pn[k] for k in
        ('traded','luS','dnS','elig','mask','P','above'))
    cold = [None]*T
    for t in range(start, end):
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cold[t] = idx
    nc = len(costs); fin = np.zeros((nsim,nc)); mdd = np.zeros((nsim,nc)); ntr = np.zeros(nsim)
    curves = []; all_trades = []; occ = np.zeros((nsim, end-start+1))
    for k in range(nsim):
        rngc = np.random.default_rng(k)
        cap = np.full((K,nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1,nc)); tl = []
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t,i] and not dnS[t,i]) or t == end):
                    r = P[t,i]/P[ent[j],i]-1
                    cap[j] *= (1+r-np.array(costs)); hold[j] = -1; tl.append((ent[j],t,i,r,j))
            if t < end and above[t]:
                cands = cold[t]
                if cands is not None:
                    free = [j for j in range(K) if hold[j] < 0]
                    if free:
                        held = set(h for h in hold if h >= 0)
                        cl = [i for i in cands if i not in held]
                        pick = list(rngc.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start] = v.sum(0); occ[k,t-start] = sum(1 for h in hold if h >= 0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq,0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        curves.append(eq); all_trades.append(tl)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), trades=all_trades, occ=occ)

def summ(o, ci=1):
    f = o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),3), p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3), mdd_med=round(float(np.median(o["mdd"][:,ci])),3),
                ntr=int(np.median(o["ntr"])))

panels = {}
panels['CRUDE'] = build(O0, C0, H0, L0, V0, C0)          # price filter on cache price (original)
panels['PRECISE'] = build(O1, C1, H1, L1, V1, rawC)      # raw-price filter, amount-preserved vol
panels['PXONLY'] = build(O1, C1, H1, L1, V1raw, rawC)    # sensitivity: raw volume
for tag, pn in panels.items():
    cn = np.array([int(pn['mask'][t].sum()) for t in range(S,E)])
    el = np.array([int(pn['elig'][t].sum()) for t in range(S,E)])
    print(f"FUNNEL {tag}: elig/day med={np.median(el):.0f} cold/day med={np.median(cn):.0f} mean={cn.mean():.2f} "
          f"zero_days={int((cn==0).sum())} gate_open={int(pn['above'][S:E].sum())}/{E-S} "
          f"bad_days_cells={int(pn['bad'][S:E][:,main].sum())}")
jac = []
for t in range(S, E):
    a = set(np.where(panels['CRUDE']['mask'][t])[0]); b = set(np.where(panels['PRECISE']['mask'][t])[0])
    if a or b: jac.append(len(a&b)/len(a|b))
print(f"SELECTION cold-mask Jaccard crude-vs-precise: mean={np.mean(jac):.3f} med={np.median(jac):.3f} days={len(jac)}; "
      f"gate agree days={int((panels['CRUDE']['above'][S:E]==panels['PRECISE']['above'][S:E]).sum())}/{E-S}")

res = {tag: run(pn) for tag, pn in panels.items()}
for tag, o in res.items():
    print(f"FULL {tag}62: 0.25%={summ(o,0)} 0.5%={summ(o,1)} 1%={summ(o,2)} occ_mean={o['occ'].mean():.2f}", flush=True)
for ci, c in ((0,'0.25%'),(1,'0.5%'),(2,'1%')):
    dd = res['PRECISE']['fin'][:,ci] - res['CRUDE']['fin'][:,ci]
    ratio = res['PRECISE']['fin'][:,ci]/res['CRUDE']['fin'][:,ci]
    print(f"PAIRED PRECISE-CRUDE cost {c}: diff med={np.median(dd):.3f} p10={np.percentile(dd,10):.3f} "
          f"p90={np.percentile(dd,90):.3f} ratio med={np.median(ratio):.3f} share_precise>crude={np.mean(dd>0):.3f}")
    dd2 = res['PXONLY']['fin'][:,ci] - res['PRECISE']['fin'][:,ci]
    print(f"PAIRED PXONLY-PRECISE cost {c}: diff med={np.median(dd2):.3f} ratio med={np.median(res['PXONLY']['fin'][:,ci]/res['PRECISE']['fin'][:,ci]):.3f}")

# ---------- same-trade repricing: CRUDE trades at precise prices (selection fixed) ----------
Cf0, Cf1 = panels['CRUDE']['Cf'], panels['PRECISE']['Cf']
costs = np.array([0.0025,0.005,0.01])
repr_fin = np.zeros((30,3)); repr_mdd = np.zeros((30,3))
for k, tl in enumerate(res['CRUDE']['trades']):
    cap = np.full((8,3), 1/8); eq = []
    by_exit = {}
    for en, ex, i, r, j in tl: by_exit.setdefault(ex, []).append((en,i,j))
    open_pos = {}   # slot -> (entry, stock)
    by_entry = {}
    for en, ex, i, r, j in tl: by_entry.setdefault(en, []).append((ex,i,j))
    for t in range(S, E+1):
        for en, i, j in by_exit.get(t, []):
            rp = Cf1[t,i]/Cf1[en,i]-1
            cap[j] *= (1+rp-costs); open_pos.pop(j, None)
        for ex, i, j in by_entry.get(t, []): open_pos[j] = (t, i)
        v = cap.copy()
        for j, (en, i) in open_pos.items(): v[j] = cap[j]*Cf1[t,i]/Cf1[en,i]
        eq.append(v.sum(0))
    eq = np.array(eq); repr_fin[k] = eq[-1]
    repr_mdd[k] = (eq/np.maximum.accumulate(eq,0)-1).min(0)
for ci, c in ((0,'0.25%'),(1,'0.5%'),(2,'1%')):
    f = repr_fin[:,ci]
    print(f"REPRICED same-trades precise cost {c}: med={np.median(f):.3f} p10={np.percentile(f,10):.3f} "
          f"p90={np.percentile(f,90):.3f} mdd_med={np.median(repr_mdd[:,ci]):.3f} "
          f"ratio_vs_crude_med={np.median(f/res['CRUDE']['fin'][:,ci]):.3f}")

# ---------- event layer on CRUDE trades (pooled 30 seeds, overlapping) ----------
logF = np.log(F); cumlogF = np.cumsum(logF, axis=0)
ev_small = (F >= 0.895) & (F < 0.998); ev_large = F < 0.895
cum_small = np.cumsum(ev_small, axis=0); cum_large = np.cumsum(ev_large, axis=0)
dens = per.reindex(syms).fillna({'n':0,'prodf':1.0})
dens_q75 = dens.n.quantile(.75)
rows = []
for tl in res['CRUDE']['trades']:
    for en, ex, i, r, j in tl:
        rc = Cf0[ex,i]/Cf0[en,i]-1; rp = Cf1[ex,i]/Cf1[en,i]-1
        rows.append((en, ex, i, rc, rp, rp-rc,
                     int(cum_small[ex,i]-cum_small[en,i]), int(cum_large[ex,i]-cum_large[en,i]),
                     float(cumlogF[ex,i]-cumlogF[en,i]), float(dens.n.iloc[i])))
tr_df = pd.DataFrame(rows, columns=['en','ex','i','r_crude','r_prec','diff','n_small','n_large','logf_win','dens_n'])
print(f"TRADES pooled crude n={len(tr_df)} per_seed={len(tr_df)/30:.0f} r_crude mean={tr_df.r_crude.mean():.4f} "
      f"r_prec mean={tr_df.r_prec.mean():.4f} diff mean={tr_df['diff'].mean():.5f} med={tr_df['diff'].median():.5f}")
for tag, sub in [('no_ev', tr_df[(tr_df.n_small==0)&(tr_df.n_large==0)]),
                 ('small_ev', tr_df[tr_df.n_small>0]),
                 ('large_ev', tr_df[tr_df.n_large>0]),
                 ('any_ev', tr_df[(tr_df.n_small>0)|(tr_df.n_large>0)]),
                 ('dense_stock_q4', tr_df[tr_df.dens_n>=dens_q75]),
                 ('dense_stock_q1half', tr_df[tr_df.dens_n<dens.n.median()])]:
    if len(sub):
        print(f"TRADE_EV {tag}: n={len(sub)} share={len(sub)/len(tr_df):.3f} diff_mean={sub['diff'].mean():.5f} "
              f"diff_med={sub['diff'].median():.5f} r_crude_mean={sub.r_crude.mean():.4f} r_prec_mean={sub.r_prec.mean():.4f}")
print(f"DENS_Q75 n_ev_threshold={dens_q75:.0f} (per-stock main-board ex count 2020-09..2026-12)")
for tag, o in res.items():
    rr = np.array([r-0.005 for tl in o['trades'] for en,ex,i,r,j in tl])
    print(f"TRADES {tag} 0.5%net pooled_n={len(rr)} mean={rr.mean():.4f} med={np.median(rr):.4f} win={np.mean(rr>0):.3f}")

# ---------- yearly / segments / weekly / bench ----------
ddays = np.array(days[S:E+1])
for tag, o in res.items():
    cur = o['curves'][:,:,1]; yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4]==str(y) for x in ddays])[0]
        i0 = max(idx[0]-1, 0); rr = cur[:,idx[-1]]/cur[:,i0]-1 if y > 2021 else cur[:,idx[-1]]-1
        yr[y] = (round(float(np.median(rr)),3), round(float(np.percentile(rr,10)),3))
    print(f"YEARLY {tag} 0.5% med/p10: {yr}")
for seg, a, b in (("2021-23","2021-01-04","2023-12-29"), ("2024-26","2024-01-02","2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i,x in enumerate(days) if x <= b)
    for tag in ('CRUDE','PRECISE'):
        print(f"SEGMENT {seg} {tag} standalone 0.5%: {summ(run(panels[tag], start=s0, end=e0),1)}")
def weekly(o, ci=1):
    cur = o['curves'][:,:,ci]; out = {}
    lr = np.diff(np.log(cur), axis=1)
    for i, x in enumerate(ddays[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        out[key] = out.get(key, 0) + lr[:,i]
    return np.array([out[k] for k in sorted(out)])
wc, wp = weekly(res['CRUDE']), weekly(res['PRECISE'])
def bench_weekly(pn):
    wk = {}
    for i, x in enumerate(ddays[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]; wk[key] = wk.get(key,0)+pn['mret'][S+1+i]
    return np.array([wk[k] for k in sorted(wk)])
for tag, diff in (("PRECISE-CRUDE (caliber effect)", wp.mean(1)-wc.mean(1)),
                  ("CRUDE vs EQW-crude", wc.mean(1)-bench_weekly(panels['CRUDE'])),
                  ("PRECISE vs EQW-precise", wp.mean(1)-bench_weekly(panels['PRECISE']))):
    t, p = stats.ttest_1samp(diff, 0)
    print(f"WEEKLY {tag}: n={len(diff)} mean_weekly_diff={diff.mean():.5f} t={t:.2f} p={p:.4f}")
for tag, pn in panels.items():
    lv = np.cumprod(1+pn['mret'][S+1:E+1]); pk = np.maximum.accumulate(lv)
    print(f"BENCH EQW {tag}: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
fy = {}
for y in (2023,2024,2025,2026):
    s0 = days.index(next(x for x in days if x >= f"{y}-01-01"))
    e0 = max(i for i,x in enumerate(days) if x <= ("2026-11-30" if y==2026 else f"{y}-12-31"))
    fy[y] = (summ(run(panels['CRUDE'], start=s0, end=e0),1)["med"],
             summ(run(panels['PRECISE'], start=s0, end=e0),1)["med"])
print(f"FIXED-PARAM yearly standalone med 0.5% (CRUDE,PRECISE) NOT rolling OOS: {fy} "
      f"cumCRUDE={np.prod([v[0] for v in fy.values()]):.3f} cumPRECISE={np.prod([v[1] for v in fy.values()]):.3f}")
print("NOTE: trials=1 rule x 2 calibers +1 sensitivity, no param search. Precise f from preclose "
      "(dividend tax/rights cashflows excluded, 未核实). Pooled trades overlap, not independent. "
      "Close-fill slippage 未核实. Paper only.")
print("DONE")
