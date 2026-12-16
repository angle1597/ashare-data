#!/usr/bin/env python3
"""5432 632余量集中构成审计(续5427,只审计不改冻结,formal_pass=0):
top5占事件净和0.7971、2024年占约2/3的逐笔构成。
口径复用5427/5422/632冻结:中标后31-365日内增持计划x低位冷票,信号日开盘买持5日
(封跌停/停牌顺延,本样本顺延0/35),单仓位顺序篮子30种子,往返成本0.5%,
滑点单边s两边计r_slip=(1+r)(1-s)/(1+s)-1再扣0.5%,f按滑点后入场价100股取整重算。
35笔=可买事件全集;净收益@0.5%=事件级毛r-0.005;avg_log=该事件在30种子篮子中
log(1+f*(r-0.005))贡献的种子平均(未入选=0)。
集中审计:净收益排序累计份额/HHI、逐年与2024-02簇分解、top5(net)与top5(avg_log)
重叠、从未入选构成、事件级剔除后余量、篮子机械删除敏感性(固定已选交易集删因子,
不重跑占用/候选替补,非新策略)、逐笔leave-one-out删除后终值中位、种子按2024-02-06
实际选中票分组。断言复现5427 top5份额/年份净和/avg_log与5422临界滑点。
不改冻结、不扫阈值、不选股、不报过线。"""
import datetime as dt, math
import numpy as np

CAP = 10000.0; COST = 0.005

# ===== 632 frozen events + basket (reuse 18w-work script, as 5427) =====
src = open('/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py').read()
g = {}; exec(src[:src.index('out=dict(funnel=funnel')], g)
days, syms, Cf, s, e = g['days'], g['syms'], g['Cf'], g['s'], g['e']
O = g['O']
by, sk = g['build'](5)
ev = [x for v in by.values() for x in v]
ev.sort(key=lambda x: (x['en'], x['i']))
runs = [g['basket'](by, sd) for sd in range(30)]
base = np.array([r['terminal'] for r in runs])
ntr = np.array([len(r['trades']) for r in runs])
assert len(ev) == 35 and len(by) == 30, (len(ev), len(by))
assert abs(float(np.median(base)) - 1.5274) < 5e-4, np.median(base)
assert int(np.median(ntr)) == 26, np.median(ntr)
print(f"REPRO632 buyable={len(ev)} entry_days={len(by)} skips={sk} trades_med={int(np.median(ntr))} "
      f"trades_min={ntr.min()} trades_max={ntr.max()} basket@0.5% med={np.median(base):.4f} "
      f"p10={np.percentile(base,10):.4f} p90={np.percentile(base,90):.4f}")

print(f"WINDOW frozen={days[s]}~{days[e]} events={ev[0]['date']}~{ev[-1]['date']} panel_shape={Cf.shape}")
en = np.array([x['en'] for x in ev]); ii = np.array([x['i'] for x in ev])
r = np.array([x['r'] for x in ev]); net = r - COST
f_ev = np.array([x['f'] for x in ev]); yr = np.array([x['yr'] for x in ev])
mon = np.array([int(x['date'][5:7]) for x in ev])
net_sum = float(net.sum()); pos = net > 0
print(f"NET win@0.5%={pos.mean():.4f} pos_n={int(pos.sum())} pos_sum={net[pos].sum():+.6f} "
      f"neg_n={int((~pos).sum())} neg_sum={net[~pos].sum():+.6f} net_sum={net_sum:+.6f} "
      f"net_mean={net.mean():+.6f} net_med={np.median(net):+.6f}")
assert abs(net_sum - 1.428514) < 1e-6 and abs(net[pos].sum() - 1.894244) < 1e-6
assert abs(net[~pos].sum() - (-0.465730)) < 1e-6

# basket inclusion + avg log contribution per event
evkey = {(int(x['en']), int(x['i'])): n for n, x in enumerate(ev)}
incl = np.zeros(len(ev), int); logc = np.zeros(len(ev))
for run in runs:
    for t in run['trades']:
        n = evkey[(int(t['en']), int(t['i']))]
        incl[n] += 1; logc[n] += math.log(1 + t['f']*(t['r'] - COST))
logc_avg = logc / 30.0
print(f"AVGLOG total_per_seed={logc_avg.sum():+.6f} exp={math.exp(logc_avg.sum()):.4f} "
      f"vs_median_terminal={np.median(base):.4f} pos_n={int((logc_avg>0).sum())} "
      f"pos_sum={logc_avg[logc_avg>0].sum():+.6f} neg_n={int((logc_avg<0).sum())} "
      f"neg_sum={logc_avg[logc_avg<0].sum():+.6f} zero_n={int((logc_avg==0).sum())}")
