#!/usr/bin/env python3
"""4136 回购 premLT20 排雷与 62 候选重叠/误杀审计: 只描述, formal_pass=0.
机制(先行): premLT20(回购价格上限溢价<0.20)已被 4121/4126/4131 核实为负超额排雷证据,
但排雷的代价取决于它会不会误杀已有候选的好交易: 若把 premLT20 当排除过滤叠加到 62 冷门候选上,
被排除的 62 交易若收益分布不差于未排除者, 排雷代价高/误杀; 若被排除者本就差或重叠近乎为零,
叠加排雷近乎无代价(也近乎无增益). 本项只量重叠与被排除交易收益分布, 不扫阈值、不改 20% 门槛、
不改 62 冻结参数、不重跑叠加过滤后的组合五线、不作买入信号; prem>=0.20 补集不作买入/加分.
口径写死:
- premLT20 事件 = 4131 口径入场合格事件中 prem<0.20(严格小于): merged_fields keep+双字段+
  剔 hard_anomaly+同 code 同日去重; 主板/上市>=120日/PIT非ST/价>=3/入场未封涨停(4131 elig);
  prem=cap_yuan/公告日含前最近收盘-1; 公告交易日 ai=公告日含前最近交易日下标, 入场 ei=公告后首交易日.
- 62 候选/交易 = 4103 冻结引擎逐字: 冷门三过滤 mask(20日涨幅分位>0.6+20日均成交额分位<=0.2+
  相对60日高回撤分位<=0.2, 62 elig 含 bad60=0 等), 信号日 t-1, 入场 t 收盘, 持10日 T+1,
  8槽, 爆发日候选>20 不进槽, 30种子 0-29, 窗口 2021-01-04..2026-11-30; 先复现中位终值 2.7307 assert.
  候选实例 = 爆发日跳过后入场日合格候选(mask[t-1]&traded[t]&elig62[t]&~luS[t])逐 (信号日,股) 一例.
  交易 = 30种子入场表逐笔(pooled, 同一入场可跨种子重复) + 唯一 (入场日,股) 去重版并报.
- 重叠窗(写死): 交易日窗, 同股且 |62信号日下标 - premLT20公告交易日 ai| <= 20.
  注: 对称窗含公告在信号之后者, 信号时点不可知, 故另拆 prior(ai<=信号日, 可知)/future(ai>信号日,
  不可知) 描述; 对称窗只作误杀上限审计, 不是可执行过滤规格.
- 交易收益: 入场收盘至到期后首可卖日(封跌停/停牌顺延, 窗口末 e 强平)粗复权价比-1-0.5%往返成本
  (另报 0.25%/1% 均值); 未到期(exd>e)未平仓笔不入收益分布, 计数单列.
试验计数: 1 个预定描述审计配置(+-20交易日窗为任务预定), 无阈值扫描、无选优; formal_pass=0 写死.
数据: ~/workspace/4117_task/merged_fields.csv; 面板 ~/workspace/18w-work/data/cache_full5_v2.npz
+ ~/workspace/18w-work/bs_aligned_v2.npz
复跑: cd 4136_task && python3 run.py > output.txt
"""
import csv, math, bisect
from pathlib import Path
from collections import Counter, defaultdict
import numpy as np
W = Path.home() / "workspace"; HERE = Path(__file__).resolve().parent
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float); T, N = C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=1 (one prespecified +-20 trading-day overlap audit; no threshold scan, no portfolio rerun)")
main = np.array([s[2:5] in ('600', '601', '603', '605', '000', '001', '002', '003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
nhist = np.cumsum(traded, 0)
P = np.cumprod(1 + Rc, axis=0)
code2j = {s[2:]: j for j, s in enumerate(syms)}

# ---------- premLT20 事件 (4131 口径逐字) ----------
elig_bb = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5)
cand_paths = [HERE.parent / "4117_task/merged_fields.csv", W / "4117_task/merged_fields.csv"]
mp = next((p for p in cand_paths if p.exists()), None)
assert mp is not None, "merged_fields.csv not found"
print(f"DATA merged_fields={mp}")
rows = list(csv.DictReader(open(mp, encoding='utf-8')))
print(f"FUNNEL_BB merged2101={len(rows)}")
keep = [r for r in rows if r['title_group'] == 'keep']; print(f"FUNNEL_BB keep={len(keep)}")
both = [r for r in keep if r['amt_high_wan'] and r['cap_yuan']]; print(f"FUNNEL_BB both_fields={len(both)}")
clean = [r for r in both if r['hard_anomaly'] != '1']; print(f"FUNNEL_BB excl_hard_anomaly={len(clean)} excluded={len(both)-len(clean)}")
seen = set(); ded = []
for r in sorted(clean, key=lambda r: (r['announce_date'], r['code'], r['art_code'])):
    k = (r['announce_date'], r['code'])
    if k in seen: continue
    seen.add(k); ded.append(r)
print(f"FUNNEL_BB dedup_same_code_day={len(ded)}")
ev = []; n_inelig = n_lu = n_other = 0
for r in ded:
    j = code2j.get(r['code'])
    if j is None: n_other += 1; continue
    ai = bisect.bisect_right(days, r['announce_date']) - 1
    if ai < 0 or not np.isfinite(Cf[ai, j]) or Cf[ai, j] <= 0: n_other += 1; continue
    prem = float(r['cap_yuan']) / Cf[ai, j] - 1
    ei = bisect.bisect_right(days, r['announce_date'])
    if ei >= T: n_other += 1; continue
    if not elig_bb[ei, j]: n_inelig += 1; continue
    if luS[ei, j]: n_lu += 1; continue
    ev.append(dict(r, j=j, ai=ai, ei=ei, prem=prem))
print(f"FUNNEL_BB entry_eligible={len(ev)} ineligible_at_entry={n_inelig} sealed_lu_at_entry={n_lu} other={n_other}")
prem_ev = [e for e in ev if e['prem'] < 0.20]
print(f"FUNNEL_BB premLT20_entry_eligible={len(prem_ev)} premGE20={len(ev)-len(prem_ev)} premLT20_by_announce_year={dict(sorted(Counter(e['announce_date'][:4] for e in prem_ev).items()))} premLT20_stocks={len(set(e['j'] for e in prem_ev))}")
assert len(prem_ev) == 168, "premLT20 count != 4131 (168), stop"
prem_by_stock = defaultdict(list)
for idx, e in enumerate(prem_ev): prem_by_stock[e['j']].append((e['ai'], idx))

# ---------- 62 候选/交易 (4103 冻结引擎逐字) ----------
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
import warnings
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
elig62 = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig62[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o + 0.5) / len(ii)
    return P_
mask = elig62 & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL62 window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL62 cand_raw_total={int(cn.sum())} cand/day_median={np.median(cn):.1f} zero_days={int((cn==0).sum())}/{len(cn)} burst_days_gt20={int((cn>20).sum())}/{len(sig)} elig/day_median={np.median([int(elig62[t].sum()) for t in sig]):.0f}")
cand_v = {}
for t in range(s, e):
    if int(mask[t - 1].sum()) > 20: continue
    ii = np.where(mask[t - 1] & traded[t] & elig62[t] & ~luS[t])[0]
    if len(ii): cand_v[t] = ii
cand_inst = [(t - 1, t, int(j)) for t in sorted(cand_v) for j in cand_v[t]]  # (signal, entry, stock)
print(f"FUNNEL62 candidate_instances_post_burst_entry_eligible={len(cand_inst)} entry_days={len(cand_v)} candidate_stocks={len(set(j for _, _, j in cand_inst))}")

def run62(seed, cost=0.005):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0 / K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e - s + 1); trades = 0; entries = []
    for t in range(s, e + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P[t, i] / P[ent[j], i] - 1; cap[j] *= (1 + r - cost); hold[j] = -1; trades += 1
        if t < e and t in cand_v:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cand_v[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + Hd; entries.append((t, int(i)))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P[t, hold[j]] / P[ent[j], hold[j]]
        eq[t - s] = v.sum()
    return eq, trades, entries

schedules, terms = [], []
for sd in range(30):
    eq, tr, entries = run62(sd)
    schedules.append(entries); terms.append(eq[-1])
terms = np.array(terms)
print(f"REPLICA62 median_term={np.median(terms):.4f} target=2.7307 entries_per_seed_median={np.median([len(x) for x in schedules]):.0f}")
assert abs(np.median(terms) - 2.7307) < 0.00005, "62 replica failed, stop"
print("REPLICA_OK 62=2.7307")

# ---------- 重叠判定 ----------
def hit_info(sig_t, j):
    """返回 (hit, has_prior, has_future, prem_event_idx_set) 对称+-20交易日窗."""
    idxs = [idx for ai, idx in prem_by_stock.get(j, []) if abs(sig_t - ai) <= 20]
    if not idxs: return False, False, False, set()
    ais = [prem_ev[i]['ai'] for i in idxs]
    return True, any(ai <= sig_t for ai in ais), any(ai > sig_t for ai in ais), set(idxs)

def trade_net(entry_t, j):
    """已平仓返回 (net005, net0025, net010, exit_t); 未到期返回 None."""
    if entry_t + 10 > e: return None
    xi = entry_t + 10
    while xi < e and not (traded[xi, j] and not dnS[xi, j]): xi += 1
    gross = P[xi, j] / P[entry_t, j] - 1
    return gross - 0.005, gross - 0.0025, gross - 0.01, xi

def dist(label, nets, nets025=None, nets100=None):
    x = np.array(nets, float)
    if len(x) == 0:
        print(f"DIST {label} n=0"); return
    extra = ""
    if nets025 is not None: extra = f" mean025={np.mean(nets025):.4f} mean100={np.mean(nets100):.4f}"
    print(f"DIST {label} n={len(x)} mean={x.mean():.4f} med={np.median(x):.4f} p10={np.percentile(x,10):.4f} p90={np.percentile(x,90):.4f} win={(x>0).mean():.4f} hit50={(x>=0.5).mean():.4f} sum={x.sum():.4f}{extra}")

# 候选层
cand_hit = [hit_info(st, j) for st, _, j in cand_inst]
n_cand_hit = sum(h[0] for h in cand_hit)
prem_hit_by_cand = set().union(*[h[3] for h in cand_hit]) if cand_hit else set()
print(f"OVERLAP candidate_instances={len(cand_inst)} hit={n_cand_hit} hit_share={n_cand_hit/len(cand_inst):.4f} "
      f"hit_prior_knowable={sum(1 for h in cand_hit if h[0] and h[1])} hit_future_only={sum(1 for h in cand_hit if h[0] and h[2] and not h[1])} "
      f"premLT20_events={len(prem_ev)} premLT20_events_with_candidate_hit={len(prem_hit_by_cand)} share={len(prem_hit_by_cand)/len(prem_ev):.4f}")
# 候选假设收益(入场t收盘持10日, 同交易口径; 未到期剔除计数)
ch, ck, n_cand_unclosed = [], [], 0
for (st, et, j), h in zip(cand_inst, cand_hit):
    tn = trade_net(et, j)
    if tn is None: n_cand_unclosed += 1; continue
    (ch if h[0] else ck).append(tn[0])
print(f"CAND_HYPOTHETICAL unclosed_excluded={n_cand_unclosed}")
dist("candidate_hypothetical_excluded_premLT20window", ch)
dist("candidate_hypothetical_kept", ck)

# 交易层 pooled (30种子逐笔) 与 unique 去重
pooled = [(et - 1, et, j) for entries in schedules for et, j in entries]
uniq = sorted(set((et, j) for _, et, j in pooled))
print(f"FUNNEL62 trades_pooled30seeds={len(pooled)} trades_unique_entry_stock={len(uniq)}")
for label, trs in [("pooled", pooled), ("unique", [(et - 1, et, j) for et, j in uniq])]:
    hits = [hit_info(st, j) for st, _, j in trs]
    n_hit = sum(h[0] for h in hits)
    prem_hit = set().union(*[h[3] for h in hits]) if hits else set()
    print(f"OVERLAP trades_{label} n={len(trs)} hit={n_hit} hit_share={n_hit/len(trs):.4f} "
          f"hit_prior_knowable={sum(1 for h in hits if h[0] and h[1])} hit_future_only={sum(1 for h in hits if h[0] and h[2] and not h[1])} "
          f"premLT20_events_with_trade_hit={len(prem_hit)}")
    ex, ex25, ex100, kp, kp25, kp100, alln = [], [], [], [], [], [], []
    n_unclosed = n_unclosed_hit = 0
    hit_years = Counter()
    for (st, et, j), h in zip(trs, hits):
        tn = trade_net(et, j)
        if tn is None:
            n_unclosed += 1; n_unclosed_hit += int(h[0]); continue
        alln.append(tn[0])
        if h[0]:
            ex.append(tn[0]); ex25.append(tn[1]); ex100.append(tn[2]); hit_years[days[et][:4]] += 1
        else:
            kp.append(tn[0]); kp25.append(tn[1]); kp100.append(tn[2])
    print(f"TRADES_{label} closed={len(alln)} unclosed_excluded={n_unclosed} unclosed_hit={n_unclosed_hit} excluded_closed_by_entry_year={dict(sorted(hit_years.items()))}")
    dist(f"trades_{label}_all_closed", alln)
    dist(f"trades_{label}_excluded_premLT20window", ex, ex25, ex100)
    dist(f"trades_{label}_kept", kp, kp25, kp100)
    if ex and kp:
        print(f"COMPARE trades_{label} excluded_minus_kept_mean={np.mean(ex)-np.mean(kp):.4f} excluded_minus_kept_med={np.median(ex)-np.median(kp):.4f} "
              f"excluded_share_of_closed={len(ex)/len(alln):.4f} excluded_share_of_net_sum={(sum(ex)/sum(alln) if sum(alln)!=0 else float('nan')):.4f}")
    # prior-only(可知)子集收益: 信号时点已公告的 premLT20 才构成可执行排除
    px = []
    for (st, et, j), h in zip(trs, hits):
        if h[0] and h[1]:
            tn = trade_net(et, j)
            if tn is not None: px.append(tn[0])
    dist(f"trades_{label}_excluded_prior_knowable_only", px)

print("formal_pass=0 (overlap/mis-kill descriptive audit only; premLT20 exclusion not a buy signal, complement premGE20 not a buy signal, no threshold scan, no filtered-portfolio rerun, downgrade observation)")
