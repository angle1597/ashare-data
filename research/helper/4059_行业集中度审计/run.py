#!/usr/bin/env python3
"""4059 行业集中度审计: paper only. 候选口径为主(分布+超配), 交易口径分开单列.
超配双基准: (a)面板股数占比 (b)非爆发信号日elig股日占比(候选信号层母集);
超配比=候选占比/基准占比. 最大行业按候选占比定, 与交易占比最大者核对是否一致.
冻结引擎=3071变体 (4005信号层+引擎逐字: 8槽等权+T+1收盘买+Hd=10+0.5%往返
+30种子+信号日候选>20爆发日不进槽); 先复现全期终值中位2.7307 assert.
行业: 数据文件cache_full5_v2.npz/bs_aligned_v2.npz无行业字段 (keys见输出);
本地申万一级F004V映射用2892 canonical配方 (2672配方+2681/2686/2692:
2565 cache+2582 csv+本地helper*/sw_rows_*.csv+1560/1565 F004V_menlei),
静态最新VARYDATE行 (VARYDATE语义未核实, 非严格PIT), 未映射单列UNMAPPED.
口径写死: 候选=入场候选股日 (cand_lists: 爆发日已剔、入场日复核后),
按入场年分组; 入场=30种子实际交易 (种子交易, 按入场年分组).
最大单一行业=全期种子交易占比最大的已映射行业 (UNMAPPED非行业不参选).
反事实只做一格: 冻结信号层/elig分位/爆发日判定, 仅从入场候选剔除该行业
全部股票, 同种子重跑全期+两段(2021-23/2024-26独立)+代码末位奇偶两半
(两半同口径: 候选限末位奇/偶, 信号层冻结); 基线同表对照. 全报不挑.
事后诊断非规则, 不报过线, formal_pass=0, 试验计数=1格反事实.
"""
import sys, os, time, pathlib, csv, glob, json
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
from collections import Counter, defaultdict
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
print(f"DATA_KEYS cache={list(d.files)} bs={list(bs.files)} industry_field=absent")
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 行业映射 (2892 canonical配方逐字) ----------
WS = os.path.expanduser("~/workspace")
def load_sw(path, f004="F004V"):
    return [{"code": r["code"], "VARYDATE": r["VARYDATE"], "F004V": r[f004]}
            for r in csv.DictReader(open(path, encoding="utf-8"))]
sw_sources = []
_cache = json.load(open(f"{WS}/goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json"))
sw_sources.append(("pilot2565_cache", [{"code": c, "VARYDATE": r.get("VARYDATE", ""),
                                        "F004V": r.get("F004V", "")}
                                       for c, v in sorted(_cache.items())
                                       for r in v.get("sw_rows") or []]))
sw_sources.append(("batch2_2582", load_sw(
    f"{WS}/goals/goal-4/hidden_files/helper-1337/2582_topic/sw_rows_2582.csv")))
_local = sorted(glob.glob(f"{WS}/helper*/sw_rows_*.csv") +
                glob.glob(f"{WS}/helper*/out/sw_rows_*.csv"))
for _f in _local:
    sw_sources.append((os.path.basename(_f), load_sw(_f)))
for _n, _rel in [(1560, "goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv"),
                 (1565, "goals/goal-4/hidden_files/helper-1217-1213/1565_task/sw_rows_1565.csv")]:
    sw_sources.append((f"done600_{_n}", load_sw(f"{WS}/{_rel}", "F004V_menlei")))
sw_rows_by_code = defaultdict(list); _seen_src = set()
for _label, _rows in sw_sources:
    _codes = set(r["code"] for r in _rows)
    print(f"SW_SOURCE {_label} rows={len(_rows)} uniq={len(_codes)} "
          f"new={len(_codes-_seen_src)} overlap_prev={len(_codes&_seen_src)}")
    _seen_src |= _codes
    for r in _rows:
        if r["F004V"]:
            sw_rows_by_code[r["code"]].append(r)
print(f"SW_SOURCES n={len(sw_sources)} local_csv={len(_local)} union_codes={len(_seen_src)} "
      f"codes_with_F004V={len(sw_rows_by_code)}")
ind_of_code = {}
for _c, _rs in sw_rows_by_code.items():
    ind_of_code[_c] = sorted(_rs, key=lambda r: r["VARYDATE"])[-1]["F004V"]
print(f"SW_STATIC industries={len(set(ind_of_code.values()))}")
code6 = [s[-6:] for s in syms]
ind = np.array([ind_of_code.get(c, "UNMAPPED") for c in code6])
print(f"COVERAGE panel mapped={int((ind!='UNMAPPED').sum())}/{N} "
      f"rate={(ind!='UNMAPPED').mean():.4f} unmapped={int((ind=='UNMAPPED').sum())}")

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