assert abs(logc_avg.sum() - 0.426296) < 1e-6

# ===== ranked 35: cumulative concentration =====
order = np.argsort(-net)
print("RANK35 rank date sym yr net@0.5% share_net_sum cum_net cum_share_net_sum cum_share_pos_sum "
      "incl/30 avg_log f same_day_cands")
cum = 0.0
for rank, n in enumerate(order, 1):
    cum += net[n]
    print(f"RANK35 {rank} {ev[n]['date']} {ev[n]['sym']} yr={yr[n]} net={net[n]:+.6f} "
          f"share={net[n]/net_sum:+.4f} cum_net={cum:+.6f} cum_share_net={cum/net_sum:+.4f} "
          f"cum_share_pos={cum/net[pos].sum():+.4f} incl={incl[n]}/30 avg_log={logc_avg[n]:+.6f} "
          f"f={f_ev[n]:.4f} same_day_cands={len(by[ev[n]['en']])}")
for k in (1, 2, 3, 4, 5, 7, 10, 15, 21):
    sel = order[:k]
    print(f"TOPK k={k} net_sum={net[sel].sum():+.6f} share_net_sum={net[sel].sum()/net_sum:+.4f} "
          f"share_pos_sum={net[sel].sum()/net[pos].sum():+.4f} "
          f"avg_log_sum={logc_avg[sel].sum():+.6f} avg_log_share_total={logc_avg[sel].sum()/logc_avg.sum():+.4f} "
          f"rest_net_sum={net_sum-net[sel].sum():+.6f} rest_n={35-k} rest_mean={(net_sum-net[sel].sum())/(35-k):+.6f}")
top5 = order[:5]
assert abs(net[top5].sum()/net_sum - 0.7971) < 5e-5, net[top5].sum()/net_sum
assert abs(net[order[:1]].sum()/net_sum - 0.1823) < 5e-5
assert abs(net[order[:3]].sum()/net_sum - 0.5082) < 5e-5
assert abs(logc_avg[top5].sum()/logc_avg.sum() - 0.4678) < 5e-5
print("ASSERT top1/top3/top5 net shares 0.1823/0.5082/0.7971 and top5 avg_log share 0.4678 OK")

def hhi(tag, x):
    xx = x[x > 0]; p = xx / xx.sum(); h = float((p**2).sum())
    print(f"HHI {tag} pos_n={len(xx)} pos_sum={xx.sum():+.6f} hhi={h:.4f} eff_N={1/h:.4f} "
          f"max_share={p.max():.4f} top5_share={np.sort(p)[-5:].sum():.4f}")
    return h
hhi("event_net_pos", net); hhi("basket_avg_log_pos", logc_avg)
yr_net = {int(y): float(net[yr == y].sum()) for y in sorted(set(yr.tolist()))}
hhi("year_net_pos", np.array(list(yr_net.values())))

# ===== year decomposition =====
for y in sorted(set(yr.tolist())):
    m = yr == y
    print(f"YEARCONC {y} n={int(m.sum())} pos_n={int((m&pos).sum())} neg_n={int((m&~pos).sum())} "
          f"net_sum={net[m].sum():+.6f} share_net_sum={net[m].sum()/net_sum:+.4f} "
          f"net_mean={net[m].mean():+.6f} pos_sum={net[m&pos].sum():+.6f} neg_sum={net[m&~pos].sum():+.6f} "
          f"avg_log_sum={logc_avg[m].sum():+.6f} avg_log_share={logc_avg[m].sum()/logc_avg.sum():+.4f} "
          f"incl_trades_total={int(incl[m].sum())}")
assert abs(yr_net[2024] - 0.940027) < 1e-6 and abs(yr_net[2023] - (-0.025579)) < 1e-6
assert abs(yr_net[2025] - 0.007054) < 1e-6
print(f"ASSERT year2024 net_sum=+0.940027 share={yr_net[2024]/net_sum:+.4f} (about 2/3) OK")

