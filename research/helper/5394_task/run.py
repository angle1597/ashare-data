#!/usr/bin/env python3
"""5394 正负格驱动不对称构成审计(续5389):正格单笔幅度与负格覆盖的逐格构成,只审计.
口径沿5384/5200冻结:62 T信号T+1收盘买,8槽,持10日,候选>20爆发日不进槽,30种子,
@0.5%主读数(逐笔净=r-0.005);代码-日格=(入场日,代码),种子覆盖=n/30,格Σ=n×单笔净.
覆盖档沿5389:满格 n=30;高 20<=n<=29;中 10<=n<=19;低 n<=9.驱动类:相对组内中位(n_med,s_med),dn=log(n/n_med),ds=log(|single|/s_med),|ds|>|dn|记amp否则cov(构造恒等式分解,非因果).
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
pos = [c for c in cells if c['csum'] > 0]; negc = [c for c in cells if c['csum'] < 0]
# 5389复现断言
assert len(pos) == 14 and len(negc) == 20
assert round(sum(c['csum'] for c in pos), 4) == 17.3916 and round(sum(c['csum'] for c in negc), 4) == -27.0437
assert round(gross_all, 4) == 44.4353 and sum(c['n'] for c in pos) == 135 and sum(c['n'] for c in negc) == 392
print(f"[REPRO_5389] pos_cells=14 pos_trades=135 pos_sum={sum(c['csum'] for c in pos):+.4f} neg_cells=20 neg_trades=392 neg_sum={sum(c['csum'] for c in negc):+.4f} gross34={gross_all:.4f} formal_pass=0")

def gini(a):
    a = np.sort(np.asarray(a, float)); n = len(a)
    return float((2*np.sum((np.arange(1, n+1))*a))/(n*a.sum()) - (n+1)/n)
def qs(a): return "/".join(f"{q(a,p):.4f}" for p in (10, 25, 50, 75, 90))
def driver(c, n_med, s_med):
    dn = float(np.log(c['n']/n_med)); ds = float(np.log(abs(c['single'])/s_med))
    cls = "amp" if abs(ds) > abs(dn) else "cov" if abs(dn) > abs(ds) else "tie"
    quad = ("n+" if dn >= 0 else "n-") + ("s+" if ds >= 0 else "s-")
    return dn, ds, cls, quad

# ---------- 正负组分布/集中度/驱动分解(组内中位为基) ----------
stats = {}
for tag, v in [("POS", pos), ("NEG", negc)]:
    n = np.array([c['n'] for c in v], float); sg = np.array([abs(c['single']) for c in v]); cs = np.array([abs(c['csum']) for c in v])
    shares = np.sort(cs/cs.sum())[::-1]; hhi = float(np.sum((cs/cs.sum())**2))
    ln, ls, lc = np.log(n), np.log(sg), np.log(cs)
    n_med, s_med = med(n), med(sg)
    for c in v:
        c['dn'], c['ds'], c['driver'], c['quad'] = driver(c, n_med, s_med)
    stats[tag] = dict(v=v, n=n, sg=sg, cs=cs, n_med=n_med, s_med=s_med, gross=float(cs.sum()))
    print(f"[5394_DIST {tag}] cells={len(v)} trades={int(n.sum())} sum={sum(c['csum'] for c in v):+.4f} gross={cs.sum():.4f} share_gross34={cs.sum()/gross_all:.4f}")
    print(f"[5394_DIST {tag} n] mean={n.mean():.4f} sd={n.std():.4f} CV={n.std()/n.mean():.4f} min={n.min():.0f} max={n.max():.0f} p10/25/50/75/90={qs(n)}")
    print(f"[5394_DIST {tag} |single|] mean={sg.mean():.4f} sd={sg.std():.4f} CV={sg.std()/sg.mean():.4f} min={sg.min():.4f} max={sg.max():.4f} p10/25/50/75/90={qs(sg)}")
    print(f"[5394_DIST {tag} |cellSum|] mean={cs.mean():.4f} sd={cs.std():.4f} CV={cs.std()/cs.mean():.4f} min={cs.min():.4f} max={cs.max():.4f} p10/25/50/75/90={qs(cs)}")
    print(f"[5394_CONC {tag}] top1_share={shares[0]:.4f} top3_share={shares[:3].sum():.4f} top5_share={shares[:5].sum():.4f} "
          f"bottom_half_cells={len(v)//2} bottom_half_share={np.sort(cs)[:len(v)//2].sum()/cs.sum():.4f} gini_absCellSum={gini(cs):.4f} HHI={hhi:.4f} effN={1/hhi:.4f} "
          f"gross_ex_top1={cs.sum()-cs.max():.4f} net_ex_top1={sum(c['csum'] for c in v)-max(v,key=lambda c:abs(c['csum']))['csum']:+.4f}")
    print(f"[5394_LOGDECOMP {tag}] Var(log|cellSum|)={lc.var():.4f} Var(log n)={ln.var():.4f}({ln.var()/lc.var():.4f}) Var(log|single|)={ls.var():.4f}({ls.var()/lc.var():.4f}) "
          f"2Cov={2*np.cov(ln,ls,ddof=0)[0,1]:.4f}({2*np.cov(ln,ls,ddof=0)[0,1]/lc.var():.4f}) sd_log_n={ln.std():.4f} sd_log_single={ls.std():.4f} sd_ratio_single_over_n={ls.std()/ln.std():.4f} "
          f"R2_on_logN={pearson(ln,lc)**2:.4f} R2_on_logSingle={pearson(ls,lc)**2:.4f} spearman_n={spearman(n,cs):+.4f} spearman_single={spearman(sg,cs):+.4f}")
    # 驱动类构成(组内中位基)
    for cls in ("amp", "cov"):
        w = [c for c in v if c['driver'] == cls]
        print(f"[5394_DRIVER {tag} {cls}] cells={len(w)}/{len(v)} share_cells={len(w)/len(v):.4f} trades={sum(c['n'] for c in w)} gross={sum(abs(c['csum']) for c in w):.4f} "
              f"share_sign_gross={sum(abs(c['csum']) for c in w)/cs.sum():.4f} mean_abs_dn={np.mean([abs(c['dn']) for c in w]):.4f} mean_abs_ds={np.mean([abs(c['ds']) for c in w]):.4f}")
    for quad in ("n+s+", "n+s-", "n-s+", "n-s-"):
        w = [c for c in v if c['quad'] == quad]
        if w:
            print(f"[5394_QUAD {tag} {quad}] cells={len(w)} trades={sum(c['n'] for c in w)} gross={sum(abs(c['csum']) for c in w):.4f} share_sign_gross={sum(abs(c['csum']) for c in w)/cs.sum():.4f}")
    # 反事实:组内固定一因子于组中位
    cf_n = n_med*sg; cf_s = n*s_med
    print(f"[5394_COUNTERFACTUAL {tag}] n_med={n_med:.1f} s_med={s_med:.4f} base_nmed_x_smed={n_med*s_med:.4f} gross_actual={cs.sum():.4f} "
          f"gross_if_n_fixed={cf_n.sum():.4f} ratio={cf_n.sum()/cs.sum():.4f} gross_if_single_fixed={cf_s.sum():.4f} ratio={cf_s.sum()/cs.sum():.4f} "
          f"spearman_actual_vs_nFixed={spearman(cs,cf_n):+.4f} spearman_actual_vs_singleFixed={spearman(cs,cf_s):+.4f}")
    # 秩错位
    rn, rs, rc = ranks(n), ranks(sg), ranks(cs)
    print(f"[5394_RANKGAP {tag}] mean_abs_rankgap_n_vs_cellSum={np.mean(np.abs(rn-rc)):.4f} mean_abs_rankgap_single_vs_cellSum={np.mean(np.abs(rs-rc)):.4f} "
          f"max_abs_rankgap_n={np.max(np.abs(rn-rc)):.1f} max_abs_rankgap_single={np.max(np.abs(rs-rc)):.1f}")

# 共同基(34格中位)驱动类:跨正负可比
n_med_all, s_med_all = med([c['n'] for c in cells]), med([abs(c['single']) for c in cells])
print(f"[5394_COMMON_BASE] n_med34={n_med_all:.1f} s_med34={s_med_all:.4f}")
for tag, v in [("POS", pos), ("NEG", negc)]:
    for cls in ("amp", "cov"):
        w = [c for c in v if driver(c, n_med_all, s_med_all)[2] == cls]
        print(f"[5394_DRIVER_COMMON {tag} {cls}] cells={len(w)}/{len(v)} gross={sum(abs(c['csum']) for c in w):.4f} share_sign_gross={sum(abs(c['csum']) for c in w)/stats[tag]['gross']:.4f}")

# 正负对比比率
P, N = stats["POS"], stats["NEG"]
print(f"[5394_CONTRAST] med_n_pos_over_neg={P['n_med']/N['n_med']:.4f} mean_n_pos_over_neg={P['n'].mean()/N['n'].mean():.4f} "
      f"med_single_pos_over_neg={P['s_med']/N['s_med']:.4f} mean_single_pos_over_neg={P['sg'].mean()/N['sg'].mean():.4f} "
      f"med_cellSum_pos_over_neg={med(P['cs'])/med(N['cs']):.4f} mean_cellSum_pos_over_neg={P['cs'].mean()/N['cs'].mean():.4f} "
      f"cells_pos_over_neg={len(pos)/len(negc):.4f} trades_pos_over_neg={P['n'].sum()/N['n'].sum():.4f} gross_pos_over_neg={P['gross']/N['gross']:.4f}")

# ---------- 分档构成:正格看单笔档,负格看覆盖档,及交叉 ----------
print("[5394_POS_SINGLE_BINS] bin cells trades share_pos_gross sum med_n")
for lo, hi, lab in [(0, .05, "<0.05"), (.05, .10, "0.05-0.10"), (.10, .20, "0.10-0.20"), (.20, 9, ">=0.20")]:
    w = [c for c in pos if lo <= abs(c['single']) < hi]
    if w: print(f"  {lab} cells={len(w)} trades={sum(c['n'] for c in w)} gross={sum(abs(c['csum']) for c in w):.4f} share_pos_gross={sum(abs(c['csum']) for c in w)/P['gross']:.4f} sum={sum(c['csum'] for c in w):+.4f} med_n={med([c['n'] for c in w]):.1f} mean_n={np.mean([c['n'] for c in w]):.2f}")
print("[5394_NEG_TIER_BINS] tier cells trades share_neg_gross sum med_abs_single")
for t in TIERS:
    w = [c for c in negc if c['tier'] == t]
    if w: print(f"  {t} cells={len(w)} trades={sum(c['n'] for c in w)} gross={sum(abs(c['csum']) for c in w):.4f} share_neg_gross={sum(abs(c['csum']) for c in w)/N['gross']:.4f} sum={sum(c['csum'] for c in w):+.4f} med_abs_single={med([abs(c['single']) for c in w]):.4f}")
for tag, v, gg in [("POS", pos, P['gross']), ("NEG", negc, N['gross'])]:
    for t in TIERS:
        w = [c for c in v if c['tier'] == t]
        print(f"[5394_SIGN_TIER {tag} {t}] cells={len(w)} trades={sum(c['n'] for c in w)} gross={sum(abs(c['csum']) for c in w):.4f} share_sign_gross={sum(abs(c['csum']) for c in w)/gg:.4f}")
    for lo, hi, lab in [(0, .05, "<0.05"), (.05, .10, "0.05-0.10"), (.10, .20, "0.10-0.20"), (.20, 9, ">=0.20")]:
        w = [c for c in v if lo <= abs(c['single']) < hi]
        print(f"[5394_SIGN_SINGLEBIN {tag} {lab}] cells={len(w)} trades={sum(c['n'] for c in w)} gross={sum(abs(c['csum']) for c in w):.4f} share_sign_gross={sum(abs(c['csum']) for c in w)/gg:.4f}")

# 月份混杂:月×符号驱动类
for m in ["2026-04", "2026-06", "2026-03"]:
    for tag, v in [("POS", pos), ("NEG", negc)]:
        w = [c for c in v if c['month'] == m]
        if w:
            print(f"[5394_MONTH_SIGN {m} {tag}] cells={len(w)} trades={sum(c['n'] for c in w)} sum={sum(c['csum'] for c in w):+.4f} mean_n={np.mean([c['n'] for c in w]):.2f} "
                  f"med_abs_single={med([abs(c['single']) for c in w]):.4f} driver_amp={sum(1 for c in w if c['driver']=='amp')} driver_cov={sum(1 for c in w if c['driver']=='cov')}")
        else:
            print(f"[5394_MONTH_SIGN {m} {tag}] cells=0 trades=0 sum=+0.0000")

# ---------- 逐格表:正格按单笔降序,负格按覆盖降序(同覆盖按|单笔|降序) ----------
def cell_table(tag, v, key):
    gg = sum(abs(c['csum']) for c in v); cum = 0.0
    rn = {id(c): r for c, r in zip(v, ranks([c['n'] for c in v]))}
    rs = {id(c): r for c, r in zip(v, ranks([abs(c['single']) for c in v]))}
    rc = {id(c): r for c, r in zip(v, ranks([abs(c['csum']) for c in v]))}
    print(f"[5394_CELLS_{tag}] month date code tier n cov single cellSum share_sign_gross cum_share dn_vs_signmed ds_vs_signmed driver quad rank_n rank_single rank_cellSum")
    for c in sorted(v, key=key):
        cum += abs(c['csum'])/gg
        print(f"  {c['month']} {c['date']} {c['code']} {c['tier']} n={c['n']} cov={c['cov']:.4f} single={c['single']:+.4f} cellSum={c['csum']:+.4f} "
              f"share={abs(c['csum'])/gg:.4f} cum={cum:.4f} dn={c['dn']:+.4f} ds={c['ds']:+.4f} driver={c['driver']} quad={c['quad']} "
              f"rank_n={rn[id(c)]:.1f} rank_single={rs[id(c)]:.1f} rank_cellSum={rc[id(c)]:.1f}")
cell_table("POS_BY_SINGLE", pos, lambda c: -abs(c['single']))
cell_table("NEG_BY_N", negc, lambda c: (-c['n'], -abs(c['single'])))
print(f"[5394_GROSS] gross34={gross_all:.4f} net34={sum(c['csum'] for c in cells):+.4f} trades34={sum(c['n'] for c in cells)}")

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
print("NOTE pooled sums double-count 30 seeds, not portfolio return; cellSum=n*single by construction (distinct(exit,r)=1 in 34/34 cells); driver decomposition is descriptive (cellSum=n*single identity), not causal/filter evidence; sign groups confounded with month")
print("rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper HOLD 0/30)")
print("formal_pass=0 (5394 pos/neg driver-asymmetry composition audit only; no filter, no pass claim, frozen unchanged, paper HOLD 0/30)")
print("DONE 5394")
