#!/usr/bin/env python3
"""5389 62双尾代码-日格种子覆盖分布审计(续5384):34格覆盖档/单笔净与格Σ关系,只审计.
口径沿5384/5200冻结:62 T信号T+1收盘买,8槽,持10日,候选>20爆发日不进槽,30种子,
@0.5%主读数(逐笔净=r-0.005);代码-日格=(入场日,代码),种子覆盖=n/30,格Σ=n×单笔净.
覆盖档(本项定义):满格 n=30;高 20<=n<=29;中 10<=n<=19;低 n<=9.
formal_pass=0(只审计,不立过滤、不改冻结、不报过线,纸面HOLD 0/30)."""
import datetime as dt
import numpy as np
from collections import Counter, defaultdict

COSTS = [0.0025, 0.005, 0.01]; COST = 0.005

def episodes(curve):
    curve = np.asarray(curve, float); eps = []
    peak_i, peak_v = 0, curve[0]; trough_i, trough_v = 0, curve[0]
    for i in range(1, len(curve)):
        if curve[i] >= peak_v:
            if trough_v < peak_v:
                eps.append(dict(peak=peak_i, peak_v=peak_v, trough=trough_i, trough_v=trough_v, rec=i, depth=trough_v/peak_v-1))
            peak_i, peak_v = i, curve[i]; trough_i, trough_v = i, curve[i]
        elif curve[i] < trough_v:
            trough_i, trough_v = i, curve[i]
    if trough_v < peak_v:
        eps.append(dict(peak=peak_i, peak_v=peak_v, trough=trough_i, trough_v=trough_v, rec=None, depth=trough_v/peak_v-1))
    return eps

def med(a): return float(np.median(np.asarray(a, float)))
def q(a, p): return float(np.percentile(np.asarray(a, float), p))
def weekly_t(x):
    x = np.asarray(x, float); return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
def ranks(a):
    a = np.asarray(a, float); order = np.argsort(a, kind="mergesort"); r = np.empty(len(a), float)
    i = 0
    while i < len(a):
        j = i
        while j+1 < len(a) and a[order[j+1]] == a[order[i]]: j += 1
        r[order[i:j+1]] = (i+j)/2 + 1; i = j+1
    return r
def pearson(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if x.std() == 0 or y.std() == 0: return float("nan")
    return float(np.corrcoef(x, y)[0, 1])
def spearman(x, y): return pearson(ranks(x), ranks(y))

# ---------- 冻结引擎(5200,同5384截取) ----------
src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}; exec(src[:src.index('o=run(curve=True')], g)
run, days, syms, mret = g['run'], g['days'], g['syms'], g['mret']
mask, traded, luS, dnS, elig, P = g['mask'], g['traded'], g['luS'], g['dnS'], g['elig'], g['P']
o = run(curve=True, collect=True)
assert abs(med(o['fin'][:, 1]) - 2.7307) < 5e-4, "62 replica fail"
s, e = o['s'], o['e']; ddates = days[s:e+1]
curves = o['curves'][:, :, 1]; medcurve = np.median(curves, axis=0)
worst = min(episodes(medcurve), key=lambda x: x['depth'])
peak_r, trough_r = worst['peak'], worst['trough']; peak_g, trough_g = s+peak_r, s+trough_r
assert ddates[peak_r] == '2026-02-25' and ddates[trough_r] == '2026-07-22' and worst['rec'] is None
print("[62 FULL] terminal_med@0.25/0.5/1%=" + "/".join(f"{med(o['fin'][:,ci]):.4f}" for ci in range(3)) +
      f" p10@0.5%={q(o['fin'][:,1],10):.4f} p90@0.5%={q(o['fin'][:,1],90):.4f} trades_med={med(o['ntr']):.0f} days={len(ddates)} {ddates[0]}..{ddates[-1]}")
