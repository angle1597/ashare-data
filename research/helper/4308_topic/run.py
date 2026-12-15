#!/usr/bin/env python3
"""4308 premLT20信号与62冷门池重叠票数及重叠后表现对照: paper only, 只判定不调参.
premLT20定义复用4227(4126/4131/4178口径): 回购公告merged_fields keep+双字段
+剔hard_anomaly+同code同日首篇; prem=cap_yuan/公告日含前最近收盘(Cf)-1<0.20;
入口合格=主板前缀/上市>=120日/PIT isST<0.5/价>=3/公告后首交易日(ei)有成交资格
且未封涨停(4227 elig口径, 无62的bad60/分位条件). premLT20为排雷描述, 非买入信号.
62引擎复用4305(4222/3077冻结): 候选=20日涨幅分位>0.6+20日均成交额分位<=0.2
+相对60日高回撤分位<=0.2(elig含近60日无|单日收益|>25%); T日信号,T+1收盘买
(复核资格/有成交/非封涨停),8槽等权,持10日收盘卖,封跌停/停牌顺延,往返成本
退出时扣; 爆发日(信号日候选>20)不进槽. 窗口2021-01-04..2026-11-30,30种子0-29,
锚点全池0.5%往返成本终值中位2.7307(assert, 不过即停).
写死口径(主口径=可执行入场日对齐): 两信号均为盘后可知、次一交易日收盘入场,
故同日=同一入场日: premLT20入场日ei == 62入场候选日t 且同股j.
重叠票数=入场候选实例数; 占比分母各信号总数: prem侧=窗内[s,e)入口合格
premLT20事件数, 62侧=入场候选实例总数6258口径(爆发日跳过+T+1复核后).
副口径(仅计数对照, 不跑引擎): 信号日对齐 prem公告映射日ai(公告日含前最近
交易日, 去重层186与入口层168两分母) vs 62信号日候选mask[t](含爆发日8425口径).
表现对照: 62入场候选按主口径分OVERLAP(同日premLT20)/NONOVERLAP(其余),
各子集独立走同一8槽引擎(独占槽位), 另BASE全池参照; 窗口全窗/2021-2023/
2024-2026(子段终值各自从1起算, 入场候选按入场日落段) x 往返成本0.25%/0.5%/1%
x 30种子, 报净终值中位(p10/p90)/净最大回撤中位/周t中位/交易中位.
日NAV/周t同4305/4279: ISO周一为键, 周内最后交易日净NAV之比.
只判定不调参: 不扫prem阈值、不改对齐方式救活、不剔重叠改规则; 重叠子集
即使好看也不报过线, formal_pass=0."""
import csv, bisect, sys, os, time, pathlib, warnings, hashlib, datetime
from collections import Counter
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
      'bs_aligned_v2', sha(W/"18w-work/bs_aligned_v2.npz"),
      'merged_fields', sha(W/"4117_task/merged_fields.csv"))
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 公共面板层 (4305/4227 verbatim) ----------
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
elig62 = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig_prem = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5)  # 4227口径
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig62[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig62 & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
e1 = max(i for i, x in enumerate(days) if x <= '2023-12-31')
s2 = days.index(next(x for x in days if x >= '2024-01-01'))
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
burst = [t for t in sig if int(mask[t].sum()) > 20]
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} sig_days={len(sig)} seg1={days[s]}..{days[e1]} seg2={days[s2]}..{days[e]}")
print(f"FUNNEL62 cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} cand_total={int(cn.sum())} burst_days={len(burst)} burst_cand={int(sum(int(mask[t].sum()) for t in burst))} elig/day median={np.median([int(elig62[t].sum()) for t in sig]):.0f}")

# 62入场候选 (4305 verbatim: 爆发日跳过, T+1复核)
strat_cands = {}
for t in range(s, e):
    if int(mask[t-1].sum()) > 20:
        continue
    ii = np.where(mask[t-1] & traded[t] & elig62[t] & ~luS[t])[0]
    if len(ii):
        strat_cands[t] = ii
entry_days = sorted(strat_cands)
n62 = int(sum(len(v) for v in strat_cands.values()))
print(f"ENTRY62 entry_days={len(entry_days)} strat_cand_total={n62} cand/entryday median={np.median([len(v) for v in strat_cands.values()]):.1f}")

