#!/usr/bin/env python3
"5558 62 lag2/lag3 out-of-window persistence source + N_eff sensitivity audit (cont. 5553). Audit only, formal_pass=0. Builders/weekly verbatim from 5553."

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

print("\n== source 2: daily autocovariance attribution (empirical gamma_m / gamma_e vs iid mech) ==")
ewc=ew[s:e+1]-ew[s:e+1].mean()
gamma_m=np.array([np.mean(ewc[:len(ewc)-h]*ewc[h:]) if h else np.mean(ewc**2) for h in range(21)])
print("daily EW market autocorr lag1-15 "+" ".join(f"{gamma_m[h]/gamma_m[0]:+.4f}" for h in range(1,16)))
resid=np.where(base,LR-ew[:,None],0.0)
gamma_e=[]
for h in range(21):
    a,b=resid[s:e+1-h],resid[s+h:e+1]; msk=base[s:e+1-h]&base[s+h:e+1]
    gamma_e.append(float(np.sum(a*b)/msk.sum()))
gamma_e=np.array(gamma_e)
print("daily pooled idio autocorr lag1-15 "+" ".join(f"{gamma_e[h]/gamma_e[0]:+.4f}" for h in range(1,16))+f" gamma_e0={gamma_e[0]:.6f} sig_e2={sig_e2:.6f}")
alpha_sp=[[(int(d),float(alpha[wi,d])) for d in np.where(alpha[wi]>0)[0]] for wi in range(n)]
qw_by_j=[]
for wi in range(n):
    dd=defaultdict(list)
    for (d,j),v in qw[wi].items(): dd[j].append((d,v))
    qw_by_j.append(dd)
var_obs=np.var(Wlog)  # ddof=0
for lag in (1,2,3,4):
    pred_m=pred_e=iid_m=iid_e=0.0
    for wi in range(n-lag):
        for d1,a1 in alpha_sp[wi]:
            for d2,a2 in alpha_sp[wi+lag]:
                h=d2-d1
                if abs(h)<=20: pred_m+=a1*a2*gamma_m[abs(h)]
                if h==0: iid_m+=a1*a2*sig_m2
        small,big=(qw_by_j[wi],qw_by_j[wi+lag]) if len(qw_by_j[wi])<len(qw_by_j[wi+lag]) else (qw_by_j[wi+lag],qw_by_j[wi])
        flip = small is qw_by_j[wi+lag]
        for j,lst in small.items():
            if j not in big: continue
            for d1,v1 in lst:
                for d2,v2 in big[j]:
                    da,db=(d2,d1) if flip else (d1,d2); h=db-da
                    if abs(h)<=20: pred_e+=v1*v2*gamma_e[abs(h)]
                    if h==0: iid_e+=v1*v2*sig_e2
    pred_m/=(n-lag); pred_e/=(n-lag); iid_m/=(n-lag); iid_e/=(n-lag)
    obs_cov=rho(Wlog,lag)*var_obs
    print(f"lag{lag} obs_rho={rho(Wlog,lag):+.4f} pred_rho[gamma_m+gamma_e]/var_obs={(pred_m+pred_e)/var_obs:+.4f} (market {pred_m/var_obs:+.4f} vs iid {iid_m/var_obs:+.4f}; samestock-idio {pred_e/var_obs:+.4f} vs iid {iid_e/var_obs:+.4f}) remainder_crossstock_state={(obs_cov-pred_m-pred_e)/var_obs:+.4f}")

print("\n== source 3: composition / state proxies ==")
print(f"candidate-count weekly rho1-4 "+" ".join(f"{rho(nwk.astype(float),k):+.4f}" for k in range(1,5))+f" corr(count,Wlog)={np.corrcoef(nwk,Wlog)[0,1]:+.4f}")
for nm,x in (("Wlog resid on count",Wlog-np.polyval(np.polyfit(nwk,Wlog,1),nwk)),
             ("|Wlog|",np.abs(Wlog)),("Wlog^2",Wlog**2),("|I|",np.abs(I))):
    print(f"{nm} rho1-4 "+" ".join(f"{rho(x,k):+.4f}" for k in range(1,5)))

