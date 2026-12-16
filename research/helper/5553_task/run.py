#!/usr/bin/env python3
"""5553 62 weekly rho1=0.5146 source audit: holding-window/slot overlap vs excess, N_eff. Audit only, formal_pass=0. Builders verbatim from 5546 (62 only)."""

import bisect, datetime as dt, glob, hashlib, pathlib, warnings
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"; WORK = W / "18w-work"; DATA = WORK / "data"
ANN = W / "goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified"
CAP = 10000.0; COST = 0.005
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
assert sha(DATA / "cache_full5_v2.npz") == "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"
assert sha(WORK / "bs_aligned_v2.npz") == "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"
print("SHA GATE PASSED v2")
d = np.load(DATA / "cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float).copy() for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(x) for x in d["syms"]]
T, N = C.shape; assert (T, N) == (1500, 3446)
bs = np.load(WORK / "bs_aligned_v2.npz", allow_pickle=False)
isST = bs["isST"].astype(bool); assert list(bs["days"]) == days and list(bs["syms"]) == syms
day_idx = {x: i for i, x in enumerate(days)}
code_idx = {}
for i, s_ in enumerate(syms): code_idx.setdefault(s_[-6:], i)
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days]); jdx = np.arange(N)
s = days.index("2021-01-04"); e = days.index("2026-11-30")
print(f"panel T={T} N={N} {days[0]}..{days[-1]} entry window {days[s]}..{days[e]}")