print(f"[MEDCURVE MAXDD] depth={worst['depth']:.4f} peak={ddates[peak_r]}({worst['peak_v']:.4f}) trough={ddates[trough_r]}({worst['trough_v']:.4f}) "
      f"recovery=UNRECOVERED(asof {ddates[-1]}) underwater_td={len(ddates)-1-peak_r} current_dd={medcurve[-1]/worst['peak_v']-1:.4f}")

# ---------- 明细复刻(同5384) ----------
cands = [None]*len(days); burst = 0; sigdays = 0
for t in range(s, e):
    sigdays += 1
    if int(mask[t-1].sum()) > 20: burst += 1; continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cands[t] = idx
trades = []; fin2 = np.zeros((30, 3)); curves2 = []
for k in range(30):
    rng = np.random.default_rng(k); cap = np.full((8, 3), 1/8)
    hold = [-1]*8; ent = [0]*8; exd = [0]*8
    eq = np.zeros((e-s+1, 3))
    for t in range(s, e+1):
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                r = P[t, i]/P[ent[j], i]-1
                trades.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r)))
                cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1
        if t < e and cands[t] is not None:
            free = [j for j in range(8) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10
        v = cap.copy()
        for j in range(8):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
        eq[t-s] = v.sum(0)
    fin2[k] = eq[-1]; curves2.append(eq[:, 1])
assert np.allclose(fin2, o['fin'], atol=1e-12) and np.allclose(np.array(curves2), curves, atol=1e-12)
assert len(trades) == len(o['trades']) == int(o['ntr'].sum())
print(f"[REPLICA_DETAIL] fin/curves/trades identical to 5200 engine: trades_pooled={len(trades)} burst_days={burst}/{sigdays}")

def net(x): return x['r']-COST
def iso_week(x):
    d = dt.date.fromisoformat(days[x['ent']]); iso = d.isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"
neg = [x for x in trades if peak_g < x['ent'] <= trough_g]
assert len(neg) == 1913 and round(float(np.mean([net(x) for x in neg])), 4) == -0.0209
week_groups = defaultdict(list)
for x in neg: week_groups[iso_week(x)].append(x)
wk = sorted(week_groups, key=lambda k: sum(net(x) for x in week_groups[k]))
assert wk[:3] == ["2026-W11", "2026-W20", "2026-W22"], wk[:3]
rest = [x for k in week_groups if k not in wk[:3] for x in week_groups[k]]
rest_sum = sum(net(x) for x in rest)
assert len(rest) == 1595 and round(rest_sum, 4) == -11.1612 and len(set(x['i'] for x in rest)) == 75
print(f"[REPRO_5384_BASE] neg_n={len(neg)} rest17_n={len(rest)} rest17_distinct=75 rest17_sum={rest_sum:+.4f} formal_pass=0")

# ---------- 34格构建 + 5384复现断言 ----------
EXPECT = {
 "2026-04": ("best", [("2026-04-24",60,7.5981),("2026-04-27",84,4.8104),("2026-04-23",30,1.9216)], 174, 14.3301, 480, 13.0976),
 "2026-06": ("worst", [("2026-06-15",60,-5.5632),("2026-06-05",30,-5.0629),("2026-06-12",60,-4.8380)], 150, -15.4641, 443, -13.2440),
 "2026-03": ("worst", [("2026-03-27",90,-5.0224),("2026-03-30",60,-2.2073),("2026-03-05",53,-1.2884)], 203, -8.5181, 343, -8.7033),
}
cells = []
for m, (direction, exp_days, exp_n, exp_sum, exp_mn, exp_msum) in EXPECT.items():
    sel = [x for x in rest if days[x['ent']][:7] == m]
    msum = sum(net(x) for x in sel)
    assert len(sel) == exp_mn and round(msum, 4) == exp_msum, (m, len(sel), msum)
    dg = defaultdict(list)
    for x in sel: dg[days[x['ent']]].append(x)
    drows = [(d, v, sum(net(x) for x in v)) for d, v in dg.items()]
    chosen = sorted(drows, key=lambda z: -z[2] if direction == "best" else z[2])[:3]
    assert [(d, len(v), round(sv, 4)) for d, v, sv in chosen] == exp_days, (m, chosen)
    ctr = [x for _, v, _ in chosen for x in v]
    assert len(ctr) == exp_n and round(sum(net(x) for x in ctr), 4) == exp_sum
    # 跨日同代码同种子对
    pairs = 0; ds = [d for d, _, _ in chosen]
    dcs = {d: set((x['i'], x['seed']) for x in dg[d]) for d in ds}
    for a in range(3):
        for b in range(a+1, 3): pairs += len(dcs[ds[a]] & dcs[ds[b]])
    assert pairs == 0, (m, pairs)
    cg = defaultdict(list)
    for x in ctr: cg[(days[x['ent']], x['i'])].append(x)
    for (d, i), v in cg.items():
        nets = [net(x) for x in v]
        assert len(set((x['ex'], round(x['r'], 12)) for x in v)) == 1
        assert max(Counter(x['seed'] for x in v).values()) == 1 and len(set(x['seed'] for x in v)) == len(v)
        assert abs(sum(nets) - len(v)*nets[0]) < 1e-12
        cells.append(dict(month=m, date=d, code=str(syms[i]), n=len(v), cov=len(v)/30,
                          single=nets[0], csum=sum(nets)))
    per_seed = [sum(net(x) for x in ctr if x['seed'] == k) for k in range(30)]
    print(f"[REPRO_5384 {m} {direction}3] days={','.join(ds)} n={len(ctr)} sum={sum(net(x) for x in ctr):+.4f} cells={len(cg)} "
          f"distinct_codes={len(set(x['i'] for x in ctr))} per_seed_sum_med={med(per_seed):+.4f} range={min(per_seed):+.4f}..{max(per_seed):+.4f} "
          f"same_code_same_seed_crossday_pairs={pairs}")
assert len(cells) == 34
# 5384标志数字
apr = [c for c in cells if c['month'] == "2026-04"]; jun = [c for c in cells if c['month'] == "2026-06"]; mar = [c for c in cells if c['month'] == "2026-03"]
top_apr = max(apr, key=lambda c: c['csum'])
assert top_apr['code'] == "sz002856" and top_apr['date'] == "2026-04-24" and top_apr['n'] == 19 and round(top_apr['csum']/13.0976, 4) == 0.4368
assert len(jun) == 5 and all(c['n'] == 30 for c in jun)
mar27 = sum(c['csum'] for c in mar if c['date'] == "2026-03-27")
assert round(mar27/-8.7033, 4) == 0.5771
print(f"[REPRO_5384_FLAGS] cells=34 (04:{len(apr)}/06:{len(jun)}/03:{len(mar)}) distinct_exit_r_eq1=34/34 max_trades_one_seed=1 "
      f"top_apr={top_apr['code']}@{top_apr['date']} n={top_apr['n']} single={top_apr['single']:+.4f} sum={top_apr['csum']:+.4f} share_month_sum={top_apr['csum']/13.0976:.4f} "
      f"jun_full_cells=5/5 mar_03-27_sum={mar27:+.4f} share_month_sum={mar27/-8.7033:.4f}")

def tier(n): return "full30" if n == 30 else "high20-29" if n >= 20 else "mid10-19" if n >= 10 else "low<=9"
for c in cells: c['tier'] = tier(c['n'])
TIERS = ["full30", "high20-29", "mid10-19", "low<=9"]
gross_all = sum(abs(c['csum']) for c in cells)

# ---------- 覆盖档分布(总+按月) ----------
print("[5389_TIER_DEF] full30:n=30 high20-29:20<=n<=29 mid10-19:10<=n<=19 low<=9:n<=9")
for t in TIERS:
    v = [c for c in cells if c['tier'] == t]
    print(f"[5389_TIER {t}] cells={len(v)}/34 share_cells={len(v)/34:.4f} trades={sum(c['n'] for c in v)} share_trades={sum(c['n'] for c in v)/527:.4f} "
          f"sum={sum(c['csum'] for c in v):+.4f} gross_abs={sum(abs(c['csum']) for c in v):.4f} share_gross_abs={sum(abs(c['csum']) for c in v)/gross_all:.4f} "
          f"pos_cells={sum(1 for c in v if c['csum']>0)} neg_cells={sum(1 for c in v if c['csum']<0)} "
          f"n_range={min(c['n'] for c in v)}..{max(c['n'] for c in v)} med_abs_single={med([abs(c['single']) for c in v]):.4f} "
          f"mean_abs_single={np.mean([abs(c['single']) for c in v]):.4f} med_abs_cellsum={med([abs(c['csum']) for c in v]):.4f}")
for m in ["2026-04", "2026-06", "2026-03"]:
    mv = [c for c in cells if c['month'] == m]
    parts = []
    for t in TIERS:
        v = [c for c in mv if c['tier'] == t]
        parts.append(f"{t}:cells={len(v)},trades={sum(c['n'] for c in v)},sum={sum(c['csum'] for c in v):+.4f},gross_abs={sum(abs(c['csum']) for c in v):.4f}")
    print(f"[5389_TIER_BY_MONTH {m}] cells={len(mv)} trades={sum(c['n'] for c in mv)} sum={sum(c['csum'] for c in mv):+.4f} | " + " | ".join(parts))
ns_sorted = sorted((c['n'] for c in cells), reverse=True)
print(f"[5389_N_DIST] n_sorted_desc={','.join(map(str, ns_sorted))} mean_n={np.mean(ns_sorted):.4f} med_n={med(ns_sorted):.1f} "
      f"p25_n={q(ns_sorted,25):.2f} p75_n={q(ns_sorted,75):.2f} cov_mean={np.mean(ns_sorted)/30:.4f} cov_med={med(ns_sorted)/30:.4f}")

# ---------- 单笔net与格Σ关系 ----------
def relation(tag, v):
    n = np.array([c['n'] for c in v], float); sg = np.array([c['single'] for c in v])
    cs = np.array([c['csum'] for c in v]); an, asg, acs = n, np.abs(sg), np.abs(cs)
    ln, ls, lc = np.log(an), np.log(asg), np.log(acs)
    vn, vs, vc = ln.var(), ls.var(), lc.var(); cov = float(np.cov(ln, ls, ddof=0)[0, 1])
    print(f"[5389_REL {tag}] cells={len(v)} pearson(n,|single|)={pearson(n,asg):+.4f} spearman(n,|single|)={spearman(n,asg):+.4f} "
          f"pearson(n,|cellSum|)={pearson(n,acs):+.4f} spearman(n,|cellSum|)={spearman(n,acs):+.4f} "
          f"pearson(|single|,|cellSum|)={pearson(asg,acs):+.4f} spearman(|single|,|cellSum|)={spearman(asg,acs):+.4f} "
          f"pearson(single,cellSum)={pearson(sg,cs):+.4f} spearman(single,cellSum)={spearman(sg,cs):+.4f}")
    print(f"[5389_LOGDECOMP {tag}] Var(log|cellSum|)={vc:.4f} = Var(log n)={vn:.4f}({vn/vc:.4f}) + Var(log|single|)={vs:.4f}({vs/vc:.4f}) "
          f"+ 2Cov={2*cov:.4f}({2*cov/vc:.4f}) corr(log n,log|single|)={pearson(ln,ls):+.4f} "
          f"R2_logCellSum_on_logN={pearson(ln,lc)**2:.4f} R2_on_logAbsSingle={pearson(ls,lc)**2:.4f} "
          f"sd_log_n={ln.std():.4f} sd_log_absSingle={ls.std():.4f}")
    print(f"[5389_DISPERSION {tag}] n:min={n.min():.0f} med={med(n):.1f} max={n.max():.0f} max/min={n.max()/n.min():.2f} CV={n.std()/n.mean():.4f} | "
          f"|single|:min={asg.min():.4f} med={med(asg):.4f} max={asg.max():.4f} max/min={asg.max()/asg.min():.2f} CV={asg.std()/asg.mean():.4f} | "
          f"|cellSum|:min={acs.min():.4f} med={med(acs):.4f} max={acs.max():.4f} max/min={acs.max()/acs.min():.2f} CV={acs.std()/acs.mean():.4f}")
relation("ALL34", cells)
for m in ["2026-04", "2026-06", "2026-03"]: relation(m, [c for c in cells if c['month'] == m])
relation("POS", [c for c in cells if c['csum'] > 0]); relation("NEG", [c for c in cells if c['csum'] < 0])

# |single|分档 -> 覆盖与|Σ|
print("[5389_ABSSINGLE_BINS] bin cells trades mean_n med_n pos/neg sum gross_abs share_gross med_abs_cellSum")
for lo, hi, lab in [(0, .05, "<0.05"), (.05, .10, "0.05-0.10"), (.10, .20, "0.10-0.20"), (.20, 9, ">=0.20")]:
    v = [c for c in cells if lo <= abs(c['single']) < hi]
    if v:
        print(f"  {lab} cells={len(v)} trades={sum(c['n'] for c in v)} mean_n={np.mean([c['n'] for c in v]):.2f} med_n={med([c['n'] for c in v]):.1f} "
              f"pos={sum(1 for c in v if c['csum']>0)}/neg={sum(1 for c in v if c['csum']<0)} sum={sum(c['csum'] for c in v):+.4f} "
              f"gross_abs={sum(abs(c['csum']) for c in v):.4f} share_gross={sum(abs(c['csum']) for c in v)/gross_all:.4f} med_abs_cellSum={med([abs(c['csum']) for c in v]):.4f}")

# 反事实:固定覆盖/固定单笔幅度时|Σ|排序与量级(只作分解读数)
n_med = med([c['n'] for c in cells]); s_med = med([abs(c['single']) for c in cells])
cf_n = [n_med*abs(c['single']) for c in cells]; cf_s = [c['n']*s_med for c in cells]; acs = [abs(c['csum']) for c in cells]
print(f"[5389_COUNTERFACTUAL] med_n={n_med:.1f} med_abs_single={s_med:.4f} gross_abs_actual={gross_all:.4f} "
      f"gross_if_n_fixed_at_med={sum(cf_n):.4f} gross_if_absSingle_fixed_at_med={sum(cf_s):.4f} "
      f"spearman(|cellSum|,nFixed_counterfactual)={spearman(acs,cf_n):+.4f} spearman(|cellSum|,singleFixed_counterfactual)={spearman(acs,cf_s):+.4f} "
      f"top5_abs_share_actual={sum(sorted(acs,reverse=True)[:5])/gross_all:.4f}")

# ---------- 正负格对照 ----------
for tag, v in [("POS", [c for c in cells if c['csum'] > 0]), ("NEG", [c for c in cells if c['csum'] < 0])]:
    print(f"[5389_SIGN {tag}] cells={len(v)}/34 trades={sum(c['n'] for c in v)} share_trades={sum(c['n'] for c in v)/527:.4f} sum={sum(c['csum'] for c in v):+.4f} "
          f"gross_abs={sum(abs(c['csum']) for c in v):.4f} share_gross={sum(abs(c['csum']) for c in v)/gross_all:.4f} "
          f"mean_n={np.mean([c['n'] for c in v]):.4f} med_n={med([c['n'] for c in v]):.1f} n_range={min(c['n'] for c in v)}..{max(c['n'] for c in v)} "
          f"full_cells={sum(1 for c in v if c['n']==30)} tiers={','.join(t+':'+str(sum(1 for c in v if c['tier']==t)) for t in TIERS)} "
          f"mean_abs_single={np.mean([abs(c['single']) for c in v]):.4f} med_abs_single={med([abs(c['single']) for c in v]):.4f} max_abs_single={max(abs(c['single']) for c in v):.4f} "
          f"mean_abs_cellSum={np.mean([abs(c['csum']) for c in v]):.4f} med_abs_cellSum={med([abs(c['csum']) for c in v]):.4f} max_abs_cellSum={max(abs(c['csum']) for c in v):.4f} "
          f"months={','.join(m+':'+str(sum(1 for c in v if c['month']==m)) for m in ['2026-04','2026-06','2026-03'])}")
for m in ["2026-04", "2026-06", "2026-03"]:
    mv = [c for c in cells if c['month'] == m]
    for tag, v in [("POS", [c for c in mv if c['csum'] > 0]), ("NEG", [c for c in mv if c['csum'] < 0])]:
        if v:
            print(f"[5389_SIGN_BY_MONTH {m} {tag}] cells={len(v)}/{len(mv)} trades={sum(c['n'] for c in v)} sum={sum(c['csum'] for c in v):+.4f} "
                  f"mean_n={np.mean([c['n'] for c in v]):.2f} med_abs_single={med([abs(c['single']) for c in v]):.4f} med_abs_cellSum={med([abs(c['csum']) for c in v]):.4f}")
        else:
            print(f"[5389_SIGN_BY_MONTH {m} {tag}] cells=0/{len(mv)} trades=0 sum=+0.0000")

# ---------- 34格全列(按|Σ|降序,散点等价表) ----------
print("[5389_CELLS_ALL by |cellSum| desc] month date code tier n cov single cellSum abs_cellSum share_gross_abs")
for c in sorted(cells, key=lambda c: -abs(c['csum'])):
    print(f"  {c['month']} {c['date']} {c['code']} {c['tier']} n={c['n']} cov={c['cov']:.4f} single={c['single']:+.4f} "
          f"cellSum={c['csum']:+.4f} abs={abs(c['csum']):.4f} share_gross={abs(c['csum'])/gross_all:.4f}")
print(f"[5389_GROSS] gross_abs_34={gross_all:.4f} net_sum_34={sum(c['csum'] for c in cells):+.4f} trades_34={sum(c['n'] for c in cells)}")

# ---------- P2支撑(同5384) ----------
lr = np.diff(np.log(medcurve)); br = mret[s+1:e+1]; wk2 = {}
for i, x in enumerate(ddates[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]
    wk2.setdefault(key, [0.0, 0.0]); wk2[key][0] += lr[i]; wk2[key][1] += br[i]
ex = np.array([wk2[k][0]-wk2[k][1] for k in sorted(wk2)])
print(f"[62 WEEKLY] weeks={len(ex)} excess_t_vs_EQW={weekly_t(ex):+.4f}")
for tag, kw in [("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))]:
    oo = run(**kw); print(f"[62 SEG {tag}] med@0.5%={med(oo['fin'][:,1]):.4f} trades_med={med(oo['ntr']):.0f}")
for y in range(2021, 2027):
    oo = run(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    print(f"[62 YEAR {y} restart] med@0.5%={med(oo['fin'][:,1]):.4f} trades_med={med(oo['ntr']):.0f}")
print("NOTE pooled sums double-count 30 seeds, not portfolio return; cellSum=n*single by construction (distinct(exit,r)=1 in 34/34 cells); correlations are descriptive decomposition, not causal/filter evidence")
print("rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper HOLD 0/30)")
print("formal_pass=0 (5389 seed-coverage distribution audit only; no filter, no pass claim, frozen unchanged, paper HOLD 0/30)")
print("DONE 5389")
