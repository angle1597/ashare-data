#!/usr/bin/env python3
"""5219 62去尾奇半3/5失败线构成审计(续5215): 只审计、不立过滤、不报过线 formal_pass=0.
冻结3071/5017/5194爆发日版引擎逐字复用: 主板含退市PIT isST剔除/上市>=120/价>=3/近60日无|单日|>25%,
候选=20日涨幅分位>0.6+20日均额分位<=0.2+相对60高回撤分位<=0.2; T信号T+1收盘买(资格/成交/非封涨停),
8槽等权持10日收盘卖封跌停停牌顺延, 信号日候选>20爆发日不进槽, 无大盘门, 30种子0-29, 成本0.5%主判.
去最好K笔定义(本项与5206对账后确认): 每种子内按单笔毛收益r排序(净r-cost同序)取最好K笔已平仓交易,
现金替代=该槽终值除以prod(1+r-cost)(槽位占用期不变、不补位、不付成本), 期末未平仓盯市不变.
对账: 全池去10笔中位1.5960/贡献份额中位71.7%/去30笔0.9546 与5206逐项吻合(assert).
奇偶分半: 候选mask全池冻结不变, 仅入场候选按代码末位奇/偶过滤(爆发日仍按全池候选数>20判定);
分半内各自去本半每种子最好10笔. 五线(既有标准, 非周t/回撤): 终值中位>1.44/两段2021-23与2024-26均>1/
p10>1/随机增量>0.2/放回重抽p10>1. 两段主判=5194重启口径(段内各自去最好10笔), 连续NAV比率作敏感性并列.
随机增量: 5202同形随机(同入场日/elig池限本半奇偶/填满空槽/持10日)1000次, 随机亦去自身最好10笔后取中位,
增量=本半去尾中位-随机去尾中位. 重抽: 500次, 每种子每槽去尾后逐笔因子(1+r-0.5%)槽内放回重抽同笔数,
终值=sum槽(1/8*prod), 取30种子中位, 报500次p10(原重抽实现细节本地未核实, 本项定义如上).
依赖缓存 ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz.
"""
import os, datetime as dt
import numpy as np
W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
import warnings
with warnings.catch_warnings():
    warnings.simplefilter("ignore", RuntimeWarning)
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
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
COSTS = [0.0025, 0.005, 0.01]; CI = 1  # 主判0.5%
PAR = np.array([int(s[-1]) % 2 for s in syms])

def cands_of(parity, s, e):
    par = np.ones(N, bool) if parity is None else (PAR == parity)
    cands = [None]*T; burst = 0
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20: burst += 1; continue
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t] & par)[0]
        if len(idx): cands[t] = idx
    return cands, burst

