#!/usr/bin/env python3
"""4014 冷门池失败笔归因: 最差5%笔共同特征, 只归因不新增过滤. paper only.
冻结引擎=3071变体 (4002/4010信号层+引擎逐字: 主板/上市>=120/价>=3/PIT isST/
近60日无|R|>25%; 候选 r20分位>0.6 & amt20分位<=0.2 & off60分位<=0.2;
T信号 T+1收盘买复核elig/traded/非封涨停, 信号日候选>20爆发日不进槽,
8槽等权 持10日 封跌停/停牌顺延 往返成本比例 30种子0-29).
先复现变体0.5%终值中位2.7307 assert, 不过停.
入场笔口径: 30种子合并种子交易 (同一入场股日可被多颗种子重复计入,
权重=被选中次数, 非独立样本); 另报去重入场股日敏感性.
最差5%: 按单笔净收益 (粗复权持有收益-0.5%往返成本) 升序取 floor(5%*n) 笔.
特征时点: 入场价=入场日收盘Cf; amt20/r20/off60及分位/候选数=信号日(入场前一
交易日)已知值, 无同日收盘门控新增. 行业沿4010申万一级F004V静态映射
(VARYDATE语义未核实, 非严格PIT). 市值/财报: 数据文件无股本/市值/财报字段,
写未核实不编, amt20只是流动性代理不冒充市值.
只归因, 不新增任何过滤/规则, 不报过线, formal_pass=0, 试验计数=0新配置.
"""
import sys, os, math, datetime, time, pathlib, csv, glob, json
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
from collections import Counter, defaultdict
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
print(f"DATA_KEYS cache={list(d.files)} bs={list(bs.files)} industry_field=absent mktcap_field=absent financial_field=absent")
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 行业映射 (4010/2892 canonical配方逐字) ----------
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
    _codes = set(r["code"] for r in _rows); _seen_src |= _codes
    for r in _rows:
        if r["F004V"]:
            sw_rows_by_code[r["code"]].append(r)
ind_of_code = {c: sorted(rs, key=lambda r: r["VARYDATE"])[-1]["F004V"]
               for c, rs in sw_rows_by_code.items()}
code6 = [s[-6:] for s in syms]
ind = np.array([ind_of_code.get(c, "UNMAPPED") for c in code6])
print(f"SW_SOURCES n={len(sw_sources)} union_codes={len(_seen_src)} industries={len(set(ind_of_code.values()))} "
      f"panel_mapped={int((ind!='UNMAPPED').sum())}/{N} rate={(ind!='UNMAPPED').mean():.4f}")

# ---------- 冷门引擎信号层 (4002/4010 verbatim) ----------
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
P_r20, P_amt20, P_off60 = pct(r20), pct(amt20), pct(off60)
mask = elig & (P_r20 > 0.6) & (P_amt20 <= 0.2) & (P_off60 <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())}")
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} share={len(burst_sig)/len(sig):.4f}")

# ---------- 组合引擎 (4010 verbatim) ----------
def cand_lists(s_, e_, skip_burst=True):
    out = {}
    for t in range(s_, e_):
        if skip_burst and int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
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
    terms, dds, ntr, all_tr, curves = [], [], [], [], []
    for sd in seeds:
        eq, tr = run(sd, cost, s_, e_, cands, Pmat)
        terms.append(eq[-1]); ntr.append(len(tr)); all_tr += tr; curves.append(eq)
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms); curve = np.median(curves, axis=0)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                curve_dd=float(np.min(curve/np.maximum.accumulate(curve)-1)),
                ntr=float(np.median(ntr)), trades=all_tr, curve=curve)

seeds = list(range(30))
cand_v = cand_lists(s, e, skip_burst=True)
cand_b = cand_lists(s, e, skip_burst=False)

