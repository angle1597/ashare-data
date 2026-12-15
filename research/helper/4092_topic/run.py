#!/usr/bin/env python3
"""4092 回购金额占市值分档 x 后续收益单调性检验.

机制(先行): 回购金额相对公司规模越大, 后续真实买盘对流通盘的吸收占比越高,
管理层低估信号越可信(真金白银而非象征性回购), 价格支撑与信号强度应随
金额占比单调增强; 反之小额回购多为姿态, 无支撑. 故预注册方向: 代理高档
后续收益 > 中档 > 低档. 但回购实施期数月、每日买量受限, 10日多为公告噪声,
故持20日(10/20二选一写死20). 慢变量驱动20日+50%概率低, 本项只测单调性,
不预设翻倍.

市值字段核查: 本地 cache_full5_v2 只有 O/C/H/L/V/days/syms, bs_aligned_v2
只有 isST/amt/close_bs/days/syms, 无总股本/流通股本/市值字段. 故按4032/4038
口径用代理 proxy_amt20 = amt_high_yuan / amt20, amt20 = 公告日前最后交易日
(含)往前20交易日成交额amt(元)有限正值均值(有效>=10日). 单位=相当于多少
个交易日平均成交额. 非市值、未核实, 不得当金额占市值比引用; 标题中的
'占市值'在本项实际测的是'金额/成交额代理', 结论只对代理成立.

规格事前写死(试验计数=1个配置: 1代理 x 三分位 x 持20日, 不选优):
- 样本: 4087 merged_fields.csv 1200篇; title_group=keep; amt_high_wan非空;
  hard_anomaly=1剔除(4087标注的600577一篇, 事前规则); 同code同公告日只取首篇.
- 分档: 合格事件 proxy_amt20 全样本三分位 T1/T2/T3(切点由样本分布定,
  属事后分档, 即便五线+分半全过也降级, formal_pass恒0).
- 入场: 公告日后首交易日收盘(T+1); 主板前缀, 上市>=120日, PIT isST<0.5,
  价>=3, 入场日封涨停/停牌/不合格跳过不替补(沿用4071).
- 离场: 入场+20交易日收盘, 封跌停/停牌顺延至可卖日; 往返成本0.5%主列
  (0.25%/1%仅描述). 事件级收益要求入场+20在面板内.
- 单调性: Spearman(proxy, 净收益) 全样本/两段/奇偶半 + 三档均值/中位序.
- 五线/分半: 仅对预注册方向的T3档做8槽等权组合(沿用4071引擎与五线),
  代码末位奇偶分半每半单独五线; 不挑表现最好的档报策略.
数据: ../4087_task/merged_fields.csv; 面板 ~/workspace/18w-work/data/cache_full5_v2.npz
+ ~/workspace/18w-work/bs_aligned_v2.npz. 复跑: cd 4092_task && python3 run.py > output.txt
"""
import bisect, csv, math
from pathlib import Path
import numpy as np

W = Path.home() / "workspace"; HERE = Path(__file__).resolve().parent
HOLD = 20; COST = 0.005
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
print(f"PANEL_FIELDS cache={list(d.files)} bs={list(bs.files)} market_cap_field=NONE proxy=amt_high/amt20_non_mktcap_unverified")
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float); AMT = bs['amt'].astype(float); T, N = C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials=1 (1 proxy x tertile x hold{HOLD})")
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
Rc = np.where(np.abs(R) > 0.25, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5)
P = np.cumprod(1 + Rc, axis=0)
code2j = {s[2:]: j for j, s in enumerate(syms)}

rows = list(csv.DictReader(open(HERE.parent / "4087_task/merged_fields.csv", encoding='utf-8')))
print(f"FUNNEL merged1200={len(rows)}")
keep = [r for r in rows if r['title_group'] == 'keep']; print(f"FUNNEL keep={len(keep)}")
amt_ok = [r for r in keep if r['amt_high_wan'].strip()]; print(f"FUNNEL amt_high_nonempty={len(amt_ok)}")
noanom = [r for r in amt_ok if r['hard_anomaly'].strip() != '1']
print(f"FUNNEL hard_anomaly_excluded={len(amt_ok)-len(noanom)} remain={len(noanom)}")
seen = set(); ded = []
for r in sorted(noanom, key=lambda r: (r['announce_date'], r['code'], r['art_code'])):
    k = (r['announce_date'], r['code'])
    if k in seen: continue
    seen.add(k); ded.append(r)
print(f"FUNNEL dedup_same_code_day={len(ded)}")