# ===== 2024-02 cluster vs rest of 2024 vs rest of sample =====
feb = (yr == 2024) & (mon == 2)
feb6 = np.array([x['date'] == '2024-02-06' for x in ev])
feb8 = np.array([x['date'] == '2024-02-08' for x in ev])
rest24 = (yr == 2024) & ~feb
for tag, m in (("2024-02_all", feb), ("2024-02-06", feb6), ("2024-02-08", feb8),
               ("2024_rest", rest24), ("2024_all", yr == 2024), ("ex2024", yr != 2024),
               ("ex2024-02", ~feb)):
    print(f"CLUSTER {tag} n={int(m.sum())} pos_n={int((m&pos).sum())} net_sum={net[m].sum():+.6f} "
          f"share_net_sum={net[m].sum()/net_sum:+.4f} net_mean={net[m].mean():+.6f} "
          f"avg_log_sum={logc_avg[m].sum():+.6f} avg_log_share={logc_avg[m].sum()/logc_avg.sum():+.4f} "
          f"incl_total={int(incl[m].sum())} events=" +
          ",".join(f"{ev[n]['date']}/{ev[n]['sym'][-6:]}:{net[n]:+.4f}/incl{incl[n]}"
                   for n in np.where(m)[0][np.argsort(-net[m])]))

# ===== top5(net) detail, top5(avg_log), overlap, never-included =====
order_log = np.argsort(-logc_avg)
for tag, sel in (("top5_by_net", top5), ("top5_by_avg_log", order_log[:5]),
                 ("top10_by_avg_log", order_log[:10])):
    print(f"TOPSET {tag} net_sum={net[sel].sum():+.6f} share_net={net[sel].sum()/net_sum:+.4f} "
          f"avg_log_sum={logc_avg[sel].sum():+.6f} avg_log_share={logc_avg[sel].sum()/logc_avg.sum():+.4f} "
          f"events=" + ",".join(f"{ev[n]['date']}/{ev[n]['sym'][-6:]}:net{net[n]:+.4f}/incl{incl[n]}/avglog{logc_avg[n]:+.4f}"
                                 for n in sel))
print(f"OVERLAP top5_net_x_top5_avglog={len(set(top5.tolist())&set(order_log[:5].tolist()))}/5 "
      f"common=" + ",".join(f"{ev[n]['date']}/{ev[n]['sym'][-6:]}"
                            for n in top5 if n in set(order_log[:5].tolist())))
never = incl == 0
print(f"NEVER n={int(never.sum())}/35 net_sum={net[never].sum():+.6f} share_net={net[never].sum()/net_sum:+.4f} "
      f"pos_n={int((never&pos).sum())} avg_log_sum={logc_avg[never].sum():+.6f} events=" +
      ",".join(f"{ev[n]['date']}/{ev[n]['sym'][-6:]}:net{net[n]:+.4f}/cands{len(by[ev[n]['en']])}"
               for n in np.where(never)[0][np.argsort(-net[never])]))
print(f"EVER n={int((~never).sum())}/35 net_sum={net[~never].sum():+.6f} "
      f"share_net={net[~never].sum()/net_sum:+.4f} avg_log_sum={logc_avg[~never].sum():+.6f}")
for tag, sel in (("top5_net", top5), ("2024", np.where(yr == 2024)[0]),
                 ("2024-02", np.where(feb)[0]), ("never_included", np.where(never)[0])):
    keepm = np.ones(35, bool); keepm[sel] = False
    print(f"EXCL_EVENT ex_{tag} removed_n={len(sel)} removed_net={net[sel].sum():+.6f} "
          f"rest_n={int(keepm.sum())} rest_net_sum={net[keepm].sum():+.6f} "
          f"rest_mean={net[keepm].mean():+.6f} rest_win={(net[keepm]>0).mean():.4f} "
          f"rest_avg_log={logc_avg[keepm].sum():+.6f}")

# ===== basket mechanical deletion sensitivity (fixed trade sets, no refill) =====
def term_delete(del_set):
    out = []
    for run in runs:
        cap = 1.0
        for t in run['trades']:
            if evkey[(int(t['en']), int(t['i']))] in del_set:
                continue
            cap *= 1 + t['f']*(t['r'] - COST)
        out.append(cap)
    return np.array(out)
margin_log = math.log(float(np.median(base))/1.44)
print(f"MARGIN term_med={np.median(base):.4f} margin_abs={np.median(base)-1.44:+.4f} "
      f"margin_log_vs1.44={margin_log:.6f} avg_log_total={logc_avg.sum():.6f} "
      f"margin_share_avg_log_total={margin_log/logc_avg.sum():.4f} "
      f"events_avg_log_gt_margin={int((logc_avg>margin_log).sum())}/35")