# ---------- 先复现全期 2.7307 ----------
ss, ee = win_idx['FULL']
cand_full = cand_lists(ss, ee)
rep = stats(seeds, 0.005, ss, ee, cand_full, P_coarse)
print(f"REPLICA FULL med={rep['med']:.4f} p10={rep['p10']:.4f} p90={rep['p90']:.4f} dd_med={rep['dd']:.4f} trades_med={rep['ntr']:.0f} seed_trades={len(rep['trades'])} target=2.7307")
assert abs(rep['med'] - 2.7307) < 0.00005, "replica failed, stop"

# ---------- 逐年候选/入场行业构成 ----------
def hhi(counter):
    tot = sum(counter.values())
    return sum((v/tot)**2 for v in counter.values()) if tot else float('nan')
def top_mapped(counter):
    tot = sum(counter.values())
    items = [(k, v) for k, v in counter.items() if k != 'UNMAPPED']
    k, v = max(items, key=lambda kv: kv[1])
    return k, v/tot
cand_by_year = defaultdict(Counter); cand_uniq_year = defaultdict(set)
for t, ii in cand_full.items():
    y = days[t][:4]
    for i in ii:
        cand_by_year[y][ind[i]] += 1; cand_uniq_year[y].add(int(i))
trade_by_year = defaultdict(Counter); trade_uniq_year = defaultdict(set)
for ent_t, _x, i, _r, _rn, _c in rep['trades']:
    y = days[ent_t][:4]
    trade_by_year[y][ind[i]] += 1; trade_uniq_year[y].add(i)
cand_all = Counter(); trade_all = Counter()
for c in cand_by_year.values(): cand_all.update(c)
for c in trade_by_year.values(): trade_all.update(c)
for y in sorted(cand_by_year):
    cc, tc = cand_by_year[y], trade_by_year[y]
    ck, cs_ = top_mapped(cc); tk, ts_ = top_mapped(tc)
    print(f"YEAR {y} cand_stockdays={sum(cc.values())} cand_uniq={len(cand_uniq_year[y])} "
          f"cand_top={ck} cand_top_share={cs_:.4f} cand_hhi={hhi(cc):.4f} cand_unmapped_share={cc['UNMAPPED']/sum(cc.values()):.4f} "
          f"seed_trades={sum(tc.values())} trade_uniq={len(trade_uniq_year[y])} "
          f"trade_top={tk} trade_top_share={ts_:.4f} trade_hhi={hhi(tc):.4f} trade_unmapped_share={tc['UNMAPPED']/sum(tc.values()):.4f}")
ck, cs_ = top_mapped(cand_all); tk, ts_ = top_mapped(trade_all)
print(f"ALL cand_stockdays={sum(cand_all.values())} cand_top={ck} cand_top_share={cs_:.4f} cand_hhi={hhi(cand_all):.4f} "
      f"cand_unmapped_share={cand_all['UNMAPPED']/sum(cand_all.values()):.4f} "
      f"seed_trades={sum(trade_all.values())} trade_top={tk} trade_top_share={ts_:.4f} trade_hhi={hhi(trade_all):.4f} "
      f"trade_unmapped_share={trade_all['UNMAPPED']/sum(trade_all.values()):.4f} eff_ind_trade={1/hhi(trade_all):.2f}")
print("IND_TABLE industry panel cand_stockdays cand_share seed_trades trade_share")
for k, v in trade_all.most_common():
    print(f"IND {k} panel={int((ind==k).sum())} cand={cand_all[k]} cand_share={cand_all[k]/sum(cand_all.values()):.4f} "
          f"trades={v} trade_share={v/sum(trade_all.values()):.4f}")

for k in sorted(set(ind) - set(trade_all)):
    print(f"IND_ZERO {k} panel={int((ind==k).sum())} cand={cand_all[k]} trades=0")

# ---------- 超配: 候选占比 vs 双基准 (候选口径) ----------
# 基准b: 非爆发信号日 (mask候选<=20) 的 elig 股日, 与 cand_lists 爆发剔除同口径;
# 注: 候选经入场日复核(traded/elig/非封涨停), 基准为信号日elig, 非严格子集, 差 disclosed.
elig_all = Counter(); elig_days = 0
for tt in range(ss, ee):
    if int(mask[tt-1].sum()) > 20: continue
    elig_days += 1
    for i in np.where(elig[tt-1])[0]:
        elig_all[ind[i]] += 1
