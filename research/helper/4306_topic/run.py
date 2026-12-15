#!/usr/bin/env python3
"""4306 冷门池62剔除涨停次日开盘买不进票后的收益衰减量化: paper only, 只判定不调参.
机制: 若62终值靠假装买进次日开盘封死涨停(买不进)的票撑起, 剔除后应明显衰减;
若剔除后终值/回撤/周t基本不变, 封死买不进不是62收益来源.
62基线=爆发日变体(3071/3077冻结,信号层与组合引擎逐字复用4305 run.py):
主板前缀,上市>=120日,价>=3,PIT isST剔除,近60日无|单日收益|>25%,
候选=20日涨幅分位>0.6+20日均成交额分位<=0.2+相对60日高回撤分位<=0.2;
T日信号,T+1收盘买(复核资格/有成交/非收盘封涨停,T+1可执行),8槽等权,持10日收盘卖,
封跌停/停牌顺延,往返成本退出时扣;爆发日(信号日候选数>20)不进槽.
窗口2021-01-04..2026-11-30,30种子0-29,锚点全池0.5%成本终值中位2.7307(assert).
剔除写死(4224主口径): 入场候选实例(爆发日跳过+T+1复核后)中, 信号次日
(=入场日en)开盘封死涨停 O[en]/C[T]-1>=9.5% 者剔除, 其余同引擎重跑.
注: 原引擎已剔入场日收盘封涨停(~luS), 故本项增量剔除=开盘封死但收盘已开板者;
另报非爆发日信号候选全集(复核前)的开盘封死数/与收盘封死重叠, 对账4224的0.4433%
(4224为data-3y 2024-06起信号、开盘买口径, 分母不同, 只作量级对照).
O缺失/<=0者不判封死、保留并计数单列. 附>=9.8%与严格一字((H-L)[en]/C[T]<=0.1%)计数, 不另跑.
每组(全池BASE/剔除版EXCL) x 窗口(全窗/2021-2023/2024-2026,子段独立起算终值)
x 往返成本(0.25%/0.5%/1%) x 30种子,报终值中位(p10/p90)/净最大回撤中位/周t中位/交易中位,
及EXCL-BASE差与终值比值. 日NAV/周t同4305/4279口径.
同种子但候选表变化会改变rng抽选路径, 终值差含种子路径噪声, 以30种子中位读.
只判定不调参: 不扫9.5%阈值、不改处理方式(不顺延/不留现金槽), formal_pass=0, trial_count=1."""
import sys, os, time, pathlib, warnings, hashlib, datetime
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0 = time.time()
W = pathlib.Path.home() / "workspace"
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()[:16]
print('SHA cache_full5_v2', sha(W/"18w-work/data/cache_full5_v2.npz"),
      'bs_aligned_v2', sha(W/"18w-work/bs_aligned_v2.npz"))
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
print("SEALED 主口径 O[en]/C[T]-1>=9.5% (en=T+1入场日, 4224口径); 附>=9.8%, 严格一字=主口径&(H-L)[en]/C[T]<=0.1%")

# ---------- 冷门引擎信号层 (4305/4222/3077 verbatim) ----------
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
P = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
e1 = max(i for i, x in enumerate(days) if x <= '2023-12-31')
s2 = days.index(next(x for x in days if x >= '2024-01-01'))
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
burst = [t for t in sig if int(mask[t].sum()) > 20]
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} sig_days={len(sig)} seg1={days[s]}..{days[e1]} seg2={days[s2]}..{days[e]}")
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} cand_total={int(cn.sum())} burst_days={len(burst)} burst_cand={int(sum(int(mask[t].sum()) for t in burst))} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f}")

# ---------- 策略入场候选 (4305 verbatim: 爆发日跳过, T+1复核) ----------
strat_cands = {}
for t in range(s, e):
    if int(mask[t-1].sum()) > 20:
        continue
    ii = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
    if len(ii):
        strat_cands[t] = ii
entry_days = sorted(strat_cands)
n_base = int(sum(len(v) for v in strat_cands.values()))
print(f"ENTRY entry_days={len(entry_days)} strat_cand_total={n_base} "
      f"cand/entryday median={np.median([len(v) for v in strat_cands.values()]):.1f}")