assert abs(margin_log - 0.058934) < 1e-6
del_sets = [("none_baseline", set()), ("top1_net", set(order[:1].tolist())),
            ("top3_net", set(order[:3].tolist())), ("top5_net", set(top5.tolist())),
            ("top5_avg_log", set(order_log[:5].tolist())),
            ("2024-02_cluster", set(np.where(feb)[0].tolist())),
            ("2024-02-06_trio", set(np.where(feb6)[0].tolist())),
            ("year2024", set(np.where(yr == 2024)[0].tolist())),
            ("year2022", set(np.where(yr == 2022)[0].tolist())),
            ("year2023", set(np.where(yr == 2023)[0].tolist())),
            ("year2026", set(np.where(yr == 2026)[0].tolist()))]
for tag, ds in del_sets:
    vals = term_delete(ds); med = float(np.median(vals))
    print(f"DELETE {tag} removed_events={len(ds)} term_med={med:.4f} p10={np.percentile(vals,10):.4f} "
          f"p90={np.percentile(vals,90):.4f} margin_log_vs1.44={math.log(med/1.44):+.6f} "
          f"below1.44={med<1.44} seeds_below1.44={int((vals<1.44).sum())}/30 "
          f"seeds_below1.0={int((vals<1.0).sum())}/30")
# leave-one-out per event
loo = []
for n in range(35):
    vals = term_delete({n}); loo.append((float(np.median(vals)), n))
loo.sort()
print(f"LOO events_whose_single_deletion_pushes_median_below1.44="
      f"{int(sum(1 for med,_ in loo if med<1.44))}/35 "
      f"ever_included_only={int(sum(1 for med,n in loo if med<1.44 and incl[n]>0))}/{int((incl>0).sum())}")
for med, n in loo[:10]:
    print(f"LOO_WORST {ev[n]['date']} {ev[n]['sym']} net={net[n]:+.6f} incl={incl[n]}/30 "
          f"avg_log={logc_avg[n]:+.6f} term_med_without={med:.4f} margin_log={math.log(med/1.44):+.6f}")
for med, n in loo[-3:]:
    print(f"LOO_BEST {ev[n]['date']} {ev[n]['sym']} net={net[n]:+.6f} incl={incl[n]}/30 "
          f"avg_log={logc_avg[n]:+.6f} term_med_without={med:.4f} margin_log={math.log(med/1.44):+.6f}")

# seeds grouped by actual 2024-02-06 pick (exactly one Feb trade per seed?)
feb_idx = set(np.where(feb)[0].tolist())
per_seed_feb = [sum(1 for t in run['trades']
                    if evkey[(int(t['en']), int(t['i']))] in feb_idx) for run in runs]
print(f"SEEDFEB feb_trades_per_seed min={min(per_seed_feb)} max={max(per_seed_feb)} "
      f"dist={ {k: per_seed_feb.count(k) for k in sorted(set(per_seed_feb))} }")
for n in np.where(feb6)[0]:
    sel = [sd for sd, run in enumerate(runs)
           if any(evkey[(int(t['en']), int(t['i']))] == n for t in run['trades'])]
    vals = base[sel]
    print(f"SEEDFEB pick={ev[n]['date']}/{ev[n]['sym']} net={net[n]:+.6f} seeds={len(sel)}/30 "
          f"term_med={np.median(vals):.4f} term_min={vals.min():.4f} term_max={vals.max():.4f}")

