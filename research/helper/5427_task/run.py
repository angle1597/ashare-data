#!/usr/bin/env python3
"""5427 632临界滑点构成审计(续5422,只审计不改冻结,formal_pass=0):
临界单边滑点0.118776%低于0.15%杀线的逐笔换手/持仓构成。
口径复用5422/632冻结:中标后31-365日内增持计划x低位冷票,信号日开盘买持5日
(封跌停/停牌顺延),单仓位顺序篮子30种子,基线往返成本0.5%,滑点单边s两边计
r_slip=(1+r)(1-s)/(1+s)-1再扣0.5%,f按滑点后入场价100股取整重算(5422 term_basket)。
35笔=5422可买事件全集(非篮子选中子集;篮子每种子中位成交26笔)。
换手=turn_aligned_v2.npz真换手%(5412口径),成交额=bs_aligned_v2.npz amt(元);
主读数=信号日前一交易日en-1(开盘买入前已知),辅读数=信号日en全天(未来信息,仅审计)。
净收益@0.5%=事件级毛r-0.005(加性,同5412);篮子因子=1+f*(r-0.005)。
临界滑点归因:临界s = ln(终值中位/1.44)/平均斜率,斜率=-dln(终值中位)/ds;
与62/548/W4对照用5422已发布终值/临界/交易中位反推平均斜率(算术分解,非重跑)。
不改冻结、不扫阈值、不报过线。"""
import datetime as dt, math
import numpy as np

CAP = 10000.0; COST = 0.005

# ===== 632 frozen events + basket (reuse 18w-work script, as 5412/5422) =====
src = open('/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py').read()
g = {}; exec(src[:src.index('out=dict(funnel=funnel')], g)
days, syms, Cf, s, e = g['days'], g['syms'], g['Cf'], g['s'], g['e']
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

# ===== turnover / amount fields =====
tz = np.load('/home/hatch/workspace/18w-work/turn_aligned_v2.npz', allow_pickle=True)
TURN = tz['turn'].astype(float)
assert list(tz['days']) == days and list(tz['syms']) == syms, "turn grid mismatch"
bz = np.load('/home/hatch/workspace/18w-work/bs_aligned_v2.npz', allow_pickle=False)
AMT = bz['amt'].astype(float)
assert list(bz['days']) == days and list(bz['syms']) == syms, "bs grid mismatch"

en = np.array([x['en'] for x in ev]); ex = np.array([x['ex'] for x in ev])
ii = np.array([x['i'] for x in ev]); r = np.array([x['r'] for x in ev])
net = r - COST; f_ev = np.array([x['f'] for x in ev]); yr = np.array([x['yr'] for x in ev])
hold_td = ex - en + 1
hold_cal = np.array([(dt.date.fromisoformat(days[x['ex']]) - dt.date.fromisoformat(days[x['en']])).days for x in ev])
turn_pre, turn_en = TURN[en-1, ii], TURN[en, ii]
amt_pre, amt_en = AMT[en-1, ii], AMT[en, ii]

# basket inclusion + log contribution per event
evkey = {(int(x['en']), int(x['i'])): n for n, x in enumerate(ev)}
incl = np.zeros(len(ev), int); logc = np.zeros(len(ev))
for run in runs:
    for t in run['trades']:
        n = evkey[(int(t['en']), int(t['i']))]
        incl[n] += 1; logc[n] += math.log(1 + t['f']*(t['r'] - COST))
logc_avg = logc / 30.0

print("EV35 detail n date sym yr turn_en-1% amt_en-1_wan turn_en% amt_en_wan hold_td hold_cal "
      "net@0.5% f incl/30 avg_log_contrib same_day_cands")
for n, x in enumerate(ev):
    print(f"EV35 {n+1} {x['date']} {x['sym']} yr={x['yr']} turn_pre%={turn_pre[n]:.4f} "
          f"amt_pre_wan={amt_pre[n]/1e4:.1f} turn_en%={turn_en[n]:.4f} amt_en_wan={amt_en[n]/1e4:.1f} "
          f"hold_td={hold_td[n]} hold_cal={hold_cal[n]} net={net[n]:+.6f} f={f_ev[n]:.4f} "
          f"incl={incl[n]}/30 avg_log={logc_avg[n]:+.6f} same_day_cands={len(by[x['en']])}")