# ---------- premLT20 (4227 verbatim漏斗) ----------
code2j = {s_[2:]: j for j, s_ in enumerate(syms)}
rows = list(csv.DictReader(open(W/"4117_task/merged_fields.csv", encoding='utf-8')))
keep = [r for r in rows if r['title_group'] == 'keep']
both = [r for r in keep if r['amt_high_wan'] and r['cap_yuan']]
clean = [r for r in both if r['hard_anomaly'] != '1']
seen = set(); ded = []
for r in sorted(clean, key=lambda r: (r['announce_date'], r['code'], r['art_code'])):
    k = (r['announce_date'], r['code'])
    if k in seen: continue
    seen.add(k); ded.append(r)
ded_prem = []; n_nocode_d = n_noprev_d = 0
for r in ded:
    j = code2j.get(r['code'])
    if j is None: n_nocode_d += 1; continue
    ai = bisect.bisect_right(days, r['announce_date']) - 1
    if ai < 0 or not np.isfinite(Cf[ai, j]) or Cf[ai, j] <= 0: n_noprev_d += 1; continue
    ded_prem.append(dict(r, j=j, ai=ai, prem=float(r['cap_yuan'])/Cf[ai, j]-1))
lt_ded = [x for x in ded_prem if x['prem'] < 0.20]
ev = []; n_noentry = n_inelig = n_lu = 0
for x in ded_prem:
    ei = bisect.bisect_right(days, x['announce_date'])
    if ei >= T: n_noentry += 1; continue
    if not elig_prem[ei, x['j']]: n_inelig += 1; continue
    if luS[ei, x['j']]: n_lu += 1; continue
    ev.append(dict(x, ei=ei))
ev_lt = [x for x in ev if x['prem'] < 0.20]
print(f"FUNNELprem merged={len(rows)} keep={len(keep)} both_fields={len(both)} excl_hard_anomaly={len(clean)} dedup={len(ded)} dedup_with_prem={len(ded_prem)} nocode={n_nocode_d} noprevclose={n_noprev_d}")
print(f"FUNNELprem premLT20_at_dedup={len(lt_ded)}/{len(ded_prem)}={len(lt_ded)/len(ded_prem):.4f} entry_eligible_all={len(ev)} premLT20_entry={len(ev_lt)}/{len(ev)}={len(ev_lt)/len(ev):.4f} drops no_entry={n_noentry} ineligible={n_inelig} sealed_lu={n_lu}")
assert len(lt_ded) == 186 and len(ev_lt) == 168, "premLT20 replica failed vs 4227 (186/168), stop"

# ---------- 重叠计数: 主口径入场日对齐 ----------
prem_entry_set = {(x['ei'], x['j']) for x in ev_lt}
prem_inwin = [x for x in ev_lt if s <= x['ei'] < e]
overlap_inst = [(t, int(j)) for t in entry_days for j in strat_cands[t] if (t, int(j)) in prem_entry_set]
ov_set = set(overlap_inst)
print(f"OVERLAP_MAIN entry_day_aligned overlap_inst={len(overlap_inst)} "
      f"share_of_premLT20_inwin={len(overlap_inst)}/{len(prem_inwin)}={len(overlap_inst)/len(prem_inwin):.4f} "
      f"share_of_premLT20_all={len(overlap_inst)}/{len(ev_lt)}={len(overlap_inst)/len(ev_lt):.4f} "
      f"share_of_62_entry_cand={len(overlap_inst)}/{n62}={len(overlap_inst)/n62:.4f} "
      f"premLT20_inwin={len(prem_inwin)} premLT20_outwin={len(ev_lt)-len(prem_inwin)} "
      f"overlap_unique_codes={len(set(j for _, j in overlap_inst))} overlap_days={len(set(t for t, _ in overlap_inst))}")
for wname, ws, we in [('FULL', s, e), ('2021-2023', s, e1+1), ('2024-2026', s2, e)]:
    # 注: 段界与4305引擎窗口一致用[ws,we)计入场候选; seg1 we=e1+1含2023-12-29入场
    ov = [(t, j) for t, j in overlap_inst if ws <= t < we]
    pm = [x for x in ev_lt if ws <= x['ei'] < we]
    c62 = int(sum(len(v) for t, v in strat_cands.items() if ws <= t < we))
    print(f"OVERLAP_SEG {wname} overlap={len(ov)} share_prem={len(ov)}/{len(pm)}={(len(ov)/len(pm) if pm else float('nan')):.4f} "
          f"share_62={len(ov)}/{c62}={(len(ov)/c62 if c62 else float('nan')):.4f} premLT20={len(pm)} cand62={c62}")
print(f"OVERLAP_BY_ENTRY_YEAR {dict(sorted(Counter(days[t][:4] for t, _ in overlap_inst).items()))} "
      f"premLT20_by_entry_year={dict(sorted(Counter(days[x['ei']][:4] for x in prem_inwin).items()))}")