def run(parity=None, start="2021-01-04", end="2026-11-30", nsim=30):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands, burst = cands_of(parity, s, e)
    seeds = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.tile(np.full(8, 1/8), (len(COSTS), 1)).T.copy()  # (8,3)
        hold = [-1]*8; ent = [0]*8; exd = [0]*8
        eq = np.zeros(e-s+1); trades = []; picks = {}
        for t in range(s, e+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1
                    trades.append((j, ent[j], t, i, r, cap[j, CI]))
                    cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1
            if t < e and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    picks[t] = [(j, int(i)) for j, i in zip(free, pick)]
                    for j, i in picks[t]: hold[j] = i; ent[j] = t; exd[j] = t+10
            v = cap[:, CI].copy()
            for j in range(8):
                if hold[j] >= 0: v[j] = cap[j, CI]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum()
        marks = np.ones(8)
        for j in range(8):
            if hold[j] >= 0: marks[j] = P[e, hold[j]]/P[ent[j], hold[j]]
        seeds.append(dict(fin=float(eq[-1]), eq=eq, trades=trades, picks=picks,
                          slotcap=cap.copy(), marks=marks, s=s, e=e))
    return seeds, burst, s, e

def topk(trades, K):
    return sorted(trades, key=lambda x: x[4], reverse=True)[:K]

def dettail_fins(seeds, K, ci=CI):
    out = []
    for sd in seeds:
        slot = sd["slotcap"][:, ci].copy()
        for x in topk(sd["trades"], K): slot[x[0]] /= (1+x[4]-COSTS[ci])
        out.append(float((slot*sd["marks"]).sum()))
    return np.array(out)

def replay_curve(sd, K):
    """同picks重演@0.5%: 去尾交易槽内现金替代(占用期不变/不付成本/盯市=现金). K=0为原曲线校验."""
    removed = set((x[1], x[3]) for x in topk(sd["trades"], K)) if K else set()
    s, e = sd["s"], sd["e"]
    cap = np.full(8, 1/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8; rem = [False]*8
    eq = np.zeros(e-s+1)
    for t in range(s, e+1):
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                if not rem[j]: cap[j] *= (1+P[t, i]/P[ent[j], i]-1-COSTS[CI])
                hold[j] = -1; rem[j] = False
        if t in sd["picks"]:
            for j, i in sd["picks"][t]:
                hold[j] = i; ent[j] = t; exd[j] = t+10; rem[j] = (t, i) in removed
        v = cap.copy()
        for j in range(8):
            if hold[j] >= 0 and not rem[j]: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq

def weekly_t(cur, s, e):
    dd = days[s:e+1]; lr = np.diff(np.log(cur)); br = mret[s+1:e+1]; wk = {}
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
    ex = np.array([wk[k][0]-wk[k][1] for k in sorted(wk)])
    return len(ex), ex.mean(), ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex)))

def cont_ratios(curves, s, e):
    dd = days[s:e+1]
    def ratio(a, b):
        ia = max(i for i, x in enumerate(dd) if x <= a); ib = max(i for i, x in enumerate(dd) if x <= b)
        return float(np.median(curves[:, ib]/curves[:, ia]))
    seg = (ratio(dd[0], "2023-12-29"), ratio("2023-12-29", "2026-11-30"))
    yrs, prev = [], dd[0]
    for y in range(2021, 2027):
        end = min(f"{y}-12-31", "2026-11-30"); yrs.append(ratio(prev, end)); prev = end
    return seg, yrs

def resample_p10(seeds, K=10, reps=500, seed=5215000):
    rng = np.random.default_rng(seed)
    fin = np.zeros((reps, len(seeds)))
    for k, sd in enumerate(seeds):
        removed = set(id(x) for x in topk(sd["trades"], K))
        tot = np.zeros(reps)
        for j in range(8):
            f = np.array([1+x[4]-COSTS[CI] for x in sd["trades"] if x[0] == j and id(x) not in removed])
            if len(f) == 0: tot += 1/8; continue
            draws = rng.integers(0, len(f), size=(reps, len(f)))
            tot += (1/8)*np.exp(np.log(f)[draws].sum(1))
        fin[:, k] = tot
    med = np.median(fin, 1)
    return float(np.percentile(med, 10)), float(np.median(med))