def dist(tag, x, unit=""):
    m = np.isfinite(x); xx = x[m]
    print(f"DIST {tag} n={len(xx)}/{len(x)} missing={len(x)-len(xx)} min={xx.min():.4f}{unit} "
          f"p10={np.percentile(xx,10):.4f}{unit} p50={np.percentile(xx,50):.4f}{unit} "
          f"mean={xx.mean():.4f}{unit} p90={np.percentile(xx,90):.4f}{unit} max={xx.max():.4f}{unit}")
    return xx

dist("turn_en-1%", turn_pre); dist("turn_en%", turn_en)
dist("amt_en-1_wan", amt_pre/1e4); dist("amt_en_wan", amt_en/1e4)
dist("hold_td", hold_td.astype(float)); dist("hold_cal_days", hold_cal.astype(float))
dist("net@0.5%", net); dist("f_lot_frac", f_ev)
print(f"HOLD hold_td_counts={ {int(k): int((hold_td==k).sum()) for k in sorted(set(hold_td.tolist()))} } "
      f"deferred(hold_td>5)={int((hold_td>5).sum())}/35 total_hold_td={int(hold_td.sum())} "
      f"exposure_td_per_seed_med={float(np.median([sum(t['ex']-t['en']+1 for t in run['trades']) for run in runs])):.0f} "
      f"window_td={e-s+1}")
print(f"NET win@0.5%={(net>0).mean():.4f} pos_n={int((net>0).sum())} pos_sum={net[net>0].sum():+.6f} "
      f"neg_n={int((net<=0).sum())} neg_sum={net[net<=0].sum():+.6f} net_sum={net.sum():+.6f}")
def ranks(x): return np.argsort(np.argsort(x)).astype(float)
for tag, x in (("turn_en-1", turn_pre), ("amt_en-1", amt_pre), ("turn_en", turn_en), ("amt_en", amt_en)):
    m = np.isfinite(x)
    print(f"CORR spearman {tag}_vs_net={float(np.corrcoef(ranks(x[m]), ranks(net[m]))[0,1]):+.4f} n={int(m.sum())}")
# turnover/amount of basket-included (incl>0) vs never, and incl-weighted
for tag, x in (("turn_en-1%", turn_pre), ("amt_en-1_wan", amt_pre/1e4)):
    xx = x
    print(f"INCL {tag} ever_included n={int((incl>0).sum())}/35 med={np.median(xx[incl>0]):.4f} "
          f"never n={int((incl==0).sum())} med={np.median(xx[incl==0]) if (incl==0).any() else float('nan'):.4f} "
          f"incl_weighted_mean={float(np.average(xx, weights=incl)):.4f} incl_med={np.median(incl):.0f} incl_max={incl.max()}")
print(f"CONC same_day_cands_dist={ {int(k): int(sum(1 for v in by.values() if len(v)==k)) for k in sorted(set(len(v) for v in by.values()))} } "
      f"events_on_multi_cand_days={int(sum(len(v) for v in by.values() if len(v)>1))}/35 "
      f"year_counts={ {int(y): int((yr==y).sum()) for y in sorted(set(yr.tolist()))} } "
      f"year_net_sum={ {int(y): round(float(net[yr==y].sum()),6) for y in sorted(set(yr.tolist()))} }")
order = np.argsort(-net)
for k in (1, 3, 5, 10):
    print(f"CONC top{k}_net share_of_net_sum={net[order[:k]].sum()/net.sum():+.4f} "
          f"avg_log_share_of_basket={logc_avg[order[:k]].sum()/logc_avg.sum():+.4f} "
          f"events=" + ",".join(f"{ev[n]['date']}/{ev[n]['sym'][-6:]}" for n in order[:k]))
print(f"CONC avg_log_total_per_seed={logc_avg.sum():+.6f} exp={math.exp(logc_avg.sum()):.4f} "
      f"vs_median_terminal={np.median(base):.4f} (mean-log vs median, not equal by construction)")


# day-relative liquidity percentile (panel-wide, descriptive benchmark)
def day_pct(mat, tt, idx):
    out=[]
    for a,b in zip(tt,idx):
        row=mat[a]; m=np.isfinite(row)&(row>0)
        out.append(float((row[m]<row[b]).mean()) if np.isfinite(row[b]) else np.nan)
    return np.array(out)
for tag, mat, tt in (("turn_en-1",TURN,en-1),("amt_en-1",AMT,en-1),("turn_en",TURN,en),("amt_en",AMT,en)):
    pc=day_pct(mat,tt,ii)
    print(f"DAYPCT {tag} event_day_percentile p10={np.percentile(pc,10):.4f} p50={np.percentile(pc,50):.4f} "
          f"p90={np.percentile(pc,90):.4f} frac_below_day_median={(pc<0.5).mean():.4f}")