# ---------- 开盘封死判定 (4224口径) ----------
def sealed_flags(t_en, ii):
    """入场日t_en, 信号日t_en-1. 返回 (sealed95, sealed98, oneword, o_missing) 布尔数组."""
    prev_c = Cf[t_en-1, ii]; o = O[t_en, ii]
    o_missing = ~(np.isfinite(o) & (o > 0) & np.isfinite(prev_c) & (prev_c > 0))
    gap = np.where(o_missing, -np.inf, o/np.where(prev_c > 0, prev_c, np.nan)-1)
    sealed95 = gap >= 0.095
    sealed98 = gap >= 0.098
    rng = (Hf[t_en, ii]-Lf[t_en, ii])/np.where(prev_c > 0, prev_c, np.nan)
    oneword = sealed95 & (rng <= 0.001)
    return sealed95, sealed98, oneword, o_missing

# 对账漏斗: 非爆发日信号候选全集(复核前) 的开盘封死/收盘封死重叠
pre_n = pre_sealed = pre_sealed98 = pre_oneword = pre_close_sealed = pre_both = pre_omiss = 0
for t in range(s, e):
    if int(mask[t-1].sum()) > 20:
        continue
    ii = np.where(mask[t-1])[0]
    if not len(ii):
        continue
    s95, s98, ow, om = sealed_flags(t, ii)
    cs = luS[t, ii]
    pre_n += len(ii); pre_sealed += int(s95.sum()); pre_sealed98 += int(s98.sum())
    pre_oneword += int(ow.sum()); pre_close_sealed += int(cs.sum())
    pre_both += int((s95 & cs).sum()); pre_omiss += int(om.sum())
print(f"PRECHECK nonburst_sig_cand={pre_n} open_sealed95={pre_sealed} share={pre_sealed/pre_n:.4%} "
      f"open_sealed98={pre_sealed98} share98={pre_sealed98/pre_n:.4%} oneword={pre_oneword} share_ow={pre_oneword/pre_n:.4%} "
      f"close_sealed_luS={pre_close_sealed} share_close={pre_close_sealed/pre_n:.4%} both_open_close={pre_both} o_missing={pre_omiss}")
print("NOTE 4224对照: data-3y爆发日变体2707笔开盘封死12笔=0.4433% (2024-06起信号/开盘买口径/复核前分母, 与本项全窗复核前分母不同, 只读量级)")

# 入场候选(复核后)中剔除开盘封死 -> EXCL
excl_cands = {}
excl_by_year = {}; base_by_year = {}
n_excl = n_excl98 = n_oneword = n_omiss = 0
excl_entry_days = 0
for t in entry_days:
    ii = strat_cands[t]
    s95, s98, ow, om = sealed_flags(t, ii)
    y = days[t][:4]
    base_by_year[y] = base_by_year.get(y, 0) + len(ii)
    excl_by_year[y] = excl_by_year.get(y, 0) + int(s95.sum())
    n_excl += int(s95.sum()); n_excl98 += int(s98.sum())
    n_oneword += int(ow.sum()); n_omiss += int(om.sum())
    if s95.any():
        excl_entry_days += 1
    keep = ii[~s95]
    if len(keep):
        excl_cands[t] = keep
n_excl_pool = int(sum(len(v) for v in excl_cands.values()))
print(f"EXCLUDE entry_cand={n_base} open_sealed_excluded={n_excl} share={n_excl/n_base:.4%} "
      f"sealed98={n_excl98} share98={n_excl98/n_base:.4%} oneword={n_oneword} share_ow={n_oneword/n_base:.4%} "
      f"o_missing_kept={n_omiss} excl_entry_days={excl_entry_days}/{len(entry_days)} excl_pool={n_excl_pool} excl_pool_days={len(excl_cands)}")
print("EXCLUDE_BY_YEAR " + " ".join(
    f"{y}:excl={excl_by_year[y]}/{base_by_year[y]}({100*excl_by_year[y]/base_by_year[y]:.4f}%)"
    for y in sorted(base_by_year)))
assert n_excl_pool == n_base - n_excl

groups = {'BASE': strat_cands, 'EXCL': excl_cands}

# ---------- 组合引擎 (4305/4222/3077逻辑 verbatim) ----------
week_key = []
for x in days:
    dt = datetime.date.fromisoformat(x)
    week_key.append((dt - datetime.timedelta(days=dt.weekday())).isoformat())
