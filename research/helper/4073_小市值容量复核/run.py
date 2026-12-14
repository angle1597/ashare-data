#!/usr/bin/env python3
"""4073 62候选小市值容量复核: 4060小档(笔数85.70%)入场成交额分布 x 4054容量曲线/冲击判据, 合并判单票金额上限.
只归因/容量判定, 不改选股、不调参. 小档定义与市值口径同4060, 成交额与冲击模型同4054(k假设未核实).
先复现0.5%终值中位2.7307与小档占比0.8570双assert. formal_pass=0. 试验=1冻结规则x小档x3金额x3系数描述.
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

# ---------- 4060 市值分层 (描述性, 不选层) ----------
# 市值口径写死: 信号日t-1收盘价Cf[t-1] x totalShare(PIT: fin_bs中pubDate<=信号日的最新一期总股本),
# 分位=信号日elig宇宙内市值百分位; 三档: 小<=1/3, 中(1/3,2/3], 大>2/3. 市值缺失单列unknown.
# 终值贡献: 每种子 sum(cap_ent*net) 按档加总, 档间加总=已实现增益, 与终值-1差为期末未平仓浮盈残差(单列), 报30种子均值与占总增益份额.
import datetime, gzip, csv
from collections import defaultdict
fin_path = W/"18w-work/data/fin_bs.csv.gz"
print(f"FIN_SRC {fin_path} fields=code,pubDate,statDate,totalShare,liqaShare")
sym_idx = {s: i for i, s in enumerate(syms)}
recs = defaultdict(list)
with gzip.open(fin_path, "rt") as f:
    for row in csv.DictReader(f):
        code = row["code"].replace(".", "")  # fin_bs sh.600000 -> 面板 sh600000
        if code in sym_idx and row["totalShare"]:
            try: ts = float(row["totalShare"])
            except ValueError: continue
            if ts > 0: recs[code].append((row["pubDate"], ts))
TS = np.full((T, N), np.nan)
day_arr = np.array(days)
for code, lst in recs.items():
    lst.sort(); pubs = np.array([x[0] for x in lst]); vals = np.array([x[1] for x in lst])
    k = np.searchsorted(pubs, day_arr, side="right") - 1
    ok = k >= 0
    TS[ok, sym_idx[code]] = vals[k[ok]]
print(f"FIN codes_in_panel={len(recs)}/{N} totalShare_coverage_cells={np.isfinite(TS).mean():.4f}")
MKTCAP = Cf * TS  # 元
pct_mkt = np.full((T, N), np.nan); cuts = []
for t in range(s-1, e):
    ii = np.where(elig[t] & np.isfinite(MKTCAP[t]) & (MKTCAP[t] > 0))[0]
    if len(ii) < 300: continue
    o = np.argsort(np.argsort(MKTCAP[t, ii])); pct_mkt[t, ii] = (o+0.5)/len(ii)
    cuts.append(np.percentile(MKTCAP[t, ii]/1e8, [100/3, 200/3]))
cuts = np.array(cuts)
print(f"ELIG_MKTCAP_CUTS_YI median_tercile1={np.median(cuts[:,0]):.2f} median_tercile2={np.median(cuts[:,1]):.2f} days={len(cuts)}")
elig_cov = np.isfinite(MKTCAP[s:e][elig[s:e]]).mean()
print(f"ELIG_MKTCAP_COVERAGE {elig_cov:.4f}")

def tier_of(p):
    if not np.isfinite(p): return "unknown"
    return "small" if p <= 1/3 else ("mid" if p <= 2/3 else "large")

def weekly_t(trs):
    g = defaultdict(list)
    for ent, rn in trs:
        g[datetime.date.fromisoformat(days[ent]).isocalendar()[:2]].append(rn)
    wm = np.array([np.mean(v) for v in g.values()])
    t_ = float(wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm)))) if len(wm) > 1 else float("nan")
    return len(wm), float(wm.mean()), t_

cands = cand_lists(s, e)
seeds = list(range(30)); cost = 0.005
terms, dds, per_seed = [], [], []
all_tr = []  # (seed, ent, exit, i, net, cap_ent, tier, pct, mktcap_yi)
for sd in seeds:
    eq, tr = run(sd, cost, s, e, cands, P_coarse)
    terms.append(eq[-1]); dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    rows = []
    for ent, ex, i, r, rn, ce in tr:
        p = pct_mkt[ent-1, i]; mc = MKTCAP[ent-1, i]/1e8
        row = (sd, ent, ex, i, rn, ce, tier_of(p), p, mc)
        rows.append(row); all_tr.append(row)
    per_seed.append(rows)
terms = np.array(terms)
med = float(np.median(terms))
print(f"FULL cost=0.0050 med={med:.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} dd_med={np.median(dds):.4f} trades_med={np.median([len(x) for x in per_seed]):.0f} trades_pooled={len(all_tr)} mean_term={terms.mean():.4f}")
assert abs(med-2.7307) < 0.00005, "replica failed"
print("REPLICA_OK med=2.7307")

# ---------- 4073 小市值容量复核 (4060分档 x 4054容量, 只判定不改选股/不调参) ----------
# 小档定义同4060: 信号日elig宇宙市值百分位<=1/3 (市值=信号日收盘x totalShare PIT).
# 成交额同4054: bs amt(元, 入场/离场日实际成交额, 缺失回退 C*V*100).
# 冲击模型同4054(假设未核实): 单边=k*sqrt(单票金额/当日成交额), 往返=入场+离场, k=0.05/0.10/0.20全报.
# 单票上限判据(预先写死, 沿用4054): (a)中位占比<=0.5% (b)p90占比<=1% (c)k=0.10往返冲击中位<=0.5%(与0.5%成本假设自洽);
# 上限=三判据各自最大金额的最小值. 另报k=0.05/0.20下(c)的敏感性与8槽总资金=8x上限.
BS_AMT = bs['amt'].astype(float)
def amt_at(t, i):
    a = BS_AMT[t, i]
    return a if np.isfinite(a) and a > 0 else AMT[t, i]*100.0
for tier in ("small", "mid", "large", "all"):
    trs = all_tr if tier == "all" else [x for x in all_tr if x[6] == tier]
    print(f"TIER_SHARE {tier} n={len(trs)} share={len(trs)/len(all_tr):.4f} net_mean={np.mean([x[4] for x in trs]):.5f} mktcap_yi_med={np.nanmedian([x[8] for x in trs]):.2f}")
small = [x for x in all_tr if x[6] == "small"]
assert abs(len(small)/len(all_tr) - 0.8570) < 0.00005, "4060 small share replica failed"
print("REPLICA_4060_SMALL_SHARE_OK 0.8570")
def cap_block(lab, trs):
    ent = np.array([amt_at(x[1], x[3]) for x in trs], float)
    ex = np.array([amt_at(x[2], x[3]) for x in trs], float)
    ok = (ent > 0) & (ex > 0)
    print(f"AMT_OK {lab} n={int(ok.sum())}/{len(ent)} zero_or_missing={int((~ok).sum())} bs_missing_entry={int(sum(1 for x in trs if not (np.isfinite(BS_AMT[x[1], x[3]]) and BS_AMT[x[1], x[3]] > 0)))}")
    ent, ex = ent[ok], ex[ok]
    def q(a): return f"p10={np.percentile(a,10)/1e4:.1f} p25={np.percentile(a,25)/1e4:.1f} med={np.median(a)/1e4:.1f} p75={np.percentile(a,75)/1e4:.1f} p90={np.percentile(a,90)/1e4:.1f} p99={np.percentile(a,99)/1e4:.1f} min={a.min()/1e4:.1f} max={a.max()/1e4:.1f} (wan_yuan)"
    print(f"ENTRY_AMT {lab} " + q(ent))
    print(f"EXIT_AMT {lab} " + q(ex))
    for amt_wan in (1, 5, 20):
        part = amt_wan*1e4/ent
        print(f"PART {lab} amt_wan={amt_wan} med_pct={np.median(part)*100:.4f} p90_pct={np.percentile(part,90)*100:.4f} p99_pct={np.percentile(part,99)*100:.4f} max_pct={part.max()*100:.4f} gt1pct_share={(part>0.01).mean():.4f} gt5pct_share={(part>0.05).mean():.4f} gt0.5pct_share={(part>0.005).mean():.4f}")
        for k in (0.05, 0.10, 0.20):
            imp_rt = k*(np.sqrt(part) + np.sqrt(amt_wan*1e4/ex))
            print(f"IMPACT {lab} amt_wan={amt_wan} k={k:.2f} rt_med_pct={np.median(imp_rt)*100:.4f} rt_p90_pct={np.percentile(imp_rt,90)*100:.4f} rt_p99_pct={np.percentile(imp_rt,99)*100:.4f} rt_gt0.5pct_share={(imp_rt>0.005).mean():.4f}")
    for amt_wan in (0.5, 1, 2, 5, 10, 20):
        part = amt_wan*1e4/ent
        imp_rt = 0.10*(np.sqrt(part) + np.sqrt(amt_wan*1e4/ex))
        print(f"CURVE {lab} amt_wan={amt_wan} med_part_pct={np.median(part)*100:.4f} p90_part_pct={np.percentile(part,90)*100:.4f} gt1pct_share={(part>0.01).mean():.4f} rt_med_pct_k0.10={np.median(imp_rt)*100:.4f} rt_p90_pct_k0.10={np.percentile(imp_rt,90)*100:.4f}")
    # 三判据最大金额(万元): (a)(b)解析解; (c)往返冲击正比sqrt(金额), 由1万档缩放
    cap_a = 0.005*np.median(ent)/1e4
    cap_b = 0.01*np.percentile(ent, 10)/1e4
    caps = {}
    for k in (0.05, 0.10, 0.20):
        rt1 = np.median(k*(np.sqrt(1e4/ent) + np.sqrt(1e4/ex)))
        caps[k] = 1.0*(0.005/rt1)**2
    cap_c = caps[0.10]
    cap_min = min(cap_a, cap_b, cap_c)
    print(f"CAP {lab} a_medpart0.5pct_wan={cap_a:.2f} b_p90part1pct_wan={cap_b:.2f} c_rtmed0.5pct_k0.10_wan={cap_c:.2f} c_k0.05_wan={caps[0.05]:.2f} c_k0.20_wan={caps[0.20]:.2f} cap_min_wan={cap_min:.2f} binding={'a' if cap_min==cap_a else ('b' if cap_min==cap_b else 'c')} slots8_total_wan={8*cap_min:.2f}")
    return cap_min
cap_small = cap_block("small", small)
cap_all = cap_block("all", all_tr)
print(f"VERDICT small_cap_wan={cap_small:.2f} all_cap_wan={cap_all:.2f} ratio_small_all={cap_small/cap_all:.4f}")
print("NOTE impact k assumed unverified; paper slippage 0/30; cap is capacity judgement only, no rule change")
print("TRIALS configs=1 frozen rule x small tier x 3 amounts x 3 k, descriptive")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