def run_random(parity, s, e, nsim=1000, seed=5215100):
    cands, _ = cands_of(parity, s, e)
    entry = [t for t in range(s, e) if cands[t] is not None]
    pool = {t: np.where(elig[t] & ~luS[t] & (PAR == parity))[0].astype(np.int64) for t in entry}
    rng = np.random.default_rng(seed)
    hold = np.full((nsim, 8), -1, dtype=np.int64)
    ent = np.zeros((nsim, 8), dtype=np.int64); exd = np.zeros((nsim, 8), dtype=np.int64)
    cap = np.full((nsim, 8), 1/8); ntr = np.zeros(nsim, dtype=np.int64)
    ex_sim, ex_slot, ex_r = [], [], []
    for t in range(s, e+1):
        hc = np.clip(hold, 0, N-1)
        can_exit = traded[t, hc] & ~dnS[t, hc]
        exit_m = (hold >= 0) & (t >= exd) & (can_exit | (t == e))
        if exit_m.any():
            r = P[t, hc]/P[ent, hc]-1
            si, sj = np.where(exit_m)
            ex_sim.append(si); ex_slot.append(sj); ex_r.append(r[exit_m])
            cap[exit_m] *= (1+r[exit_m]-COSTS[CI]); ntr += exit_m.sum(1); hold[exit_m] = -1
        if t < e and cands[t] is not None:
            free = hold < 0
            if free.any():
                pl = pool[t]
                pick = pl[rng.integers(0, len(pl), size=(nsim, 8))]
                for _ in range(50):
                    occ = np.where(free, pick, hold)
                    conflict = free & ((pick[:, :, None] == occ[:, None, :]) &
                                       ~np.eye(8, dtype=bool)[None]).any(2)
                    if not conflict.any(): break
                    pick[conflict] = pl[rng.integers(0, len(pl), size=int(conflict.sum()))]
                else:
                    raise RuntimeError("dedup resample not converged")
                hold[free] = pick[free]; ent[free] = t; exd[free] = t+10
    hc = np.clip(hold, 0, N-1)
    marks = np.ones((nsim, 8)); held = hold >= 0
    marks[held] = (P[e, hc]/P[ent, hc])[held]
    fin = (cap*marks).sum(1)
    # 去自身最好10笔
    si = np.concatenate(ex_sim); sj = np.concatenate(ex_slot); rr = np.concatenate(ex_r)
    div = np.ones((nsim, 8))
    order = np.argsort(si, kind="stable"); si, sj, rr = si[order], sj[order], rr[order]
    bounds = np.searchsorted(si, np.arange(nsim+1))
    for k in range(nsim):
        a, b = bounds[k], bounds[k+1]
        idx = np.argpartition(rr[a:b], -10)[-10:] + a
        np.multiply.at(div[k], sj[idx], 1+rr[idx]-COSTS[CI])
    fin_dt = (cap/div*marks).sum(1)
    return fin, fin_dt, ntr, len(entry)

def summarize(tag, seeds, burst, s, e):
    fin = np.array([sd["fin"] for sd in seeds])
    dt10 = dettail_fins(seeds, 10); dt30 = dettail_fins(seeds, 30)
    ntr = np.array([len(sd["trades"]) for sd in seeds])
    share = np.array([sum(x[5]*(x[4]-COSTS[CI]) for x in topk(sd["trades"], 10))/(sd["fin"]-1)
                      for sd in seeds])
    curves = np.array([replay_curve(sd, 10) for sd in seeds])
    assert np.allclose(curves[:, -1], dt10, atol=1e-9), "replay final mismatch"
    mdd = np.median([(c/np.maximum.accumulate(c)-1).min() for c in curves])
    seg_c, yrs = cont_ratios(curves, s, e)
    nwk, exm, twk = weekly_t(np.median(curves, 0), s, e)
    costs_dt = [float(np.median(dettail_fins(seeds, 10, ci))) for ci in range(3)]
    costs_base = [float(np.median([(sd["slotcap"][:, ci]*sd["marks"]).sum() for sd in seeds]))
                  for ci in range(3)]
    print(f"[{tag}] burst={burst} trades_med={np.median(ntr):.0f} top10_share_trades={10/np.median(ntr):.4f} "
          f"top10_profit_share_med={np.median(share):.4f}")
    print(f"[{tag}] base@0.5 med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f}")
    print(f"[{tag}] dettail10@0.5 med={np.median(dt10):.4f} p10={np.percentile(dt10,10):.4f} "
          f"p90={np.percentile(dt10,90):.4f} n<1={int((dt10<1).sum())}/30 mdd_med={mdd:.4f}")
    print(f"[{tag}] dettail30@0.5 med={np.median(dt30):.4f} n<1={int((dt30<1).sum())}/30")
    print(f"[{tag}] costs base med 0.25/0.5/1% = {costs_base[0]:.4f}/{costs_base[1]:.4f}/{costs_base[2]:.4f} "
          f"dettail10 = {costs_dt[0]:.4f}/{costs_dt[1]:.4f}/{costs_dt[2]:.4f}")
    print(f"[{tag}] dettail10 seg_continuous 21-23/24-26 = {seg_c[0]:.4f}/{seg_c[1]:.4f} "
          f"years = " + "/".join(f"{y:.4f}" for y in yrs))
    print(f"[{tag}] dettail10 weekly n={nwk} excess_mean={exm:.6f} t={twk:.4f}")
    return dict(fin=fin, dt10=dt10, curves=curves, seg_c=seg_c, yrs=yrs, twk=twk, mdd=mdd)