elig_tot = sum(elig_all.values()); cand_tot = sum(cand_all.values()); trade_tot = sum(trade_all.values())
print(f"ELIG_BASE nonburst_signal_days={elig_days} elig_stockdays={elig_tot}")
print("OVERWEIGHT_TABLE industry panel_share elig_share cand_share ow_vs_panel ow_vs_elig trade_share trade_ow_vs_elig")
for k, v in cand_all.most_common():
    ps = int((ind==k).sum())/N; es = elig_all[k]/elig_tot; cs2 = v/cand_tot; ts2 = trade_all[k]/trade_tot
    print(f"OW {k} panel_share={ps:.4f} elig_share={es:.4f} cand_share={cs2:.4f} ow_panel={cs2/ps:.3f} ow_elig={cs2/es:.3f} trade_share={ts2:.4f} trade_ow_elig={ts2/es:.3f}")
for k in sorted(set(ind) - set(cand_all)):
    ps = int((ind==k).sum())/N; es = elig_all[k]/elig_tot
    print(f"OW_ZERO {k} panel_share={ps:.4f} elig_share={es:.4f} cand_share=0.0000 ow_elig=0.000")
# elig等权对照 + 周t (4050口径)
def ew_control(ss_, ee_):
    eq=[1.0]
    for tt in range(ss_+1, ee_+1):
        m=elig[tt-1]&traded[tt]
        eq.append(eq[-1]*(1+(float(Rc[tt,m].mean()) if m.sum() else 0.0)))
    eq=np.array(eq); return float(eq[-1]), float(np.min(eq/np.maximum.accumulate(eq)-1))
ew, ewdd = ew_control(ss, ee)
print(f"EW_CONTROL FULL ew_term={ew:.4f} ew_dd={ewdd:.4f} ratio_base_vs_ew={rep['med']/ew:.4f}")
from collections import defaultdict as _dd
import datetime as _dt
_g=_dd(list)
for ent_t,_x,_i,_r,rn,_c in rep['trades']:
    _g[_dt.date.fromisoformat(days[ent_t]).isocalendar()[:2]].append(rn)
_wm=np.array([np.mean(v) for v in _g.values()])
print(f"WEEKLY_T weeks={len(_wm)} wk_mean={_wm.mean():.5f} wk_t={_wm.mean()/(_wm.std(ddof=1)/np.sqrt(len(_wm))):.3f}")

# ---------- 一格反事实: 剔除最大入场占比行业 ----------
TARGET = ck  # 候选口径最大行业
print(f'TARGET_CHECK cand_top={ck} trade_top={tk} same={ck==tk}')
assert ck == tk, 'cand/trade top differ, report both'
keep_excl = ind != TARGET
print(f"TARGET industry={TARGET} panel_n={int((ind==TARGET).sum())} trade_share={ts_:.4f} cand_share={cand_all[TARGET]/sum(cand_all.values()):.4f}")
last_digit = np.array([int(c[-1]) for c in code6])
for lab, a, b in WINDOWS:
    ss, ee = win_idx[lab]
    base = rep if lab == 'FULL' else stats(seeds, 0.005, ss, ee, cand_lists(ss, ee), P_coarse)
    excl = stats(seeds, 0.005, ss, ee, cand_lists(ss, ee, keep_excl), P_coarse)
    print(f"EXCL {lab} base_med={base['med']:.4f} base_p10={base['p10']:.4f} base_dd={base['dd']:.4f} base_trades_med={base['ntr']:.0f} "
          f"excl_med={excl['med']:.4f} excl_p10={excl['p10']:.4f} excl_p90={excl['p90']:.4f} excl_dd={excl['dd']:.4f} excl_trades_med={excl['ntr']:.0f} "
          f"ratio={excl['med']/base['med']:.4f}")
for half, hm in [('ODD', last_digit % 2 == 1), ('EVEN', last_digit % 2 == 0)]:
    base = stats(seeds, 0.005, win_idx['FULL'][0], win_idx['FULL'][1],
                 cand_lists(*win_idx['FULL'], hm), P_coarse)
    excl = stats(seeds, 0.005, win_idx['FULL'][0], win_idx['FULL'][1],
                 cand_lists(*win_idx['FULL'], hm & keep_excl), P_coarse)
    print(f"HALF {half} panel_n={int(hm.sum())} base_med={base['med']:.4f} base_p10={base['p10']:.4f} base_dd={base['dd']:.4f} base_trades_med={base['ntr']:.0f} "
          f"excl_med={excl['med']:.4f} excl_p10={excl['p10']:.4f} excl_p90={excl['p90']:.4f} excl_dd={excl['dd']:.4f} excl_trades_med={excl['ntr']:.0f} "
          f"ratio={excl['med']/base['med']:.4f}")

print("TRIALS configs=1 exclusion cell (max candidate-share industry, =max trade-share), frozen signal layer); descriptive audit only, no rule change")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