print("\n== source 4: concentration of lag2/lag3 numerator (pair products, Wlog) ==")
xc=Wlog-Wlog.mean(); den=float(np.sum(xc**2)); years=np.array([k[0] for k in keys])
for lag in (2,3):
    prod=xc[lag:]*xc[:-lag]; tot=prod.sum(); order=np.argsort(-prod)
    print(f"lag{lag} pairs={len(prod)} pos_share={(prod>0).mean():.4f} top5_share={prod[order[:5]].sum()/tot:.4f} top10_share={prod[order[:10]].sum()/tot:.4f} top20_share={prod[order[:20]].sum()/tot:.4f} pairdel_rho_ex_top5={(tot-prod[order[:5]].sum())/den:+.4f} ex_top10={(tot-prod[order[:10]].sum())/den:+.4f}")
    print(f"lag{lag} top5 earlier-weeks "+" ".join(f"{keys[i]}:{prod[i]/tot:+.3f}" for i in order[:5]))
    for y in sorted(set(years.tolist())):
        msk=years[:-lag]==y
        print(f"lag{lag} year{y} pairs={msk.sum()} numerator_share={prod[msk].sum()/tot:+.4f} rho_contrib={prod[msk].sum()/den:+.4f}")
    for y in sorted(set(years.tolist())):
        msk=(years[:-lag]!=y)&(years[lag:]!=y)
        print(f"lag{lag} leave-year{y}-out pairdel_rho={prod[msk].sum()/den:+.4f} pairs={msk.sum()}")
    h1=rho(Wlog[:139],lag); h2=rho(Wlog[139:],lag)
    print(f"lag{lag} halves rho first139={h1:+.4f} second139={h2:+.4f}")
    # conditioning
    cnt=nwk[:-lag].astype(float); qs=np.quantile(cnt,[1/3,2/3])
    vol=np.array([np.std(ew[max(s,int(np.mean([x['en'] for x in wk[keys[wi]]]))-20):int(np.mean([x['en'] for x in wk[keys[wi]]]))]) for wi in range(n-lag)])
    vq=np.quantile(vol,[1/3,2/3])
    groups=[("earlierW>0",xc[:-lag]>0),("earlierW<=0",xc[:-lag]<=0),
            ("count_lo",cnt<=qs[0]),("count_mid",(cnt>qs[0])&(cnt<=qs[1])),("count_hi",cnt>qs[1]),
            ("priorvol_lo",vol<=vq[0]),("priorvol_mid",(vol>vq[0])&(vol<=vq[1])),("priorvol_hi",vol>vq[1])]
    for nm,msk in groups:
        print(f"lag{lag} cond {nm} n={msk.sum()} rho_contrib={prod[msk].sum()/den:+.4f} mean_prod/var={prod[msk].mean()/var_obs:+.4f}")

print("\n== N_eff sensitivity ==")
t_ord=Wk.mean()/(Wk.std(ddof=1)/np.sqrt(n))
print(f"t_ordinary={t_ord:+.4f} implied t at N_eff: t_ord*sqrt(N_eff/n)")
for L in (1,2,3,4,6,8,12,16):
    print(f"L={L} Bartlett N_eff={neff_bartlett(rW,L):.1f} rho-sum N_eff={neff_rhosum(rW,L):.1f}")
scen={"base":rW[:],
      "lag23->mech":rW[:2]+[mech_rho[2],mech_rho[3]]+rW[4:],
      "lag23->0":[rW[0],0.0,0.0]+rW[3:],
      "lag123->mech":[mech_rho[1],mech_rho[2],mech_rho[3]]+rW[3:],
      "lag1234->mech_only_rest0":[mech_rho[1],mech_rho[2],mech_rho[3],mech_rho[4]]+[0.0]*8}
