#!/usr/bin/env python3
"""5262 distinct低频A组余4笔删次大笔构成审计(续5257): 只审计、不立过滤、不报过线 formal_pass=0.
本项: A去2025余5删最大笔sz002835后余4笔再删其次大笔sh603895(余4最大笔,r=0.4013,entered=1)后余3笔逐笔r/entered构成与B组5笔对照; 事后删笔不可执行. 以下5257口径逐字复用.
5257 distinct低频A组去2025余5笔删最大笔构成审计(续5252): 只审计、不立过滤、不报过线 formal_pass=0.
本项: A去2025余5笔再删最大笔sz002835(r=0.6540)后余4笔逐笔r/entered/freq构成与B组5笔对照(中位/均值/区间/成对/年份/分半/集中度); 删最大笔为事后删笔, 不立过滤. 以下5252口径逐字复用.
5252 distinct低频A组去2025后构成审计(续5247): 只审计、不立过滤、不报过线 formal_pass=0.
本项: A组去2025余5笔逐笔r/entered/freq构成与B组5笔对照(中位/均值/区间重叠/成对/年份/分半/集中度); 5247 LOYO已报去2025中位, 本项深化逐笔构成不重复中位叙事. 以下5247口径逐字复用.
5247 distinct低频A组年份簇稳健性审计(续5242): 只审计、不立过滤、不报过线 formal_pass=0.
本项: A组8笔逐年leave-one-year-out(去一年份)后r中位/均值/entered中位/均值变化, 及单年子集对照; 年份簇稳健性只审计不立过滤. 以下5242口径逐字复用.
5242 distinct低频A组稀有确定笔构成审计(续5237): 只审计、不立过滤、不报过线 formal_pass=0.
本项: 沿用5237冻结引擎/数据复算低频A组8笔(cond=1)逐笔年份/entered/r, 与B组5笔
(entered>=10,cond<1)对照中位/分布/年份簇/入场特征重叠, 判事前可分性. entered/r/cond
均为30种子跑完/持有期结束才知的事后量. 以下5237口径逐字复用.
5237 distinct低频头部笔构成审计(续5232): 只审计、不立过滤、不报过线 formal_pass=0.
对象=5227/5232两半最好10笔distinct中低频(freq<10/30)笔, 与高频(freq>=10)头部对照.
5232已报主分组年份/收益/特征中位差; 本项深化: (1)低频按漏选机制分型(cond=1稀有确定型/
入选>=10但cond<1边际型/两者皆低), 高收益子集r>=0.40/0.60描述性计数;
(2)非出现分解: 30-freq = 未入选种子 + 入选未进最好10种子;
(3)入场日槽位竞争重构: 同半候选数/空槽数/已持有/无空槽/有空槽未抽中, 及条件抽中概率
min(1,空槽/(同半候选-已持有候选))求和的期望入选种子数 vs 实际entered;
(4)信号日候选窗(mask连续日/+-10日mask日数/同股其他distinct头部笔);
(5)入场特征重叠: 低频笔落入高频组range/IQR的比例. 全部事后描述, freq/entered/cond
事前不可知, 不立过滤. P2表沿5231固定表式, 数值复用5232引擎对账.
---以下5227口径逐字复用---
本项新算: 两半每种子最好10笔(按毛收益r排序)的年份/持有收益/入场特征构成对照.
聚合口径(明确, 三口径并列不混): (A)pooled occurrence=30种子x10=300个名次槽位/半, 同一笔交易
(入场日+代码)可在多粒种子重复出现并重复计数, 年份/特征分布主口径; (B)distinct=按(入场日,代码)
去重后的独立交易, 报独立笔数/出现频次分布/高频清单, 不加权; (C)rank-median=每名次1..10跨30种子
取中位(5219 top10_r_rank_med同口径). 对照组=同半全部交易occurrence与非最好10笔occurrence.
入场特征: 信号日T(=入场日前一交易日)三项分位(r20/amt20/off60, 候选门内)及原值(r20/off60/价),
信号日全池候选数; 入场日T+1当日收益(收盘买入时点已知, 与信号日特征分开标注); 持有=实际
持有交易日数(exit-entry, 含封跌停/停牌顺延)/毛收益r/净收益r-0.5%/利润贡献cap*(r-0.5%).
occurrence间不独立(同笔跨种子重复/持仓重叠), 只作描述性对照, 不做t检验、不立过滤阈值.
5219引擎/去尾/五线逐字复用如下, 对账奇去尾中位1.1587/偶1.5733/全池1.5960(assert).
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
PCT_R20, PCT_AMT, PCT_OFF = pct(r20), pct(amt20), pct(off60)  # 5227: 存分位供入场特征审计, mask定义不变
mask = elig & (PCT_R20 > 0.6) & (PCT_AMT <= 0.2) & (PCT_OFF <= 0.2)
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
    results[name]=(h,seg_restart,cur,kmax,retain,hs)


# ---- 5227 新增: 奇偶右尾笔构成对照审计 (只审计不立过滤) ----
from collections import Counter, defaultdict
FEATS = [("r", "毛收益r"), ("hold", "持有交易日"), ("pr20", "信号日r20分位"),
         ("pamt", "信号日amt20分位"), ("poff", "信号日off60分位"),
         ("r20raw", "信号日20日涨幅原值"), ("off60raw", "信号日相对60高回撤原值"),
         ("price_sig", "信号日价"), ("cand_n", "信号日全池候选数"),
         ("entry_ret", "入场日当日收益")]
def feat_row(x, rank=None, seed=None):
    j, ent, ex, i, r, cap = x; sig = ent - 1
    return dict(seed=seed, rank=rank, slot=j, ent=ent, ex=ex, i=i, sym=syms[i],
                entry_date=days[ent], exit_date=days[ex], year=int(days[ent][:4]),
                r=r, net=r - COSTS[CI], hold=ex - ent, cap=cap, contrib=cap * (r - COSTS[CI]),
                pr20=float(PCT_R20[sig, i]), pamt=float(PCT_AMT[sig, i]), poff=float(PCT_OFF[sig, i]),
                r20raw=float(r20[sig, i]), off60raw=float(off60[sig, i]),
                price_sig=float(Cf[sig, i]), cand_n=int(mask[sig].sum()),
                entry_ret=float(R[ent, i]))
def q3(vals):
    a = np.array(vals, float)
    return np.percentile(a, 25), np.median(a), np.percentile(a, 75), a.mean()
def audit_half(name, seeds):
    top, rest, allr = [], [], []
    for k, sd in enumerate(seeds):
        ranked = sorted(sd["trades"], key=lambda x: x[4], reverse=True)
        top += [feat_row(x, rank=q + 1, seed=k) for q, x in enumerate(ranked[:10])]
        rest += [feat_row(x, seed=k) for x in ranked[10:]]
        allr += [feat_row(x, seed=k) for x in sd["trades"]]
    assert len(top) == 300 and len(top) + len(rest) == len(allr)
    print(f"[AUDIT5227 {name}] pooled_occurrence top10={len(top)} rest={len(rest)} all={len(allr)} "
          f"trades_per_seed_med={np.median([len(sd['trades']) for sd in seeds]):.0f}")
    # (B) distinct by (ent, sym)
    by = defaultdict(list)
    for row in top: by[(row["ent"], row["i"])].append(row)
    freq = Counter(len(v) for v in by.values())
    top_distinct = sorted(by.values(), key=lambda v: (-len(v), -v[0]["r"]))
    print(f"[AUDIT5227 {name}] distinct_top10_trades={len(by)} freq_dist(freq:ndistinct)="
          + ",".join(f"{f}:{freq[f]}" for f in sorted(freq))
          + f" occ_from_freq>=10={sum(len(v) for v in by.values() if len(v)>=10)}/300"
          + f" occ_from_top10_distinct={sum(len(v) for v in top_distinct[:10])}/300"
          + f" distinct_syms={len(set(r['i'] for r in top))}")
    for v in top_distinct:  # 全清单
        r0 = v[0]; ranks = [r["rank"] for r in v]
        print(f"[AUDIT5227 {name} DISTINCT] {r0['sym']} entry={r0['entry_date']} exit={r0['exit_date']} "
              f"r={r0['r']:.4f} hold={r0['hold']} freq={len(v)}/30 rank_med={np.median(ranks):.1f} rank_range={min(ranks)}-{max(ranks)}")
    # 年份构成 (pooled occurrence) + 利润贡献份额 + 与rest对照
    tot_contrib = sum(r["contrib"] for r in top)
    for y in range(2021, 2027):
        ty = [r for r in top if r["year"] == y]; ry = [r for r in rest if r["year"] == y]
        if not ty and not ry: continue
        print(f"[AUDIT5227 {name} YEAR {y}] top10_occ={len(ty)}/300 share={len(ty)/300:.4f} "
              f"rest_share={len(ry)/len(rest):.4f} enrich={(len(ty)/300)/(len(ry)/len(rest)) if ry else float('nan'):.3f} "
              f"top10_contrib_share={sum(r['contrib'] for r in ty)/tot_contrib:.4f} "
              f"top10_r_med={np.median([r['r'] for r in ty]) if ty else float('nan'):.4f} "
              f"distinct={len(set((r['ent'],r['i']) for r in ty))}")
    # 持有/收益/入场特征: top10 vs rest (pooled occurrence, 描述性)
    for key, lab in FEATS:
        tq, rq = q3([r[key] for r in top]), q3([r[key] for r in rest])
        print(f"[AUDIT5227 {name} FEAT {key} {lab}] top10 p25/med/p75/mean={tq[0]:.4f}/{tq[1]:.4f}/{tq[2]:.4f}/{tq[3]:.4f} "
              f"rest={rq[0]:.4f}/{rq[1]:.4f}/{rq[2]:.4f}/{rq[3]:.4f} med_diff={tq[1]-rq[1]:+.4f}")
    # 持有天数分布 / 顺延
    hc = Counter(r["hold"] for r in top); hcr = Counter(r["hold"] for r in rest)
    print(f"[AUDIT5227 {name} HOLD_DIST] top10=" + ",".join(f"{h}:{hc[h]}" for h in sorted(hc))
          + f" share_hold>10={sum(v for h,v in hc.items() if h>10)/300:.4f} rest_share_hold>10={sum(v for h,v in hcr.items() if h>10)/len(rest):.4f}")
    # distinct不加权对照 (每独立交易一票, 与pooled occurrence并列防权重误读)
    drows=[v[0] for v in by.values()]
    for key,lab in FEATS:
        dq=q3([r[key] for r in drows])
        print(f"[AUDIT5227 {name} DISTINCT_FEAT {key}] n={len(drows)} p25/med/p75/mean={dq[0]:.4f}/{dq[1]:.4f}/{dq[2]:.4f}/{dq[3]:.4f}")
    # (C) rank profile
    for q in range(1, 11):
        rq_ = [r for r in top if r["rank"] == q]
        yc = Counter(r["year"] for r in rq_); ymode, ycnt = yc.most_common(1)[0]
        print(f"[AUDIT5227 {name} RANK {q}] r_med={np.median([r['r'] for r in rq_]):.4f} r_p25/p75="
              f"{np.percentile([r['r'] for r in rq_],25):.4f}/{np.percentile([r['r'] for r in rq_],75):.4f} "
              f"year_mode={ymode}({ycnt}/30) hold_med={np.median([r['hold'] for r in rq_]):.1f} "
              f"pr20_med={np.median([r['pr20'] for r in rq_]):.4f} pamt_med={np.median([r['pamt'] for r in rq_]):.4f} "
              f"poff_med={np.median([r['poff'] for r in rq_]):.4f} entry_ret_med={np.median([r['entry_ret'] for r in rq_]):.4f}")
    # 入场月份/信号日候选数粗分 (描述性, 防单年叙事)
    mc = Counter(r["entry_date"][5:7] for r in top)
    print(f"[AUDIT5227 {name} ENTRY_MONTH] " + ",".join(f"{m}:{mc.get(m,0)}" for m in [f"{x:02d}" for x in range(1,13)]))
    return top, rest, by
audit = {}
for name in ["ODD奇", "EVEN偶"]:
    audit[name] = audit_half(name, results[name][5])
# 两半 distinct 交集应为0 (奇偶代码不交, 校验)
odd_keys = set(audit["ODD奇"][2]); even_keys = set(audit["EVEN偶"][2])
print(f"[AUDIT5227 CROSS] distinct_overlap_odd_even={len(odd_keys & even_keys)} (奇偶代码不交, 应为0)")
assert len(odd_keys & even_keys) == 0



# ---- 5232 新增: distinct笔频次构成审计 (续5227, 只审计不立过滤) ----
# 主阈值(描述性, 事后): 高频 freq>=10/30, 低频 freq<10. 敏感性 >=20 / =30.
# distinct不加权为主; occurrence份额与利润贡献(cap*(r-0.5%)逐occurrence求和)为辅.
def spearman(x, y):
    x=np.array(x,float); y=np.array(y,float)
    rx=np.argsort(np.argsort(x)); ry=np.argsort(np.argsort(y))
    return float(np.corrcoef(rx,ry)[0,1]) if len(x)>2 else float("nan")
for name in ["ODD奇","EVEN偶"]:
    top, rest, by = audit[name]
    seeds = results[name][5]
    # 入选分母: 该distinct(入场日,代码)在30种子中被实际买入的种子数(不论是否进最好10)
    entered = Counter()
    for sd in seeds:
        for key in set((x[1],x[3]) for x in sd["trades"]): entered[key]+=1
    # 每种子最好10笔门槛r(rank10)分布
    cut10=[sorted(sd["trades"],key=lambda x:x[4],reverse=True)[9][4] for sd in seeds]
    drows=[]
    for key,v in by.items():
        r0=dict(v[0]); r0["freq"]=len(v); r0["entered"]=entered[key]
        r0["cond"]=len(v)/entered[key] if entered[key] else float("nan")
        r0["rank_med"]=float(np.median([r["rank"] for r in v]))
        r0["contrib_occ"]=sum(r["contrib"] for r in v)
        drows.append(r0)
    drows.sort(key=lambda r:(-r["freq"],-r["r"]))
    tot_occ=len(top); tot_contrib=sum(r["contrib"] for r in top)
    print(f"[AUDIT5232 {name}] distinct={len(drows)} occ={tot_occ} rank10_cutoff_r p25/med/p75="
          f"{np.percentile(cut10,25):.4f}/{np.median(cut10):.4f}/{np.percentile(cut10,75):.4f} "
          f"spearman_freq_r={spearman([r['freq'] for r in drows],[r['r'] for r in drows]):.4f} "
          f"spearman_freq_entered={spearman([r['freq'] for r in drows],[r['entered'] for r in drows]):.4f} "
          f"spearman_freq_cond={spearman([r['freq'] for r in drows],[r['cond'] for r in drows]):.4f}")
    for r in drows:
        print(f"[AUDIT5232 {name} DISTINCT_FREQ] {r['sym']} entry={r['entry_date']} year={r['year']} r={r['r']:.4f} "
              f"freq={r['freq']}/30 entered={r['entered']}/30 cond_top10_given_entered={r['cond']:.4f} rank_med={r['rank_med']:.1f} hold={r['hold']}")
    for thr,lab in [(10,"freq>=10主阈值"),(20,"freq>=20敏感性"),(30,"freq=30敏感性")]:
        for gname,grp in [("HIGH",[r for r in drows if r["freq"]>=thr]),("LOW",[r for r in drows if r["freq"]<thr])]:
            if not grp:
                print(f"[AUDIT5232 {name} {lab} {gname}] n_distinct=0"); continue
            occ=sum(r["freq"] for r in grp); con=sum(r["contrib_occ"] for r in grp)
            yc=Counter(r["year"] for r in grp)
            yocc=Counter()
            for r in grp: yocc[r["year"]]+=r["freq"]
            print(f"[AUDIT5232 {name} {lab} {gname}] n_distinct={len(grp)}/{len(drows)} occ={occ}/300 occ_share={occ/300:.4f} "
                  f"contrib_share={con/tot_contrib:.4f} freq_med={np.median([r['freq'] for r in grp]):.1f} "
                  f"entered_med={np.median([r['entered'] for r in grp]):.1f} cond_med={np.median([r['cond'] for r in grp]):.4f} "
                  f"rank_med_of_distinct={np.median([r['rank_med'] for r in grp]):.1f} "
                  f"year_distinct=" + ",".join(f"{y}:{yc.get(y,0)}" for y in range(2021,2027))
                  + " year_occ=" + ",".join(f"{y}:{yocc.get(y,0)}" for y in range(2021,2027)))
            for key,flab in FEATS+ [("entered","入选种子数"),("cond","P(最好10|入选)"),("rank_med","名次中位")]:
                qq=q3([r[key] for r in grp])
                print(f"[AUDIT5232 {name} {lab} {gname} FEAT {key}] n={len(grp)} p25/med/p75/mean={qq[0]:.4f}/{qq[1]:.4f}/{qq[2]:.4f}/{qq[3]:.4f}")
    # 主阈值中位差汇总行(distinct不加权)
    hi=[r for r in drows if r["freq"]>=10]; lo=[r for r in drows if r["freq"]<10]
    for key,flab in FEATS+[("entered","入选种子数"),("cond","P(最好10|入选)")]:
        print(f"[AUDIT5232 {name} MAIN_DIFF {key}] high_med={np.median([r[key] for r in hi]):.4f} low_med={np.median([r[key] for r in lo]):.4f} "
              f"diff={np.median([r[key] for r in hi])-np.median([r[key] for r in lo]):+.4f} n_high={len(hi)} n_low={len(lo)}")

# ---- 5237 新增: distinct低频头部笔构成深化审计 (续5232, 只审计不立过滤) ----
def build_drows(name):
    top, rest, by = audit[name]; seeds = results[name][5]
    entered = Counter()
    for sd in seeds:
        for key in set((x[1], x[3]) for x in sd["trades"]): entered[key] += 1
    rows = []
    for key, v in by.items():
        r0 = dict(v[0]); r0["freq"] = len(v); r0["entered"] = entered[key]
        r0["cond"] = len(v)/entered[key] if entered[key] else float("nan")
        r0["rank_med"] = float(np.median([r["rank"] for r in v]))
        r0["contrib_occ"] = sum(r["contrib"] for r in v)
        r0["half"] = name
        rows.append(r0)
    return rows

def mech(name, row):
    """入场日槽位竞争重构: 30种子逐粒分类 chosen/held/no_free/not_chosen + 期望入选."""
    parity = 1 if name == "ODD奇" else 0
    seeds = results[name][5]; t, i = row["ent"], row["i"]
    cands, _ = cands_of(parity, s, e)
    cl = list(cands[t]) if cands[t] is not None else []
    cat = Counter(); frees = []; exp_entered = 0.0
    for sd in seeds:
        pos = [(x[1], x[2], x[3]) for x in sd["trades"]]
        closed = set((x[1], x[3]) for x in sd["trades"])
        for pt, picks in sd["picks"].items():
            for j, pi in picks:
                if (pt, pi) not in closed: pos.append((pt, e+1, pi))
        held = [pi for (a, b, pi) in pos if a < t < b]
        free = 8 - len(held); frees.append(free)
        chosen = i in [pi for j, pi in sd["picks"].get(t, [])]
        if chosen: cat["chosen"] += 1
        elif i in held: cat["already_held"] += 1
        elif free <= 0: cat["no_free"] += 1
        else: cat["eligible_not_chosen"] += 1
        if i not in held and free > 0:
            denom = len([c for c in cl if c not in held])
            if denom > 0: exp_entered += min(1.0, free/denom)
    assert sum(cat.values()) == 30, (name, row["sym"], cat)
    assert cat["chosen"] == row["entered"], (name, row["sym"], cat, row["entered"])
    sig = t - 1; run_len = 0; tt = sig
    while tt >= 0 and mask[tt, i]: run_len += 1; tt -= 1
    return dict(cand_parity=len(cl), free_med=float(np.median(frees)),
                free_mean=float(np.mean(frees)), exp_entered=exp_entered,
                already_held=cat["already_held"], no_free=cat["no_free"],
                not_chosen=cat["eligible_not_chosen"],
                mask_run_sig=run_len,
                mask_days_pm10=int(mask[max(0,sig-10):sig+11, i].sum()))

all_rows = []
for name in ["ODD奇", "EVEN偶"]:
    rows = build_drows(name)
    for r in rows: r.update(mech(name, r))
    all_rows += rows
    lo = sorted([r for r in rows if r["freq"] < 10], key=lambda r: -r["r"])
    hi = [r for r in rows if r["freq"] >= 10]
    print(f"[AUDIT5237 {name}] low_n={len(lo)} high_n={len(hi)} low_syms={len(set(r['i'] for r in lo))} "
          f"high_syms={len(set(r['i'] for r in hi))}")
    for r in lo:
        typ = ("A稀有确定(cond=1)" if r["cond"] == 1.0 else
               "B边际(entered>=10,cond<1)" if r["entered"] >= 10 else "C双低(entered<10,cond<1)")
        print(f"[AUDIT5237 {name} LOW] {r['sym']} entry={r['entry_date']} year={r['year']} r={r['r']:.4f} "
              f"freq={r['freq']}/30 entered={r['entered']}/30 cond={r['cond']:.4f} rank_med={r['rank_med']:.1f} "
              f"type={typ} not_entered={30-r['entered']} entered_not_top={r['entered']-r['freq']} "
              f"cand_full={r['cand_n']} cand_parity={r['cand_parity']} free_med={r['free_med']:.1f} "
              f"exp_entered={r['exp_entered']:.2f} held={r['already_held']} no_free={r['no_free']} "
              f"not_chosen={r['not_chosen']} mask_run={r['mask_run_sig']} mask_pm10={r['mask_days_pm10']} "
              f"pr20={r['pr20']:.4f} pamt={r['pamt']:.4f} poff={r['poff']:.4f} r20raw={r['r20raw']:.4f} "
              f"off60raw={r['off60raw']:.4f} price_sig={r['price_sig']:.4f} entry_ret={r['entry_ret']:.4f} hold={r['hold']}")
    for gname, grp in [("LOW", lo), ("HIGH", hi)]:
        if not grp: continue
        nonapp = sum(30-r["freq"] for r in grp)
        notent = sum(30-r["entered"] for r in grp)
        entnot = sum(r["entered"]-r["freq"] for r in grp)
        assert notent + entnot == nonapp
        print(f"[AUDIT5237 {name} {gname} DECOMP] n={len(grp)} freq_sum={sum(r['freq'] for r in grp)} "
              f"entered_sum={sum(r['entered'] for r in grp)} nonappear={nonapp} not_entered={notent} "
              f"({notent/nonapp:.4f}) entered_not_top={entnot} ({entnot/nonapp:.4f}) "
              f"cond1_n={sum(r['cond']==1.0 for r in grp)} r>=0.40_n={sum(r['r']>=0.40 for r in grp)} "
              f"r>=0.60_n={sum(r['r']>=0.60 for r in grp)} rank_med<=5_n={sum(r['rank_med']<=5 for r in grp)} "
              f"rank_med>=9_n={sum(r['rank_med']>=9 for r in grp)} "
              f"not_entered_mech held={sum(r['already_held'] for r in grp)}/no_free={sum(r['no_free'] for r in grp)}/"
              f"not_chosen={sum(r['not_chosen'] for r in grp)} exp_entered_sum={sum(r['exp_entered'] for r in grp):.2f}")
        for key in ["cand_n", "cand_parity", "free_med", "exp_entered", "already_held", "no_free",
                    "not_chosen", "mask_run_sig", "mask_days_pm10", "entered", "cond"]:
            qq = q3([r[key] for r in grp])
            print(f"[AUDIT5237 {name} {gname} MECH {key}] p25/med/p75/mean={qq[0]:.4f}/{qq[1]:.4f}/{qq[2]:.4f}/{qq[3]:.4f}")
        yc = Counter(r["year"] for r in grp); yocc = Counter(); yent = Counter()
        for r in grp: yocc[r["year"]] += r["freq"]; yent[r["year"]] += r["entered"]
        print(f"[AUDIT5237 {name} {gname} YEAR] distinct=" + ",".join(f"{y}:{yc.get(y,0)}" for y in range(2021,2027))
              + " occ=" + ",".join(f"{y}:{yocc.get(y,0)}" for y in range(2021,2027))
              + " entered=" + ",".join(f"{y}:{yent.get(y,0)}" for y in range(2021,2027)))
    # 低频分型汇总
    for typ, grp in [("A稀有确定", [r for r in lo if r["cond"] == 1.0]),
                     ("B边际", [r for r in lo if r["cond"] < 1.0 and r["entered"] >= 10]),
                     ("C双低", [r for r in lo if r["cond"] < 1.0 and r["entered"] < 10])]:
        if not grp:
            print(f"[AUDIT5237 {name} TYPE {typ}] n=0"); continue
        print(f"[AUDIT5237 {name} TYPE {typ}] n={len(grp)} r_med={np.median([r['r'] for r in grp]):.4f} "
              f"r_range={min(r['r'] for r in grp):.4f}-{max(r['r'] for r in grp):.4f} "
              f"entered_med={np.median([r['entered'] for r in grp]):.1f} freq_med={np.median([r['freq'] for r in grp]):.1f} "
              f"cand_parity_med={np.median([r['cand_parity'] for r in grp]):.1f} "
              f"exp_entered_med={np.median([r['exp_entered'] for r in grp]):.2f} "
              f"not_entered_mech held={sum(r['already_held'] for r in grp)}/no_free={sum(r['no_free'] for r in grp)}/"
              f"not_chosen={sum(r['not_chosen'] for r in grp)} "
              f"years=" + ",".join(f"{y}:{Counter(r['year'] for r in grp).get(y,0)}" for y in range(2021,2027)))
    # 特征重叠: 低频落入高频range/IQR比例
    for key, lab in FEATS:
        hv = np.array([r[key] for r in hi], float); lv = [r[key] for r in lo]
        q25, q75 = np.percentile(hv, 25), np.percentile(hv, 75)
        print(f"[AUDIT5237 {name} OVERLAP {key}] low_in_high_range={sum(hv.min()<=x<=hv.max() for x in lv)}/{len(lv)} "
              f"low_in_high_IQR={sum(q25<=x<=q75 for x in lv)}/{len(lv)} high_range={hv.min():.4f}-{hv.max():.4f} "
              f"high_IQR={q25:.4f}-{q75:.4f} low_med={np.median(lv):.4f} high_med={np.median(hv):.4f}")

# 两半合并描述性(奇偶distinct不交, 合并仅作量级参照, 主口径仍分半)
for gname, grp in [("LOW", [r for r in all_rows if r["freq"] < 10]),
                   ("HIGH", [r for r in all_rows if r["freq"] >= 10])]:
    nonapp = sum(30-r["freq"] for r in grp); notent = sum(30-r["entered"] for r in grp)
    entnot = sum(r["entered"]-r["freq"] for r in grp)
    print(f"[AUDIT5237 POOLED {gname}] n={len(grp)} syms={len(set((r['half'],r['i']) for r in grp))} "
          f"freq_sum={sum(r['freq'] for r in grp)}/600 entered_sum={sum(r['entered'] for r in grp)} "
          f"nonappear={nonapp} not_entered={notent}({notent/nonapp:.4f}) entered_not_top={entnot}({entnot/nonapp:.4f}) "
          f"cond1_n={sum(r['cond']==1.0 for r in grp)} r>=0.40_n={sum(r['r']>=0.40 for r in grp)} "
          f"r>=0.60_n={sum(r['r']>=0.60 for r in grp)} r_med={np.median([r['r'] for r in grp]):.4f} "
          f"r_mean={np.mean([r['r'] for r in grp]):.4f} entered_med={np.median([r['entered'] for r in grp]):.1f} "
          f"cand_parity_med={np.median([r['cand_parity'] for r in grp]):.1f} "
          f"exp_entered_med={np.median([r['exp_entered'] for r in grp]):.2f} "
          f"exp_entered_sum={sum(r['exp_entered'] for r in grp):.2f} entered_actual_sum={sum(r['entered'] for r in grp)}")
    yc = Counter(r["year"] for r in grp)
    print(f"[AUDIT5237 POOLED {gname} YEAR] distinct=" + ",".join(f"{y}:{yc.get(y,0)}" for y in range(2021,2027)))
lo_all = [r for r in all_rows if r["freq"] < 10]
for typ, grp in [("A稀有确定", [r for r in lo_all if r["cond"] == 1.0]),
                 ("B边际", [r for r in lo_all if r["cond"] < 1.0 and r["entered"] >= 10]),
                 ("C双低", [r for r in lo_all if r["cond"] < 1.0 and r["entered"] < 10])]:
    if grp:
        print(f"[AUDIT5237 POOLED TYPE {typ}] n={len(grp)}/{len(lo_all)} r_med={np.median([r['r'] for r in grp]):.4f} "
              f"r_mean={np.mean([r['r'] for r in grp]):.4f} entered_med={np.median([r['entered'] for r in grp]):.1f} "
              f"freq_sum={sum(r['freq'] for r in grp)} cand_parity_med={np.median([r['cand_parity'] for r in grp]):.1f}")
# 同股多distinct头部笔(低频股是否另有高频笔)
for name in ["ODD奇", "EVEN偶"]:
    rows = [r for r in all_rows if r["half"] == name]
    bysym = defaultdict(list)
    for r in rows: bysym[r["sym"]].append(r)
    multi = {k: v for k, v in bysym.items() if len(v) > 1}
    print(f"[AUDIT5237 {name} SYM_MULTI] " + ("; ".join(
        f"{k}:" + ",".join(f"{r['entry_date']} r={r['r']:.4f} freq={r['freq']}" for r in sorted(v, key=lambda x: x['entry_date']))
        for k, v in sorted(multi.items())) or "none"))

# ---- 5242 新增: A组8笔 vs B组5笔构成对照 (续5237, 只审计不立过滤) ----
lo_all5242 = [r for r in all_rows if r["freq"] < 10]
A5242 = sorted([r for r in lo_all5242 if r["cond"] == 1.0], key=lambda r: -r["r"])
B5242 = sorted([r for r in lo_all5242 if r["cond"] < 1.0 and r["entered"] >= 10], key=lambda r: -r["r"])
C5242 = [r for r in lo_all5242 if r["cond"] < 1.0 and r["entered"] < 10]
assert len(A5242) == 8 and len(B5242) == 5 and len(C5242) == 1, (len(A5242), len(B5242), len(C5242))
# A组定义恒等式: cond=1 <=> freq==entered; B组 freq<entered
assert all(r["freq"] == r["entered"] for r in A5242)
assert all(r["freq"] < r["entered"] for r in B5242)
for gname, grp in [("A稀有确定", A5242), ("B边际", B5242), ("C双低对照", C5242)]:
    for r in sorted(grp, key=lambda x: -x["r"]):
        print(f"[AUDIT5242 {gname} TRADE] half={r['half']} {r['sym']} entry={r['entry_date']} year={r['year']} "
              f"r={r['r']:.4f} freq={r['freq']}/30 entered={r['entered']}/30 cond={r['cond']:.4f} "
              f"rank_med={r['rank_med']:.1f} cand_parity={r['cand_parity']} cand_full={r['cand_n']} "
              f"exp_entered={r['exp_entered']:.2f} held={r['already_held']} no_free={r['no_free']} not_chosen={r['not_chosen']} "
              f"pr20={r['pr20']:.4f} pamt={r['pamt']:.4f} poff={r['poff']:.4f} r20raw={r['r20raw']:.4f} "
              f"off60raw={r['off60raw']:.4f} price_sig={r['price_sig']:.4f} entry_ret={r['entry_ret']:.4f} hold={r['hold']}")
    yc = Counter(r["year"] for r in grp)
    print(f"[AUDIT5242 {gname} YEAR] n={len(grp)} distinct_year=" + ",".join(f"{y}:{yc.get(y,0)}" for y in range(2021,2027))
          + f" year_list={sorted(r['year'] for r in grp)} half_odd={sum(r['half']=='ODD奇' for r in grp)} half_even={sum(r['half']=='EVEN偶' for r in grp)}"
          + f" r>=0.40_n={sum(r['r']>=0.40 for r in grp)} r>=0.60_n={sum(r['r']>=0.60 for r in grp)}")
    for key in ["r","entered","freq","cond","rank_med","cand_parity","cand_n","exp_entered",
                "already_held","no_free","not_chosen","mask_run_sig","mask_days_pm10",
                "pr20","pamt","poff","r20raw","off60raw","price_sig","entry_ret","hold"]:
        vals = np.array([r[key] for r in grp], float)
        print(f"[AUDIT5242 {gname} DIST {key}] n={len(grp)} min={vals.min():.4f} p25={np.percentile(vals,25):.4f} "
              f"med={np.median(vals):.4f} p75={np.percentile(vals,75):.4f} max={vals.max():.4f} mean={vals.mean():.4f} "
              f"sorted=" + ",".join(f"{x:.4f}" for x in sorted(vals)))
# A vs B 中位差 + 区间重叠 (事前可观测特征单列; r/entered/cond/rank为事后量)
for key, lab, exante in [("r","毛收益r",0),("entered","入选种子数",0),("freq","头部频次",0),
                         ("rank_med","名次中位",0),("cand_parity","同半候选数",1),("cand_n","全池候选数",1),
                         ("pr20","r20分位",1),("pamt","amt20分位",1),("poff","off60分位",1),
                         ("r20raw","20日涨幅原值",1),("off60raw","off60原值",1),("price_sig","信号日价",1),
                         ("entry_ret","入场日收益(买入时点已知)",1),("mask_run_sig","mask连续日",1),
                         ("mask_days_pm10","mask_pm10日数",1)]:
    av = np.array([r[key] for r in A5242], float); bv = np.array([r[key] for r in B5242], float)
    print(f"[AUDIT5242 A_vs_B {key} {lab} exante={exante}] A_med={np.median(av):.4f} B_med={np.median(bv):.4f} "
          f"diff_AminusB={np.median(av)-np.median(bv):+.4f} A_range={av.min():.4f}-{av.max():.4f} B_range={bv.min():.4f}-{bv.max():.4f} "
          f"A_in_B_range={sum(bv.min()<=x<=bv.max() for x in av)}/8 B_in_A_range={sum(av.min()<=x<=av.max() for x in bv)}/5 "
          f"range_overlap={'yes' if max(av.min(),bv.min())<=min(av.max(),bv.max()) else 'no'}")
# 分半 A/B (防合并掩盖奇偶差异)
for name in ["ODD奇","EVEN偶"]:
    for gname, grp0 in [("A",A5242),("B",B5242)]:
        grp=[r for r in grp0 if r["half"]==name]
        if grp:
            print(f"[AUDIT5242 HALF {name} {gname}] n={len(grp)} years={sorted(r['year'] for r in grp)} "
                  f"r_med={np.median([r['r'] for r in grp]):.4f} r_list=" + ",".join(f"{r['r']:.4f}" for r in sorted(grp,key=lambda x:-x['r']))
                  + f" entered_med={np.median([r['entered'] for r in grp]):.1f} entered_list={sorted(r['entered'] for r in grp)}")
        else:
            print(f"[AUDIT5242 HALF {name} {gname}] n=0")
# 年份簇: A/B同年共现与先后 (描述性, n=8/5不作年份叙事)
for y in range(2021,2027):
    print(f"[AUDIT5242 YEARCLUSTER {y}] A_n={sum(r['year']==y for r in A5242)} B_n={sum(r['year']==y for r in B5242)} "
          f"A_r=" + ",".join(f"{r['r']:.4f}" for r in A5242 if r['year']==y)
          + " B_r=" + ",".join(f"{r['r']:.4f}" for r in B5242 if r['year']==y))
print("[AUDIT5242 NOTE] entered/freq/cond/r/rank_med均为事后量; 事前仅信号日特征/候选数/mask窗, 上表exante=1行判可分性; n=8/5不做t、不扫阈值、不立过滤")


# ---- 5247 新增: A组8笔年份簇稳健性 leave-one-year-out (续5242, 只审计不立过滤) ----
A5247=A5242
assert len(A5247)==8
r_all=np.array([r["r"] for r in A5247],float); e_all=np.array([r["entered"] for r in A5247],float)
print(f"[AUDIT5247 BASE] n=8 years={sorted(r['year'] for r in A5247)} r_med={np.median(r_all):.4f} r_mean={r_all.mean():.4f} "
      f"r_sorted=" + ",".join(f"{x:.4f}" for x in sorted(r_all)) +
      f" entered_med={np.median(e_all):.4f} entered_mean={e_all.mean():.4f} entered_sorted={sorted(int(x) for x in e_all)} "
      f"freq_eq_entered={all(r['freq']==r['entered'] for r in A5247)} r>=0.40_n={int((r_all>=0.40).sum())} r>=0.60_n={int((r_all>=0.60).sum())}")
assert abs(float(np.median(r_all))-0.3629)<5e-4, np.median(r_all)
assert abs(float(r_all.mean())-0.5151)<5e-4
assert abs(float(np.median(e_all))-5.5)<1e-9
assert sorted(r["year"] for r in A5247)==[2023,2024,2024,2025,2025,2025,2026,2026]
loyo={}
for y in range(2021,2027):
    drop=[r for r in A5247 if r["year"]==y]; keep=[r for r in A5247 if r["year"]!=y]
    rk=np.array([r["r"] for r in keep],float); ek=np.array([r["entered"] for r in keep],float)
    loyo[y]=(keep,rk,ek)
    print(f"[AUDIT5247 LOYO drop_{y}] dropped_n={len(drop)} dropped=" +
          (",".join(f"{r['sym']}@{r['entry_date']} r={r['r']:.4f} entered={r['entered']}" for r in sorted(drop,key=lambda x:-x['r'])) or "none") +
          f" keep_n={len(keep)} keep_years={sorted(r['year'] for r in keep)} "
          f"r_med={np.median(rk):.4f} r_med_delta={np.median(rk)-np.median(r_all):+.4f} r_mean={rk.mean():.4f} r_mean_delta={rk.mean()-r_all.mean():+.4f} "
          f"r_min={rk.min():.4f} r_max={rk.max():.4f} r>=0.40_n={int((rk>=0.40).sum())}/{len(keep)} r>=0.60_n={int((rk>=0.60).sum())}/{len(keep)} "
          f"entered_med={np.median(ek):.4f} entered_med_delta={np.median(ek)-np.median(e_all):+.4f} entered_mean={ek.mean():.4f} entered_mean_delta={ek.mean()-e_all.mean():+.4f} "
          f"entered_range={int(ek.min())}-{int(ek.max())} odd_n={sum(r['half']=='ODD奇' for r in keep)} even_n={sum(r['half']=='EVEN偶' for r in keep)} "
          f"rank_med_of_meds={np.median([r['rank_med'] for r in keep]):.4f}")
    if drop:
        rd=np.array([r["r"] for r in drop],float); ed=np.array([r["entered"] for r in drop],float)
        print(f"[AUDIT5247 YEARONLY {y}] n={len(drop)}/8 share={len(drop)/8:.4f} r_med={np.median(rd):.4f} r_mean={rd.mean():.4f} "
              f"r_list=" + ",".join(f"{x:.4f}" for x in sorted(rd,reverse=True)) +
              f" entered_med={np.median(ed):.4f} entered_mean={ed.mean():.4f} entered_list={sorted(int(x) for x in ed)} "
              f"odd_n={sum(r['half']=='ODD奇' for r in drop)} even_n={sum(r['half']=='EVEN偶' for r in drop)}")
# LOYO汇总(仅有笔年份2023-2026; 2021/2022无笔去之不变, 单列不混入极值)
eff=[y for y in range(2021,2027) if any(r["year"]==y for r in A5247)]
rmeds={y:float(np.median(loyo[y][1])) for y in eff}; emeds={y:float(np.median(loyo[y][2])) for y in eff}
rmeans={y:float(loyo[y][1].mean()) for y in eff}; emeans={y:float(loyo[y][2].mean()) for y in eff}
print(f"[AUDIT5247 LOYO_SUMMARY eff_years={eff}] r_med_range={min(rmeds.values()):.4f}-{max(rmeds.values()):.4f} "
      f"r_med_min_drop={min(rmeds,key=rmeds.get)} r_med_max_drop={max(rmeds,key=rmeds.get)} "
      f"max_abs_r_med_delta={max(abs(v-float(np.median(r_all))) for v in rmeds.values()):.4f} "
      f"r_mean_range={min(rmeans.values()):.4f}-{max(rmeans.values()):.4f} "
      f"entered_med_range={min(emeds.values()):.4f}-{max(emeds.values()):.4f} "
      f"entered_med_min_drop={min(emeds,key=emeds.get)} entered_med_max_drop={max(emeds,key=emeds.get)} "
      f"entered_mean_range={min(emeans.values()):.4f}-{max(emeans.values()):.4f} "
      f"all_loyo_r_med_above_B_med0.2865={all(v>0.2865 for v in rmeds.values())} "
      f"all_loyo_entered_med_below_B_med24={all(v<24 for v in emeds.values())}")
# 对账assert: LOYO关键数(5242 A组逐笔手算复核)
exp5247={2023:(7,0.3245,5.0),2024:(6,0.4405,7.0),2025:(5,0.3245,3.0),2026:(6,0.4021,5.5)}
for y,(n,rm,em) in exp5247.items():
    assert len(loyo[y][0])==n and abs(float(np.median(loyo[y][1]))-rm)<5e-4 and abs(float(np.median(loyo[y][2]))-em)<1e-9,(y,loyo[y])
assert len(loyo[2021][0])==8 and len(loyo[2022][0])==8  # 无A笔年份去之不变
print("[AUDIT5247 NOTE] LOYO为事后删年敏感性, n_keep=5-7; r/entered事后量, 年份事前已知但删年不构成可执行规则; 不立年份过滤、不扫阈值、不做t")


# ---- 5252 新增: A组去2025余5笔构成 vs B组5笔 (续5247, 只审计不立过滤) ----
A5252_keep=sorted([r for r in A5242 if r["year"]!=2025],key=lambda r:-r["r"])
A5252_drop=sorted([r for r in A5242 if r["year"]==2025],key=lambda r:-r["r"])
B5252=B5242
assert len(A5252_keep)==5 and len(A5252_drop)==3 and len(B5252)==5
assert sorted(r["year"] for r in A5252_keep)==[2023,2024,2024,2026,2026]
assert sorted(r["year"] for r in B5252)==[2021,2022,2022,2024,2024]
# 对账5247: 去2025余5 r中位0.3245/均值0.4008/entered中位3/均值4.4; B组r中位0.2865/entered中位24
assert abs(float(np.median([r["r"] for r in A5252_keep]))-0.3245)<5e-4
assert abs(float(np.mean([r["r"] for r in A5252_keep]))-0.4008)<5e-4
assert float(np.median([r["entered"] for r in A5252_keep]))==3.0
assert abs(float(np.mean([r["entered"] for r in A5252_keep]))-4.4)<1e-9
assert abs(float(np.median([r["r"] for r in B5252]))-0.2865)<5e-4
assert float(np.median([r["entered"] for r in B5252]))==24.0
for gname,grp in [("A去2025余",A5252_keep),("A去2025删去",A5252_drop),("B边际",B5252)]:
    for r in grp:
        print(f"[AUDIT5252 {gname} TRADE] half={r['half']} {r['sym']} entry={r['entry_date']} year={r['year']} "
              f"r={r['r']:.4f} freq={r['freq']}/30 entered={r['entered']}/30 cond={r['cond']:.4f} rank_med={r['rank_med']:.1f} hold={r['hold']}")
    yc=Counter(r["year"] for r in grp)
    print(f"[AUDIT5252 {gname} YEAR] n={len(grp)} distinct_year=" + ",".join(f"{y}:{yc.get(y,0)}" for y in range(2021,2027))
          + f" year_list={sorted(r['year'] for r in grp)} half_odd={sum(r['half']=='ODD奇' for r in grp)} half_even={sum(r['half']=='EVEN偶' for r in grp)}"
          + f" r>=0.40_n={sum(r['r']>=0.40 for r in grp)}/{len(grp)} r>=0.60_n={sum(r['r']>=0.60 for r in grp)}/{len(grp)}")
    for key in ["r","entered","freq","cond","rank_med"]:
        vals=np.array([r[key] for r in grp],float)
        print(f"[AUDIT5252 {gname} DIST {key}] n={len(grp)} min={vals.min():.4f} p25={np.percentile(vals,25):.4f} "
              f"med={np.median(vals):.4f} p75={np.percentile(vals,75):.4f} max={vals.max():.4f} mean={vals.mean():.4f} "
              f"width={vals.max()-vals.min():.4f} sum={vals.sum():.4f} sorted=" + ",".join(f"{x:.4f}" for x in sorted(vals)))
# 余5 vs B: 中位/均值差、区间重叠、成对胜负(25对, 描述性不做t)
for key,lab in [("r","毛收益r"),("entered","入选种子数"),("freq","头部频次"),("cond","cond"),("rank_med","名次中位")]:
    av=np.array([r[key] for r in A5252_keep],float); bv=np.array([r[key] for r in B5252],float)
    full8=np.array([r[key] for r in A5242],float)
    gt=sum(1 for x in av for y in bv if x>y); lt=sum(1 for x in av for y in bv if x<y); eq=sum(1 for x in av for y in bv if x==y)
    print(f"[AUDIT5252 Akeep_vs_B {key} {lab}] Akeep_med={np.median(av):.4f} B_med={np.median(bv):.4f} med_diff={np.median(av)-np.median(bv):+.4f} "
          f"Akeep_mean={av.mean():.4f} B_mean={bv.mean():.4f} mean_diff={av.mean()-bv.mean():+.4f} "
          f"Afull8_med_diff={np.median(full8)-np.median(bv):+.4f} Afull8_mean_diff={full8.mean()-bv.mean():+.4f} "
          f"Akeep_range={av.min():.4f}-{av.max():.4f} B_range={bv.min():.4f}-{bv.max():.4f} "
          f"Akeep_in_B_range={sum(bv.min()<=x<=bv.max() for x in av)}/5 B_in_Akeep_range={sum(av.min()<=x<=av.max() for x in bv)}/5 "
          f"range_overlap={'yes' if max(av.min(),bv.min())<=min(av.max(),bv.max()) else 'no'} "
          f"gap_if_disjoint={max(av.min(),bv.min())-min(av.max(),bv.max()):+.4f} pairwise_AgtB={gt}/25 AltB={lt}/25 AeqB={eq}/25")
# 年份共现与分半
for y in range(2021,2027):
    print(f"[AUDIT5252 YEARCLUSTER {y}] Akeep_n={sum(r['year']==y for r in A5252_keep)} Adrop2025_n={sum(r['year']==y for r in A5252_drop)} B_n={sum(r['year']==y for r in B5252)} "
          f"Akeep_r=" + ",".join(f"{r['r']:.4f}" for r in A5252_keep if r['year']==y)
          + " B_r=" + ",".join(f"{r['r']:.4f}" for r in B5252 if r['year']==y))
for name in ["ODD奇","EVEN偶"]:
    for gname,grp0 in [("Akeep",A5252_keep),("B",B5252)]:
        grp=[r for r in grp0 if r["half"]==name]
        print(f"[AUDIT5252 HALF {name} {gname}] n={len(grp)} years={sorted(r['year'] for r in grp)} "
              f"r_med={np.median([r['r'] for r in grp]):.4f} r_list=" + ",".join(f"{r['r']:.4f}" for r in sorted(grp,key=lambda x:-x['r']))
              + f" entered_med={np.median([r['entered'] for r in grp]):.1f} entered_list={sorted(r['entered'] for r in grp)} freq_list={sorted(r['freq'] for r in grp)}")
# 集中度: 删去2025占全A r和份额; 余5/B各自最大笔与前2笔占组内r和
rs_keep=sorted([r["r"] for r in A5252_keep],reverse=True); rs_drop=sorted([r["r"] for r in A5252_drop],reverse=True); rs_b=sorted([r["r"] for r in B5252],reverse=True)
print(f"[AUDIT5252 CONC] Afull_r_sum={sum(rs_keep)+sum(rs_drop):.4f} drop2025_r_sum={sum(rs_drop):.4f} drop_share={sum(rs_drop)/(sum(rs_keep)+sum(rs_drop)):.4f} "
      f"Akeep_r_sum={sum(rs_keep):.4f} Akeep_top1_share={rs_keep[0]/sum(rs_keep):.4f} Akeep_top2_share={sum(rs_keep[:2])/sum(rs_keep):.4f} "
      f"Akeep_bottom3_r={','.join(f'{x:.4f}' for x in sorted(rs_keep)[:3])} Akeep_bottom3_share={sum(sorted(rs_keep)[:3])/sum(rs_keep):.4f} "
      f"B_r_sum={sum(rs_b):.4f} B_top1_share={rs_b[0]/sum(rs_b):.4f} B_top2_share={sum(rs_b[:2])/sum(rs_b):.4f} "
      f"Akeep_r_width={max(rs_keep)-min(rs_keep):.4f} B_r_width={max(rs_b)-min(rs_b):.4f} width_ratio={(max(rs_keep)-min(rs_keep))/(max(rs_b)-min(rs_b)):.2f} "
      f"Akeep_min_minus_B_max={min(rs_keep)-max(rs_b):+.4f} Akeep_med_minus_B_max={float(np.median(rs_keep))-max(rs_b):+.4f}")
print("[AUDIT5252 NOTE] 去2025为事后删年、A/B分型与r/entered/freq/cond/rank均为事后量; 区间不重叠/成对25对为分型定义延续, n=5/5不做t、不扫阈值、不立年份或构成过滤")


# ---- 5257 新增: A去2025余5删最大笔sz002835后余4 vs B组5 (续5252, 只审计不立过滤) ----
A5257_dropmax=[r for r in A5252_keep if r["sym"]=="sz002835"]
A5257_keep=sorted([r for r in A5252_keep if r["sym"]!="sz002835"],key=lambda r:-r["r"])
B5257=B5252
assert len(A5257_dropmax)==1 and len(A5257_keep)==4 and len(B5257)==5
assert A5257_dropmax[0]["r"]==max(r["r"] for r in A5252_keep)
assert abs(A5257_dropmax[0]["r"]-0.6540)<5e-4 and A5257_dropmax[0]["entered"]==8 and A5257_dropmax[0]["year"]==2023
assert sorted(r["year"] for r in A5257_keep)==[2024,2024,2026,2026]
assert sorted(r["sym"] for r in A5257_keep)==["sh600561","sh603895","sh603988","sz002856"]
# 对账5252锚: 余5 r中位0.3245/均值0.4008/entered中位3/均值4.4; B r中位0.2865/entered中位24
assert abs(float(np.median([r["r"] for r in A5252_keep]))-0.3245)<5e-4
assert abs(float(np.mean([r["r"] for r in A5252_keep]))-0.4008)<5e-4
assert float(np.median([r["entered"] for r in A5252_keep]))==3.0
assert abs(float(np.mean([r["entered"] for r in A5252_keep]))-4.4)<1e-9
assert abs(float(np.median([r["r"] for r in B5257]))-0.2865)<5e-4
assert float(np.median([r["entered"] for r in B5257]))==24.0
for gname,grp in [("A余4",A5257_keep),("A删最大笔",A5257_dropmax),("B边际",B5257)]:
    for r in grp:
        print(f"[AUDIT5257 {gname} TRADE] half={r['half']} {r['sym']} entry={r['entry_date']} year={r['year']} "
              f"r={r['r']:.4f} freq={r['freq']}/30 entered={r['entered']}/30 cond={r['cond']:.4f} rank_med={r['rank_med']:.1f} hold={r['hold']}")
    yc=Counter(r["year"] for r in grp)
    print(f"[AUDIT5257 {gname} YEAR] n={len(grp)} distinct_year=" + ",".join(f"{y}:{yc.get(y,0)}" for y in range(2021,2027))
          + f" year_list={sorted(r['year'] for r in grp)} half_odd={sum(r['half']=='ODD奇' for r in grp)} half_even={sum(r['half']=='EVEN偶' for r in grp)}"
          + f" r>=0.40_n={sum(r['r']>=0.40 for r in grp)}/{len(grp)} r>=0.60_n={sum(r['r']>=0.60 for r in grp)}/{len(grp)}")
    for key in ["r","entered","freq","cond","rank_med"]:
        vals=np.array([r[key] for r in grp],float)
        print(f"[AUDIT5257 {gname} DIST {key}] n={len(grp)} min={vals.min():.4f} p25={np.percentile(vals,25):.4f} "
              f"med={np.median(vals):.4f} p75={np.percentile(vals,75):.4f} max={vals.max():.4f} mean={vals.mean():.4f} "
              f"width={vals.max()-vals.min():.4f} sum={vals.sum():.4f} sorted=" + ",".join(f"{x:.4f}" for x in sorted(vals)))
for key,lab in [("r","毛收益r"),("entered","入选种子数"),("freq","头部频次"),("cond","cond"),("rank_med","名次中位")]:
    av=np.array([r[key] for r in A5257_keep],float); bv=np.array([r[key] for r in B5257],float)
    keep5=np.array([r[key] for r in A5252_keep],float); full8=np.array([r[key] for r in A5242],float)
    gt=sum(1 for x in av for y in bv if x>y); lt=sum(1 for x in av for y in bv if x<y); eq=sum(1 for x in av for y in bv if x==y)
    print(f"[AUDIT5257 Akeep4_vs_B {key} {lab}] Akeep4_med={np.median(av):.4f} B_med={np.median(bv):.4f} med_diff={np.median(av)-np.median(bv):+.4f} "
          f"Akeep4_mean={av.mean():.4f} B_mean={bv.mean():.4f} mean_diff={av.mean()-bv.mean():+.4f} "
          f"Akeep5_med_diff={np.median(keep5)-np.median(bv):+.4f} Akeep5_mean_diff={keep5.mean()-bv.mean():+.4f} "
          f"Afull8_med_diff={np.median(full8)-np.median(bv):+.4f} Afull8_mean_diff={full8.mean()-bv.mean():+.4f} "
          f"Akeep4_range={av.min():.4f}-{av.max():.4f} B_range={bv.min():.4f}-{bv.max():.4f} "
          f"Akeep4_in_B_range={sum(bv.min()<=x<=bv.max() for x in av)}/4 B_in_Akeep4_range={sum(av.min()<=x<=av.max() for x in bv)}/5 "
          f"range_overlap={'yes' if max(av.min(),bv.min())<=min(av.max(),bv.max()) else 'no'} "
          f"gap_if_disjoint={max(av.min(),bv.min())-min(av.max(),bv.max()):+.4f} pairwise_AgtB={gt}/20 AltB={lt}/20 AeqB={eq}/20")
for y in range(2021,2027):
    print(f"[AUDIT5257 YEARCLUSTER {y}] Akeep4_n={sum(r['year']==y for r in A5257_keep)} Adropmax_n={sum(r['year']==y for r in A5257_dropmax)} B_n={sum(r['year']==y for r in B5257)} "
          f"Akeep4_r=" + ",".join(f"{r['r']:.4f}" for r in A5257_keep if r['year']==y)
          + " B_r=" + ",".join(f"{r['r']:.4f}" for r in B5257 if r['year']==y))
for name in ["ODD奇","EVEN偶"]:
    for gname,grp0 in [("Akeep4",A5257_keep),("B",B5257)]:
        grp=[r for r in grp0 if r["half"]==name]
        print(f"[AUDIT5257 HALF {name} {gname}] n={len(grp)} years={sorted(r['year'] for r in grp)} "
              f"r_med={np.median([r['r'] for r in grp]):.4f} r_list=" + ",".join(f"{r['r']:.4f}" for r in sorted(grp,key=lambda x:-x['r']))
              + f" entered_med={np.median([r['entered'] for r in grp]):.1f} entered_list={sorted(r['entered'] for r in grp)} freq_list={sorted(r['freq'] for r in grp)}")
rs_keep4=sorted([r["r"] for r in A5257_keep],reverse=True); rs_keep5=sorted([r["r"] for r in A5252_keep],reverse=True)
rs_drop25=sorted([r["r"] for r in A5252_drop],reverse=True); rs_b=sorted([r["r"] for r in B5257],reverse=True)
r_dropmax=A5257_dropmax[0]["r"]
print(f"[AUDIT5257 CONC] Afull_r_sum={sum(rs_keep5)+sum(rs_drop25):.4f} drop2025_r_sum={sum(rs_drop25):.4f} drop2025_share={sum(rs_drop25)/(sum(rs_keep5)+sum(rs_drop25)):.4f} "
      f"Akeep5_r_sum={sum(rs_keep5):.4f} dropmax_r={r_dropmax:.4f} dropmax_share_of_keep5={r_dropmax/sum(rs_keep5):.4f} "
      f"cumul_drop_r_sum={sum(rs_drop25)+r_dropmax:.4f} cumul_drop_share_of_full={ (sum(rs_drop25)+r_dropmax)/(sum(rs_keep5)+sum(rs_drop25)):.4f} "
      f"Akeep4_r_sum={sum(rs_keep4):.4f} Akeep4_share_of_full={sum(rs_keep4)/(sum(rs_keep5)+sum(rs_drop25)):.4f} "
      f"Akeep4_top1_share={rs_keep4[0]/sum(rs_keep4):.4f} Akeep4_top2_share={sum(rs_keep4[:2])/sum(rs_keep4):.4f} "
      f"Akeep4_bottom3_r={','.join(f'{x:.4f}' for x in sorted(rs_keep4)[:3])} Akeep4_bottom3_share={sum(sorted(rs_keep4)[:3])/sum(rs_keep4):.4f} "
      f"B_r_sum={sum(rs_b):.4f} B_top1_share={rs_b[0]/sum(rs_b):.4f} B_top2_share={sum(rs_b[:2])/sum(rs_b):.4f} "
      f"Akeep4_r_width={max(rs_keep4)-min(rs_keep4):.4f} B_r_width={max(rs_b)-min(rs_b):.4f} width_ratio={(max(rs_keep4)-min(rs_keep4))/(max(rs_b)-min(rs_b)):.2f} "
      f"Akeep4_min_minus_B_max={min(rs_keep4)-max(rs_b):+.4f} Akeep4_med_minus_B_max={float(np.median(rs_keep4))-max(rs_b):+.4f} "
      f"Akeep4_r_med={float(np.median(rs_keep4)):.4f} Akeep4_r_mean={float(np.mean(rs_keep4)):.4f} "
      f"Akeep4_entered_med={float(np.median([r['entered'] for r in A5257_keep])):.4f} Akeep4_entered_mean={float(np.mean([r['entered'] for r in A5257_keep])):.4f}")
print("[AUDIT5257 NOTE] 去2025+删最大笔均为事后删年/删笔、A/B分型与r/entered/freq/cond/rank均为事后量; 区间不重叠/成对20对为分型定义延续, n=4/5不做t、不扫阈值、不立年份或构成过滤")


# ---- 5262 新增: A余4删次大笔sh603895后余3 vs B组5 (续5257, 只审计不立过滤) ----
A5262_drop=[r for r in A5257_keep if r["sym"]=="sh603895"]
A5262_keep=sorted([r for r in A5257_keep if r["sym"]!="sh603895"],key=lambda r:-r["r"])
B5262=B5257
assert len(A5262_drop)==1 and len(A5262_keep)==3 and len(B5262)==5
# sh603895是余5次大笔(最大sz002835已删)、余4最大笔
assert sorted([r["r"] for r in A5252_keep],reverse=True)[1]==A5262_drop[0]["r"]
assert A5262_drop[0]["r"]==max(r["r"] for r in A5257_keep)
assert abs(A5262_drop[0]["r"]-0.4013)<5e-4 and A5262_drop[0]["entered"]==1 and A5262_drop[0]["year"]==2026 and A5262_drop[0]["half"]=="ODD奇"
assert sorted(r["sym"] for r in A5262_keep)==["sh600561","sh603988","sz002856"]
assert sorted(r["year"] for r in A5262_keep)==[2024,2024,2026]
# 对账5257锚: 余4 r中位0.3218/均值0.3374/entered中位2.0/均值3.5; B r中位0.2865/均值0.2814/entered中位24
assert abs(float(np.median([r["r"] for r in A5257_keep]))-0.3218)<5e-4
assert abs(float(np.mean([r["r"] for r in A5257_keep]))-0.3374)<5e-4
assert float(np.median([r["entered"] for r in A5257_keep]))==2.0
assert abs(float(np.mean([r["entered"] for r in A5257_keep]))-3.5)<1e-9
assert abs(float(np.median([r["r"] for r in B5262]))-0.2865)<5e-4
assert abs(float(np.mean([r["r"] for r in B5262]))-0.2814)<5e-4
assert float(np.median([r["entered"] for r in B5262]))==24.0
for gname,grp in [("A余3",A5262_keep),("A删次大笔",A5262_drop),("B边际",B5262)]:
    for r in grp:
        print(f"[AUDIT5262 {gname} TRADE] half={r['half']} {r['sym']} entry={r['entry_date']} year={r['year']} "
              f"r={r['r']:.4f} freq={r['freq']}/30 entered={r['entered']}/30 cond={r['cond']:.4f} rank_med={r['rank_med']:.1f} hold={r['hold']}")
    yc=Counter(r["year"] for r in grp)
    print(f"[AUDIT5262 {gname} YEAR] n={len(grp)} distinct_year=" + ",".join(f"{y}:{yc.get(y,0)}" for y in range(2021,2027))
          + f" year_list={sorted(r['year'] for r in grp)} half_odd={sum(r['half']=='ODD奇' for r in grp)} half_even={sum(r['half']=='EVEN偶' for r in grp)}"
          + f" r>=0.40_n={sum(r['r']>=0.40 for r in grp)}/{len(grp)} r>=0.60_n={sum(r['r']>=0.60 for r in grp)}/{len(grp)}")
    for key in ["r","entered","freq","cond","rank_med"]:
        vals=np.array([r[key] for r in grp],float)
        print(f"[AUDIT5262 {gname} DIST {key}] n={len(grp)} min={vals.min():.4f} p25={np.percentile(vals,25):.4f} "
              f"med={np.median(vals):.4f} p75={np.percentile(vals,75):.4f} max={vals.max():.4f} mean={vals.mean():.4f} "
              f"width={vals.max()-vals.min():.4f} sum={vals.sum():.4f} sorted=" + ",".join(f"{x:.4f}" for x in sorted(vals)))
for key,lab in [("r","毛收益r"),("entered","入选种子数"),("freq","头部频次"),("cond","cond"),("rank_med","名次中位")]:
    av=np.array([r[key] for r in A5262_keep],float); bv=np.array([r[key] for r in B5262],float)
    keep4=np.array([r[key] for r in A5257_keep],float); keep5=np.array([r[key] for r in A5252_keep],float); full8=np.array([r[key] for r in A5242],float)
    gt=sum(1 for x in av for y in bv if x>y); lt=sum(1 for x in av for y in bv if x<y); eq=sum(1 for x in av for y in bv if x==y)
    print(f"[AUDIT5262 Akeep3_vs_B {key} {lab}] Akeep3_med={np.median(av):.4f} B_med={np.median(bv):.4f} med_diff={np.median(av)-np.median(bv):+.4f} "
          f"Akeep3_mean={av.mean():.4f} B_mean={bv.mean():.4f} mean_diff={av.mean()-bv.mean():+.4f} "
          f"Akeep4_med_diff={np.median(keep4)-np.median(bv):+.4f} Akeep4_mean_diff={keep4.mean()-bv.mean():+.4f} "
          f"Akeep5_med_diff={np.median(keep5)-np.median(bv):+.4f} Akeep5_mean_diff={keep5.mean()-bv.mean():+.4f} "
          f"Afull8_med_diff={np.median(full8)-np.median(bv):+.4f} Afull8_mean_diff={full8.mean()-bv.mean():+.4f} "
          f"Akeep3_range={av.min():.4f}-{av.max():.4f} B_range={bv.min():.4f}-{bv.max():.4f} "
          f"Akeep3_in_B_range={sum(bv.min()<=x<=bv.max() for x in av)}/3 B_in_Akeep3_range={sum(av.min()<=x<=av.max() for x in bv)}/5 "
          f"range_overlap={'yes' if max(av.min(),bv.min())<=min(av.max(),bv.max()) else 'no'} "
          f"gap_if_disjoint={max(av.min(),bv.min())-min(av.max(),bv.max()):+.4f} pairwise_AgtB={gt}/15 AltB={lt}/15 AeqB={eq}/15")
for y in range(2021,2027):
    print(f"[AUDIT5262 YEARCLUSTER {y}] Akeep3_n={sum(r['year']==y for r in A5262_keep)} Adrop2nd_n={sum(r['year']==y for r in A5262_drop)} B_n={sum(r['year']==y for r in B5262)} "
          f"Akeep3_r=" + ",".join(f"{r['r']:.4f}" for r in A5262_keep if r['year']==y)
          + " B_r=" + ",".join(f"{r['r']:.4f}" for r in B5262 if r['year']==y))
for name in ["ODD奇","EVEN偶"]:
    for gname,grp0 in [("Akeep3",A5262_keep),("B",B5262)]:
        grp=[r for r in grp0 if r["half"]==name]
        print(f"[AUDIT5262 HALF {name} {gname}] n={len(grp)} years={sorted(r['year'] for r in grp)} "
              f"r_med={np.median([r['r'] for r in grp]):.4f} r_list=" + ",".join(f"{r['r']:.4f}" for r in sorted(grp,key=lambda x:-x['r']))
              + f" entered_med={np.median([r['entered'] for r in grp]):.1f} entered_list={sorted(r['entered'] for r in grp)} freq_list={sorted(r['freq'] for r in grp)}")
rs_keep3=sorted([r["r"] for r in A5262_keep],reverse=True); rs_keep4=sorted([r["r"] for r in A5257_keep],reverse=True)
rs_keep5=sorted([r["r"] for r in A5252_keep],reverse=True); rs_drop25=sorted([r["r"] for r in A5252_drop],reverse=True); rs_b=sorted([r["r"] for r in B5262],reverse=True)
r_drop2=A5262_drop[0]["r"]; full_sum=sum(rs_keep5)+sum(rs_drop25); cumul=sum(rs_drop25)+r_dropmax+r_drop2
print(f"[AUDIT5262 CONC] Afull_r_sum={full_sum:.4f} drop2025_r_sum={sum(rs_drop25):.4f} dropmax_r={r_dropmax:.4f} drop2nd_r={r_drop2:.4f} "
      f"drop2nd_share_of_keep4={r_drop2/sum(rs_keep4):.4f} cumul_drop_n=5/8 cumul_drop_r_sum={cumul:.4f} cumul_drop_share_of_full={cumul/full_sum:.4f} "
      f"Akeep3_r_sum={sum(rs_keep3):.4f} Akeep3_share_of_full={sum(rs_keep3)/full_sum:.4f} "
      f"Akeep3_top1_share={rs_keep3[0]/sum(rs_keep3):.4f} Akeep3_top2_share={sum(rs_keep3[:2])/sum(rs_keep3):.4f} "
      f"B_r_sum={sum(rs_b):.4f} B_top1_share={rs_b[0]/sum(rs_b):.4f} B_top2_share={sum(rs_b[:2])/sum(rs_b):.4f} "
      f"Akeep3_r_width={max(rs_keep3)-min(rs_keep3):.4f} B_r_width={max(rs_b)-min(rs_b):.4f} width_ratio={(max(rs_keep3)-min(rs_keep3))/(max(rs_b)-min(rs_b)):.2f} "
      f"Akeep3_min_minus_B_max={min(rs_keep3)-max(rs_b):+.4f} Akeep3_med_minus_B_max={float(np.median(rs_keep3))-max(rs_b):+.4f} "
      f"Akeep3_r_med={float(np.median(rs_keep3)):.4f} Akeep3_r_mean={float(np.mean(rs_keep3)):.4f} "
      f"Akeep3_entered_med={float(np.median([r['entered'] for r in A5262_keep])):.4f} Akeep3_entered_mean={float(np.mean([r['entered'] for r in A5262_keep])):.4f}")
print("[AUDIT5262 NOTE] 去2025+删最大笔+删次大笔均为事后删年/删笔、A/B分型与r/entered/freq/cond/rank均为事后量; 余3中位即中间笔, n=3/5成对15对不做t、不扫阈值、不立年份或构成过滤")

# 对账assert 5215/5219关键数
odd_med=float(np.median(results["ODD奇"][0]["dt10"])); even_med=float(np.median(results["EVEN偶"][0]["dt10"]))
odd_seg=results["ODD奇"][1]
print(f"ASSERT5215 ODD dettail10 med={odd_med:.4f} target1.1587 seg_restart={odd_seg[0]:.4f}/{odd_seg[1]:.4f} target0.9874/0.9258 EVEN med={even_med:.4f} target1.5733 FULL med={np.median(full['dt10']):.4f} target1.5960")
assert abs(odd_med-1.1587)<5e-4 and abs(odd_seg[0]-0.9874)<5e-4 and abs(odd_seg[1]-0.9258)<5e-4
assert abs(even_med-1.5733)<5e-4 and abs(float(np.median(full["dt10"]))-1.5960)<5e-4
print("formal_pass=0 (5262 distinct低频A组余4删次大笔sh603895后余3笔构成vs B组5笔事后审计;freq/entered/cond/r不可执行;只审计不立过滤不报过线;新增试验0;62纸面HOLD 0/30不变)")
