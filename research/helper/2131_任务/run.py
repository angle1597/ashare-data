#!/usr/bin/env python3
"""2131: 62满仓纸面熔断影子对照 (只记录, 不改仓位规则, 不报过线).

背景: 2126裁定材料中满仓 f=1.0 为唯一与翻倍验证目标一致选项
(终值2.3442/回撤-42.15%), 上限f=0.3225已分半降级, 停腿影子零进展.
本项只问: 若纸面满仓同时挂一条熔断影子线 (只记录触发, 不实际改仓),
历史上会触发多 often / 触发时点与净值如何 / 假想触发后永久停腿
(余现金, 不恢复) 的终值与满仓差多少. 纯描述, 不挑最优线.

熔断候选 = 2118跑前写死网格原样继承, 本项不新增/不扫阈值:
 连亏笔数 k=[3,4,5,6] (逐笔净收益<=0记亏, 沿2118);
 累亏线 thr=[-10,-15,-20]% (逐笔净值自峰值回撤, 仅在每笔出场收盘后
 判定, 沿2118 TRIG口径; 持仓中日历回撤不触发, 更深日历回撤未核实).
影子停腿定义 (跑前写死): 触发笔出场收盘后判定, 此后不再入场
(含触发当日收盘的新信号), 净值冻结于触发时cap, 现金利息按0未核实;
无恢复规则 (2118已注明无恢复=提前结束样本), 本项不试恢复/暂停期.
引擎/候选/门/掩码/hold10/涨停pend/跌停顺延/rng(k,t)冻结沿2118
(源2111), 唯一新增=逐笔记录+影子判定. 主判flat 0.5%, 0.25/1%只给
影子终值中位填P2成本列 (触发判定随成本下逐笔净收益符号/净值重算).
2118 bootstrap触发概率为常数抄录对照 (iid近似), 本项不重跑bootstrap.
trials: 7条既有影子线全展示, 0条被选中/推荐, 0个新策略比较;
任一线影子终值好看也只是样本内描述, 未做分半, 不构成过线候选.
锚点: FULL K1 0.5%终值中位2.3442, 回撤中位-0.4215, 每种子98笔,
合并2940笔, 最长连亏分布3:1,4:10,5:7,6:5,7:3,8:3,10:1 (2118).
"""
import os, warnings, hashlib
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
           os.path.expanduser("~/workspace/2111_task/run.py")]:
    _h = hashlib.sha256()
    with open(_p, "rb") as _f:
        for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
    print(f"MANIFEST2131 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")

_iso = pd.to_datetime(dts).isocalendar(); _key = [f"{y}-{w:02d}" for y, w in zip(_iso.year, _iso.week)]
GROUPS = []; _cur = [0]
for _i in range(1, len(dts)):
    if _key[_i] == _key[_i-1]: _cur.append(_i)
    else: GROUPS.append(_cur); _cur = [_i]