ev = []; n_nocode = n_noproxy = n_noentry = n_inelig = n_lu = n_short = 0
for r in ded:
    j = code2j.get(r['code'].strip().zfill(6))
    if j is None: n_nocode += 1; continue
    ai = bisect.bisect_left(days, r['announce_date']) - 1  # 公告日前最后交易日(4032口径)
    if ai < 0: n_noproxy += 1; continue
    seg = AMT[max(0, ai - 19):ai + 1, j]; seg = seg[np.isfinite(seg) & (seg > 0)]
    if len(seg) < 10: n_noproxy += 1; continue
    proxy = float(r['amt_high_wan']) * 1e4 / float(seg.mean())
    ei = bisect.bisect_right(days, r['announce_date'])  # T+1入场
    if ei >= T: n_noentry += 1; continue
    if not elig[ei, j]: n_inelig += 1; continue
    if luS[ei, j]: n_lu += 1; continue
    if ei + HOLD >= T: n_short += 1; continue
    xi = ei + HOLD
    while xi < T - 1 and not (traded[xi, j] and not dnS[xi, j]): xi += 1
    gross = P[xi, j] / P[ei, j] - 1
    ev.append(dict(date=r['announce_date'], code=r['code'], name=r['name'], art=r['art_code'],
                   j=j, ei=ei, xi=xi, proxy=proxy, amt_high_wan=float(r['amt_high_wan']),
                   gross=gross, net=gross - COST, delayed=int(xi > ei + HOLD)))
print(f"FUNNEL proxy_fail={n_noproxy} nocode={n_nocode} no_entry={n_noentry} ineligible_at_entry={n_inelig} sealed_lu_at_entry={n_lu} horizon_beyond_panel={n_short}")
print(f"FUNNEL entry_eligible_events={len(ev)} entry_days={len(set(e['ei'] for e in ev))} delayed_exits={sum(e['delayed'] for e in ev)}")
print(f"EVENTS announce {min(e['date'] for e in ev)}..{max(e['date'] for e in ev)} entry {days[min(e['ei'] for e in ev)]}..{days[max(e['ei'] for e in ev)]}")

prox = np.array([e['proxy'] for e in ev]); net = np.array([e['net'] for e in ev])
q1, q2 = np.percentile(prox, [100/3, 200/3])
for e in ev: e['bin'] = 1 if e['proxy'] <= q1 else (2 if e['proxy'] <= q2 else 3)
print(f"TERTILE_CUTS q33={q1:.4f} q67={q2:.4f} proxy_med={np.median(prox):.4f} proxy_p10={np.percentile(prox,10):.4f} proxy_p90={np.percentile(prox,90):.4f} (in-sample cuts, downgrade)")

def ranks(x):
    x = np.asarray(x, float); order = np.argsort(x, kind='mergesort'); rk = np.empty(len(x))
    rk[order] = np.arange(len(x)); i = 0
    sx = x[order]
    while i < len(x):
        k = i
        while k + 1 < len(x) and sx[k + 1] == sx[i]: k += 1
        if k > i: rk[order[i:k+1]] = (i + k) / 2
        i = k + 1
    return rk

def spearman(x, y):
    if len(x) < 3: return float('nan')
    a, b = ranks(x), ranks(y)
    return float(np.corrcoef(a, b)[0, 1])

def bin_stats(label, evs):
    means, meds = [], []
    for b in (1, 2, 3):
        v = np.array([e['net'] for e in evs if e['bin'] == b])
        if len(v):
            means.append(v.mean()); meds.append(np.median(v))
            print(f"{label} T{b} n={len(v)} net_mean={v.mean():.4f} net_med={np.median(v):.4f} win={(v>0).mean():.4f} hit50={(v>=0.5).mean():.4f} proxy_med={np.median([e['proxy'] for e in evs if e['bin']==b]):.4f}")
        else:
            means.append(float('nan')); meds.append(float('nan')); print(f"{label} T{b} n=0")
    mono_m = bool(means[0] < means[1] < means[2]); mono_d = bool(meds[0] < meds[1] < meds[2])
    sp = spearman([e['proxy'] for e in evs], [e['net'] for e in evs])
    print(f"{label} MONO mean_T1<T2<T3={mono_m} med_T1<T2<T3={mono_d} spearman_proxy_net={sp:.4f} n={len(evs)} T3minusT1_mean={means[2]-means[0]:.4f}")
    return means, meds, sp