# ---- 5219 新增: 临界K/缺口分解 ----
def curve_med(seeds, kmax=30):
    return np.array([float(np.median(dettail_fins(seeds,k))) for k in range(kmax+1)])
def crit(seeds, thr, label):
    cur=curve_med(seeds,30)
    passing=[k for k in range(31) if cur[k]>thr]
    kmax=max(passing) if passing else -1
    retain=max(0,10-kmax) if kmax>=0 else None
    ntr=float(np.median([len(sd["trades"]) for sd in seeds]))
    share10=float(np.median([sum(x[5]*(x[4]-COSTS[CI]) for x in topk(sd["trades"],10))/(sd["fin"]-1) if sd["fin"]!=1 else np.nan for sd in seeds]))
    # top10 r distribution median across seeds (median of each rank)
    ranks=np.array([[x[4] for x in topk(sd["trades"],10)] for sd in seeds])
    print(f"[CRIT {label}] thr={thr} trades_med={ntr:.0f} remove10_share_trades={10/ntr:.4f} top10_profit_share_med={share10:.4f}")
    print(f"[CRIT {label}] top10_r_rank_med=" + "/".join(f"{x:.4f}" for x in np.median(ranks,0)))
    print(f"[CRIT {label}] Kcurve_remove0..30_med=" + "/".join(f"{x:.4f}" for x in cur))
    print(f"[CRIT {label}] Kmax_remove_still_pass={kmax} retain_from_top10_needed={retain} "
          f"med_at_Kmax={cur[kmax]:.4f}" + (f" med_at_Kmax+1={cur[kmax+1]:.4f}" if 0<=kmax<30 else ""))
    if thr==1.44:
        print(f"[CRIT {label}] gap_remove10_to_1.44 abs={1.44-cur[10]:.4f} ratio_needed={1.44/cur[10]-1:.4f} "
              f"log_gap={np.log(1.44/cur[10]):.4f} log_drop_base_to_remove10={np.log(cur[0]/cur[10]):.4f} "
              f"gap_as_share_of_log_drop={np.log(1.44/cur[10])/np.log(cur[0]/cur[10]):.4f}")
        # retaining best m of top10 = remove 10-m; incremental per retained rank (median curve diff, note median seed may switch)
        print(f"[CRIT {label}] retain_best_m_of_top10 m=0..10 med=" + "/".join(f"{cur[10-m]:.4f}" for m in range(11)))
    return cur,kmax,retain,share10

seeds,burst,s,e=run()
chk=np.array([replay_curve(sd,0) for sd in seeds])
assert np.allclose(chk[:,-1],[sd["fin"] for sd in seeds],atol=1e-9)
full=summarize("FULL",seeds,burst,s,e)
assert abs(float(np.median(full["dt10"]))-1.5960)<5e-4, np.median(full["dt10"])
print(f"ASSERT5215 FULL dettail10 med={np.median(full['dt10']):.4f} target1.5960 OK")
crit(seeds,1.44,"FULL")