# ---------- 复现 + 固定表素材 ----------
var = {c: stats(seeds, c, s, e, cand_v, P_coarse) for c in (0.0025, 0.005, 0.01)}
base05 = stats(seeds, 0.005, s, e, cand_b, P_coarse)
print(f"REPLICA variant05 med={var[0.005]['med']:.4f} p10={var[0.005]['p10']:.4f} p90={var[0.005]['p90']:.4f} dd_seedmed={var[0.005]['dd']:.4f} curve_dd={var[0.005]['curve_dd']:.4f} trades_med={var[0.005]['ntr']:.0f} seed_trades={len(var[0.005]['trades'])} target=2.7307")
assert abs(var[0.005]['med'] - 2.7307) < 0.00005, "replica failed, stop"
print("REPLICA_OK variant=2.7307")
for c in (0.0025, 0.005, 0.01):
    v = var[c]
    print(f"COST {c:.4f} variant_med={v['med']:.4f} p10={v['p10']:.4f} p90={v['p90']:.4f} dd_seedmed={v['dd']:.4f} curve_dd={v['curve_dd']:.4f} trades_med={v['ntr']:.0f}")
print(f"CONTROL baseline_noburstskip cost=0.0050 med={base05['med']:.4f} p10={base05['p10']:.4f} p90={base05['p90']:.4f} dd_seedmed={base05['dd']:.4f} curve_dd={base05['curve_dd']:.4f} trades_med={base05['ntr']:.0f} diff_med={var[0.005]['med']-base05['med']:+.4f}")

# elig等权对照 + 周t
def ew_curve():
    daily = np.zeros(e-s+1)
    for k, t in enumerate(range(s, e+1)):
        ii = np.where(elig[t])[0]
        daily[k] = Rc[t, ii].mean() if len(ii) else 0.0
    return np.cumprod(1+daily)
ew = ew_curve()
print(f"EW elig terminal={ew[-1]:.4f} curve_dd={float((ew/np.maximum.accumulate(ew)-1).min()):.4f}")
def weekly_logrets(curve, s_):
    wk = {}
    for k in range(len(curve)):
        key = datetime.date.fromisoformat(days[s_+k]).isocalendar()[:2]; wk[key] = curve[k]
    vals = np.array([wk[k] for k in sorted(wk)])
    return np.diff(np.log(vals))
def wt(a, b):
    m = min(len(a), len(b)); diff = a[:m]-b[:m]
    tstat = diff.mean()/(diff.std(ddof=1)/math.sqrt(m))
    return m, diff.mean(), diff.std(ddof=1), tstat, math.erfc(abs(tstat)/math.sqrt(2))
w_var, w_base, w_ew = (weekly_logrets(var[0.005]['curve'], s),
                       weekly_logrets(base05['curve'], s), weekly_logrets(ew, s))
for lab, a, b in [('variant_vs_ewelig', w_var, w_ew), ('baseline_vs_ewelig', w_base, w_ew),
                  ('variant_minus_baseline', w_var, w_base)]:
    m, mu, sd, tstat, p = wt(a, b)
    print(f"WEEKLY {lab} n={m} weekly_excess_mean={mu:.5f} sd={sd:.5f} t={tstat:.4f} p~{p:.4f}")

# 两段 + 逐年独立重跑 (段内资本重置, 0.5%)
def window(a, b):
    ss = days.index(next(x for x in days if x >= a))
    ee = max(i for i, x in enumerate(days) if x <= b)
    return ss, ee
for lab, a, b in [('2021-23', '2021-01-04', '2023-12-31'), ('2024-26', '2024-01-01', '2026-11-30')]:
    ss, ee = window(a, b)
    st = stats(seeds, 0.005, ss, ee, cand_lists(ss, ee), P_coarse)
    print(f"SEGMENT {lab} {days[ss]}..{days[ee]} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_seedmed={st['dd']:.4f} trades_med={st['ntr']:.0f}")
for y in range(2021, 2027):
    ss, ee = window(f'{y}-01-01', f'{y}-12-31' if y < 2026 else '2026-11-30')
    st = stats(seeds, 0.005, ss, ee, cand_lists(ss, ee), P_coarse)
    print(f"YEAR_INDEP {y} {days[ss]}..{days[ee]} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_seedmed={st['dd']:.4f} trades_med={st['ntr']:.0f}")