bin_stats("ALL", ev)
seg1 = [e for e in ev if e['date'] <= '2023-12-31']; seg2 = [e for e in ev if e['date'] >= '2024-01-01']
bin_stats("SEG2021-23", seg1); bin_stats("SEG2024-26", seg2)
for y in range(2021, 2027):
    ey = [e for e in ev if e['date'][:4] == str(y)]
    if ey: bin_stats(f"YEAR{y}", ey)
odd = [e for e in ev if int(e['code'][-1]) % 2 == 1]; even = [e for e in ev if int(e['code'][-1]) % 2 == 0]
bin_stats("HALF_odd", odd); bin_stats("HALF_even", even)
# weekly aggregation of event net by entry ISO week (descriptive t, overlapping holds caveat)
from collections import defaultdict
wk = defaultdict(list)
for e in ev:
    import datetime
    iso = datetime.date.fromisoformat(days[e['ei']]).isocalendar()
    wk[(iso[0], iso[1])].append(e['net'])
wmeans = np.array([np.mean(v) for v in wk.values()])
wt = wmeans.mean() / (wmeans.std(ddof=1) / math.sqrt(len(wmeans))) if len(wmeans) > 2 else float('nan')
print(f"EVENT_WEEKLY weeks={len(wmeans)} weekly_mean_of_means={wmeans.mean():.4f} t={wt:.4f} (overlapping {HOLD}d holds, descriptive only)")

# ---- T3 8-slot portfolio (4071 engine) for 13-col / five lines ----
s = days.index(next(x for x in days if x >= '2021-01-04')); e_end = T - 1
def cand_of(evs):
    c = {}
    for e in evs: c.setdefault(e['ei'], []).append(e['j'])
    return c
cand = cand_of([e for e in ev if e['bin'] == 3])
print(f"T3_CAND events={sum(len(v) for v in cand.values())} entry_days={len(cand)} WINDOW {days[s]}..{days[e_end]}")

def run(seed, cost, s_, e_, cands):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e_ - s_ + 1); trades = []; delayed = 0
    for t in range(s_, e_ + 1):
        for jj in range(K):
            i = hold[jj]
            if i >= 0 and t >= exd[jj]:
                if (traded[t, i] and not dnS[t, i]) or t == e_:
                    if t > exd[jj]: delayed += 1
                    r = P[t, i] / P[ent[jj], i] - 1; cap[jj] *= (1 + r - cost); hold[jj] = -1
                    trades.append((ent[jj], t, int(i), r))
        if t < e_ and t in cands:
            free = [jj for jj in range(K) if hold[jj] < 0]; held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for jj, i in zip(free, pick): hold[jj] = int(i); ent[jj] = t; exd[jj] = t + HOLD
        v = cap.copy()
        for jj in range(K):
            if hold[jj] >= 0: v[jj] = cap[jj] * P[t, hold[jj]] / P[ent[jj], hold[jj]]
        eq[t - s_] = v.sum()
    return eq, trades, delayed

def stats(cost, s_, e_, cands, seeds=range(30)):
    terms, dds, ntr, curves = [], [], [], []
    for sd in seeds:
        eq, tr, _ = run(sd, cost, s_, e_, cands); terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr))
        dds.append(np.min(eq / np.maximum.accumulate(eq) - 1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)), p90=float(np.percentile(terms, 90)),
                dd=float(np.median(dds)), ntr=float(np.median(ntr)), curve=np.median(curves, axis=0))

def rand_med(cands, univ=None):
    terms = []
    for sd in range(30):
        rng = np.random.default_rng(1000 + sd); rc = {}
        for t, cl in cands.items():
            pool = np.where(elig[t] & traded[t] & ~luS[t])[0]
            if univ is not None: pool = np.array([i for i in pool if univ[i]])
            pool = np.array([i for i in pool if i not in set(cl)])
            if len(pool): rc[t] = list(rng.choice(pool, min(len(cl), len(pool)), replace=False))
        eq, _, _ = run(sd, COST, s, e_end, rc); terms.append(eq[-1])
    return float(np.median(terms))

def boot_p10(trades, cost, nb=500):
    f = np.array([1 + t[3] - cost for t in trades]); n = len(f)
    if n < 16: return float('nan')
    rng = np.random.default_rng(7); per = n // 8; out = []
    for _ in range(nb):
        samp = rng.choice(f, size=per * 8, replace=True).reshape(8, per)
        out.append(np.prod(samp, axis=1).mean())
    return float(np.percentile(out, 10))

def seg_stats(a, b, cands):
    s_ = days.index(next(x for x in days if x >= a)); e_ = max(i for i, x in enumerate(days) if x <= b)
    return stats(COST, s_, e_, {t: v for t, v in cands.items() if a <= days[t] <= b})

