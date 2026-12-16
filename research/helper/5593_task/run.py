"""5593 62 shared-week single-candidate sz002923 composition audit (cont. 5588). Audit only, formal_pass=0. Engine and 5563/5568/5573/5578/5583/5588 sections verbatim, 5593 section appended."""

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

# ---------- 5558 audit: lag2/lag3 out-of-window persistence sources + N_eff sensitivity ----------
print("\n== 5558 asserts vs 5553 ==")
assert abs(rho(Wk,2)-0.1896)<5e-4 and abs(rho(Wk,3)-0.1223)<5e-4
assert abs(rho(Wlog,2)-0.1860)<5e-4 and abs(rho(Wlog,3)-0.1127)<5e-4
n=len(Wk)
def rhos_of(x,L=12): return [rho(x,k) for k in range(1,L+1)]
def neff_bartlett(r,L): return n/(1+2*sum((1-k/(L+1))*r[k-1] for k in range(1,L+1)))
def neff_rhosum(r,L): return n/(1+2*sum(r[:L]))
def neff_nw(x,L):
    xc=x-x.mean(); g=[float(np.sum(xc[k:]*xc[:n-k])/n) for k in range(L+1)]
    lrv=g[0]+2*sum((1-k/(L+1))*g[k] for k in range(1,L+1)); return n*n*g[0]/((n-1)*lrv)
rW=rhos_of(Wk,16); print(f"assert rho1={rho(Wk,1):.4f} rho2={rho(Wk,2):.4f} rho3={rho(Wk,3):.4f} N_eff NW4={neff_nw(Wk,4):.1f} NW8={neff_nw(Wk,8):.1f}")
assert abs(neff_nw(Wk,4)-129.2)<0.05 and abs(neff_nw(Wk,8)-126.6)<0.05
mech_rho={}
for lag in (1,2,3,4):
    cm=np.mean([sig_m2*np.sum(alpha[wi]*alpha[wi+lag]) for wi in range(n-lag)])
    ce=np.mean([sig_e2*idio_inner(wi,wi+lag) for wi in range(n-lag)])
    mech_rho[lag]=(cm+ce)/(var_m+var_e).mean()
    print(f"assert mech lag{lag} rho_mech={mech_rho[lag]:+.4f} excess_log={rho(Wlog,lag)-mech_rho[lag]:+.4f}")
assert abs((rho(Wlog,2)-mech_rho[2])-0.1036)<5e-4 and abs((rho(Wlog,3)-mech_rho[3])-0.1093)<5e-4

print("\n== source 1: market component vs residual component (Wlog = M + I) ==")
M=alpha@ew; I=Wlog-M
print(f"var shares M={np.var(M)/np.var(Wlog):.4f} I={np.var(I)/np.var(Wlog):.4f} 2covMI/var={2*np.cov(M,I,bias=True)[0,1]/np.var(Wlog):.4f} corr(M,I)={np.corrcoef(M,I)[0,1]:+.4f}")
for lag in (1,2,3,4):
    Mc,Ic=M-M.mean(),I-I.mean(); den=np.sum((Wlog-Wlog.mean())**2)
    tMM=np.sum(Mc[lag:]*Mc[:-lag])/den; tII=np.sum(Ic[lag:]*Ic[:-lag])/den
    tMI=np.sum(Mc[lag:]*Ic[:-lag])/den; tIM=np.sum(Ic[lag:]*Mc[:-lag])/den
    print(f"lag{lag} rho_log={rho(Wlog,lag):+.4f} contrib MM={tMM:+.4f} II={tII:+.4f} MI={tMI:+.4f} IM={tIM:+.4f} | rho_M={rho(M,lag):+.4f} rho_I={rho(I,lag):+.4f}")

print("\n== 5563: 2024+2026 concentration composition (audit only) ==")
xc = Wlog - Wlog.mean(); den = float(np.sum(xc**2)); var_obs = float(np.var(Wlog))
years = np.array([k[0] for k in keys]); Mc = M - M.mean(); Ic = I - I.mean()
# calendar labels from ISO Monday of earlier week
months = np.array([d.month for d in mondays]); quarters = (months - 1) // 3 + 1
assert abs(rho(Wlog,2)-0.1860) < 5e-4 and abs(rho(Wlog,3)-0.1127) < 5e-4

def comp_prod(lag):
    # total pair product and its MM/II/MI/IM split (later x earlier)
    return dict(
        tot=xc[lag:]*xc[:-lag],
        MM=Mc[lag:]*Mc[:-lag], II=Ic[lag:]*Ic[:-lag],
        MI=Mc[lag:]*Ic[:-lag], IM=Ic[lag:]*Mc[:-lag])

for lag in (2,3):
    cp = comp_prod(lag); prod = cp["tot"]; tot = prod.sum()
    yr_e = years[:-lag]; yr_l = years[lag:]
    share2426 = prod[np.isin(yr_e,[2024,2026])].sum()/tot
    print(f"\n-- lag{lag} rho_log={rho(Wlog,lag):+.4f} pairs={len(prod)} share2024+2026(earlier-yr)={share2426:.4f} "
          f"share2024+2026(later-yr)={prod[np.isin(yr_l,[2024,2026])].sum()/tot:.4f} "
          f"boundary_pairs(yr_e!=yr_l)={int((yr_e!=yr_l).sum())} boundary_share={prod[yr_e!=yr_l].sum()/tot:+.4f}")
    if lag==2: assert abs(share2426-0.8737) < 5e-4
    else: assert abs(share2426-0.9652) < 5e-4

    print(f"lag{lag} BY-YEAR(earlier): yr pairs share rho_contrib pos_share meanprod/var top1share top3share | comp rho_contrib MM II MI IM | IM_share_of_yearprod")
    for y in sorted(set(yr_e.tolist())):
        m = yr_e==y; p = prod[m]; o = np.argsort(-p)
        comps = " ".join(f"{cp[k][m].sum()/den:+.4f}" for k in ("MM","II","MI","IM"))
        print(f"lag{lag} yr{y} pairs={m.sum()} share={p.sum()/tot:+.4f} rho_contrib={p.sum()/den:+.4f} "
              f"pos_share={(p>0).mean():.4f} meanprod/var={p.mean()/var_obs:+.4f} "
              f"top1={p[o[0]]/tot:+.4f} top3={p[o[:3]].sum()/tot:+.4f} | {comps} | IM/yrprod={cp['IM'][m].sum()/p.sum() if p.sum()!=0 else float('nan'):+.4f}")
    # component concentration in 2024+2026 vs rest
    m2426 = np.isin(yr_e,[2024,2026])
    for k in ("tot","MM","II","MI","IM"):
        v = cp[k]
        print(f"lag{lag} comp {k} rho_contrib_total={v.sum()/den:+.4f} contrib_2024+2026={v[m2426].sum()/den:+.4f} "
              f"contrib_rest={v[~m2426].sum()/den:+.4f} share_of_own_total_in2426={v[m2426].sum()/v.sum() if v.sum()!=0 else float('nan'):+.4f} "
              f"share_of_grand_numerator_from2426={v[m2426].sum()/tot:+.4f}")
    # sign quadrants
    for nm, m0 in (("ALL",np.ones(len(prod),bool)),("2024",yr_e==2024),("2026",yr_e==2026),
                   ("2024+2026",m2426),("rest",~m2426)):
        quads=[]
        for nmq, mq in (("++",(xc[:-lag]>0)&(xc[lag:]>0)),("--",(xc[:-lag]<=0)&(xc[lag:]<=0)),
                        ("+-",(xc[:-lag]>0)&(xc[lag:]<=0)),("-+",(xc[:-lag]<=0)&(xc[lag:]>0))):
            mm=m0&mq; quads.append(f"{nmq}:n={mm.sum()},share={prod[mm].sum()/tot:+.4f}")
        print(f"lag{lag} quad {nm} "+" ".join(quads))
    # magnitude: earlier |xc| quintile (full-sample cutoffs)
    aq=np.quantile(np.abs(xc[:-lag]),[0.2,0.4,0.6,0.8]); bins=np.digitize(np.abs(xc[:-lag]),aq)
    for b in range(5):
        m=bins==b
        print(f"lag{lag} earlier_absW_quintile{b+1} n={m.sum()} share={prod[m].sum()/tot:+.4f} share2426within={prod[m&m2426].sum()/prod[m].sum() if prod[m].sum()!=0 else float('nan'):+.4f}")
    # concentration curve / HHI on positive products
    o=np.argsort(-prod); cum=np.cumsum(prod[o])/tot
    for thr in (0.5,0.8,1.0):
        print(f"lag{lag} pairs_to_reach_{thr:.1f}_of_net_numerator={int(np.argmax(cum>=thr))+1}")
    pos=prod[prod>0]; w=pos/pos.sum(); hhi=float(np.sum(w**2))
    pos2426=prod[m2426&(prod>0)]; w2=pos2426/pos2426.sum(); hhi2=float(np.sum(w2**2))
    print(f"lag{lag} positive_pairs={len(pos)} pos_sum/net={pos.sum()/tot:.4f} HHI_pos={hhi:.4f} eff_pairs={1/hhi:.1f} | "
          f"2024+2026 pos_pairs={len(pos2426)} pos_sum2426/pos_sum_all={pos2426.sum()/pos.sum():.4f} HHI2426={hhi2:.4f} eff_pairs2426={1/hhi2:.1f}")
    # quarters within 2024 and 2026 (earlier-week Monday month), leave-one-quarter-out
    q_e=quarters[:-lag]
    for y in (2024,2026):
        for qq in (1,2,3,4):
            m=(yr_e==y)&(q_e==qq)
            if m.sum()==0: continue
            p=prod[m]; oo=np.argsort(-p)
            comps=" ".join(f"{k}={cp[k][m].sum()/den:+.4f}" for k in ("MM","II","MI","IM"))
            keep=~m
            print(f"lag{lag} {y}Q{qq} pairs={m.sum()} share={p.sum()/tot:+.4f} rho_contrib={p.sum()/den:+.4f} pos_share={(p>0).mean():.4f} "
                  f"top1share={p[oo[0]]/tot:+.4f} top3share={p[oo[:3]].sum()/tot:+.4f} {comps} pairdel_rho_ex_thisQ={prod[keep].sum()/den:+.4f}")
    # months within 2024+2026, only |share|>=0.03 printed, plus max
    mo_e=months[:-lag]; rows=[]
    for y in (2024,2026):
        for mo in range(1,13):
            m=(yr_e==y)&(mo_e==mo)
            if m.sum(): rows.append((prod[m].sum()/tot,y,mo,int(m.sum()),float((prod[m]>0).mean())))
    rows.sort(reverse=True)
    print(f"lag{lag} top_months(earlier) "+" ".join(f"{y}-{mo:02d}:share={sh:+.4f},n={nn},pos={ps:.2f}" for sh,y,mo,nn,ps in rows[:6]))
    print(f"lag{lag} bottom_months(earlier) "+" ".join(f"{y}-{mo:02d}:share={sh:+.4f},n={nn},pos={ps:.2f}" for sh,y,mo,nn,ps in rows[-3:]))
    # rolling 4-consecutive-pair windows (chronological), top5 non-overlapping greedy
    win=np.array([prod[i:i+4].sum() for i in range(len(prod)-3)])/tot
    order=np.argsort(-win); chosen=[]
    for i in order:
        if all(abs(i-c)>=4 for c in chosen): chosen.append(int(i))
        if len(chosen)==5: break
    print(f"lag{lag} top_nonoverlap_4pair_windows "+" ".join(
        f"{keys[i]}..{keys[i+3]}:share={win[i]:+.4f}" for i in chosen)+
        f" sum_top5={sum(win[i] for i in chosen):+.4f} windows_in2426={sum(1 for i in chosen if years[i] in (2024,2026))}")
    # chronological cumulation within each of 2024/2026: pair index reaching half of year total
    for y in (2024,2026):
        idx=np.where(yr_e==y)[0]; p=prod[idx]; c=np.cumsum(p); half=p.sum()/2
        hit=int(np.argmax(c>=half)) if p.sum()>0 else -1
        print(f"lag{lag} yr{y} chrono_half_reached_at_pair={hit+1}/{len(idx)} earlier_week={keys[idx[hit]]} cum_share_at_hit={c[hit]/tot:+.4f} year_share={p.sum()/tot:+.4f}")
    # top15 pairs detail
    print(f"lag{lag} TOP15 pairs: earlier_week later_week share W_e W_l M_e I_l count_e count_l")
    for i in o[:15]:
        print(f"lag{lag} top {keys[i]}->{keys[i+lag]} share={prod[i]/tot:+.4f} W_e={Wlog[i]:+.4f} W_l={Wlog[i+lag]:+.4f} "
              f"M_e={M[i]:+.4f} I_l={I[i+lag]:+.4f} IMshare={cp['IM'][i]/tot:+.4f} cnt_e={nwk[i]} cnt_l={nwk[i+lag]}")