# ---------- 失败笔归因: 30种子合并种子交易 ----------
trades = var[0.005]['trades']  # (ent_t, exit_t, i, gross_r, net_r, cap_ent)
n = len(trades)
order = np.argsort([tr[4] for tr in trades])
n_worst = int(0.05*n)
worst_idx = set(order[:n_worst].tolist())
print(f"TRADES seed_pooled n={n} worst5_n={n_worst} rest_n={n-n_worst} "
      f"worst_net_max={trades[order[n_worst-1]][4]:.4f} rest_net_min={trades[order[n_worst]][4]:.4f}")
# 去重敏感性: 唯一(入场日,股)
uniq = {}
for tr in trades:
    uniq.setdefault((tr[0], tr[2]), tr)
print(f"TRADES_UNIQUE entry_stockdays={len(uniq)} dup_factor={n/len(uniq):.4f}")

def feats(tr):
    ent_t, exit_t, i, gr, nr, cap_ent = tr
    sig_t = ent_t - 1
    return dict(ent_t=ent_t, exit_t=exit_t, i=i, gross=gr, net=nr, hold=exit_t-ent_t,
                price=float(Cf[ent_t, i]), sig_price=float(Cf[sig_t, i]),
                amt20=float(amt20[sig_t, i]), p_amt20=float(P_amt20[sig_t, i]),
                r20=float(r20[sig_t, i]), p_r20=float(P_r20[sig_t, i]),
                off60=float(off60[sig_t, i]), p_off60=float(P_off60[sig_t, i]),
                cand_sig=int(mask[sig_t].sum()), cand_entry=len(cand_v.get(ent_t, [])),
                burst=int(mask[sig_t].sum() > 20), year=days[ent_t][:4], ind=ind[i])
F = [feats(tr) for tr in trades]
WORST = [F[k] for k in range(n) if k in worst_idx]
REST = [F[k] for k in range(n) if k not in worst_idx]

def summ(rows, key):
    x = np.array([r[key] for r in rows], float)
    return np.median(x), np.mean(x), np.percentile(x, 10), np.percentile(x, 90)
for key, lab in [('net', 'net_r'), ('gross', 'gross_r'), ('hold', 'hold_days'),
                 ('price', 'entry_price'), ('amt20', 'amt20_sig'), ('p_amt20', 'amt20_pct_sig'),
                 ('r20', 'r20_sig'), ('p_r20', 'r20_pct_sig'), ('off60', 'off60_sig'),
                 ('p_off60', 'off60_pct_sig'), ('cand_sig', 'cand_count_sigday'),
                 ('cand_entry', 'cand_count_entrylist')]:
    wm, wmean, wp10, wp90 = summ(WORST, key)
    rm, rmean, rp10, rp90 = summ(REST, key)
    print(f"FEAT {lab} worst_med={wm:.4f} worst_mean={wmean:.4f} worst_p10={wp10:.4f} worst_p90={wp90:.4f} "
          f"rest_med={rm:.4f} rest_mean={rmean:.4f} rest_p10={rp10:.4f} rest_p90={rp90:.4f} "
          f"med_diff={wm-rm:+.4f} mean_diff={wmean-rmean:+.4f}")
# 分桶占比: 低价/极低流动性/深回撤/弱反弹/候选多
for lab, fn in [('price_lt5', lambda r: r['price'] < 5), ('price_5_10', lambda r: 5 <= r['price'] < 10),
                ('price_ge20', lambda r: r['price'] >= 20),
                ('p_amt20_le005', lambda r: r['p_amt20'] <= 0.05),
                ('p_amt20_015_02', lambda r: 0.15 < r['p_amt20'] <= 0.2),
                ('off60_lt_m05', lambda r: r['off60'] < -0.5),
                ('off60_gt_m03', lambda r: r['off60'] > -0.3),
                ('r20_lt0', lambda r: r['r20'] < 0), ('r20_gt01', lambda r: r['r20'] > 0.1),
                ('cand_sig_1', lambda r: r['cand_sig'] == 1),
                ('cand_sig_ge10', lambda r: r['cand_sig'] >= 10),
                ('cand_sig_16_20', lambda r: 16 <= r['cand_sig'] <= 20),
                ('burst_sig_gt20', lambda r: r['burst'] == 1),
                ('hold_gt10', lambda r: r['hold'] > 10), ('hold_ge15', lambda r: r['hold'] >= 15),
                ('net_lt_m02', lambda r: r['net'] < -0.2)]:
    ws_ = np.mean([fn(r) for r in WORST]); rs_ = np.mean([fn(r) for r in REST])
    print(f"BUCKET {lab} worst_share={ws_:.4f} rest_share={rs_:.4f} diff_pp={100*(ws_-rs_):+.2f}")