def run(seed, cands, cost, s_, e_):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    ntr = 0; nav = np.empty(e_-s_+1)
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                cap[j] *= (1 + P[t, i]/P[ent[j], i] - 1 - cost); hold[j] = -1; ntr += 1
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [i for i in cands[t] if i not in held]
                if cl:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        nav[t-s_] = sum(cap[j] if hold[j] < 0 else cap[j]*P[t, hold[j]]/P[ent[j], hold[j]] for j in range(K))
    v = cap.copy()
    for j in range(K):
        if hold[j] >= 0: v[j] = cap[j]*P[e_, hold[j]]/P[ent[j], hold[j]]
    terminal = float(v.sum())
    assert abs(nav[-1] - terminal) < 1e-9
    nav1 = np.concatenate([[1.0], nav])
    dd = float((nav1/np.maximum.accumulate(nav1) - 1).min())
    wk = {}
    for k, t in enumerate(range(s_, e_+1)):
        wk[week_key[t]] = nav[k]
    wv = np.array([wk[k] for k in sorted(wk)]); wr = wv[1:]/wv[:-1]-1
    wt = float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr)))) if len(wr) > 1 and wr.std(ddof=1) > 0 else float('nan')
    return terminal, ntr, dd, wt, len(wr)

windows = [('FULL', s, e), ('2021-2023', s, e1), ('2024-2026', s2, e)]
costs = [0.0025, 0.005, 0.01]
# 分段剔除计数 (入场日口径同4305 cand计数: ws<=t<we)
for wname, ws, we in windows:
    nb = int(sum(len(v) for t, v in strat_cands.items() if ws <= t < we))
    nx = int(sum(len(v) for t, v in excl_cands.items() if ws <= t < we))
    print(f"EXCLUDE_SEG {wname} base_cand={nb} excluded={nb-nx} share={(nb-nx)/nb:.4%} excl_pool={nx}")
results = {}
for g, cands in groups.items():
    for wname, ws, we in windows:
        n_inst = int(sum(len(v) for t, v in cands.items() if ws <= t < we))
        n_days = int(sum(1 for t in cands if ws <= t < we))
        for cost in costs:
            terms, ntrs, dds, wts, nw = [], [], [], [], 0
            for sd in range(30):
                f, n, dd, wt, nw = run(sd, cands, cost, ws, we)
                terms.append(f); ntrs.append(n); dds.append(dd); wts.append(wt)
            terms, dds, wts = np.array(terms), np.array(dds), np.array(wts)
            results[(g, wname, cost)] = (float(np.median(terms)), float(np.median(dds)), float(np.median(wts)))
            print(f"ROW {g} {wname} cost={cost*100:.2f}% cand={n_inst} entry_days={n_days} "
                  f"term_med={np.median(terms):.4f} term_p10={np.percentile(terms,10):.4f} term_p90={np.percentile(terms,90):.4f} "
                  f"term_min={terms.min():.4f} term_max={terms.max():.4f} "
                  f"maxDD_med={np.median(dds):.4f} weekly_t_med={np.median(wts):+.4f} n_weeks={nw} trades_med={np.median(ntrs):.0f}")
for wname, ws, we in windows:
    for cost in costs:
        b = results[('BASE', wname, cost)]; x = results[('EXCL', wname, cost)]
        print(f"DIFF {wname} cost={cost*100:.2f}% term_excl_minus_base={x[0]-b[0]:+.4f} term_ratio={x[0]/b[0]:.4f} "
              f"term_change={x[0]/b[0]-1:+.4%} maxDD_diff={x[1]-b[1]:+.4f} weekly_t_diff={x[2]-b[2]:+.4f}")

anchor = results[('BASE', 'FULL', 0.005)][0]
print(f"ANCHOR base_full_cost0.5 term_med={anchor:.4f} target=2.7307 diff={anchor-2.7307:+.4f}")
assert abs(anchor - 2.7307) < 0.0001, "62 replica failed, stop"
print("NOTE 剔除=候选层直接移除(槽位由其余候选补位, 非留现金/非顺延); 同种子候选表变化改变rng抽选路径, 差含种子路径噪声, 以30种子中位读")
print("NOTE 成本=往返成本退出时一次性扣(62冻结口径), 非单边; 期末未平仓按收盘盯市不扣卖出成本; 子段终值各自从1起算")
print("NOTE 未核实: 开盘封死为日线代理(O/Cf口径, 竞价封单/排队成交/盘中开板后可买性未核实, 主口径为保守上界); 面板O/C复权口径差与除权日gap失真未核实; 粗复权(P=|R|>25%置0累乘)与精确复权差; 真实滑点/冲击未核实, 0.25/0.5/1%为假定往返成本; 退市末段损失沿62引擎未单独核实")
print("NOTE 未跑五线/奇偶分半(本项为成交可行性衰减测算非新候选申报); 只判定不调参不扫阈值, trial_count=1")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