print("\n== yearly scale check: is concentration just variance scale? ==")
for y in sorted(set(years.tolist())):
    m=years==y
    print(f"yr{y} weeks={m.sum()} Wlog_mean={Wlog[m].mean():+.4f} Wlog_sd={Wlog[m].std(ddof=1):.4f} mean_absW={np.abs(Wlog[m]).mean():.4f} "
          f"M_sd={M[m].std(ddof=1):.4f} I_sd={I[m].std(ddof=1):.4f} cand_count_mean={nwk[m].mean():.2f} cand_count_med={np.median(nwk[m]):.0f}")
for lag in (2,3):
    prod=xc[lag:]*xc[:-lag]; yr_e=years[:-lag]
    for y in sorted(set(yr_e.tolist())):
        m=yr_e==y
        # within-year pair correlation (earlier vs later values, pairs assigned by earlier year)
        cc=np.corrcoef(xc[:-lag][m],xc[lag:][m])[0,1]
        print(f"lag{lag} yr{y} within_pair_corr={cc:+.4f} meanprod/year_var={prod[m].mean()/np.var(Wlog[years==y]):+.4f} meanprod/global_var={prod[m].mean()/var_obs:+.4f}")
    # leave segments out
    for nm,m in (("ex2024",yr_e!=2024),("ex2026",yr_e!=2026),("ex2024+2026",~np.isin(yr_e,[2024,2026])),
                 ("only2024+2026",np.isin(yr_e,[2024,2026])),("ex2024Q1",(yr_e!=2024)|(quarters[:-lag]!=1))):
        print(f"lag{lag} pairdel {nm} pairs={m.sum()} rho_pairdel={prod[m].sum()/den:+.4f}")

print("\n== gross positive/negative cancellation (shares of net numerator) ==")
for lag in (2,3):
    prod=xc[lag:]*xc[:-lag]; tot=prod.sum(); yr_e=years[:-lag]
    for nm,m in (("2024",yr_e==2024),("2026",yr_e==2026),("2024+2026",np.isin(yr_e,[2024,2026])),("rest",~np.isin(yr_e,[2024,2026]))):
        p=prod[m]
        print(f"lag{lag} gross {nm} pairs={m.sum()} net_share={p.sum()/tot:+.4f} pos_share_of_net={p[p>0].sum()/tot:+.4f} neg_share_of_net={p[p<0].sum()/tot:+.4f} gross_abs_share_of_net={np.abs(p).sum()/tot:.4f}")
    mo_e=months[:-lag]; rows=[]
    for y in (2024,2026):
        for mo in range(1,13):
            m=(yr_e==y)&(mo_e==mo)
            if m.sum(): rows.append((prod[m].sum()/tot,y,mo))
    rows.sort(reverse=True)
    for k in (2,3,4,6):
        print(f"lag{lag} top{k}_months_2024_2026_cum_share={sum(r[0] for r in rows[:k]):+.4f} months="+" ".join(f"{y}-{mo:02d}" for _,y,mo in rows[:k]))
print("NOTE audit only; no filter, no freeze change, no regime label asserted, formal_pass=0")
print("DONE 5563-REPRO")