# ===== critical slip reproduction (5422 engine) =====
def r_slip(rr, sl): return (1.0+rr)*(1.0-sl)/(1.0+sl)-1.0
def term_med2(sl):
    out = []
    for run in runs:
        cap = 1.0
        for t in run['trades']:
            p = float(O[t['en'], t['i']]); p_s = p*(1+sl)
            sh = int(CAP//(p_s*100))*100
            fr = sh*p_s/CAP if sh > 0 else 0.0
            cap *= 1 + fr*(r_slip(t['r'], sl) - COST)
        out.append(cap)
    return float(np.median(out))
for sl, exp in ((0.0, 1.5274), (0.003, 1.3133), (0.005, 1.1861), (0.01, 0.9250)):
    v = term_med2(sl)
    print(f"TIER632 slip={sl:.3%} med={v:.4f} vs5422={exp:.4f}")
    assert abs(v-exp) < 5e-4, (sl, v, exp)
def critical(thr):
    lo, hi = 0.0, 0.01
    while term_med2(hi) >= thr: hi *= 2
    for _ in range(80):
        mid = 0.5*(lo+hi)
        if term_med2(mid) > thr: lo = mid
        else: hi = mid
        if hi-lo < 1e-9: break
    return 0.5*(lo+hi)
crit144, crit100 = critical(1.44), critical(1.0)
print(f"CRIT632 thr=1.44 critical_slip={crit144:.6%} vs5422=0.118776% med_at_root={term_med2(crit144):.6f} "
      f"thr=1.00 critical_slip={crit100:.6%} vs5422=0.845110% med_at_0.15%={term_med2(0.0015):.4f} vs5422=1.4178")
assert abs(crit144-0.00118776) < 1e-6 and abs(crit100-0.00845110) < 1e-6
print("ASSERT critical slips 0.118776%/0.845110% OK")

# ===== P2 ingredients: costs / DD / segments / yearly / weekly t / control =====
for c in (0.0025, 0.005, 0.01):
    vals = [float(np.prod([1+t['f']*(t['r']-c) for t in run['trades']])) for run in runs]
    print(f"COST632 cost={c:.2%} med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} p90={np.percentile(vals,90):.4f}")
dds = []
for run in runs:
    eq = np.ones(e-s+1); cap = 1.0
    for t in run['trades']:
        en_, ex_, i_ = t['en'], t['ex'], t['i']
        p = float(O[en_, i_])
        if ex_ > en_: eq[en_-s:ex_-s] = cap*(1+t['f']*(Cf[en_:ex_, i_]/p-1))
        cap *= 1+t['f']*(t['r']-COST); eq[ex_-s:] = cap
    dds.append(float(np.min(eq/np.maximum.accumulate(eq)-1)))
print(f"DD632 dd_med={np.median(dds):.4f} dd_p10={np.percentile(dds,10):.4f} dd_p90={np.percentile(dds,90):.4f} vs5427base=-0.1476")
for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
    vals = [float(np.prod([1+t['f']*(t['r']-COST) for t in run['trades'] if cond(t['yr'])]))
            if any(cond(t['yr']) for t in run['trades']) else np.nan for run in runs]
    print(f"SEG632 {nm} med={np.nanmedian(vals):.4f}")
for y in sorted(set(yr.tolist())):
    vals = [float(np.prod([1+t['f']*(t['r']-COST) for t in run['trades'] if t['yr']==y]))
            if any(t['yr']==y for t in run['trades']) else np.nan for run in runs]
    print(f"YEAR632 {y} events={int((yr==y).sum())} basket_factor_med={np.nanmedian(vals):.4f} "
          f"seeds_with_trade={int(sum(any(t['yr']==y for t in run['trades']) for run in runs))}/30")
wk = [dt.date.fromisoformat(x['date']).isocalendar()[:2] for x in ev]
weeks = sorted(set(wk))
wk_mean = np.array([net[[n for n in range(35) if wk[n]==w]].mean() for w in weeks])
t_wk = float(wk_mean.mean()/(wk_mean.std(ddof=1)/math.sqrt(len(wk_mean)))) if len(wk_mean) > 1 else float('nan')
print(f"WEEK632 indep_weeks_events={len(weeks)} weekly_eqwt_net_mean={wk_mean.mean():+.6f} "
      f"weekly_sd={wk_mean.std(ddof=1):.6f} t={t_wk:+.4f} (event-level descriptive, overlap ignored)")
print(f"WEEK632 basket_trades_per_seed indep_weeks_med="
      f"{float(np.median([len(set(dt.date.fromisoformat(t['date']).isocalendar()[:2] for t in run['trades'])) for run in runs])):.0f}")
ctrl_by = g['control'](5)
cruns = [g['basket'](ctrl_by, 1000+sd) for sd in range(30)]
cbase = np.array([r_['terminal'] for r_ in cruns])
diff = base - cbase
t_diff = float(diff.mean()/(diff.std(ddof=1)/math.sqrt(30)))
print(f"CTRL632 random_same_days med={np.median(cbase):.4f} p10={np.percentile(cbase,10):.4f} "
      f"p90={np.percentile(cbase,90):.4f} increment_med={np.median(base)-np.median(cbase):+.4f} "
      f"paired_diff_mean={diff.mean():+.4f} paired_diff_t={t_diff:+.4f} (seed sd vs 1000+sd, descriptive)")
print("TRIALS: 0 new parameter sets (descriptive concentration/deletion audit only, no selection); cumulative historical trials 632 per topic record, not re-verified here")
print("formal_pass=0 (632 margin-concentration audit only, freeze unchanged, no pass report)")
print("DONE 5432")
