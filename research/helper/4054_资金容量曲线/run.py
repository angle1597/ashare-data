#!/usr/bin/env python3
"""4054 资金容量曲线: 单票1/5/20万占入场日成交额比例+sqrt冲击估计(假设未核实).
机制: 冷门低成交额票容量决定成本假设(0.5%往返)是否可信; 只测容量不改规则.
先复现0.5%全期终值中位2.7307 assert, 取30种子入场笔成交额分布(AMT=C*V,元).
冲击模型(自设未核实): 单边impact=k*sqrt(单票金额/当日成交额), k=0.05/0.10/0.20三档全报;
往返≈入场单边+离场单边(离场用实际离场日成交额). 对照4003: 入场成交额中位2688.9万/容量约12.14万自设判据.
formal_pass=0 诊断项. 试验=3金额x3系数格, 描述性不挑档.
"""
import sys, os, time, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0=time.time(); W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV'); ISST=bs['isST'].astype(float).copy(); T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
print(f"DATA_KEYS cache={list(d.files)} bs={list(bs.files)}")
# ---------- 冷门引擎信号层 (4005/3071 verbatim) ----------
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
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())}")
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} share={len(burst_sig)/len(sig):.4f}")

# ---------- 组合引擎 (4005 verbatim, Hd=10) ----------
def cand_lists(s_, e_, keep=None):
    out = {}
    for t in range(s_, e_):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        if keep is not None: mm = mm & keep
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, Hd=10):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost, cap_ent[j]))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    return eq, trades

def stats(seeds, cost, s_, e_, cands, Pmat):
    terms, dds, ntr, all_tr = [], [], [], []
    for sd in seeds:
        eq, tr = run(sd, cost, s_, e_, cands, Pmat)
        terms.append(eq[-1]); ntr.append(len(tr)); all_tr += tr
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)), trades=all_tr)

seeds = list(range(30))
WINDOWS = [('FULL', '2021-01-04', '2026-11-30'),
           ('2021-23', '2021-01-04', '2023-12-31'),
           ('2024-26', '2024-01-01', '2026-11-30')]
win_idx = {}
for lab, a, b in WINDOWS:
    ss = days.index(next(x for x in days if x >= a))
    ee = max(i for i, x in enumerate(days) if x <= b)
    win_idx[lab] = (ss, ee)
    print(f"WINDOW {lab} {days[ss]}..{days[ee]} days={ee-ss+1}")


# ---------- 4054 容量曲线 ----------
cands=cand_lists(s,e)
st=stats(seeds,0.005,s,e,cands,P_coarse)
print(f"BASE med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd']:.4f} trades_med={st['ntr']:.0f} trades_pooled={len(st['trades'])}")
assert abs(st['med']-2.7307)<0.00005, "replica failed"
print("REPLICA_OK med=2.7307")
BS_AMT=bs['amt'].astype(float)  # yuan; V is in lots(100 shares), engine AMT=C*V is approx wan-yuan
def amt_at(t,i):
    a=BS_AMT[t,i]
    return a if np.isfinite(a) and a>0 else AMT[t,i]*100.0
ent_amt=np.array([amt_at(ent,i) for ent,_x,i,_r,_rn,_c in st['trades']],float)
exit_amt=np.array([amt_at(x,i) for _e,x,i,_r,_rn,_c in st['trades']],float)
print(f"AMT_SRC bs_amt yuan, fallback C*V*100; bs_missing_entry={int(sum(1 for ent,_x,i,_r,_rn,_c in st['trades'] if not(np.isfinite(BS_AMT[ent,i]) and BS_AMT[ent,i]>0)))}")
ok=(ent_amt>0)&(exit_amt>0)
print(f"AMT_OK n={int(ok.sum())}/{len(ent_amt)} zero_or_missing={int((~ok).sum())}")
ent_amt,exit_amt=ent_amt[ok],exit_amt[ok]
def q(a): return f"p10={np.percentile(a,10)/1e4:.1f} p25={np.percentile(a,25)/1e4:.1f} med={np.median(a)/1e4:.1f} p75={np.percentile(a,75)/1e4:.1f} p90={np.percentile(a,90)/1e4:.1f} p99={np.percentile(a,99)/1e4:.1f} min={a.min()/1e4:.1f} max={a.max()/1e4:.1f} (wan_yuan)"
print("ENTRY_AMT "+q(ent_amt))
print("EXIT_AMT "+q(exit_amt))
print("CHECK_4003 entry_med_wan=2688.9 (prior) vs above")
for amt_wan in (1,5,20):
    part=amt_wan*1e4/ent_amt  # fraction
    print(f"PART amt_wan={amt_wan} med_pct={np.median(part)*100:.4f} p90_pct={np.percentile(part,90)*100:.4f} p99_pct={np.percentile(part,99)*100:.4f} max_pct={part.max()*100:.4f} gt1pct_share={(part>0.01).mean():.4f} gt5pct_share={(part>0.05).mean():.4f} gt0.5pct_share={(part>0.005).mean():.4f}")
    for k in (0.05,0.10,0.20):
        imp1=k*np.sqrt(part); imp_rt=k*(np.sqrt(part)+np.sqrt(amt_wan*1e4/exit_amt))
        print(f"IMPACT amt_wan={amt_wan} k={k:.2f} oneway_med_pct={np.median(imp1)*100:.4f} oneway_p90_pct={np.percentile(imp1,90)*100:.4f} oneway_p99_pct={np.percentile(imp1,99)*100:.4f} roundtrip_med_pct={np.median(imp_rt)*100:.4f} roundtrip_p90_pct={np.percentile(imp_rt,90)*100:.4f} roundtrip_p99_pct={np.percentile(imp_rt,99)*100:.4f} rt_gt0.5pct_share={(imp_rt>0.005).mean():.4f}")
print("CURVE amt_wan med_part_pct p90_part_pct gt1pct_share impact_rt_med_pct_k0.10 impact_rt_p90_pct_k0.10")
for amt_wan in (0.5,1,2,5,10,12.14,20,50,100):
    part=amt_wan*1e4/ent_amt
    imp_rt=0.10*(np.sqrt(part)+np.sqrt(amt_wan*1e4/exit_amt))
    print(f"CURVE amt_wan={amt_wan} med_part_pct={np.median(part)*100:.4f} p90_part_pct={np.percentile(part,90)*100:.4f} gt1pct_share={(part>0.01).mean():.4f} gt5pct_share={(part>0.05).mean():.4f} rt_med_pct={np.median(imp_rt)*100:.4f} rt_p90_pct={np.percentile(imp_rt,90)*100:.4f}")
# 容量判据复核: 中位占比=0.5%对应金额 / p90占比=1%对应金额 (自设, 未核实)
print(f"CAP_CRITERIA med_part0.5pct_amt_wan={0.005*np.median(ent_amt)/1e4:.2f} p90part1pct_amt_wan={0.01*np.percentile(ent_amt,10)/1e4:.2f} med_part1pct_amt_wan={0.01*np.median(ent_amt)/1e4:.2f}")
print("NOTE impact model assumed unverified; paper slippage 0/30; entry/exit amt=bs amt yuan, fallback close*V*100 (V in lots)")
print("TRIALS configs=3 amounts x 3 k, frozen rule, descriptive")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