print("\n== 5568: top4-month composition + exclusion (audit only) ==")
# 5563 key asserts (values from 5563 report/output)
assert abs(rho(Wlog,2)-0.1860)<5e-4 and abs(rho(Wlog,3)-0.1127)<5e-4
ym = np.array([d.year*100+d.month for d in mondays])  # earlier-week Monday YYYYMM
top4_by_lag={}
for lag in (2,3):
    cp=comp_prod(lag); prod=cp["tot"]; tot=prod.sum(); yr_e=years[:-lag]; ym_e=ym[:-lag]
    share2426=prod[np.isin(yr_e,[2024,2026])].sum()/tot
    # pairs to reach 100%
    o=np.argsort(-prod); cum=np.cumsum(prod[o])/tot
    n100=int(np.argmax(cum>=1.0))+1
    # monthly table, all years and 2024+2026 subset
    rows=[]
    for v in sorted(set(ym_e.tolist())):
        m=ym_e==v; p=prod[m]
        rows.append(dict(ym=int(v),n=int(m.sum()),share=float(p.sum()/tot),rho_c=float(p.sum()/den),
                         pos=float((p>0).mean()),pos_sum=float(p[p>0].sum()/tot),neg_sum=float(p[p<0].sum()/tot),
                         gross=float(np.abs(p).sum()/tot),
                         MM=float(cp["MM"][m].sum()/den),II=float(cp["II"][m].sum()/den),
                         MI=float(cp["MI"][m].sum()/den),IM=float(cp["IM"][m].sum()/den),
                         top1=float(p.max()/tot)))
    rows_sorted=sorted(rows,key=lambda r:-r["share"])
    rows2426=[r for r in rows_sorted if r["ym"]//100 in (2024,2026)]
    top4=rows2426[:4]; top4_by_lag[lag]=[r["ym"] for r in top4]
    top4_share=sum(r["share"] for r in top4)
    print(f"\n-- 5568 lag{lag} REPRO share2024+2026={share2426:.4f} top4_share={top4_share:.4f} pairs_to_100pct={n100} "
          f"top4_months="+" ".join(f"{r['ym']//100}-{r['ym']%100:02d}:{r['share']:+.4f}" for r in top4)+
          f" top4_overall_months="+" ".join(f"{r['ym']//100}-{r['ym']%100:02d}:{r['share']:+.4f}" for r in rows_sorted[:4]))
    if lag==2:
        assert abs(share2426-0.8737)<5e-4 and abs(top4_share-0.6312)<5e-4 and n100==21
        assert top4_by_lag[lag]==[202605,202401,202410,202409]
    else:
        assert abs(share2426-0.9651)<5e-4 and abs(top4_share-0.9311)<5e-4 and n100==12
        assert top4_by_lag[lag]==[202401,202605,202409,202410]
    assert [r["ym"] for r in rows_sorted[:4]]==top4_by_lag[lag], "top4 overall != top4 in 2024+2026"
    # full monthly ranking
    print(f"lag{lag} MONTH-RANK rank ym pairs share cum_share_ranked rho_contrib pos_share pos_sum/net neg_sum/net gross/net top1pair/net MM II MI IM (rho contrib)")
    csum=0.0
    for i,r in enumerate(rows_sorted,1):
        csum+=r["share"]
        print(f"lag{lag} rank{i} {r['ym']//100}-{r['ym']%100:02d} n={r['n']} share={r['share']:+.4f} cum={csum:+.4f} rho_c={r['rho_c']:+.4f} "
              f"pos={r['pos']:.2f} pos_sum={r['pos_sum']:+.4f} neg_sum={r['neg_sum']:+.4f} gross={r['gross']:.4f} top1={r['top1']:+.4f} "
              f"MM={r['MM']:+.4f} II={r['II']:+.4f} MI={r['MI']:+.4f} IM={r['IM']:+.4f}")
    # top4 aggregate composition
    m4=np.isin(ym_e,top4_by_lag[lag]); p4=prod[m4]
    print(f"lag{lag} TOP4-AGG pairs={m4.sum()} ({m4.mean():.4f} of pairs) share={p4.sum()/tot:+.4f} rho_contrib={p4.sum()/den:+.4f} "
          f"pos_pairs={int((p4>0).sum())}/{len(p4)} pos_sum/net={p4[p4>0].sum()/tot:+.4f} neg_sum/net={p4[p4<0].sum()/tot:+.4f} gross/net={np.abs(p4).sum()/tot:.4f} "
          f"meanprod/globalvar={p4.mean()/var_obs:+.4f} cand_e_mean={nwk[:-lag][m4].mean():.2f} cand_l_mean={nwk[lag:][m4].mean():.2f} "
          f"cand_e_med={np.median(nwk[:-lag][m4]):.0f} cand_l_med={np.median(nwk[lag:][m4]):.0f}")
    for k in ("MM","II","MI","IM"):
        print(f"lag{lag} TOP4 comp {k} rho_contrib={cp[k][m4].sum()/den:+.4f} share_of_net_numerator={cp[k][m4].sum()/tot:+.4f} share_of_top4_numerator={cp[k][m4].sum()/p4.sum():+.4f} share_of_own_total={cp[k][m4].sum()/cp[k].sum() if cp[k].sum()!=0 else float('nan'):+.4f}")
    for nmq,mq in (("++",(xc[:-lag]>0)&(xc[lag:]>0)),("--",(xc[:-lag]<=0)&(xc[lag:]<=0)),
                   ("+-",(xc[:-lag]>0)&(xc[lag:]<=0)),("-+",(xc[:-lag]<=0)&(xc[lag:]>0))):
        mm=m4&mq; print(f"lag{lag} TOP4 quad {nmq} n={int(mm.sum())} share={prod[mm].sum()/tot:+.4f}")
    o4=np.argsort(-p4); idx4=np.where(m4)[0]
    for kk in (1,2,3,4,5,8,10):
        if kk<=len(p4): print(f"lag{lag} TOP4 within top{kk}pairs share_of_net={p4[o4[:kk]].sum()/tot:+.4f} share_of_top4={p4[o4[:kk]].sum()/p4.sum():+.4f}")
    pos4=p4[p4>0]; w4=pos4/pos4.sum()
    print(f"lag{lag} TOP4 HHI_pos={np.sum(w4**2):.4f} eff_pos_pairs={1/np.sum(w4**2):.1f}")
    # per top4 month + every pair in it
    for r in top4:
        v=r["ym"]; m=ym_e==v; idx=np.where(m)[0]; p=prod[m]; oo=np.argsort(-p)
        print(f"lag{lag} TOP4MONTH {v//100}-{v%100:02d} pairs={r['n']} share={r['share']:+.4f} rho_c={r['rho_c']:+.4f} pos={r['pos']:.2f} "
              f"pos_sum={r['pos_sum']:+.4f} neg_sum={r['neg_sum']:+.4f} gross={r['gross']:.4f} top1={r['top1']:+.4f} top1_within_month={p.max()/p.sum():+.4f} "
              f"MM={r['MM']:+.4f} II={r['II']:+.4f} MI={r['MI']:+.4f} IM={r['IM']:+.4f} "
              f"cand_e={list(nwk[idx])} cand_l={list(nwk[idx+lag])}")
        for i in idx:  # chronological
            print(f"lag{lag} pair {v//100}-{v%100:02d} {keys[i]}({mondays[i]})->{keys[i+lag]}({mondays[i+lag]}) share={prod[i]/tot:+.4f} rho_c={prod[i]/den:+.4f} "
                  f"W_e={Wlog[i]:+.4f} W_l={Wlog[i+lag]:+.4f} M_e={M[i]:+.4f} I_e={I[i]:+.4f} M_l={M[i+lag]:+.4f} I_l={I[i+lag]:+.4f} "
                  f"MM={cp['MM'][i]/tot:+.4f} II={cp['II'][i]/tot:+.4f} MI={cp['MI'][i]/tot:+.4f} IM={cp['IM'][i]/tot:+.4f} cnt_e={nwk[i]} cnt_l={nwk[i+lag]}")
    # exclusion: cumulative top1..4 (rank order), each single month, both-side week exclusion
    def excl_stats(nm,keep):
        pk=prod[keep]
        pear=float(np.corrcoef(xc[:-lag][keep],xc[lag:][keep])[0,1]) if keep.sum()>2 else float('nan')
        print(f"lag{lag} EXCL {nm} kept_pairs={int(keep.sum())} kept_numerator_share={pk.sum()/tot:+.4f} rho_pairdel_origden={pk.sum()/den:+.4f} "
              f"pearson_corr_kept_pairs={pear:+.4f} meanprod_kept/globalvar={pk.mean()/var_obs:+.4f} "
              f"kept_pos_sum/net={pk[pk>0].sum()/tot:+.4f} kept_neg_sum/net={pk[pk<0].sum()/tot:+.4f} "
              f"comp_rho_c "+" ".join(f"{k}={cp[k][keep].sum()/den:+.4f}" for k in ("MM","II","MI","IM")))
    for kk in (1,2,3,4):
        excl_stats(f"ex_top{kk}_earlier_months",~np.isin(ym_e,top4_by_lag[lag][:kk]))
    for v in top4_by_lag[lag]:
        excl_stats(f"ex_only_{v//100}-{v%100:02d}",ym_e!=v)
    # sensitivity: drop pair if earlier OR later week Monday in top4 months
    excl_stats("ex_top4_either_side",~(np.isin(ym_e,top4_by_lag[lag])|np.isin(ym[lag:],top4_by_lag[lag])))
    excl_stats("only_top4_earlier",m4)
    # remaining after top4: by year
    keep=~m4
    for y in sorted(set(yr_e[keep].tolist())):
        mm=keep&(yr_e==y)
        print(f"lag{lag} EX-TOP4 remaining yr{y} pairs={int(mm.sum())} share={prod[mm].sum()/tot:+.4f} rho_c={prod[mm].sum()/den:+.4f}")
    # next months after top4 (what remains on top)
    print(f"lag{lag} NEXT months rank5-10 "+" ".join(f"{r['ym']//100}-{r['ym']%100:02d}:{r['share']:+.4f}(n={r['n']})" for r in rows_sorted[4:10])+
          f" cum_top10={sum(r['share'] for r in rows_sorted[:10]):+.4f} bottom3="+" ".join(f"{r['ym']//100}-{r['ym']%100:02d}:{r['share']:+.4f}" for r in rows_sorted[-3:]))
print(f"5568 top4 sets lag2={top4_by_lag[2]} lag3={top4_by_lag[3]} same_set={set(top4_by_lag[2])==set(top4_by_lag[3])}")
print("NOTE audit only; top4 selected ex-post by numerator share, exclusion is descriptive not a filter; formal_pass=0")
print("DONE 5568")

print("\n== 5573: ex-top4 residual numerator composition by year/month (audit only) ==")
# Residual = pairs whose earlier-week Monday month not in lag-specific top4 (5568 pairdel, original denominator).
# Shares reported three ways: /residual net, /original full-sample net numerator, rho contribution (original den).
for lag in (2,3):
    cp=comp_prod(lag); prod=cp["tot"]; tot=prod.sum(); yr_e=years[:-lag]; ym_e=ym[:-lag]
    keep=~np.isin(ym_e,top4_by_lag[lag]); pk=prod[keep]; resid=pk.sum()
    print(f"\n-- 5573 lag{lag} RESID kept_pairs={int(keep.sum())}/{len(prod)} resid_share_of_orig_net={resid/tot:+.4f} "
          f"rho_pairdel_origden={resid/den:+.4f} pearson_kept={np.corrcoef(xc[:-lag][keep],xc[lag:][keep])[0,1]:+.4f} "
          f"pos_pairs={int((pk>0).sum())}/{len(pk)} pos_sum/resid={pk[pk>0].sum()/resid:+.4f} neg_sum/resid={pk[pk<0].sum()/resid:+.4f} "
          f"gross/resid={np.abs(pk).sum()/resid:.4f} meanprod/globalvar={pk.mean()/var_obs:+.4f}")
    if lag==2:
        assert int(keep.sum())==258 and abs(resid/tot-0.3688)<5e-4 and abs(resid/den-0.0686)<5e-4
    else:
        assert int(keep.sum())==257 and abs(resid/tot-0.0689)<5e-4 and abs(resid/den-0.0078)<5e-4
    for k in ("MM","II","MI","IM"):
        v=cp[k][keep].sum()
        print(f"lag{lag} RESID comp {k} rho_c={v/den:+.4f} share_of_resid={v/resid:+.4f} share_of_orig_net={v/tot:+.4f}")
    for nmq,mq in (("++",(xc[:-lag]>0)&(xc[lag:]>0)),("--",(xc[:-lag]<=0)&(xc[lag:]<=0)),
                   ("+-",(xc[:-lag]>0)&(xc[lag:]<=0)),("-+",(xc[:-lag]<=0)&(xc[lag:]>0))):
        mm=keep&mq
        print(f"lag{lag} RESID quad {nmq} n={int(mm.sum())} share_of_resid={prod[mm].sum()/resid:+.4f} share_of_orig_net={prod[mm].sum()/tot:+.4f}")
    # by year
    print(f"lag{lag} RESID-BY-YEAR yr pairs share_resid share_orig rho_c pos_n pos_sum/resid neg_sum/resid gross/resid top1pair/resid top3pair/resid cand_e_mean | comp share_resid MM II MI IM")
    for y in sorted(set(yr_e[keep].tolist())):
        m=keep&(yr_e==y); p=prod[m]; o=np.argsort(-p)
        comps=" ".join(f"{cp[k][m].sum()/resid:+.4f}" for k in ("MM","II","MI","IM"))
        print(f"lag{lag} yr{y} n={int(m.sum())} share_resid={p.sum()/resid:+.4f} share_orig={p.sum()/tot:+.4f} rho_c={p.sum()/den:+.4f} "
              f"pos={int((p>0).sum())}/{len(p)} pos_sum/resid={p[p>0].sum()/resid:+.4f} neg_sum/resid={p[p<0].sum()/resid:+.4f} gross/resid={np.abs(p).sum()/resid:.4f} "
              f"top1/resid={p[o[0]]/resid:+.4f} top3/resid={p[o[:3]].sum()/resid:+.4f} cand_e_mean={nwk[:-lag][m].mean():.2f} | {comps}")
    # chronological halves / era split (descriptive)
    for nm,m in (("2021-2023",keep&(yr_e<=2023)),("2024-2026exTop4",keep&(yr_e>=2024)),
                 ("2024+2026exTop4",keep&np.isin(yr_e,[2024,2026])),("rest_years",keep&~np.isin(yr_e,[2024,2026]))):
        print(f"lag{lag} RESID era {nm} n={int(m.sum())} share_resid={prod[m].sum()/resid:+.4f} share_orig={prod[m].sum()/tot:+.4f} rho_c={prod[m].sum()/den:+.4f}")
    # leave-one-year-out of residual (descriptive sensitivity only)
    for y in sorted(set(yr_e[keep].tolist())):
        m=keep&(yr_e!=y)
        print(f"lag{lag} RESID leave_yr{y}_out kept={int(m.sum())} rho_pairdel_origden={prod[m].sum()/den:+.4f} share_orig={prod[m].sum()/tot:+.4f}")
    # by month: chronological table + ranking
    mrows=[]
    for v in sorted(set(ym_e[keep].tolist())):
        m=keep&(ym_e==v); p=prod[m]; o=np.argsort(-p)
        mrows.append(dict(ym=int(v),n=int(m.sum()),s_resid=float(p.sum()/resid),s_orig=float(p.sum()/tot),
                          rho_c=float(p.sum()/den),pos=int((p>0).sum()),
                          pos_sum=float(p[p>0].sum()/resid),neg_sum=float(p[p<0].sum()/resid),
                          gross=float(np.abs(p).sum()/resid),top1=float(p[o[0]]/resid),
                          cand=float(nwk[:-lag][m].mean()),
                          comp={k:float(cp[k][m].sum()/resid) for k in ("MM","II","MI","IM")}))
    print(f"lag{lag} RESID-MONTH-CHRONO ym n share_resid share_orig rho_c pos pos_sum/resid neg_sum/resid gross/resid top1pair/resid cand_e_mean MM II MI IM(share_resid)")
    for r in mrows:
        print(f"lag{lag} {r['ym']//100}-{r['ym']%100:02d} n={r['n']} share_resid={r['s_resid']:+.4f} share_orig={r['s_orig']:+.4f} rho_c={r['rho_c']:+.4f} "
              f"pos={r['pos']}/{r['n']} pos_sum={r['pos_sum']:+.4f} neg_sum={r['neg_sum']:+.4f} gross={r['gross']:.4f} top1={r['top1']:+.4f} cand_e={r['cand']:.1f} "
              +" ".join(f"{k}={r['comp'][k]:+.4f}" for k in ("MM","II","MI","IM")))
    ranked=sorted(mrows,key=lambda r:-r["s_resid"])
    print(f"lag{lag} RESID-MONTH-RANK rank ym n share_resid cum_share_resid share_orig rho_c pos gross/resid top1pair/resid")
    csum=0.0
    for i,r in enumerate(ranked,1):
        csum+=r["s_resid"]
        print(f"lag{lag} rank{i} {r['ym']//100}-{r['ym']%100:02d} n={r['n']} share_resid={r['s_resid']:+.4f} cum={csum:+.4f} share_orig={r['s_orig']:+.4f} "
              f"rho_c={r['rho_c']:+.4f} pos={r['pos']}/{r['n']} gross={r['gross']:.4f} top1={r['top1']:+.4f}")
    pos_months=[r for r in mrows if r["s_resid"]>0]; neg_months=[r for r in mrows if r["s_resid"]<0]
    print(f"lag{lag} RESID months_total={len(mrows)} pos_months={len(pos_months)} neg_months={len(neg_months)} "
          f"pos_month_sum/resid={sum(r['s_resid'] for r in pos_months):+.4f} neg_month_sum/resid={sum(r['s_resid'] for r in neg_months):+.4f}")
    for kk in (1,2,3,4,5,6,8,10,15,20):
        print(f"lag{lag} RESID top{kk}_months share_resid={sum(r['s_resid'] for r in ranked[:kk]):+.4f} months="+" ".join(f"{r['ym']//100}-{r['ym']%100:02d}" for r in ranked[:kk]))
    cumr=np.cumsum([r["s_resid"] for r in ranked])
    for thr in (0.5,0.8,1.0):
        print(f"lag{lag} RESID ranked_months_to_reach_{thr:.1f}_of_resid={int(np.argmax(cumr>=thr))+1}")
    w=np.array([r["s_resid"] for r in pos_months]); w=w/w.sum()
    print(f"lag{lag} RESID HHI_pos_months={np.sum(w**2):.4f} eff_pos_months={1/np.sum(w**2):.1f}")
    # pair-level concentration within residual
    idx=np.where(keep)[0]; o=np.argsort(-pk); cump=np.cumsum(pk[o])/resid
    for kk in (1,2,3,4,5,8,10,15,20,30):
        print(f"lag{lag} RESID top{kk}_pairs share_resid={pk[o[:kk]].sum()/resid:+.4f} share_orig={pk[o[:kk]].sum()/tot:+.4f}")
    for thr in (0.5,0.8,1.0):
        print(f"lag{lag} RESID ranked_pairs_to_reach_{thr:.1f}_of_resid={int(np.argmax(cump>=thr))+1}")
    wp=pk[pk>0]/pk[pk>0].sum()
    print(f"lag{lag} RESID HHI_pos_pairs={np.sum(wp**2):.4f} eff_pos_pairs={1/np.sum(wp**2):.1f} pos_pairs={int((pk>0).sum())}")
    print(f"lag{lag} RESID TOP15 pairs earlier->later share_resid share_orig W_e W_l cnt_e cnt_l ym_e")
    for ii in o[:15]:
        i=idx[ii]
        print(f"lag{lag} resid_top {keys[i]}->{keys[i+lag]} share_resid={prod[i]/resid:+.4f} share_orig={prod[i]/tot:+.4f} "
              f"W_e={Wlog[i]:+.4f} W_l={Wlog[i+lag]:+.4f} cnt_e={nwk[i]} cnt_l={nwk[i+lag]} ym_e={ym_e[i]//100}-{ym_e[i]%100:02d}")
    print(f"lag{lag} RESID BOTTOM5 pairs earlier->later share_resid share_orig W_e W_l cnt_e cnt_l ym_e")
    for ii in o[-5:][::-1]:
        i=idx[ii]
        print(f"lag{lag} resid_bottom {keys[i]}->{keys[i+lag]} share_resid={prod[i]/resid:+.4f} share_orig={prod[i]/tot:+.4f} "
              f"W_e={Wlog[i]:+.4f} W_l={Wlog[i+lag]:+.4f} cnt_e={nwk[i]} cnt_l={nwk[i+lag]} ym_e={ym_e[i]//100}-{ym_e[i]%100:02d}")
    # leave-top-residual-months-out sensitivity (descriptive; NOT a filter proposal)
    for kk in (1,2,3,4,5,10):
        drop=[r["ym"] for r in ranked[:kk]]; m=keep&~np.isin(ym_e,drop)
        print(f"lag{lag} RESID also_ex_top{kk}_resid_months kept={int(m.sum())} rho_pairdel_origden={prod[m].sum()/den:+.4f} share_orig={prod[m].sum()/tot:+.4f}")
print("NOTE audit only; residual defined ex-post by 5568 top4, no filter/threshold/freeze change; formal_pass=0")
print("DONE 5573")

print("\n== 5578: residual top6-month composition + re-exclusion (audit only) ==")
# Residual as in 5573 (ex 5568 top4 earlier-months). Within residual, rank earlier-months by
# numerator share; audit the top6 months pair-by-pair and the remaining months, then
# descriptively re-exclude top-k residual months (original denominator throughout).
for lag in (2, 3):
    cp = comp_prod(lag); prod = cp["tot"]; tot = prod.sum()
    yr_e = years[:-lag]; ym_e = ym[:-lag]
    keep = ~np.isin(ym_e, top4_by_lag[lag]); resid = prod[keep].sum()
    mrows = []
    for v in sorted(set(ym_e[keep].tolist())):
        m = keep & (ym_e == v)
        mrows.append((float(prod[m].sum() / resid), int(v), int(m.sum())))
    ranked = sorted(mrows, reverse=True)
    top6 = [v for _, v, _ in ranked[:6]]
    m_top6 = keep & np.isin(ym_e, top6); m_rest = keep & ~np.isin(ym_e, top6)
    top6_share = prod[m_top6].sum() / resid
    print(f"\n-- 5578 lag{lag} REPRO resid_pairs={int(keep.sum())} resid_share_orig={resid/tot:+.4f} "
          f"rho_resid={resid/den:+.4f} top6_months=" + " ".join(f"{v//100}-{v%100:02d}" for v in top6) +
          f" top6_share_resid={top6_share:+.4f} top6_share_orig={prod[m_top6].sum()/tot:+.4f} "
          f"top6_rho_c={prod[m_top6].sum()/den:+.4f} rest_months={len(ranked)-6} rest_pairs={int(m_rest.sum())} "
          f"rest_share_resid={prod[m_rest].sum()/resid:+.4f} rest_rho_c={prod[m_rest].sum()/den:+.4f}")
    if lag == 2:
        assert int(keep.sum()) == 258 and abs(resid / den - 0.0686) < 5e-4
        assert top6 == [202201, 202205, 202603, 202607, 202507, 202412], top6
        assert abs(top6_share - 0.9984) < 5e-4
        drop5 = keep & ~np.isin(ym_e, [v for _, v, _ in ranked[:5]])
        assert abs(prod[drop5].sum() / den - 0.0084) < 5e-4
        assert abs(prod[m_rest].sum() / den - 0.0001) < 5e-4
    else:
        assert int(keep.sum()) == 257 and abs(resid / den - 0.0078) < 5e-4
        assert top6 == [202205, 202504, 202602, 202607, 202608, 202507], top6
        assert abs(top6_share - 5.9190) < 5e-4

    def agg(nm, m):
        p = prod[m]
        pear = float(np.corrcoef(xc[:-lag][m], xc[lag:][m])[0, 1]) if m.sum() > 2 else float("nan")
        print(f"lag{lag} 5578 AGG {nm} pairs={int(m.sum())} share_resid={p.sum()/resid:+.4f} share_orig={p.sum()/tot:+.4f} "
              f"rho_c={p.sum()/den:+.4f} pearson={pear:+.4f} pos={int((p>0).sum())}/{len(p)} "
              f"pos_sum/resid={p[p>0].sum()/resid:+.4f} neg_sum/resid={p[p<0].sum()/resid:+.4f} gross/resid={np.abs(p).sum()/resid:.4f} "
              f"meanprod/globalvar={p.mean()/var_obs:+.4f} cand_e_mean={nwk[:-lag][m].mean():.2f} cand_e_med={np.median(nwk[:-lag][m]):.0f} "
              f"cand_l_mean={nwk[lag:][m].mean():.2f} cand_l_med={np.median(nwk[lag:][m]):.0f} "
              f"cand_e_le8_share={(nwk[:-lag][m]<=8).mean():.4f} cand_l_le8_share={(nwk[lag:][m]<=8).mean():.4f}")
        print(f"lag{lag} 5578 AGG {nm} comp_share_resid " +
              " ".join(f"{k}={cp[k][m].sum()/resid:+.4f}(rho_c={cp[k][m].sum()/den:+.4f})" for k in ("MM", "II", "MI", "IM")))
        for nmq, mq in (("++", (xc[:-lag] > 0) & (xc[lag:] > 0)), ("--", (xc[:-lag] <= 0) & (xc[lag:] <= 0)),
                        ("+-", (xc[:-lag] > 0) & (xc[lag:] <= 0)), ("-+", (xc[:-lag] <= 0) & (xc[lag:] > 0))):
            mm = m & mq
            print(f"lag{lag} 5578 AGG {nm} quad {nmq} n={int(mm.sum())} share_resid={prod[mm].sum()/resid:+.4f} share_orig={prod[mm].sum()/tot:+.4f}")

    agg("resid_all", keep); agg("top6_months", m_top6); agg("rest_months", m_rest)
    # top6 by calendar year of earlier-week Monday (aligns with month labels)
    calyr_e = ym_e // 100
    for y in sorted(set(calyr_e[m_top6].tolist())):
        m = m_top6 & (calyr_e == y)
        print(f"lag{lag} 5578 TOP6-BY-YEAR yr{y} months={sorted(set((ym_e[m]%100).tolist()))} pairs={int(m.sum())} "
              f"share_resid={prod[m].sum()/resid:+.4f} rho_c={prod[m].sum()/den:+.4f}")
    # per top6 month summary + every pair chronological
    csum = 0.0
    for rnk, (sh, v, nn) in enumerate(ranked[:6], 1):
        m = keep & (ym_e == v); idx = np.where(m)[0]; p = prod[m]; o = np.argsort(-p); csum += sh
        print(f"lag{lag} 5578 TOP6MONTH rank{rnk} {v//100}-{v%100:02d} pairs={nn} share_resid={sh:+.4f} cum={csum:+.4f} "
              f"share_orig={p.sum()/tot:+.4f} rho_c={p.sum()/den:+.4f} pos={int((p>0).sum())}/{nn} "
              f"pos_sum/resid={p[p>0].sum()/resid:+.4f} neg_sum/resid={p[p<0].sum()/resid:+.4f} gross/resid={np.abs(p).sum()/resid:.4f} "
              f"top1/resid={p[o[0]]/resid:+.4f} top1/within_month={p[o[0]]/p.sum():+.4f} top2/within_month={p[o[:2]].sum()/p.sum():+.4f} "
              f"cand_e={list(nwk[idx])} cand_l={list(nwk[idx+lag])} comp_share_resid " +
              " ".join(f"{k}={cp[k][m].sum()/resid:+.4f}" for k in ("MM", "II", "MI", "IM")))
        for i in idx:
            print(f"lag{lag} 5578 pair {v//100}-{v%100:02d} {keys[i]}({mondays[i]})->{keys[i+lag]}({mondays[i+lag]}) "
                  f"share_resid={prod[i]/resid:+.4f} share_orig={prod[i]/tot:+.4f} rho_c={prod[i]/den:+.4f} "
                  f"W_e={Wlog[i]:+.4f} W_l={Wlog[i+lag]:+.4f} M_e={M[i]:+.4f} I_e={I[i]:+.4f} M_l={M[i+lag]:+.4f} I_l={I[i+lag]:+.4f} "
                  f"MM={cp['MM'][i]/resid:+.4f} II={cp['II'][i]/resid:+.4f} MI={cp['MI'][i]/resid:+.4f} IM={cp['IM'][i]/resid:+.4f} "
                  f"cnt_e={nwk[i]} cnt_l={nwk[i+lag]}")
    # pair concentration inside top6, and week reuse
    idx6 = np.where(m_top6)[0]; p6 = prod[m_top6]; o6 = np.argsort(-p6)
    for kk in (1, 2, 3, 4, 5, 8, 10, 15, 20):
        if kk <= len(p6):
            print(f"lag{lag} 5578 TOP6 within top{kk}pairs share_resid={p6[o6[:kk]].sum()/resid:+.4f} share_top6={p6[o6[:kk]].sum()/p6.sum():+.4f}")
    w6 = p6[p6 > 0] / p6[p6 > 0].sum()
    print(f"lag{lag} 5578 TOP6 HHI_pos_pairs={np.sum(w6**2):.4f} eff_pos_pairs={1/np.sum(w6**2):.1f} pos_pairs={int((p6>0).sum())}/{len(p6)}")
    weeks_e = set(idx6.tolist()); weeks_l = set((idx6 + lag).tolist())
    shared = sum(1 for a in range(len(idx6)) for b in range(a + 1, len(idx6))
                 if {idx6[a], idx6[a] + lag} & {idx6[b], idx6[b] + lag})
    print(f"lag{lag} 5578 TOP6 distinct_earlier_weeks={len(weeks_e)} distinct_later_weeks={len(weeks_l)} "
          f"earlier_later_overlap={len(weeks_e & weeks_l)} pair_of_pairs_sharing_a_week={shared}/{len(idx6)*(len(idx6)-1)//2} "
          f"later_months=" + " ".join(f"{v//100}-{v%100:02d}:{c}" for v, c in sorted(Counter(ym[idx6 + lag].tolist()).items())))
    print(f"lag{lag} 5578 TOP6 ranked pairs:")
    for ii in o6:
        i = idx6[ii]
        print(f"lag{lag} 5578 top6pair {keys[i]}->{keys[i+lag]} ym_e={ym_e[i]//100}-{ym_e[i]%100:02d} share_resid={prod[i]/resid:+.4f} "
              f"W_e={Wlog[i]:+.4f} W_l={Wlog[i+lag]:+.4f} cnt_e={nwk[i]} cnt_l={nwk[i+lag]}")
    # rest months: by year, next ranks, bottom, month sign sums, pair concentration
    for y in sorted(set(calyr_e[m_rest].tolist())):
        m = m_rest & (calyr_e == y)
        print(f"lag{lag} 5578 REST-BY-YEAR yr{y} pairs={int(m.sum())} share_resid={prod[m].sum()/resid:+.4f} "
              f"share_orig={prod[m].sum()/tot:+.4f} rho_c={prod[m].sum()/den:+.4f} pos={int((prod[m]>0).sum())}/{int(m.sum())}")
    print(f"lag{lag} 5578 NEXT ranked residual months 7-16 " +
          " ".join(f"{v//100}-{v%100:02d}:{sh:+.4f}(n={nn})" for sh, v, nn in ranked[6:16]))
    print(f"lag{lag} 5578 BOTTOM residual months " +
          " ".join(f"{v//100}-{v%100:02d}:{sh:+.4f}(n={nn})" for sh, v, nn in ranked[-5:][::-1]))
    rest_ranked = ranked[6:]
    print(f"lag{lag} 5578 REST pos_months={sum(1 for sh,_,_ in rest_ranked if sh>0)}/{len(rest_ranked)} "
          f"pos_month_sum/resid={sum(sh for sh,_,_ in rest_ranked if sh>0):+.4f} "
          f"neg_month_sum/resid={sum(sh for sh,_,_ in rest_ranked if sh<0):+.4f}")
    idxr = np.where(m_rest)[0]; pr = prod[m_rest]; orr = np.argsort(-pr)
    for kk in (1, 3, 5, 10):
        print(f"lag{lag} 5578 REST top{kk}pairs share_resid={pr[orr[:kk]].sum()/resid:+.4f} share_orig={pr[orr[:kk]].sum()/tot:+.4f}")
    print(f"lag{lag} 5578 REST top5/bottom5 pairs:")
    for ii in list(orr[:5]) + list(orr[-5:][::-1]):
        i = idxr[ii]
        print(f"lag{lag} 5578 restpair {keys[i]}->{keys[i+lag]} ym_e={ym_e[i]//100}-{ym_e[i]%100:02d} share_resid={prod[i]/resid:+.4f} "
              f"W_e={Wlog[i]:+.4f} W_l={Wlog[i+lag]:+.4f} cnt_e={nwk[i]} cnt_l={nwk[i+lag]}")
    # re-exclusion ladder: also drop top-k residual months (k=0 is the 5573 residual)
    for kk in range(0, 11):
        drop = [v for _, v, _ in ranked[:kk]]; m = keep & ~np.isin(ym_e, drop); p = prod[m]
        pear = float(np.corrcoef(xc[:-lag][m], xc[lag:][m])[0, 1])
        print(f"lag{lag} 5578 REEXCL also_ex_top{kk}_resid_months kept={int(m.sum())} rho_pairdel_origden={p.sum()/den:+.4f} "
              f"share_orig={p.sum()/tot:+.4f} share_resid={p.sum()/resid:+.4f} pearson_kept={pear:+.4f} "
              f"pos={int((p>0).sum())}/{len(p)} gross/resid={np.abs(p).sum()/resid:.4f} comp_rho_c " +
              " ".join(f"{k}={cp[k][m].sum()/den:+.4f}" for k in ("MM", "II", "MI", "IM")))
    # leave-one-top6-month-out (from residual) and pair-level re-exclusion sensitivity
    for v in top6:
        m = keep & (ym_e != v)
        print(f"lag{lag} 5578 REEXCL ex_only_residmonth_{v//100}-{v%100:02d} kept={int(m.sum())} rho_pairdel_origden={prod[m].sum()/den:+.4f}")
    idxk = np.where(keep)[0]; pk = prod[keep]; ok = np.argsort(-pk)
    for kk in (1, 3, 5, 10):
        m = np.ones(len(prod), bool); m[idxk[ok[:kk]]] = False; m &= keep
        print(f"lag{lag} 5578 REEXCL ex_top{kk}_resid_pairs kept={int(m.sum())} rho_pairdel_origden={prod[m].sum()/den:+.4f} share_orig={prod[m].sum()/tot:+.4f}")
print("NOTE audit only; top6 selected ex-post by residual numerator share, re-exclusion is descriptive not a filter; formal_pass=0")
print("DONE 5578")

print("\n== 5583: lag2 residual top6-month internal pair composition (audit only) ==")
# Lag2 only (the 27-pair top6 of 5578). Top4 pairs = top4 of the 27 by residual share.
# All shares ex-post descriptive; no filter/threshold/freeze change.
lag = 2
cp = comp_prod(lag); prod = cp["tot"]; tot = prod.sum()
yr_e = years[:-lag]; ym_e = ym[:-lag]
keep = ~np.isin(ym_e, top4_by_lag[lag]); resid = prod[keep].sum()
mrows5583 = []
for v in sorted(set(ym_e[keep].tolist())):
    m = keep & (ym_e == v)
    mrows5583.append((float(prod[m].sum() / resid), int(v), int(m.sum())))
ranked5583 = sorted(mrows5583, reverse=True)
top6_5583 = [v for _, v, _ in ranked5583[:6]]
m_top6 = keep & np.isin(ym_e, top6_5583); m_rest = keep & ~np.isin(ym_e, top6_5583)
idx6 = np.where(m_top6)[0]; p6 = prod[m_top6]; o6 = np.argsort(-p6)
ranked_idx = idx6[o6]                      # 27 pairs, share descending
top4_idx = ranked_idx[:4]; rest23_idx = ranked_idx[4:]
# --- asserts reproducing 5578 key numbers (5578 output.txt) ---
assert len(cand62) == 6258 and abs(med62 - 2.7307) < 5e-4
assert abs(rho(Wlog, 2) - 0.1860) < 5e-4 and abs(rho(Wlog, 3) - 0.1127) < 5e-4
assert top6_5583 == [202201, 202205, 202603, 202607, 202507, 202412], top6_5583
assert int(keep.sum()) == 258 and len(idx6) == 27 and int(m_rest.sum()) == 231
assert abs(prod[m_top6].sum() / resid - 0.9984) < 5e-4
assert abs(prod[m_top6].sum() / den - 0.0685) < 5e-4
assert abs(prod[top4_idx].sum() / resid - 0.5044) < 5e-4, prod[top4_idx].sum() / resid
assert abs(prod[ranked_idx[:1]].sum() / resid - 0.2052) < 5e-4
assert abs(prod[ranked_idx[:8]].sum() / resid - 0.7963) < 5e-4
assert abs(prod[ranked_idx[:10]].sum() / resid - 0.8881) < 5e-4
assert float(np.median(nwk[idx6])) == 7 and float(np.median(nwk[idx6 + lag])) == 10
assert abs((nwk[idx6] <= 8).mean() - 0.5185) < 5e-4
drop5 = keep & ~np.isin(ym_e, [v for _, v, _ in ranked5583[:5]])
assert abs(prod[drop5].sum() / den - 0.0084) < 5e-4
assert abs(prod[m_rest].sum() / den - 0.0001) < 5e-4
assert abs(resid / den - 0.0686) < 5e-4
print(f"-- 5583 REPRO resid_pairs={int(keep.sum())} rho_resid={resid/den:+.4f} top6_months=" +
      " ".join(f"{v//100}-{v%100:02d}" for v in top6_5583) +
      f" top6_pairs={len(idx6)} top6_share_resid={prod[m_top6].sum()/resid:+.4f} top6_rho_c={prod[m_top6].sum()/den:+.4f} "
      f"top4pairs_share_resid={prod[top4_idx].sum()/resid:+.4f} cand_e_med_top6={np.median(nwk[idx6]):.0f} "
      f"reexcl_top5months_rho={prod[drop5].sum()/den:+.4f} reexcl_top6months_rho={prod[m_rest].sum()/den:+.4f}")

def quad_of(i):
    return ("+" if xc[i] > 0 else "-") + ("+" if xc[i + lag] > 0 else "-")

# --- full ranked 27-pair table ---
print("5583 PAIR-RANK rank earlier(ISO,Monday)->later(ISO,Monday) ym_e quad share_resid cum_share_resid share_top6 share_orig rho_c prod xc_e xc_l W_e W_l cnt_e cnt_l MM II MI IM(share_resid)")
csum = 0.0
for rnk, i in enumerate(ranked_idx, 1):
    csum += prod[i] / resid
    print(f"5583 rank{rnk} {keys[i]}({mondays[i]})->{keys[i+lag]}({mondays[i+lag]}) ym_e={ym_e[i]//100}-{ym_e[i]%100:02d} quad={quad_of(i)} "
          f"share_resid={prod[i]/resid:+.4f} cum={csum:+.4f} share_top6={prod[i]/prod[m_top6].sum():+.4f} share_orig={prod[i]/tot:+.4f} "
          f"rho_c={prod[i]/den:+.4f} prod={prod[i]:+.6f} xc_e={xc[i]:+.4f} xc_l={xc[i+lag]:+.4f} W_e={Wlog[i]:+.4f} W_l={Wlog[i+lag]:+.4f} "
          f"cnt_e={nwk[i]} cnt_l={nwk[i+lag]} " +
          " ".join(f"{k}={cp[k][i]/resid:+.4f}" for k in ("MM", "II", "MI", "IM")))
# chronological 27
print("5583 PAIR-CHRONO (same 27, earlier-week order):")
for i in idx6:
    print(f"5583 chrono {keys[i]}({mondays[i]})->{keys[i+lag]}({mondays[i+lag]}) ym_e={ym_e[i]//100}-{ym_e[i]%100:02d} "
          f"share_resid={prod[i]/resid:+.4f} W_e={Wlog[i]:+.4f} W_l={Wlog[i+lag]:+.4f} cnt_e={nwk[i]} cnt_l={nwk[i+lag]}")

def agg5583(nm, idx):
    p = prod[idx]
    print(f"5583 AGG {nm} pairs={len(idx)} share_resid={p.sum()/resid:+.4f} share_top6={p.sum()/prod[m_top6].sum():+.4f} "
          f"share_orig={p.sum()/tot:+.4f} rho_c={p.sum()/den:+.4f} pos={int((p>0).sum())}/{len(p)} "
          f"pos_sum/resid={p[p>0].sum()/resid:+.4f} neg_sum/resid={p[p<0].sum()/resid:+.4f} gross/resid={np.abs(p).sum()/resid:.4f} "
          f"mean_share_resid={p.mean()/resid:+.4f} med_share_resid={np.median(p)/resid:+.4f}")
    print(f"5583 AGG {nm} comp_share_resid " +
          " ".join(f"{k}={cp[k][idx].sum()/resid:+.4f}(rho_c={cp[k][idx].sum()/den:+.4f})" for k in ("MM", "II", "MI", "IM")))
    for q in ("++", "--", "+-", "-+"):
        sel = [i for i in idx if quad_of(i) == q]
        print(f"5583 AGG {nm} quad {q} n={len(sel)} share_resid={prod[sel].sum()/resid if sel else 0.0:+.4f}")
    print(f"5583 AGG {nm} months=" + " ".join(f"{v//100}-{v%100:02d}:{c}" for v, c in sorted(Counter(ym_e[idx].tolist()).items())) +
          f" calyears=" + " ".join(f"{v}:{c}" for v, c in sorted(Counter((ym_e[idx]//100).tolist()).items())))
    for side, arr in (("cnt_e", nwk[idx]), ("cnt_l", nwk[idx + lag])):
        print(f"5583 AGG {nm} {side} sorted={sorted(arr.tolist())} med={np.median(arr):.1f} mean={arr.mean():.2f} "
              f"min={arr.min()} max={arr.max()} q25={np.quantile(arr,0.25):.1f} q75={np.quantile(arr,0.75):.1f} "
              f"le2={int((arr<=2).sum())}/{len(arr)} le5={int((arr<=5).sum())}/{len(arr)} le8={int((arr<=8).sum())}/{len(arr)} "
              f"le10={int((arr<=10).sum())}/{len(arr)} gt20={int((arr>20).sum())}/{len(arr)}")
    print(f"5583 AGG {nm} absW_e med={np.median(np.abs(Wlog[idx])):.4f} mean={np.abs(Wlog[idx]).mean():.4f} "
          f"absW_l med={np.median(np.abs(Wlog[idx+lag])):.4f} mean={np.abs(Wlog[idx+lag]).mean():.4f} "
          f"absxc_e med={np.median(np.abs(xc[idx])):.4f} absxc_l med={np.median(np.abs(xc[idx+lag])):.4f}")

agg5583("top6_27pairs", ranked_idx)
agg5583("top4_pairs", top4_idx)
agg5583("rest23_pairs", rest23_idx)
agg5583("top6_pos_pairs", ranked_idx[prod[ranked_idx] > 0])
agg5583("top6_neg_pairs", ranked_idx[prod[ranked_idx] < 0])
# context candidate distributions
for nm, m in (("resid_all_258", keep), ("rest_months_231", m_rest)):
    idx = np.where(m)[0]
    for side, arr in (("cnt_e", nwk[idx]), ("cnt_l", nwk[idx + lag])):
        print(f"5583 CONTEXT {nm} {side} med={np.median(arr):.1f} mean={arr.mean():.2f} q25={np.quantile(arr,0.25):.1f} "
              f"q75={np.quantile(arr,0.75):.1f} le8_share={(arr<=8).mean():.4f} le5_share={(arr<=5).mean():.4f}")

# --- concentration shape: single extreme vs multi-pair same direction ---
p_rank = prod[ranked_idx] / resid
for kk in range(1, 28):
    print(f"5583 CUM top{kk}pairs share_resid={p_rank[:kk].sum():+.4f} share_top6={prod[ranked_idx[:kk]].sum()/prod[m_top6].sum():+.4f} "
          f"increment_k={p_rank[kk-1]:+.4f}")
print(f"5583 SHAPE top1/top4={p_rank[0]/p_rank[:4].sum():.4f} top1/top6net={p_rank[0]/(prod[m_top6].sum()/resid):.4f} "
      f"top4_mean_increment={p_rank[:4].mean():+.4f} ranks5-10_mean={p_rank[4:10].mean():+.4f} "
      f"pos_pairs={int((p_rank>0).sum())}/27 pos_sum/resid={p_rank[p_rank>0].sum():+.4f} neg_sum/resid={p_rank[p_rank<0].sum():+.4f} "
      f"neg_offset_share_of_pos={-p_rank[p_rank<0].sum()/p_rank[p_rank>0].sum():.4f}")
w_pos = prod[ranked_idx][prod[ranked_idx] > 0]; w_pos = w_pos / w_pos.sum()
print(f"5583 SHAPE HHI_pos={np.sum(w_pos**2):.4f} eff_pos_pairs={1/np.sum(w_pos**2):.1f} "
      f"top4_share_of_pos_sum={prod[top4_idx].sum()/prod[ranked_idx][prod[ranked_idx]>0].sum():.4f}")
cum_rank = np.cumsum(p_rank)
for thr in (0.25, 0.5, 0.8, 0.9984, 1.0):
    print(f"5583 SHAPE pairs_to_reach_{thr:.4f}_of_resid={int(np.argmax(cum_rank>=thr))+1}")
# week reuse within top4 / top6
for nm, idx in (("top4", top4_idx), ("top6_27", ranked_idx), ("rest23", rest23_idx)):
    we = set(idx.tolist()); wl = set((idx + lag).tolist())
    shared = [(int(a), int(b)) for ii, a in enumerate(idx) for b in idx[ii+1:]
              if {a, a + lag} & {b, b + lag}]
    print(f"5583 REUSE {nm} distinct_earlier={len(we)} distinct_later={len(wl)} earlier_later_overlap={len(we & wl)} "
          f"overlap_weeks={sorted(keys[w] for w in (we & wl))} pair_of_pairs_sharing_a_week={len(shared)}/{len(idx)*(len(idx)-1)//2}")
# candidate-count buckets within top6 (descriptive only, NOT a filter)
for nm, sel in (("cnt_e_le8", ranked_idx[nwk[ranked_idx] <= 8]), ("cnt_e_gt8", ranked_idx[nwk[ranked_idx] > 8]),
                ("cnt_e_le5", ranked_idx[nwk[ranked_idx] <= 5]), ("cnt_e_6to20", ranked_idx[(nwk[ranked_idx] > 5) & (nwk[ranked_idx] <= 20)]),
                ("cnt_e_gt20", ranked_idx[nwk[ranked_idx] > 20]),
                ("min_cnt_le8", ranked_idx[np.minimum(nwk[ranked_idx], nwk[ranked_idx+lag]) <= 8]),
                ("min_cnt_gt8", ranked_idx[np.minimum(nwk[ranked_idx], nwk[ranked_idx+lag]) > 8])):
    print(f"5583 BUCKET {nm} pairs={len(sel)} share_resid={prod[sel].sum()/resid:+.4f} pos={int((prod[sel]>0).sum())}/{len(sel)} "
          f"in_top4={int(np.isin(sel, top4_idx).sum())}")
def spearman(a, b):
    ra = np.argsort(np.argsort(a)); rb = np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])
sh27 = prod[ranked_idx] / resid
print(f"5583 CORR within27 pearson(cnt_e,share)={np.corrcoef(nwk[ranked_idx], sh27)[0,1]:+.4f} "
      f"spearman(cnt_e,share)={spearman(nwk[ranked_idx], sh27):+.4f} "
      f"pearson(cnt_l,share)={np.corrcoef(nwk[ranked_idx+lag], sh27)[0,1]:+.4f} "
      f"spearman(cnt_l,share)={spearman(nwk[ranked_idx+lag], sh27):+.4f} "
      f"pearson(absW_e,share)={np.corrcoef(np.abs(Wlog[ranked_idx]), sh27)[0,1]:+.4f} "
      f"pearson(absW_l,share)={np.corrcoef(np.abs(Wlog[ranked_idx+lag]), sh27)[0,1]:+.4f}")
# descriptive re-exclusion of top4 pairs (from residual, original denominator)
for nm, drop_idx in (("ex_top1pair_of_top6", top4_idx[:1]), ("ex_top2pairs_of_top6", top4_idx[:2]),
                     ("ex_top3pairs_of_top6", top4_idx[:3]), ("ex_top4pairs_of_top6", top4_idx),
                     ("ex_rest23pairs_keep_top4only_in_top6", rest23_idx)):
    m = keep.copy(); m[drop_idx] = False
    print(f"5583 REEXCL {nm} kept={int(m.sum())} rho_pairdel_origden={prod[m].sum()/den:+.4f} share_resid={prod[m].sum()/resid:+.4f}")
for rnk, i in enumerate(top4_idx, 1):
    m = keep.copy(); m[i] = False
    print(f"5583 REEXCL ex_only_top6rank{rnk}_pair {keys[i]}->{keys[i+lag]} kept={int(m.sum())} rho_pairdel_origden={prod[m].sum()/den:+.4f}")
print("NOTE audit only; top6/top4 selected ex-post by residual numerator share, buckets/re-exclusion descriptive not a filter; formal_pass=0")
print("DONE 5583")

print("\n== 5588: top4 rank3/rank4 shared extreme week (2022,3) composition + dedup audit (cont. 5583) ==")
# Lag2 only, variables from 5583 section (lag, cp, prod, tot, ym_e, keep, resid,
# ranked_idx, top4_idx, rest23_idx, m_top6, m_rest). Audit only: every dedup /
# half-weight / leave-week-out number below is descriptive arithmetic on the
# ex-post selected pairs with the ORIGINAL denominators (resid, den) held fixed.
# No filter, no threshold, no freeze change, formal_pass=0.
i3 = int(top4_idx[2]); i4 = int(top4_idx[3])          # rank3 / rank4 earlier-week indices
s_idx = i3                                            # shared week = rank3 earlier = rank4 later
assert keys[s_idx] == (2022, 3) and keys[i4 + lag] == (2022, 3)
assert keys[i3] == (2022, 3) and keys[i3 + lag] == (2022, 6)
assert keys[i4] == (2022, 1) and keys[i4 + lag] == (2022, 3)
# --- asserts reproducing 5583 key numbers ---
assert len(cand62) == 6258 and abs(med62 - 2.7307) < 5e-4
assert abs(rho(Wlog, 2) - 0.1860) < 5e-4 and abs(resid / den - 0.0686) < 5e-4
assert int(keep.sum()) == 258 and len(ranked_idx) == 27
assert abs(prod[m_top6].sum() / resid - 0.9984) < 5e-4
assert abs(prod[top4_idx].sum() / resid - 0.5044) < 5e-4
assert abs(prod[i3] / resid - 0.1018) < 5e-4 and abs(prod[i4] / resid - 0.0830) < 5e-4
assert abs(Wlog[s_idx] - (-0.1719)) < 5e-4 and int(nwk[s_idx]) == 1
_we = set(top4_idx.tolist()); _wl = set((top4_idx + lag).tolist())
assert len(_we) == 4 and len(_wl) == 4 and (_we & _wl) == {s_idx}
for _i, _rho in ((i3, 0.0616), (i4, 0.0629)):
    _m = keep.copy(); _m[_i] = False
    assert abs(prod[_m].sum() / den - _rho) < 5e-4
_m = keep.copy(); _m[top4_idx] = False
assert abs(prod[_m].sum() / den - 0.0340) < 5e-4
print(f"-- 5588 REPRO resid_pairs={int(keep.sum())} rho_resid={resid/den:+.4f} top6_pairs=27 "
      f"top6_share_resid={prod[m_top6].sum()/resid:+.4f} top4_share_resid={prod[top4_idx].sum()/resid:+.4f} "
      f"rank3_share_resid={prod[i3]/resid:+.4f} rank4_share_resid={prod[i4]/resid:+.4f} "
      f"shared_week={keys[s_idx]}({mondays[s_idx]}) W={Wlog[s_idx]:+.4f} cnt={int(nwk[s_idx])} "
      f"top4_reuse_overlap=1 pair_of_pairs_sharing=1/6")

def week_line(tag, w):
    # rank among all 278 entry weeks: W ascending (1=most negative), |xc| descending
    rW = int((Wlog < Wlog[w]).sum()) + 1
    rA = int((np.abs(xc) > np.abs(xc[w])).sum()) + 1
    print(f"5588 WEEK {tag} {keys[w]}({mondays[w]}) idx={w} cnt={int(nwk[w])} Wlog={Wlog[w]:+.6f} "
          f"xc={xc[w]:+.6f} M={M[w]:+.6f} I={I[w]:+.6f} Mc={Mc[w]:+.6f} Ic={Ic[w]:+.6f} "
          f"M_share_of_W={M[w]/Wlog[w] if Wlog[w]!=0 else float('nan'):+.4f} I_share_of_W={I[w]/Wlog[w] if Wlog[w]!=0 else float('nan'):+.4f} "
          f"W_rank_asc={rW}/{len(keys)} absxc_rank_desc={rA}/{len(keys)} xc2={xc[w]**2:.6f} xc2_share_den={xc[w]**2/den:.4f} "
          f"Wk_simple={Wk[w]:+.6f}")
    return rW, rA

print("5588 -- the three distinct weeks of rank3+rank4 (4 slots, 3 weeks) --")
for tag, w in (("rank4_earlier", i4), ("SHARED_rank4_later_rank3_earlier", s_idx), ("rank3_later", i3 + lag)):
    week_line(tag, w)
print("5588 -- all top4 week slots for context (8 slots) --")
for rnk, i in enumerate(top4_idx, 1):
    week_line(f"top4rank{rnk}_earlier", int(i)); week_line(f"top4rank{rnk}_later", int(i + lag))
top4_slots = [int(i) for i in top4_idx] + [int(i + lag) for i in top4_idx]
print(f"5588 TOP4-SLOTS slots=8 distinct_weeks={len(set(top4_slots))} "
      f"distinct={sorted(keys[w] for w in set(top4_slots))} shared={[keys[w] for w in set(top4_slots) if top4_slots.count(w) > 1]}")
slots27 = [int(i) for i in ranked_idx] + [int(i + lag) for i in ranked_idx]
from collections import Counter as _Ctr
_c27 = _Ctr(slots27)
print(f"5588 TOP6-27-SLOTS slots=54 distinct_weeks={len(_c27)} weeks_used_twice={sum(1 for v in _c27.values() if v == 2)} "
      f"max_uses={max(_c27.values())} shared_week_uses_in_27={_c27[s_idx]}")

# candidate-level composition of the three weeks + stock/holding overlap
for tag, w in (("rank4_earlier", i4), ("SHARED", s_idx), ("rank3_later", i3 + lag)):
    evs = wk[keys[w]]
    print(f"5588 CAND {tag} {keys[w]} n={len(evs)} entries=" +
          " ".join(f"{x['date']}:{syms[x['j']]}:r10={x['r']:+.4f}" for x in evs))
    # daily contribution decomposition of Wlog[w] (Cmat rows sum to Wlog)
    nz = np.where(np.abs(Cmat[w]) > 0)[0]
    print(f"5588 CAND {tag} {keys[w]} Wlog_daily_contrib " +
          " ".join(f"{days[d]}:{Cmat[w][d]:+.4f}(alpha={alpha[w][d]:.2f})" for d in nz) +
          f" sum={Cmat[w].sum():+.6f}")
for a, b, nm in ((i4, s_idx, "rank4_pair_weeks"), (s_idx, i3 + lag, "rank3_pair_weeks"),
                 (i4, i3 + lag, "outer_weeks_rank4earlier_vs_rank3later")):
    sa = _Ctr(x["j"] for x in wk[keys[a]]); sb = _Ctr(x["j"] for x in wk[keys[b]])
    ov_days = float(np.sum((alpha[a] * len(wk[keys[a]])) * (alpha[b] * len(wk[keys[b]]))) /
                    (len(wk[keys[a]]) * len(wk[keys[b]])))
    print(f"5588 OVERLAP {nm} {keys[a]}->{keys[b]} index_gap={b-a} monday_gap_weeks={(mondays[b]-mondays[a]).days//7} "
          f"same_stock_crosspair_share={sum(sa[j]*sb[j] for j in sa.keys() & sb.keys())/(len(wk[keys[a]])*len(wk[keys[b]])):.4f} "
          f"distinct_shared_stocks={len(sa.keys() & sb.keys())} avg_shared_hold_days_per_crosspair={ov_days:.3f} "
          f"alpha_inner={float(np.sum(alpha[a]*alpha[b])):.6f} idio_inner={idio_inner(a, b):.6f}")

def pair_line(rnk, i):
    print(f"5588 PAIR rank{rnk} {keys[i]}({mondays[i]})->{keys[i+lag]}({mondays[i+lag]}) ym_e={ym_e[i]//100}-{ym_e[i]%100:02d} "
          f"quad={quad_of(i)} share_resid={prod[i]/resid:+.4f} share_top6={prod[i]/prod[m_top6].sum():+.4f} "
          f"share_top4={prod[i]/prod[top4_idx].sum():+.4f} share_orig={prod[i]/tot:+.4f} rho_c={prod[i]/den:+.4f} "
          f"prod={prod[i]:+.6f} xc_e={xc[i]:+.6f} xc_l={xc[i+lag]:+.6f} W_e={Wlog[i]:+.4f} W_l={Wlog[i+lag]:+.4f} "
          f"cnt_e={int(nwk[i])} cnt_l={int(nwk[i+lag])} " +
          " ".join(f"{k}={cp[k][i]/resid:+.4f}(within_pair={cp[k][i]/prod[i]:+.4f})" for k in ("MM", "II", "MI", "IM")))
    _other = xc[i+lag] if i == i3 else (xc[i] if i == i4 else float("nan"))
    print(f"5588 PAIR rank{rnk} factor xc_shared={xc[s_idx] if i in (i3, i4) else float('nan'):+.6f} xc_other={_other:+.6f} "
          f"abs_ratio_shared_over_other={abs(xc[s_idx])/abs(_other) if i in (i3, i4) else float('nan'):.4f} "
          f"Mc_e={Mc[i]:+.6f} Ic_e={Ic[i]:+.6f} Mc_l={Mc[i+lag]:+.6f} Ic_l={Ic[i+lag]:+.6f} "
          f"comp_sum_check={sum(cp[k][i] for k in ('MM','II','MI','IM')) - prod[i]:+.2e}")
print("5588 -- rank3 / rank4 per-pair --")
pair_line(3, i3); pair_line(4, i4)
pair_line(1, int(top4_idx[0])); pair_line(2, int(top4_idx[1]))

both = np.array([i3, i4])
print(f"5588 BOTH rank3+rank4 pairs=2 distinct_weeks=3 slots=4 share_resid={prod[both].sum()/resid:+.4f} "
      f"share_top6={prod[both].sum()/prod[m_top6].sum():+.4f} share_top4={prod[both].sum()/prod[top4_idx].sum():+.4f} "
      f"share_orig={prod[both].sum()/tot:+.4f} rho_c={prod[both].sum()/den:+.4f} prod_sum={prod[both].sum():+.6f} "
      f"rank3_within_both={prod[i3]/prod[both].sum():.4f} rank4_within_both={prod[i4]/prod[both].sum():.4f}")
print(f"5588 BOTH comp_share_resid " +
      " ".join(f"{k}={cp[k][both].sum()/resid:+.4f}(within_both={cp[k][both].sum()/prod[both].sum():+.4f})" for k in ("MM", "II", "MI", "IM")))
# algebra: prod3+prod4 = xc_s*(xc_outer_later + xc_outer_earlier)
_outer_sum = xc[i3 + lag] + xc[i4]
print(f"5588 ALGEBRA prod3+prod4={prod[both].sum():+.6f} xc_shared*(xc_rank3later+xc_rank4earlier)="
      f"{xc[s_idx]*_outer_sum:+.6f} xc_shared={xc[s_idx]:+.6f} outer_xc_sum={_outer_sum:+.6f} "
      f"outer_xc_rank4earlier={xc[i4]:+.6f} outer_xc_rank3later={xc[i3+lag]:+.6f} "
      f"deriv_dBoth_dXcShared={_outer_sum:+.6f} per_+0.01_xc_shared_share_resid_change={0.01*_outer_sum/resid:+.4f}")
# hypothetical merged outer pair (NOT a lag2 pair; index gap shown, descriptive only)
print(f"5588 MERGED-OUTER hypothetical xc_rank4earlier*xc_rank3later={xc[i4]*xc[i3+lag]:+.6f} "
      f"share_resid_equiv={xc[i4]*xc[i3+lag]/resid:+.4f} index_gap={(i3+lag)-i4} "
      f"ratio_both_over_merged={prod[both].sum()/(xc[i4]*xc[i3+lag]):.4f} NOTE not a lag2 pair, not comparable as an estimator")

# every lag2 pair touching the shared week, in each universe
touch_all = [i for i in range(len(prod)) if i == s_idx or i + lag == s_idx]
touch_resid = [i for i in touch_all if keep[i]]
touch_27 = [i for i in touch_all if i in set(ranked_idx.tolist())]
print(f"5588 TOUCH shared_week lag2_pairs_touching_all={[(keys[i], keys[i+lag]) for i in touch_all]} "
      f"in_resid={len(touch_resid)} in_top6_27={len(touch_27)} in_top4={sum(1 for i in touch_all if i in set(top4_idx.tolist()))}")
# context: combined touching-pair share for every week (residual pairs only), rank of shared week
touch_share = {}
for w in range(len(keys)):
    ii = [i for i in (w, w - lag) if 0 <= i < len(prod) and keep[i]]
    if ii: touch_share[w] = float(prod[ii].sum() / resid)
_ranked_touch = sorted(touch_share.items(), key=lambda kv: -kv[1])
_s_rank = [w for w, _ in _ranked_touch].index(s_idx) + 1
print(f"5588 TOUCH-CONTEXT weeks_with_resid_touching_pairs={len(_ranked_touch)} shared_week_combined_share_resid={touch_share[s_idx]:+.4f} "
      f"rank_desc={_s_rank}/{len(_ranked_touch)} top5=" +
      " ".join(f"{keys[w]}:{v:+.4f}" for w, v in _ranked_touch[:5]))
# same within the 27 top6 pairs only
touch27 = {}
for w in set(slots27):
    ii = [int(i) for i in ranked_idx if i == w or i + lag == w]
    touch27[w] = float(prod[ii].sum() / resid)
_r27 = sorted(touch27.items(), key=lambda kv: -kv[1])
print(f"5588 TOUCH27 distinct_weeks={len(_r27)} shared_week_combined_share_resid={touch27[s_idx]:+.4f} "
      f"rank_desc={[w for w,_ in _r27].index(s_idx)+1}/{len(_r27)} top5=" +
      " ".join(f"{keys[w]}:{v:+.4f}" for w, v in _r27[:5]) +
      f" weeks_touching_2pairs_in27={sum(1 for w in touch27 if sum(1 for i in ranked_idx if i==w or i+lag==w)==2)}")

# --- dedup contrasts (original denominators fixed; descriptive arithmetic only) ---
def dedup_line(nm, weights):
    # weights: dict pair-index -> weight applied to that pair's prod in residual numerator
    num = resid - sum((1.0 - wgt) * prod[i] for i, wgt in weights.items())
    top4_num = prod[top4_idx].sum() - sum((1.0 - wgt) * prod[i] for i, wgt in weights.items() if i in set(top4_idx.tolist()))
    top6_num = prod[m_top6].sum() - sum((1.0 - wgt) * prod[i] for i, wgt in weights.items() if i in set(ranked_idx.tolist()))
    print(f"5588 DEDUP {nm} resid_num_share_of_orig_resid={num/resid:+.4f} rho_pairdel_origden={num/den:+.4f} "
          f"top4_share_of_orig_resid={top4_num/resid:+.4f} top6_share_of_orig_resid={top6_num/resid:+.4f} "
          f"rank34_share_of_orig_resid={(weights.get(i3,1.0)*prod[i3]+weights.get(i4,1.0)*prod[i4])/resid:+.4f}")
dedup_line("baseline_no_dedup", {})
dedup_line("drop_rank3_only_keep_rank4", {i3: 0.0})
dedup_line("drop_rank4_only_keep_rank3", {i4: 0.0})
dedup_line("drop_both_leave_shared_week_out", {i3: 0.0, i4: 0.0})
dedup_line("half_weight_both_shared_pairs", {i3: 0.5, i4: 0.5})
dedup_line("count_shared_once_via_rank3_only_equals_drop_rank4", {i4: 0.0})
dedup_line("count_shared_once_via_rank4_only_equals_drop_rank3", {i3: 0.0})
# kept-pair counts for the drop variants
for nm, drop in (("drop_rank3", [i3]), ("drop_rank4", [i4]), ("drop_both", [i3, i4])):
    m = keep.copy(); m[drop] = False
    m27 = [int(i) for i in ranked_idx if i not in drop]
    print(f"5588 DEDUP-COUNT {nm} resid_kept_pairs={int(m.sum())}/258 top6_kept_pairs={len(m27)}/27 "
          f"top4_kept_pairs={sum(1 for i in top4_idx if int(i) not in drop)}/4 rho_pairdel_origden={prod[m].sum()/den:+.4f} "
          f"share_resid_kept={prod[m].sum()/resid:+.4f}")
# xc_s set to 0 (= mean) is numerator-identical to drop-both; show explicitly
print(f"5588 DEDUP xc_shared_set_to_0 both_prods_become_0 resid_share_kept={(resid-prod[both].sum())/resid:+.4f} "
      f"rho={(resid-prod[both].sum())/den:+.4f} identical_to_drop_both_numerator=1")
# effective counts: pairs vs distinct weeks, HHI of top4 with/without half-weighting shared pairs
for nm, wts in (("top4_baseline", {int(i): 1.0 for i in top4_idx}),
                ("top4_halfweight_rank34", {int(top4_idx[0]): 1.0, int(top4_idx[1]): 1.0, i3: 0.5, i4: 0.5}),
                ("top4_drop_rank4", {int(top4_idx[0]): 1.0, int(top4_idx[1]): 1.0, i3: 1.0}),
                ("top4_drop_rank3", {int(top4_idx[0]): 1.0, int(top4_idx[1]): 1.0, i4: 1.0})):
    vals = np.array([wts[i] * prod[i] for i in wts]); w = vals / vals.sum()
    print(f"5588 EFF {nm} pairs_counted={len(wts)} weighted_share_resid={vals.sum()/resid:+.4f} "
          f"HHI_within={np.sum(w**2):.4f} eff_pairs={1/np.sum(w**2):.2f}")
print("NOTE audit only; rank3/rank4/shared week selected ex-post from 5583 top4, dedup/half-weight/leave-week-out "
      "are descriptive arithmetic with original denominators, not a filter/estimator; formal_pass=0")
print("DONE 5588")

print("\n== 5593: shared week (2022,3) single candidate sz002923 daily / M-I / slot-seed composition audit (cont. 5588) ==")
# Audit only. Definitions inherited verbatim from 5588 engine:
#   ew[d]  = equal-weight mean daily log return LR=log1p(Rc) over base=main&traded&~bad
#            stocks that day (Rc zeroes |R|>25% days); this is the "market" leg.
#   M[w]   = sum_d alpha[w,d]*ew[d];  I[w] = Wlog[w]-M[w]  (residual/idiosyncratic leg,
#            NOT beta-adjusted). For this n=1 week alpha=1 on the 10 holding days, so
#            M = sum of ew over holding days, I = sum of (LR_stock - ew) over holding days.
#   Entry = close of entry day t (signal = mask[t-1]); scheduled exit = close of t+10,
#            deferred in run62 only if exit day is suspended (not traded) or dnS-sealed.
#   luS/dnS = traded & R>=+9.5% & close at high / R<=-9.5% & close at low (engine proxy).
# No filter, no threshold, no freeze change, formal_pass=0.
ev5593 = wk[(2022, 3)]
assert len(ev5593) == 1
x5593 = ev5593[0]; j5593 = int(x5593["j"]); en5593 = int(x5593["en"]); ex5593 = int(x5593["ex"])
sig5593 = en5593 - 1
assert syms[j5593] == "sz002923" and days[en5593] == "2022-01-18" and ex5593 == en5593 + 10
# --- asserts reproducing 5588 key numbers ---
assert len(cand62) == 6258 and abs(med62 - 2.7307) < 5e-4
assert abs(Wlog[s_idx] - (-0.1719)) < 5e-4 and int(nwk[s_idx]) == 1 and keys[s_idx] == (2022, 3)
assert abs(x5593["r"] - (-0.1579)) < 5e-4, x5593["r"]
assert abs(M[s_idx] - (-0.0536)) < 5e-4 and abs(I[s_idx] - (-0.1183)) < 5e-4
assert abs(Wk[s_idx] - (-0.1629)) < 5e-4 and abs(resid / den - 0.0686) < 5e-4
assert abs(prod[i3] / resid - 0.1018) < 5e-4 and abs(prod[i4] / resid - 0.0830) < 5e-4
print(f"-- 5593 REPRO week=(2022,3)({mondays[s_idx]}) Wlog={Wlog[s_idx]:+.6f} cnt=1 cand={syms[j5593]} "
      f"entry={days[en5593]} r10={x5593['r']:+.6f} M={M[s_idx]:+.6f} I={I[s_idx]:+.6f} "
      f"Wk_simple_net05={Wk[s_idx]:+.6f} resid_rho={resid/den:+.4f} "
      f"rank3_share_resid={prod[i3]/resid:+.4f} rank4_share_resid={prod[i4]/resid:+.4f}")

# --- signal / entry identity and gate state ---
print(f"5593 IDENT sym={syms[j5593]} j={j5593} signal_day={days[sig5593]} entry_day={days[en5593]} "
      f"scheduled_exit_day={days[ex5593]} hold_trading_days={ex5593-en5593} "
      f"calendar_days_entry_to_exit={(dt.date.fromisoformat(days[ex5593])-dt.date.fromisoformat(days[en5593])).days}")
print(f"5593 GATE mask_signal={bool(mask[sig5593, j5593])} elig62_signal={bool(elig62[sig5593, j5593])} "
      f"elig62_entry={bool(elig62[en5593, j5593])} traded_entry={bool(traded[en5593, j5593])} "
      f"luS_entry={bool(luS[en5593, j5593])} dnS_entry={bool(dnS[en5593, j5593])} isST_signal={bool(isST[sig5593, j5593])} "
      f"isST_entry={bool(isST[en5593, j5593])} mask_count_signal_day={int(mask[sig5593].sum())} burst_gate_le20={bool(mask[sig5593].sum() <= 20)} "
      f"cand_v_entry_day={[syms[i] for i in cand_v.get(en5593, [])]} cand_v_entry_n={len(cand_v.get(en5593, []))}")
print(f"5593 SIGNAL-FEAT close_signal={C[sig5593, j5593]:.4f} close_entry={C[en5593, j5593]:.4f} "
      f"r20_signal={r20[sig5593, j5593]:+.6f} amt20_signal={amt20[sig5593, j5593]:.1f} off60_signal={off60[sig5593, j5593]:+.6f} "
      f"nhist_signal={int(nhist[sig5593, j5593])} bad60_signal={int(bad60[sig5593, j5593])} "
      f"entry_day_R={R[en5593, j5593]:+.6f} entry_day_V={V[en5593, j5593]:.0f}")
# same-stock candidate occurrences in a +-30 trading-day window (context for held-exclusion)
_occ = [(days[t], t - en5593) for t, jj in cand62 if jj == j5593 and abs(t - en5593) <= 30]
print(f"5593 SAME-STOCK cand occurrences within +-30 trading days of entry: {_occ} total_cand_occurrences_all_sample="
      f"{sum(1 for t, jj in cand62 if jj == j5593)}")

# --- daily table: signal, entry, holding days 1..10 ---
print("5593 DAILY tag date O H L C V R_simple LR_log ew_market idio_LR_minus_ew cum_log_vs_entry cum_simple_vs_entry(P) "
      "cum_simple_vs_entry(C) traded luS dnS isST bad_absR_gt25 alpha_week Cmat_contrib")
_cum_log = 0.0
for tag, t in [("signal", sig5593), ("entry", en5593)] + [(f"hold{t-en5593}", t) for t in range(en5593 + 1, ex5593 + 1)]:
    if t > en5593: _cum_log += LR[t, j5593]
    print(f"5593 {tag} {days[t]} O={O[t, j5593]:.4f} H={H[t, j5593]:.4f} L={L[t, j5593]:.4f} C={C[t, j5593]:.4f} "
          f"V={V[t, j5593]:.0f} R={R[t, j5593]:+.6f} LR={LR[t, j5593]:+.6f} ew={ew[t]:+.6f} idio={LR[t, j5593]-ew[t]:+.6f} "
          f"cum_log={_cum_log if t >= en5593 else float('nan'):+.6f} "
          f"cum_simple_P={P[t, j5593]/P[en5593, j5593]-1:+.6f} cum_simple_C={C[t, j5593]/C[en5593, j5593]-1:+.6f} "
          f"traded={bool(traded[t, j5593])} luS={bool(luS[t, j5593])} dnS={bool(dnS[t, j5593])} "
          f"isST={bool(isST[t, j5593])} bad={bool(bad[t, j5593])} alpha={alpha[s_idx, t]:.2f} Cmat={Cmat[s_idx, t]:+.6f}")
_hold = list(range(en5593 + 1, ex5593 + 1))
print(f"5593 HOLD-SUMMARY days={len(_hold)} suspended_days={sum(1 for t in _hold if not traded[t, j5593])} "
      f"luS_days={sum(1 for t in _hold if luS[t, j5593])} dnS_days={sum(1 for t in _hold if dnS[t, j5593])} "
      f"isST_days={sum(1 for t in _hold if isST[t, j5593])} bad_days={sum(1 for t in _hold if bad[t, j5593])} "
      f"down_days={sum(1 for t in _hold if LR[t, j5593] < 0)} up_days={sum(1 for t in _hold if LR[t, j5593] > 0)} "
      f"worst_day={days[min(_hold, key=lambda t: LR[t, j5593])]}:{min(LR[t, j5593] for t in _hold):+.6f} "
      f"best_day={days[max(_hold, key=lambda t: LR[t, j5593])]}:{max(LR[t, j5593] for t in _hold):+.6f} "
      f"first5_log={sum(LR[t, j5593] for t in _hold[:5]):+.6f} last5_log={sum(LR[t, j5593] for t in _hold[5:]):+.6f} "
      f"min_cum_simple_P={min(P[t, j5593]/P[en5593, j5593]-1 for t in _hold):+.6f} "
      f"min_cum_day={days[min(_hold, key=lambda t: P[t, j5593])]}")
# calendar gap inside holding window (holiday), purely from panel dates
_gaps = [(days[_hold[k]], days[_hold[k+1]], (dt.date.fromisoformat(days[_hold[k+1]]) - dt.date.fromisoformat(days[_hold[k]])).days)
         for k in range(len(_hold) - 1)]
print(f"5593 CALENDAR-GAPS " + " ".join(f"{a}->{b}:{g}d" for a, b, g in _gaps if g > 3) +
      f" max_gap_days={max(g for _, _, g in _gaps)}")

# --- exit and three-tier cost (engine arithmetic: net = gross r - cost) ---
_r_gross = float(P[ex5593, j5593] / P[en5593, j5593] - 1)
print(f"5593 EXIT scheduled={days[ex5593]} close_exit={C[ex5593, j5593]:.4f} close_entry={C[en5593, j5593]:.4f} "
      f"traded_exit={bool(traded[ex5593, j5593])} dnS_exit={bool(dnS[ex5593, j5593])} luS_exit={bool(luS[ex5593, j5593])} "
      f"isST_exit={bool(isST[ex5593, j5593])} deferral_triggered={bool(not (traded[ex5593, j5593] and not dnS[ex5593, j5593]))} "
      f"gross_r_P={_r_gross:+.6f} gross_r_C={C[ex5593, j5593]/C[en5593, j5593]-1:+.6f} log_r={float(np.sum(LR[en5593+1:ex5593+1, j5593])):+.6f} "
      f"exp_log_minus1={float(np.exp(np.sum(LR[en5593+1:ex5593+1, j5593]))-1):+.6f}")
for _c in (0.0025, 0.005, 0.01):
    print(f"5593 COST cost={_c:.4f} net_r={_r_gross-_c:+.6f} net_factor={1+_r_gross-_c:.6f}")
print(f"5593 COST-CHECK Wk_simple(=r-0.005, n=1)={Wk[s_idx]:+.6f} diff_vs_net05={Wk[s_idx]-(_r_gross-0.005):+.2e}")

# --- M / I decomposition, daily and holding-period ---
_M_daily = [float(ew[t]) for t in _hold]; _I_daily = [float(LR[t, j5593] - ew[t]) for t in _hold]
print(f"5593 MI-DEF ew=equal-weight mean LR over main&traded&~bad that day; M=sum ew over 10 hold days; "
      f"I=sum (LR_stock-ew) over 10 hold days; Wlog=M+I (residual leg, not beta-adjusted)")
print(f"5593 MI-TOTAL M={sum(_M_daily):+.6f} I={sum(_I_daily):+.6f} M+I={sum(_M_daily)+sum(_I_daily):+.6f} Wlog={Wlog[s_idx]:+.6f} "
      f"check_diff={sum(_M_daily)+sum(_I_daily)-Wlog[s_idx]:+.2e} M_share_of_W={M[s_idx]/Wlog[s_idx]:+.4f} I_share_of_W={I[s_idx]/Wlog[s_idx]:+.4f} "
      f"Mc={Mc[s_idx]:+.6f} Ic={Ic[s_idx]:+.6f} xc={xc[s_idx]:+.6f} mean_M_allweeks={M.mean():+.6f} mean_I_allweeks={I.mean():+.6f}")
_cumM = _cumI = 0.0
for k, t in enumerate(_hold, 1):
    _cumM += _M_daily[k-1]; _cumI += _I_daily[k-1]
    print(f"5593 MI-DAILY hold{k} {days[t]} LR={LR[t, j5593]:+.6f} ew_M={_M_daily[k-1]:+.6f} idio_I={_I_daily[k-1]:+.6f} "
          f"cum_M={_cumM:+.6f} cum_I={_cumI:+.6f} cum_W={_cumM+_cumI:+.6f} base_n_market={int(base[t].sum())}")
print(f"5593 MI-SPLIT first5 M={sum(_M_daily[:5]):+.6f} I={sum(_I_daily[:5]):+.6f} | last5 M={sum(_M_daily[5:]):+.6f} I={sum(_I_daily[5:]):+.6f} | "
      f"neg_I_days={sum(1 for v in _I_daily if v < 0)}/10 neg_M_days={sum(1 for v in _M_daily if v < 0)}/10 "
      f"worst_I_day={days[_hold[int(np.argmin(_I_daily))]]}:{min(_I_daily):+.6f} worst_M_day={days[_hold[int(np.argmin(_M_daily))]]}:{min(_M_daily):+.6f}")

# --- how the single candidate constitutes the week Wlog ---
print(f"5593 WEEK-COMPOSITION n_cand={int(nwk[s_idx])} weight_of_this_cand={1.0/int(nwk[s_idx]):.4f} "
      f"alpha_hold_days={[float(alpha[s_idx, t]) for t in _hold]} alpha_nonhold_max="
      f"{float(np.max(np.delete(alpha[s_idx], _hold))):.4f} Cmat_row_sum={Cmat[s_idx].sum():+.6f} "
      f"Wlog={Wlog[s_idx]:+.6f} diff={Cmat[s_idx].sum()-Wlog[s_idx]:+.2e} "
      f"cand_log_r={float(np.sum(LR[en5593+1:ex5593+1, j5593])):+.6f} W_rank_asc={int((Wlog < Wlog[s_idx]).sum())+1}/278 "
      f"absxc_rank_desc={int((np.abs(xc) > np.abs(xc[s_idx])).sum())+1}/278 xc2_share_den={xc[s_idx]**2/den:.4f} "
      f"weeks_with_n1_all={int((nwk == 1).sum())}/278 weeks_with_n_le2={int((nwk <= 2).sum())}/278 "
      f"median_nwk={np.median(nwk):.0f} mean_nwk={nwk.mean():.2f}")
print(f"5593 WEEK-COMPOSITION note: no equal-weight dilution - Wlog, Wk, M, I of (2022,3) are exactly this one "
      f"candidate's 10-day quantities; the two lag2 pair products touching it are xc_shared*xc_other "
      f"(rank3 {prod[i3]:+.6f}, rank4 {prod[i4]:+.6f}, see 5588)")

# --- 30-seed slot occupancy: instrumented replica of run62 (frozen logic copied, recording added) ---
def run62_instr(seed, cost=COST):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0 / K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    entries = []; open_rec = {}; decision = None
    for t in range(s, e + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                rr = P[t, i] / P[ent[j], i] - 1
                cap[j] *= (1 + rr - cost)
                hold[j] = -1
                _rec = open_rec.pop(j); _rec["r"] = float(rr); _rec["exit_t"] = int(t); _rec["cap_after"] = float(cap[j])
        if t == en5593:
            decision = dict(free_slots=[j for j in range(K) if hold[j] < 0],
                            held=[int(h) for h in hold if h >= 0],
                            held_syms=[syms[h] for h in hold if h >= 0],
                            target_already_held=bool(j5593 in set(h for h in hold if h >= 0)),
                            cand=[int(i) for i in cand_v.get(t, [])])
        if t < e and t in cand_v:
            free = [j for j in range(K) if hold[j] < 0]; held = set(h for h in hold if h >= 0)
            cl = [i for i in cand_v[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
                    rec = dict(en=int(t), i=int(i), date=days[t], r=np.nan, yr=int(yrs[t]),
                               slot=int(j), cap_at_entry=float(cap[j]))
                    entries.append(rec); open_rec[j] = rec
    term = float(cap.sum() + sum(cap[j] * (P[e, hold[j]] / P[ent[j], hold[j]] - 1)
                                 for j in range(K) if hold[j] >= 0))
    return term, entries, decision

_bought = []; _notbought = []; _caps = []; _contribs = []; _cshares = []; _slots = []
for sd_ in range(30):
    _term, _entries, _dec = run62_instr(sd_)
    assert abs(_term - runs62[sd_]["terminal"]) < 1e-9, (sd_, _term, runs62[sd_]["terminal"])
    assert len(_entries) == len(runs62[sd_]["trades"])
    _hit = [r for r in _entries if r["en"] == en5593 and r["i"] == j5593]
    assert len(_hit) <= 1
    if _hit:
        _r = _hit[0]
        _bought.append(sd_); _caps.append(_r["cap_at_entry"]); _slots.append(_r["slot"])
        _contribs.append(_r["cap_at_entry"] * (_r["r"] - 0.005))
        _cshares.append(_r["cap_at_entry"] * (_r["r"] - 0.005) / _term)
        print(f"5593 SEED seed={sd_} BOUGHT slot={_r['slot']} cap_at_entry={_r['cap_at_entry']:.6f} "
              f"exit={days[_r['exit_t']]} exit_delay_trading_days={_r['exit_t']-ex5593} r={_r['r']:+.6f} "
              f"net05={_r['r']-0.005:+.6f} cap_after={_r['cap_after']:.6f} "
              f"slot_pnl_contrib_to_terminal={_r['cap_at_entry']*(_r['r']-0.005):+.6f} "
              f"contrib_share_of_seed_terminal={_r['cap_at_entry']*(_r['r']-0.005)/_term:+.6f} "
              f"free_slots_at_decision={len(_dec['free_slots'])} held_at_decision={_dec['held_syms']}")
    else:
        _reason = ("already_held" if _dec["target_already_held"]
                   else ("no_free_slot" if not _dec["free_slots"] else "not_picked_UNEXPECTED_single_cand"))
        _notbought.append((sd_, _reason, len(_dec["free_slots"])))
        print(f"5593 SEED seed={sd_} NOT_BOUGHT reason={_reason} free_slots_at_decision={len(_dec['free_slots'])} "
              f"held_at_decision={_dec['held_syms']} target_already_held={_dec['target_already_held']}")
assert all(r != "not_picked_UNEXPECTED_single_cand" for _, r, _ in _notbought)
print(f"5593 SEED-SUMMARY bought_seeds={_bought} bought={len(_bought)}/30 not_bought={30-len(_bought)}/30 "
      f"not_bought_reasons={Counter(r for _, r, _ in _notbought)} "
      f"free_slots_at_decision_distribution={Counter(len(run62_instr(sd_)[2]['free_slots']) for sd_ in range(30))} "
      f"NOTE single candidate that day: bought iff a slot was free and sz002923 not already held; no RNG choice involved")
# cross-check against the original (uninstrumented) runs62 trade lists
_orig_hits = sum(1 for sd_ in range(30)
                 for r in runs62[sd_]["trades"] if r["en"] == en5593 and r["i"] == j5593)
print(f"5593 SEED-CHECK orig_runs62_hits={_orig_hits} instrumented_hits={len(_bought)} match={_orig_hits == len(_bought)} "
      f"pooled_trades={pooled62} median_terminal={med62:.4f}")
if _caps:
    print(f"5593 SEED-AGG slots_used={Counter(_slots)} cap_at_entry med={np.median(_caps):.6f} "
          f"min={min(_caps):.6f} max={max(_caps):.6f} slot_pnl_contrib med={np.median(_contribs):+.6f} "
          f"min={min(_contribs):+.6f} max={max(_contribs):+.6f} contrib_share_of_terminal med={np.median(_cshares):+.6f} "
          f"min={min(_cshares):+.6f} max={max(_cshares):+.6f} occupancy_trading_days={ex5593-en5593} "
          f"exit_all_on_schedule={len(_bought)}/30")
print("NOTE audit only; single candidate selected ex-post via 5588 shared week, no filter/threshold/freeze change; formal_pass=0")
print("DONE 5593")