# fix lag23 scenarios: rW index0=lag1
scen["lag23->mech"]=[rW[0],mech_rho[2],mech_rho[3]]+rW[3:]
for nm,r in scen.items():
    print(f"scen {nm} Bartlett4={neff_bartlett(r,4):.1f} Bartlett8={neff_bartlett(r,8):.1f} rhosum4={neff_rhosum(r,4):.1f} rhosum8={neff_rhosum(r,8):.1f} implied_t_B8={t_ord*np.sqrt(neff_bartlett(r,8)/n):+.4f}")
for nm,x in (("Wlog",Wlog),("winsor1/99",np.clip(Wk,*np.quantile(Wk,[0.01,0.99]))),
             ("winsor2.5/97.5",np.clip(Wk,*np.quantile(Wk,[0.025,0.975])))):
    r=rhos_of(x); print(f"series {nm} rho1-3 {r[0]:+.4f} {r[1]:+.4f} {r[2]:+.4f} NW4={neff_nw(x,4):.1f} NW8={neff_nw(x,8):.1f} Bartlett8={neff_bartlett(r,8):.1f}")
drop=np.argsort(-np.abs(Wk))[:5]; keep=np.array([i for i in range(n) if i not in set(drop.tolist())])
r=rhos_of(Wk[keep]); print(f"series drop_top5_absW (compressed,n={len(keep)}) rho1-3 {r[0]:+.4f} {r[1]:+.4f} {r[2]:+.4f} Bartlett8_on278scale={neff_bartlett(r,8):.1f}")
for nm,x in (("first139",Wk[:139]),("second139",Wk[139:])):
    r=rhos_of(x); print(f"half {nm} rho1-3 {r[0]:+.4f} {r[1]:+.4f} {r[2]:+.4f} Bartlett8_rate_Neff_per278={neff_bartlett(r,8):.1f}")
rng=np.random.default_rng(5558)
for bl in (1,4,8,13):
    R2=[];R3=[];NE=[];bad=0
    for it in range(2000):
        starts=rng.integers(0,n,int(np.ceil(n/bl)))
        idx=np.concatenate([(np.arange(st,st+bl)%n) for st in starts])[:n]
        x=Wk[idx]; r=rhos_of(x,8); R2.append(r[1]); R3.append(r[2])
        d=1+2*sum((1-k/9)*r[k-1] for k in range(1,9))
        if d<=0.05: bad+=1
        else: NE.append(n/d)
    print(f"blockboot bl={bl} rho2 med={np.median(R2):+.4f} p5={np.percentile(R2,5):+.4f} p95={np.percentile(R2,95):+.4f} | rho3 med={np.median(R3):+.4f} p5={np.percentile(R3,5):+.4f} p95={np.percentile(R3,95):+.4f} | N_effB8 med={np.median(NE):.1f} p5={np.percentile(NE,5):.1f} p95={np.percentile(NE,95):.1f} denom_le0.05_share={bad/2000:.4f}")

print("\n== source 1b: cross-term sign split (earlier market M vs later residual I (dominant IM term = I_later x M_earlier)) ==")
for lag in (2,3):
    Ic, Mc = I-I.mean(), M-M.mean(); den=np.sum((Wlog-Wlog.mean())**2)
    prod_im = Mc[:-lag]*Ic[lag:]
    for nm,msk in (("M_earlier>0",Mc[:-lag]>0),("M_earlier<=0",Mc[:-lag]<=0)):
        print(f"lag{lag} IM {nm} n={msk.sum()} rho_contrib={prod_im[msk].sum()/den:+.4f}")
    print(f"lag{lag} corr(I_t,M_t+lag)={np.corrcoef(I[:-lag],M[lag:])[0,1]:+.4f} corr(M_t,I_t+lag)={np.corrcoef(M[:-lag],I[lag:])[0,1]:+.4f} corr(I_t,Wlog_t+lag)={np.corrcoef(I[:-lag],Wlog[lag:])[0,1]:+.4f}")
print("NOTE audit only; no filter, no freeze change, formal_pass=0")
print("DONE 5558")