GROUPS.append(_cur)
def weekly(curves):
    ext = np.hstack([np.ones((len(curves),1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
m_ew = main & traded & ~bad & (np.arange(T)[:,None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
EW = np.cumprod(1+mret[s0:e0+1])
print(f"EW2131 term={EW[-1]:.4f} nweeks={len(GROUPS)}")

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
mask = elig_b & (pct_within(r20, elig_b) > 0.6) & (pct_within(amt_raw, elig_b) <= 0.2) & (pct_within(off60, elig_b) <= 0.2)
cands = [None]*T
for t in range(s0, e0):
    if not above[t-1]: continue
    idx = np.where(mask[t-1] & traded[t] & elig_b[t])[0]
    if len(idx): cands[t] = idx
names = set()
for t in range(s0, e0):
    if cands[t] is not None: names.update(int(i) for i in cands[t])
print(f"FUNNEL2131 gate_days={int(above[s0:e0].sum())}/{e0-s0} cand_days={sum(1 for c in cands[s0:e0] if c is not None)} "
      f"cand_pool={sum(len(c) for c in cands[s0:e0] if c is not None)} distinct_names={len(names)}")

def run62K1(k, cost, Hd=10):
    """2118 run62K1 verbatim (2111 K=1 + trade recording)."""
    cap = 1.0; hold = -1; ent = 0; exd = 0; pend = -1
    eq = np.zeros(e0-s0+1); trades = []; occ = 0.0
    for t in range(s0, e0+1):
        if hold >= 0 and t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e0):
            r = P[t, hold]/P[ent, hold]-1; cap *= (1+r-cost)
            trades.append((k, ent, t, hold, float(RAW[ent, hold]), float(r), float(r-cost)))
            hold = -1
        if t < e0:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                hold = pend; ent = t; exd = t+Hd; pend = -1
            if cands[t] is not None and hold < 0 and pend < 0:
                cl = [int(i) for i in cands[t]]
                rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                i = cl[0]
                if luS[t, i]:
                    rest = [j for j in cl[1:] if not luS[t, j]]
                    if rest: pend = rest[0]
                else:
                    hold = i; ent = t; exd = t+Hd
        eq[t-s0] = cap*(P[t, hold]/P[ent, hold]) if hold >= 0 else cap
        occ += 1.0 if hold >= 0 else 0.0
    return eq, trades, occ/len(eq)

COSTS = [0.0025, 0.005, 0.01]
curves = {}; trades_by_cost = {}
for cost in COSTS:
    cs = []; tr_all = []
    for k in range(30):
        eq, tr, oc = run62K1(k, cost); cs.append(eq); tr_all += tr
    curves[cost] = np.array(cs); trades_by_cost[cost] = tr_all
    print(f"COSTS2131 K1 med_{cost}={np.median(curves[cost][:,-1]):.4f}")

def cell_stats(cur):
    fin = cur[:, -1]
    ext = np.hstack([np.ones((30,1)), cur]); mdd = (ext/np.maximum.accumulate(ext,1)-1).min(1)
    we = weekly(EW[None,:])[0]; w = weekly(cur)
    # zero-variance weeks after permanent stop: ttest may warn/nan per seed; keep finite only
    t0 = []; te = []
    for k in range(30):
        a = stats.ttest_1samp(w[k],0).statistic; b = stats.ttest_rel(w[k],we).statistic
        t0.append(a); te.append(b)
    segs = []; yrs = []
    for y0,y1 in [(2021,2023),(2024,2026)]:
        idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
        base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(30); segs.append(float(np.median(cur[:,idx[-1]]/base)))
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
        base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(30); yrs.append(float(np.median(cur[:,idx[-1]]/base)))
    roll_med=[];roll_p10=[];roll_gt1=[]
    for k in range(30):
        f=ext[k,504:]/ext[k,:-504]; roll_med.append(np.median(f));roll_p10.append(np.percentile(f,10));roll_gt1.append((f>1).mean())
    return dict(fin=fin, mdd=mdd, med=float(np.median(fin)), p10=float(np.percentile(fin,10)),
                p90=float(np.percentile(fin,90)), mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                segs=segs, yrs=yrs, t0=float(np.nanmedian(t0)), te=float(np.nanmedian(te)),
                roll_med=float(np.median(roll_med)), roll_p10=float(np.median(roll_p10)),
                roll_gt1=float(np.median(roll_gt1)))

cur = curves[0.005]; base = cell_stats(cur)
all_trades = trades_by_cost[0.005]
ntr_seed = [sum(1 for tr in all_trades if tr[0]==k) for k in range(30)]
print(f"CELL FULL_K1 med={base['med']:.4f} p10={base['p10']:.4f} p90={base['p90']:.4f} "
      f"mdd_med={base['mdd_med']:.4f} mdd_worst={base['mdd_worst']:.4f} seg21_23={base['segs'][0]:.4f} seg24_26={base['segs'][1]:.4f} "
      f"yrs="+" ".join(f"{2021+i}={y:.4f}" for i,y in enumerate(base['yrs']))+
      f" wk_t0_med={base['t0']:.3f} wk_tEW_med={base['te']:.3f} roll504_med={base['roll_med']:.4f} "
      f"roll504_p10={base['roll_p10']:.4f} roll504_gt1={base['roll_gt1']:.4f} "
      f"trades_med={np.median(ntr_seed):.0f} trades_min={min(ntr_seed)} trades_max={max(ntr_seed)}")
anchor_ok = abs(base['med']-2.3442)<5e-5 and abs(base['mdd_med']+0.4215)<5e-5 and np.median(ntr_seed)==98
print(f"ANCHOR2131 replicates_2118_FULL_K1={anchor_ok}")

seed_trades = {c: {k: [tr for tr in trades_by_cost[c] if tr[0]==k] for k in range(30)} for c in COSTS}
net = np.array([tr[6] for tr in all_trades])
def max_run_loss(seq):
    best=cur_r=0
    for x in seq:
        cur_r = cur_r+1 if x<=0 else 0; best=max(best,cur_r)
    return best
runs_hist = np.array([max_run_loss([tr[6] for tr in seed_trades[0.005][k]]) for k in range(30)])
print(f"HIST2131 max_consec_loss_per_seed median={np.median(runs_hist):.1f} p90={np.percentile(runs_hist,90):.1f} "
      f"max={runs_hist.max()} dist=" + ",".join(f"{v}:{int((runs_hist==v).sum())}" for v in sorted(set(runs_hist.tolist()))))
print(f"TRADE2131 n_pooled={len(net)} win_rate={(net>0).mean():.4f} loss_rate={(net<=0).mean():.4f} "
      f"mean={net.mean():.4f} worst={net.min():.4f}")

# ---- shadow breaker lines: inherited 2118 grid only ----
# 2118 bootstrap constants (iid approx, copied from 2118 output.txt)
BOOT2118 = {("k",3):0.9998, ("k",4):0.9605, ("k",5):0.7644, ("k",6):0.4823,
            ("dd",-0.10):1.0000, ("dd",-0.15):0.9992, ("dd",-0.20):0.9881}
BOOT_HIT2118 = {("dd",-0.10):7.0, ("dd",-0.15):12.0, ("dd",-0.20):19.0}
WAIT2118 = {3:15.0, 4:32.8, 5:69.6, 6:145.1}
COND2118 = {3:(-0.1295,-0.2134,-0.0642), 4:(-0.1722,-0.2629,-0.0972),
            5:(-0.2105,-0.3074,-0.1293), 6:(-0.2484,-0.3471,-0.1612)}
LINES = [("k",3),("k",4),("k",5),("k",6),("dd",-0.10),("dd",-0.15),("dd",-0.20)]

def shadow(cost, kind, thr):
    """Return stopped calendar curves + per-seed trigger records."""
    cur_c = curves[cost]; stopped = cur_c.copy(); recs = []
    for k in range(30):
        trs = seed_trades[cost][k]; cap = 1.0; peak = 1.0; run = 0; run_rets = []
        trig = None
        for i, tr in enumerate(trs):
            r = tr[6]; cap *= (1+r); peak = max(peak, cap)
            if r <= 0: run += 1; run_rets.append(r)
            else: run = 0; run_rets = []
            hit = (run >= thr) if kind == "k" else (cap/peak - 1 <= thr)
            if hit:
                trig = dict(seed=k, trade_no=i+1, exit_t=tr[2], exit_date=days[tr[2]],
                            eq_trig=cap, dd_trig=cap/peak-1,
                            run_cum=float(np.prod([1+x for x in run_rets])-1) if kind=="k" else float("nan"),
                            remaining=len(trs)-(i+1))
                # freeze calendar equity from trigger exit day onward at cap
                stopped[k, tr[2]-s0:] = cap
                break
        recs.append(trig)
    return stopped, recs

results = {}
for kind, thr in LINES:
    label = f"k{thr}" if kind=="k" else f"dd{int(thr*100)}"
    stopped, recs = shadow(0.005, kind, thr)
    st = cell_stats(stopped)
    trig = [r for r in recs if r is not None]
    # cost columns: shadow terminal median at 0.25/1%
    cost_med = {}
    for c in COSTS:
        sc, _ = shadow(c, kind, thr); cost_med[c] = float(np.median(sc[:,-1]))
    full_fin = base['fin']; stop_fin = st['fin']
    helped = float((stop_fin > full_fin + 1e-12).mean())
    if trig:
        eq_t = np.array([r['eq_trig'] for r in trig]); no_t = np.array([r['trade_no'] for r in trig], float)
        rem = np.array([r['remaining'] for r in trig], float)
        post = np.array([full_fin[r['seed']]/r['eq_trig'] for r in trig])
        ords = np.array([pd.Timestamp(r['exit_date']).toordinal() for r in trig])
        med_date = pd.Timestamp.fromordinal(int(np.median(ords))).strftime("%Y-%m-%d")
        extra = (f"run_cum_med={np.median([r['run_cum'] for r in trig]):.4f}" if kind=="k"
                 else f"dd_at_trig_med={np.median([r['dd_trig'] for r in trig]):.4f}")
        trig_str = (f"first_trade_med={np.median(no_t):.1f} first_trade_p10={np.percentile(no_t,10):.1f} "
                    f"first_trade_p90={np.percentile(no_t,90):.1f} exit_date_med={med_date} "
                    f"eq_trig_med={np.median(eq_t):.4f} eq_trig_p10={np.percentile(eq_t,10):.4f} "
                    f"eq_trig_p90={np.percentile(eq_t,90):.4f} {extra} remaining_trades_med={np.median(rem):.1f} "
                    f"post_trig_full_factor_med={np.median(post):.4f} post_trig_factor_gt1_share={float((post>1).mean()):.4f}")
    else:
        trig_str = "first_trade_med=nan eq_trig_med=nan remaining_trades_med=nan post_trig_full_factor_med=nan"
    results[label] = dict(kind=kind, thr=thr, st=st, recs=recs, trig_share=len(trig)/30,
                          cost_med=cost_med, helped=helped)
    print(f"SHADOW2131 line={label} trig_seeds={len(trig)}/30 trig_share={len(trig)/30:.4f} "
          f"boot2118_P={BOOT2118[(kind,thr)]:.4f} {trig_str} "
          f"stop_term_med={st['med']:.4f} stop_term_p10={st['p10']:.4f} stop_term_p90={st['p90']:.4f} "
          f"stop_mdd_med={st['mdd_med']:.4f} stop_mdd_worst={st['mdd_worst']:.4f} "
          f"term_vs_full_med={st['med']-base['med']:+.4f} helped_share={helped:.4f}")
    print(f"CELL SHADOW_{label} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} "
          f"mdd_med={st['mdd_med']:.4f} mdd_worst={st['mdd_worst']:.4f} seg21_23={st['segs'][0]:.4f} seg24_26={st['segs'][1]:.4f} "
          f"yrs="+" ".join(f"{2021+i}={y:.4f}" for i,y in enumerate(st['yrs']))+
          f" wk_t0_med={st['t0']:.3f} wk_tEW_med={st['te']:.3f} roll504_med={st['roll_med']:.4f} "
          f"roll504_p10={st['roll_p10']:.4f} roll504_gt1={st['roll_gt1']:.4f} "
          f"cost_med_0.0025={cost_med[0.0025]:.4f} cost_med_0.005={cost_med[0.005]:.4f} cost_med_0.01={cost_med[0.01]:.4f}")
    if kind=="k":
        cm, cp10, cp90 = COND2118[thr]
        print(f"NOTE2118 line={label} expected_wait_trades={WAIT2118[thr]:.1f} cond_cum_med={cm:.4f} "
              f"cond_cum_p10={cp10:.4f} cond_cum_p90={cp90:.4f} (bootstrap iid近似)")
    else:
        print(f"NOTE2118 line={label} boot_median_trade_at_hit={BOOT_HIT2118[(kind,thr)]:.1f} (bootstrap iid近似)")

# identity / monotonicity checks
checks = []
def chk(name, cond): checks.append((name, bool(cond)))
chk("anchor_2118", anchor_ok)
chk("pooled_2940", len(net)==2940 and sum(ntr_seed)==2940)
chk("hist_dist_2118", sorted(set(runs_hist.tolist()))==[3,4,5,6,7,8,10]
    and int((runs_hist==4).sum())==10 and int(runs_hist.max())==10)
chk("k_trig_share_monotone", results['k3']['trig_share']>=results['k4']['trig_share']
    >=results['k5']['trig_share']>=results['k6']['trig_share'])
chk("dd_trig_share_monotone", results['dd-10']['trig_share']>=results['dd-15']['trig_share']
    >=results['dd-20']['trig_share'])
# stopped terminal identity: triggered seed terminal == eq at trigger; else == full terminal
ident_ok = True; mdd_ok = True
for label, res in results.items():
    for k in range(30):
        r = res['recs'][k]
        expect = r['eq_trig'] if r else base['fin'][k]
        if abs(res['st']['fin'][k]-expect) > 1e-9: ident_ok = False
        if res['st']['mdd'][k] < base['mdd'][k] - 1e-9: mdd_ok = False
chk("stop_terminal_identity", ident_ok)
chk("stop_mdd_not_deeper_than_full", mdd_ok)
chk("all_finite", bool(np.isfinite(net).all() and all(np.isfinite(r['st']['fin']).all() for r in results.values())))
chk("grid_is_2118_only_7lines", len(LINES)==7)
for nm, ok in checks: print(f"CHECK {nm} {'PASS' if ok else 'FAIL'}")
npass = sum(ok for _, ok in checks)
print(f"CHECKS2131 {npass}/{len(checks)} PASS trials=7条既有影子线全展示/0选中/0新策略比较 不改规则 不报过线")
print("VERDICT2131 影子对照只记录: 触发份额/时点/假想永久停腿终值见SHADOW2131行; "
      "不挑最优线、不扫新阈值、不试恢复规则, 满仓纸面规则不变")
assert npass == len(checks)