# ===== terminal(slip) exact, critical root, slope decomposition (5422 engine) =====
def r_slip(rr, sl): return (1.0+rr)*(1.0-sl)/(1.0+sl)-1.0
# entry price not stored in 632 trades; recover p=O[en,i] from panel
O = g['O']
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
term0 = term_med2(0.0)
margin_abs, margin_log = term0-1.44, math.log(term0/1.44)
# slope: central finite diff of ln median terminal, per unit s and per +0.01pp
for s0, tag in ((0.0, "at0"), (crit144, "at_crit144"), (0.0015, "at_killline")):
    h = 1e-5
    dln = (math.log(term_med2(s0+h)) - math.log(term_med2(max(s0-h,0.0)))) / ((s0+h)-max(s0-h,0.0))
    dterm_001pp = term_med2(s0+0.0001) - term_med2(s0)
    print(f"SLOPE632 {tag} s={s0:.6%} dlnterm_ds={dln:.4f} per_+0.01pp_slip dterm={dterm_001pp:+.6f} "
          f"dln={math.log(term_med2(s0+0.0001)/term_med2(s0)):+.6f} term={term_med2(s0):.4f}")
avg_slope = margin_log/crit144
print(f"DECOMP632 term0={term0:.4f} margin_abs_vs1.44={margin_abs:+.4f} margin_pct_of_term={margin_abs/term0:.4%} "
      f"margin_log={margin_log:.6f} crit144={crit144:.6%} avg_slope_dln_ds={avg_slope:.4f} "
      f"implied_per_trade_slope={avg_slope/np.median(ntr):.4f} trades_med={int(np.median(ntr))} "
      f"avg_log_contrib_per_trade={logc_avg.sum()/ (sum(len(r['trades']) for r in runs)/30):+.6f} "
      f"margin_log_per_trade={margin_log/np.median(ntr):.6f}")
# cross-line arithmetic decomposition from 5422 published numbers (not a rerun)
print("DECOMP_XLINE from5422published: line term0 crit144% trades_med margin_log avg_slope=margin_log/crit "
      "slope_per_trade crit_if_632margin% crit_if_632slope%")
lines = [("62", 2.7307, 0.00286843, 911), ("548", 1.9259, 0.00537105, 29),
         ("632", 1.5274, 0.00118776, 26), ("W4", 3.5885, 0.00322037, 151)]
for nm, t0_, cr, ntr_ in lines:
    ml = math.log(t0_/1.44); sl_ = ml/cr
    print(f"DECOMP_XLINE {nm} term0={t0_:.4f} crit144={cr:.6%} trades_med={ntr_} margin_log={ml:.6f} "
          f"avg_slope={sl_:.4f} slope_per_trade={sl_/ntr_:.4f} "
          f"crit_if_632margin={margin_log/sl_:.6%} crit_if_632slope={ml/avg_slope:.6%}")
print(f"DECOMP note 62 trades are 8-slot (per-slot ~{911/8:.1f}); slope_per_trade for 62 is per slot-trade, "
      f"effective full-position trades ~911/8")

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
print(f"DD632 dd_med={np.median(dds):.4f} dd_p10={np.percentile(dds,10):.4f} dd_p90={np.percentile(dds,90):.4f} vs5422base=-0.1476")
for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
    vals = [float(np.prod([1+t['f']*(t['r']-COST) for t in run['trades'] if cond(t['yr'])]))
            if any(cond(t['yr']) for t in run['trades']) else np.nan for run in runs]
    print(f"SEG632 {nm} med={np.nanmedian(vals):.4f}")
for y in sorted(set(yr.tolist())):
    vals = [float(np.prod([1+t['f']*(t['r']-COST) for t in run['trades'] if t['yr']==y]))
            if any(t['yr']==y for t in run['trades']) else np.nan for run in runs]
    print(f"YEAR632 {y} events={int((yr==y).sum())} basket_factor_med={np.nanmedian(vals):.4f} "
          f"seeds_with_trade={int(sum(any(t['yr']==y for t in run['trades']) for run in runs))}/30")
# independent weeks + weekly equal-weight t (event-level, descriptive)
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
print("TRIALS: 0 new parameter sets (descriptive composition/decomposition audit only, no selection); cumulative historical trials 632 per topic record, not re-verified here")
print("formal_pass=0 (632 critical-slip composition audit only, freeze unchanged, no pass report)")
print("DONE 5427")