# ---------- 62 (5533 verbatim logic + per-trade exit record) ----------
main = np.array([x[2:5] in ("600", "601", "603", "605", "000", "001", "002", "003") for x in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
nhist = np.cumsum(traded, 0); P = np.cumprod(1 + Rc, axis=0)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
elig62 = main & traded & (nhist >= 120) & (Cf >= 3) & (~isST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig62[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); Pp[t, ii] = (o + 0.5) / len(ii)
    return Pp
mask = elig62 & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
cand_v = {}
for t in range(s, e):
    if int(mask[t - 1].sum()) > 20: continue
    ii = np.where(mask[t - 1] & traded[t] & elig62[t] & ~luS[t])[0]
    if len(ii): cand_v[t] = ii
cand62 = [(t, int(j)) for t in sorted(cand_v) for j in cand_v[t]]
def run62(seed, cost=COST, excl=lambda d: False):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0 / K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    entries = []  # dicts, r filled at exit (or MTM at e if still open)
    eq = np.zeros(e - s + 1); slot_excl = np.zeros(K, bool)
    open_rec = {}
    for t in range(s, e + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                rr = P[t, i] / P[ent[j], i] - 1
                if not slot_excl[j]: cap[j] *= (1 + rr - cost)
                hold[j] = -1; slot_excl[j] = False
                open_rec.pop(j)["r"] = float(rr)
        if t < e and t in cand_v:
            free = [j for j in range(K) if hold[j] < 0]; held = set(h for h in hold if h >= 0)
            cl = [i for i in cand_v[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + Hd; slot_excl[j] = excl(days[t])
                    rec = dict(en=int(t), i=int(i), date=days[t], r=np.nan, yr=int(yrs[t]))
                    entries.append(rec); open_rec[j] = rec
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0 and not slot_excl[j]: v[j] = cap[j] * P[t, hold[j]] / P[ent[j], hold[j]]
        eq[t - s] = v.sum()
    for j, rec in open_rec.items():  # still open at e: MTM, terminal deducts no cost -> offset so r-cost=MTM
        rec["r"] = float(P[e, rec["i"]] / P[rec["en"], rec["i"]] - 1) + cost
    term = float(cap.sum() + sum(cap[j] * (P[e, hold[j]] / P[ent[j], hold[j]] - 1)
                                 for j in range(K) if hold[j] >= 0 and not slot_excl[j]))
    return term, entries, eq
# NOTE terminal above: cap already includes exited slots; open slots MTM-added.
runs62 = []
for sd_ in range(30):
    term, entries, eq62 = run62(sd_); runs62.append(dict(terminal=term, trades=entries, eq=eq62))
med62 = float(np.median([r["terminal"] for r in runs62]))
pooled62 = sum(len(r["trades"]) for r in runs62)
print(f"62 cand_instances={len(cand62)} pooled_trades={pooled62} median={med62:.4f}")
assert len(cand62) == 6258 and pooled62 == 27432 and abs(med62 - 2.7307) < 0.00005, (len(cand62), pooled62, med62)
# 62 candidate-level events for weekly t / event counts
ev62 = [dict(date=days[t], en=t, ex=min(t + 10, e), r=float(P[min(t + 10, e), j] / P[t, j] - 1)) for t, j in cand62]

# ---------- 5553 audit ----------
from collections import defaultdict, Counter
COST=0.005
ev=[dict(en=t,j=j,date=days[t],ex=min(t+10,e),r=float(P[min(t+10,e),j]/P[t,j]-1)) for t,j in cand62]
wk=defaultdict(list)
for x in ev:
    d0=dt.date.fromisoformat(x["date"]); iso=d0.isocalendar()
    wk[(iso[0],iso[1])].append(x)
keys=sorted(wk); mondays=[dt.date.fromisocalendar(k[0],k[1],1) for k in keys]
Wk=np.array([np.mean([x["r"]-COST for x in wk[k]]) for k in keys]); nwk=np.array([len(wk[k]) for k in keys])
gaps=np.array([(mondays[i+1]-mondays[i]).days//7 for i in range(len(keys)-1)])
def rho(x,k):
    xc=x-x.mean(); return float(np.sum(xc[k:]*xc[:-k])/np.sum(xc*xc))
print(f"\n62 weekly n={len(keys)} mean={Wk.mean():+.6f} sd={Wk.std(ddof=1):.6f} t={Wk.mean()/(Wk.std(ddof=1)/np.sqrt(len(Wk))):+.4f}")
print("rho lag1-8 "+" ".join(f"{rho(Wk,k):+.4f}" for k in range(1,9)))
assert len(keys)==278 and abs(rho(Wk,1)-0.5146)<5e-4
# log-return version + daily contributions c[w,d]
LR=np.log1p(Rc)
Wlog=np.zeros(len(keys)); Cmat=np.zeros((len(keys),T)); alpha=np.zeros((len(keys),T))
q=defaultdict(float)  # (w,d,j)->count/n
for wi,k in enumerate(keys):
    for x in wk[k]:
        Wlog[wi]+=np.sum(LR[x["en"]+1:x["ex"]+1,x["j"]])/len(wk[k])
        for d in range(x["en"]+1,x["ex"]+1):
            Cmat[wi,d]+=LR[d,x["j"]]/len(wk[k]); alpha[wi,d]+=1/len(wk[k]); q[(wi,d,x["j"])]+=1/len(wk[k])
print(f"Wlog rho1-4 "+" ".join(f"{rho(Wlog,k):+.4f}" for k in range(1,5))+f" corr(Wk,Wlog)={np.corrcoef(Wk,Wlog)[0,1]:.4f} maxabsdiff={np.max(np.abs(Cmat.sum(1)-Wlog)):.2e}")
# overlap stats adjacent pairs
for lag in (1,2,3):
    ov=[]; same=[]; rep=[]
    for wi in range(len(keys)-lag):
        a,b=wk[keys[wi]],wk[keys[wi+lag]]
        # avg shared holding days per cross pair = sum_d cnt_a(d)cnt_b(d)/(na nb)
        ov.append(float(np.sum((alpha[wi]*len(a))*(alpha[wi+lag]*len(b)))/(len(a)*len(b))))
        sa=Counter(x["j"] for x in a); sb=Counter(x["j"] for x in b)
        same.append(sum(sa[j]*sb[j] for j in sa.keys()&sb.keys())/(len(a)*len(b)))
        rep.append(len(sa.keys()&sb.keys())/max(len(sb),1))
    print(f"lag{lag} avg_shared_hold_days_per_crosspair mean={np.mean(ov):.3f} med={np.median(ov):.3f} same_stock_crosspair_share={np.mean(same):.4f} stock_repeat_share_of_later_week={np.mean(rep):.4f}")
print(f"gap1 share={(gaps==1).mean():.4f} events/week med={np.median(nwk):.0f} mean={nwk.mean():.2f} max={nwk.max()}")
# exact decomposition of lag-k covariance numerator: shared-day vs non-shared components
for lag in (1,2,3,4):
    A=[];B=[];A2=[];B2=[]
    for wi in range(len(keys)-lag):
        shared=(alpha[wi]>0)&(alpha[wi+lag]>0)
        A.append(Cmat[wi,shared].sum()); B.append(Cmat[wi,~shared].sum())
        A2.append(Cmat[wi+lag,shared].sum()); B2.append(Cmat[wi+lag,~shared].sum())
    A,B,A2,B2=[np.array(v) for v in (A,B,A2,B2)]
    ac,bc,a2c,b2c=A-A.mean(),B-B.mean(),A2-A2.mean(),B2-B2.mean()
    terms=dict(shared_shared=float(np.sum(ac*a2c)),shared_non=float(np.sum(ac*b2c)),non_shared=float(np.sum(bc*a2c)),non_non=float(np.sum(bc*b2c)))
    tot=sum(terms.values()); denom=float(np.sum((Wlog-Wlog.mean())**2))
    print(f"decomp lag{lag} pairs={len(A)} rho_log={rho(Wlog,lag):+.4f} numerator_terms_share "+" ".join(f"{k}={v/tot:+.4f}(rho_contrib={v/denom:+.4f})" for k,v in terms.items()))
    print(f"decomp lag{lag} var_share shared_earlier={np.var(A,ddof=0)/np.var(Wlog,ddof=0):.4f} shared_later={np.var(A2,ddof=0)/np.var(Wlog,ddof=0):.4f} corr_shared_pair={np.corrcoef(A,A2)[0,1]:+.4f} corr_nonpair={np.corrcoef(B,B2)[0,1]:+.4f}")
# factor-mechanical expectation: R_dj = m_d + e_dj, days independent
base=main[None,:]&traded&~bad
ew=np.where(base.sum(1)>0,np.where(base,LR,0).sum(1)/np.maximum(base.sum(1),1),0)
sig_m2=float(np.var(ew[s:e+1],ddof=1))
cs_var=[]
for t in range(s,e+1):
    v=LR[t,base[t]]; cs_var.append(np.var(v-ew[t],ddof=0))
sig_e2=float(np.mean(cs_var))
print(f"factor sig_m={np.sqrt(sig_m2):.5f} sig_e={np.sqrt(sig_e2):.5f} sig_m2_share_of_stock_var={sig_m2/(sig_m2+sig_e2):.4f}")
# idio q inner products per week pair (sparse)
qw=[defaultdict(float) for _ in keys]
for (wi,d,j),v in q.items(): qw[wi][(d,j)]=v
def idio_inner(a,b):
    if len(qw[a])>len(qw[b]): a,b=b,a
    return sum(v*qw[b].get(kk,0.0) for kk,v in qw[a].items())
var_m=sig_m2*np.sum(alpha**2,axis=1); var_e=np.array([sig_e2*idio_inner(wi,wi) for wi in range(len(keys))])
print(f"mech var mean market={var_m.mean():.6f} idio={var_e.mean():.6f} total={var_m.mean()+var_e.mean():.6f} observed Wlog var={np.var(Wlog,ddof=0):.6f} ratio_mech/obs={(var_m.mean()+var_e.mean())/np.var(Wlog,ddof=0):.4f}")
for lag in (1,2,3,4):
    cm=np.array([sig_m2*np.sum(alpha[wi]*alpha[wi+lag]) for wi in range(len(keys)-lag)])
    ce=np.array([sig_e2*idio_inner(wi,wi+lag) for wi in range(len(keys)-lag)])
    vt=(var_m+var_e).mean()
    print(f"mech lag{lag} rho_mech_total={ (cm.mean()+ce.mean())/vt:+.4f} market_part={cm.mean()/vt:+.4f} idio_samestock_part={ce.mean()/vt:+.4f} rho_obs_log={rho(Wlog,lag):+.4f} excess_obs_minus_mech={rho(Wlog,lag)-(cm.mean()+ce.mean())/vt:+.4f}")
# simulation of mechanical null (iid days, factor structure, same event structure)
rng=np.random.default_rng(5553); ens=np.array([x["en"] for x in ev]); exs=np.array([x["ex"] for x in ev]); js=np.array([x["j"] for x in ev])
wk_id=np.concatenate([[wi]*len(wk[k]) for wi,k in enumerate(keys)]); cnt=np.bincount(wk_id).astype(float)
sims={k:[] for k in ("full","market","idio")}
for it in range(100):
    m=rng.normal(0,np.sqrt(sig_m2),T); mc=np.concatenate([[0],np.cumsum(m)])
    ev_m=mc[exs+1]-mc[ens+1]
    E=rng.normal(0,np.sqrt(sig_e2),(T,N)).astype(np.float32); Ec=np.vstack([np.zeros((1,N),np.float32),np.cumsum(E,axis=0)])
    ev_e=(Ec[exs+1,js]-Ec[ens+1,js]).astype(float)
    for nm,evr in (("full",ev_m+ev_e),("market",ev_m),("idio",ev_e)):
        w=np.bincount(wk_id,weights=evr)/cnt; sims[nm].append([rho(w,k) for k in (1,2,3)])
for nm in sims:
    a=np.array(sims[nm]); print(f"sim {nm} rho1 mean={a[:,0].mean():+.4f} sd={a[:,0].std():.4f} p5={np.percentile(a[:,0],5):+.4f} p95={np.percentile(a[:,0],95):+.4f} rho2mean={a[:,1].mean():+.4f} rho3mean={a[:,2].mean():+.4f}")
# excess vs EW (5546口径) rho vs idio-mechanical
ew_logpref=np.concatenate([[0.0],np.cumsum(np.log1p(np.where(base.sum(1)>0,np.where(base,Rc,0).sum(1)/np.maximum(base.sum(1),1),0)))])
exc=np.array([np.mean([(x["r"]-COST)-(np.exp(ew_logpref[x["ex"]+1]-ew_logpref[x["en"]+1])-1) for x in wk[k]]) for k in keys])
print(f"excess rho1-4 "+" ".join(f"{rho(exc,k):+.4f}" for k in range(1,5))+" (5546 anchor rho1 +0.4198)")
assert abs(rho(exc,1)-0.4198)<5e-4
# slot-level: taken trades weekly rho per seed + occupancy overlap approx (exit=en+10)
slot_rho=[]; slot_wks=[]; cont_share=[]
for r_ in runs62:
    swk=defaultdict(list)
    for tr in r_["trades"]:
        d0=dt.date.fromisoformat(tr["date"]); iso=d0.isocalendar(); swk[(iso[0],iso[1])].append(tr["r"]-COST)
    kk=sorted(swk); w=np.array([np.mean(swk[k]) for k in kk]); slot_rho.append(rho(w,1)); slot_wks.append(len(kk))
    # slot-days in each calendar week from positions entered in earlier weeks / all slot-days that week
    num=den=0
    for tr in r_["trades"]:
        for d in range(tr["en"]+1,min(tr["en"]+10,e)+1):
            den+=1
            if dt.date.fromisoformat(days[d]).isocalendar()[:2]!=dt.date.fromisoformat(tr["date"]).isocalendar()[:2]: num+=1
    cont_share.append(num/den)
print(f"slot taken/week-series weeks med={np.median(slot_wks):.0f} rho1 per-seed med={np.median(slot_rho):+.4f} p10={np.percentile(slot_rho,10):+.4f} p90={np.percentile(slot_rho,90):+.4f} trades_per_seed_med={np.median([len(r_['trades']) for r_ in runs62]):.0f}")
print(f"slot holding-days falling outside entry ISO week share med={np.median(cont_share):.4f} (exit=en+10 approx, deferral ignored)")
# N_eff variants
n=len(Wk); xc=Wk-Wk.mean(); g=[float(np.sum(xc[k:]*xc[:n-k])/n) for k in range(13)]; rhos=[g[k]/g[0] for k in range(1,13)]
for L in (4,8):
    lrv=g[0]+2*sum((1-k/(L+1))*g[k] for k in range(1,L+1)); print(f"N_eff NW{L}={n*n*g[0]/((n-1)*lrv):.1f} (5546: {129.2 if L==4 else 126.6})")
for L in (4,8,12):
    print(f"N_eff rho-sum trunc{L}={n/(1+2*sum(rhos[:L])):.1f} Bartlett{L}={n/(1+2*sum((1-k/(L+1))*rhos[k-1] for k in range(1,L+1))):.1f}")
print(f"N_eff AR1 approx={n*(1-rhos[0])/(1+rhos[0]):.1f} nonoverlap_2wk={n/2:.1f} rho1_firsthalf={rho(Wk[:139],1):+.4f} rho1_secondhalf={rho(Wk[139:],1):+.4f}")
# gap split lag1 numerator
num1=np.sum(xc[1:]*xc[:-1])
for gv in (1,2):
    msk=(gaps==gv) if gv==1 else (gaps>1)
    print(f"lag1 pairs gap{'=1' if gv==1 else '>1'} n={msk.sum()} numerator_share={np.sum(xc[1:][msk]*xc[:-1][msk])/num1:.4f} mean_product={np.mean(xc[1:][msk]*xc[:-1][msk]):.6f}")
ce1=np.mean([sig_e2*idio_inner(wi,wi+1) for wi in range(len(keys)-1)])
print(f"excess mech idio-only rho approx={ce1/np.var(exc,ddof=0):+.4f} obs={rho(exc,1):+.4f} excess_part={rho(exc,1)-ce1/np.var(exc,ddof=0):+.4f} (sector factor not modelled, approx)")
mech_rhos=[0.4555,0.0824,0.0034,0.0]
print(f"N_eff mech-only Bartlett4={278/(1+2*sum((1-k/5)*mech_rhos[k-1] for k in range(1,5))):.1f} rho-sum4={278/(1+2*sum(mech_rhos)):.1f}")
print("NOTE weekly series is candidate-level (6258 events), slots do not enter it; slot rho is separate diagnostic. formal_pass=0")
print("DONE 5553")