results={}
for parity,name in [(1,"ODD奇"),(0,"EVEN偶")]:
    hs,hb,hs_s,hs_e=run(parity=parity)
    h=summarize(name,hs,hb,hs_s,hs_e)
    cur,kmax,retain,share10=crit(hs,1.44,name)
    seg_restart=[]; seg_crit={}
    for tag,kw in [("21-23",dict(end="2023-12-29")),("24-26",dict(start="2024-01-02"))]:
        ss,sb,_,_=run(parity=parity,**kw)
        f_seg=np.array([sd["fin"] for sd in ss]); d_seg=dettail_fins(ss,10)
        seg_restart.append(float(np.median(d_seg)))
        print(f"[{name} SEG {tag} restart] trades_med={np.median([len(sd['trades']) for sd in ss]):.0f} "
              f"base med={np.median(f_seg):.4f} dettail10 med={np.median(d_seg):.4f} "
              f"p10={np.percentile(d_seg,10):.4f} n<1={int((d_seg<1).sum())}/30")
        seg_crit[tag]=crit(ss,1.0,f"{name} SEG{tag}")
        # also segment vs 1.44 for scale (not the segment line)
        sc=seg_crit[tag][0]
        print(f"[CRIT {name} SEG{tag}] vs1.44(not seg line) base={sc[0]:.4f} remove10={sc[10]:.4f} gap={1.44-sc[10]:.4f}")
    rfin,rdt,rntr,nentry=run_random(parity,s,e,seed=5215100+parity)
    incr=float(np.median(h["dt10"])-np.median(rdt))
    print(f"[{name} RAND1000] entry_days={nentry} trades_med={np.median(rntr):.0f} base med={np.median(rfin):.4f} dettail10 med={np.median(rdt):.4f} p10={np.percentile(rdt,10):.4f} increment_dettail={incr:+.4f}")
    rp=resample_p10(hs,seed=5215000+parity)
    print(f"[{name}] resample500 dettail10 p10={rp[0]:.4f} med_of_med={rp[1]:.4f}")
    lines=[("L1 med>1.44",float(np.median(h["dt10"])),float(np.median(h["dt10"]))>1.44),
           ("L2 seg_restart both>1",seg_restart,all(x>1 for x in seg_restart)),
           ("L3 p10>1",float(np.percentile(h["dt10"],10)),float(np.percentile(h["dt10"],10))>1),
           ("L4 rand_increment>0.2",incr,incr>0.2),("L5 resample_p10>1",rp[0],rp[0]>1)]
    for lab,val,ok in lines:
        vs="/".join(f"{x:.4f}" for x in val) if isinstance(val,list) else f"{val:.4f}"
        print(f"[{name} FIVE] {lab}: {vs} -> {'PASS' if ok else 'FAIL'}")
    print(f"[{name} FIVE] total={sum(ok for _,_,ok in lines)}/5 seg_continuous {h['seg_c'][0]:.4f}/{h['seg_c'][1]:.4f}")
    results[name]=(h,seg_restart,cur,kmax,retain)

# 对账assert 5215关键数
odd_med=float(np.median(results["ODD奇"][0]["dt10"])); even_med=float(np.median(results["EVEN偶"][0]["dt10"]))
odd_seg=results["ODD奇"][1]
print(f"ASSERT5215 ODD dettail10 med={odd_med:.4f} target1.1587 seg_restart={odd_seg[0]:.4f}/{odd_seg[1]:.4f} target0.9874/0.9258 EVEN med={even_med:.4f} target1.5733 FULL med={np.median(full['dt10']):.4f} target1.5960")
assert abs(odd_med-1.1587)<5e-4 and abs(odd_seg[0]-0.9874)<5e-4 and abs(odd_seg[1]-0.9258)<5e-4
assert abs(even_med-1.5733)<5e-4 and abs(float(np.median(full["dt10"]))-1.5960)<5e-4
print("formal_pass=0 (事后去尾审计;不可执行;只审计不立过滤不报过线;62纸面HOLD 0/30不变)")