for t, j in sorted(overlap_inst):
    x = next(x for x in ev_lt if x['ei'] == t and x['j'] == j)
    print(f"OVERLAP_INST entry_day={days[t]} code={syms[j][2:]} announce={x['announce_date']} prem={x['prem']:.4f}")

# 副口径: 信号日对齐 (prem映射日ai vs 62信号日mask, 含爆发日)
sig62_set = {(t, int(j)) for t in sig for j in np.where(mask[t])[0]}
for label, pool in [('dedup186', lt_ded), ('entry168', ev_lt)]:
    pool_inwin = [x for x in pool if s <= x['ai'] < e]
    ov = [x for x in pool_inwin if (x['ai'], x['j']) in sig62_set]
    print(f"OVERLAP_ALT signal_day_aligned pool={label} overlap={len(ov)} "
          f"share_prem_inwin={len(ov)}/{len(pool_inwin)}={len(ov)/len(pool_inwin):.4f} "
          f"share_62_sig_cand={len(ov)}/{int(cn.sum())}={len(ov)/int(cn.sum()):.4f} prem_inwin={len(pool_inwin)} cand62_sig={int(cn.sum())}")

# 健全性诊断(仅防索引错位误判, 非新口径/不跑引擎): 同股异日是否曾入62池
codes62 = set(int(j) for t in entry_days for j in strat_cands[t])
prem_codes = set(x['j'] for x in prem_inwin)
print(f"DIAG same_code_ever premLT20_inwin_unique_codes={len(prem_codes)} codes62_entry_unique={len(codes62)} "
      f"intersection_codes={len(prem_codes & codes62)} prem_events_code_ever_in62={sum(1 for x in prem_inwin if x['j'] in codes62)}/{len(prem_inwin)} "
      f"prem_outwin_entry_days={[days[x['ei']] for x in ev_lt if not (s <= x['ei'] < e)]}")

# ---------- 分组与引擎 (4305 verbatim) ----------
groups = {'BASE': strat_cands, 'OVERLAP': {}, 'NONOVERLAP': {}}
for t in entry_days:
    ii = strat_cands[t]
    ov = np.array([j for j in ii if (t, int(j)) in ov_set], dtype=int)
    non = np.array([j for j in ii if (t, int(j)) not in ov_set], dtype=int)
    if len(ov): groups['OVERLAP'][t] = ov
    if len(non): groups['NONOVERLAP'][t] = non
for g, c in groups.items():
    print(f"GROUP {g} cand_instances={int(sum(len(v) for v in c.values()))} entry_days={len(c)}")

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
            results[(g, wname, cost)] = float(np.median(terms))
            print(f"ROW {g} {wname} cost={cost*100:.2f}% cand={n_inst} entry_days={n_days} "
                  f"term_med={np.median(terms):.4f} term_p10={np.percentile(terms,10):.4f} term_p90={np.percentile(terms,90):.4f} "
                  f"term_min={terms.min():.4f} term_max={terms.max():.4f} "
                  f"maxDD_med={np.median(dds):.4f} weekly_t_med={np.median(wts):+.4f} n_weeks={nw} trades_med={np.median(ntrs):.0f}")

anchor = results[('BASE', 'FULL', 0.005)]
print(f"ANCHOR base_full_cost0.5 term_med={anchor:.4f} target=2.7307 diff={anchor-2.7307:+.4f}")
assert abs(anchor - 2.7307) < 0.0001, "62 replica failed, stop"
print("NOTE 主口径=入场日对齐(两信号均盘后可知/次日收盘入场); 副口径信号日对齐仅计数; 重叠子集独占8槽与全池不可直接比贡献, 候选稀少时终值主要反映槽位闲置")
print("NOTE 成本=往返成本退出时一次性扣(62冻结口径), 非单边; 期末未平仓按收盘盯市不扣卖出成本; 子段终值各自从1起算")
print("NOTE 未核实: 公告时戳无字段, 盘后可知/T+1收盘入场为4227保守假设逐篇未核实; cap_yuan解析值与原文一致性未核实; 粗复权(P=|R|>25%置0累乘)与精确复权差; 真实滑点/冲击未核实, 0.25/0.5/1%为假定往返成本; 退市末段损失沿62引擎未单独核实")
print("NOTE 未跑五线/奇偶分半(本项为重叠测算非新候选申报); premLT20为排雷描述非买入信号, 即使重叠子集好看也不报过线、不改规则")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