def evaluate(label, cands, univ=None):
    st = stats(COST, s, e_end, cands); rm = rand_med(cands, univ)
    g1 = seg_stats('2021-01-04', '2023-12-31', cands); g2 = seg_stats('2024-01-01', days[e_end], cands)
    _, tr0, delayed = run(0, COST, s, e_end, cands); bt = boot_p10(tr0, COST)
    lines = [st['med'] > 1.44, g1['med'] > 1 and g2['med'] > 1, st['p10'] > 1, st['med'] - rm > 0.2, bt > 1]
    print(f"{label} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd']:.4f} trades_med={st['ntr']:.0f} delayed_exits_seed0={delayed}")
    print(f"{label} seg2021-23={g1['med']:.4f} seg2024-26={g2['med']:.4f} random_med={rm:.4f} incr={st['med']-rm:.4f} boot_p10={bt:.4f} seed0_trades={len(tr0)}")
    print(f"{label} FIVE lines={lines} score={sum(lines)}/5")
    return st, lines, tr0

st, lines, tr0 = evaluate("T3_FULL", cand)
for cost in (0.0025, 0.01):
    x = stats(cost, s, e_end, cand); print(f"T3_COST {cost} med={x['med']:.4f} p10={x['p10']:.4f} p90={x['p90']:.4f}")
rets = np.array([t[3] - COST for t in tr0])
print(f"T3_DIAG seed0 trades={len(tr0)} net_ret_mean={rets.mean():.4f} median={np.median(rets):.4f} hit50={(rets>=0.5).mean():.4f} win={(rets>0).mean():.4f}")
for y in range(2021, 2027):
    a, b = f"{y}-01-01", f"{y}-12-31"
    if a > days[e_end]: continue
    x = seg_stats(max(a, '2021-01-04'), min(b, days[e_end]), cand)
    n = sum(len(v) for t, v in cand.items() if a <= days[t] <= b)
    print(f"T3_YEAR {y} cand={n} med={x['med']:.4f} trades_med={x['ntr']:.0f}")
curve = st['curve']; wkc = curve[4::5]; wr = np.diff(np.log(wkc))
tstat = wr.mean() / (wr.std(ddof=1) / math.sqrt(len(wr))) if len(wr) > 2 else float('nan')
print(f"T3_WEEKLY n={len(wr)} t={tstat:.4f}")
ew = np.ones(T)
for t in range(s + 1, e_end + 1):
    ii = np.where(elig[t - 1])[0]; ew[t] = ew[t - 1] * (1 + Rc[t, ii].mean()) if len(ii) else ew[t - 1]
print(f"CONTROL elig_ew_terminal={ew[e_end]/ew[s]:.4f} (from {days[s]})")
ewr = np.diff(np.log(ew[s:e_end + 1][4::5])); m = min(len(wr), len(ewr)); diff = wr[:m] - ewr[:m]
print(f"T3_WEEKLY diff_vs_ew t={diff.mean()/(diff.std(ddof=1)/math.sqrt(m)):.4f} n={m}")
lastdigit = np.array([int(x[-1]) for x in syms]); half_lines = {}
for name, univ in [('odd', lastdigit % 2 == 1), ('even', lastdigit % 2 == 0)]:
    hc = {t: [i for i in v if univ[i]] for t, v in cand.items()}; hc = {t: v for t, v in hc.items() if v}
    print(f"T3_HALF {name} cand={sum(len(v) for v in hc.values())}")
    half_lines[name] = evaluate(f"T3_HALF_{name}", hc, univ)[1]
print(f"FIVE_SUMMARY full={sum(lines)}/5 odd={sum(half_lines['odd'])}/5 even={sum(half_lines['even'])}/5")
print("formal_pass=0 (tertile cuts in-sample ex-post + proxy non-mktcap unverified + 1200/2101 parsed sample; downgrade regardless)")

with open(HERE / "events_detail.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(['announce_date','code','name','art_code','entry_date','exit_date','amt_high_wan','proxy_amt20_non_mktcap','tertile','gross_ret','net_ret_cost0.5pct','delayed_exit'])
    for e in sorted(ev, key=lambda e: (e['date'], e['code'])):
        w.writerow([e['date'], e['code'], e['name'], e['art'], days[e['ei']], days[e['xi']],
                    e['amt_high_wan'], f"{e['proxy']:.6f}", e['bin'], f"{e['gross']:.6f}", f"{e['net']:.6f}", e['delayed']])
print(f"WROTE events_detail.csv rows={len(ev)}")