# 入场年分布 + 各年最差率
for y in sorted(set(r['year'] for r in F)):
    tot = [r for r in F if r['year'] == y]; wst = [r for r in WORST if r['year'] == y]
    print(f"YEAR_ATTR {y} trades={len(tot)} worst_n={len(wst)} worst_rate_in_year={len(wst)/len(tot):.4f} "
          f"share_of_worst={len(wst)/len(WORST):.4f} share_of_all={len(tot)/n:.4f} "
          f"mean_net_all={np.mean([r['net'] for r in tot]):.4f}")
# 行业分布 worst vs rest
cw, cr = Counter(r['ind'] for r in WORST), Counter(r['ind'] for r in REST)
print("IND_ATTR industry worst_n worst_share rest_n rest_share diff_pp ratio_worst_rate")
rows = []
for k in set(cw) | set(cr):
    ws_, rs_ = cw[k]/len(WORST), cr[k]/len(REST)
    rate = cw[k]/(cw[k]+cr[k]) if cw[k]+cr[k] else float('nan')
    rows.append((k, cw[k], ws_, cr[k], rs_, 100*(ws_-rs_), rate))
for k, wn, ws_, rn, rs_, diff, rate in sorted(rows, key=lambda x: -x[5]):
    print(f"IND {k} worst_n={wn} worst_share={ws_:.4f} rest_n={rn} rest_share={rs_:.4f} diff_pp={diff:+.2f} worst_rate={rate:.4f}")
# 集中度: 唯一股/重复入场
for lab, rows_ in [('worst', WORST), ('rest', REST), ('all', F)]:
    stocks = Counter(r['i'] for r in rows_)
    print(f"CONC {lab} n={len(rows_)} uniq_stocks={len(stocks)} max_repeat_same_stock={max(stocks.values())} "
          f"top10_stock_share={sum(v for _, v in stocks.most_common(10))/len(rows_):.4f}")
# 最差20笔清单 (种子合并口径, 可能同股日重复)
print("WORST20 entry_day exit_day code industry price net hold cand_sig p_amt20 r20 off60")
for k in order[:20]:
    r = F[k]
    print(f"W20 {days[r['ent_t']]} {days[r['exit_t']]} {code6[r['i']]} {r['ind']} price={r['price']:.2f} "
          f"net={r['net']:.4f} hold={r['hold']} cand_sig={r['cand_sig']} p_amt20={r['p_amt20']:.4f} r20={r['r20']:.4f} off60={r['off60']:.4f}")
# 去重敏感性: 唯一入场股日最差5% 特征中位对照
UF = [feats(tr) for tr in uniq.values()]
uo = np.argsort([r['net'] for r in UF]); un_w = int(0.05*len(UF))
UW = [UF[k] for k in uo[:un_w]]; UR = [UF[k] for k in uo[un_w:]]
print(f"UNIQ_SENS n={len(UF)} worst_n={un_w} worst_net_max={UF[uo[un_w-1]]['net']:.4f}")
for key in ('price', 'p_amt20', 'r20', 'off60', 'cand_sig'):
    print(f"UNIQ_FEAT {key} worst_med={np.median([r[key] for r in UW]):.4f} rest_med={np.median([r[key] for r in UR]):.4f} "
          f"worst_mean={np.mean([r[key] for r in UW]):.4f} rest_mean={np.mean([r[key] for r in UR]):.4f}")

print("NOTE mktcap=未核实 financial=未核实 (no shares/mktcap/financial fields in data files; amt20 is liquidity proxy only)")
print("NOTE attribution_only=1 new_filter=0 in_sample=1 true_oos=0 rolling_oos=not_done")
print("TRIALS configs=0 new (descriptive attribution of frozen 3071 variant trades)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
