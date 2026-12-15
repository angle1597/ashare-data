#!/usr/bin/env python3
"""4311 2021-2023与2024-2026两段滚动样本外: Q1及62各做12个月滚动窗, 只判定不调参.
Q1复用4301引擎(原Q1月度锚点净2.4461): PIT真实市值(fin_bs totalShare按pubDate<=形成日
取最近一期 x close_bs未复权), 每月末形成Q1=int(0.2*elig)只最小市值, 资格=主板&有成交&
非ST&Cf>=3&市值有限>0, 次月持有、组内每日等权再平衡, Rc=Cf前填粗复权|R|>0.25记0,
valid=C有限&|R|<=0.25, 成本=单边费率 x 月度单边换手月末扣(日等权再平衡+成员更替,
换手归属沿4301记在前一交易日所在月; 窗口首日建仓/末日清仓未扣, 4241口径).
62复用4305引擎(全池锚点2.7307, 爆发日变体3071/3077冻结, 信号层与组合引擎逐字复用):
主板前缀,上市>=120日,价>=3,PIT isST剔除,近60日无|单日收益|>25%,
候选=20日涨幅分位>0.6+20日均成交额(close x volume代理)分位<=0.2+相对60日高回撤分位<=0.2;
T日信号,T+1收盘买(复核资格/有成交/非封涨停,T+1可执行),8槽等权,持10日收盘卖,
封跌停/停牌顺延,往返成本退出时一次性扣;爆发日(信号日候选数>20)不进槽. 30种子0-29,
每窗终值取30种子中位. 期末未平仓按收盘盯市不扣卖出成本(62冻结口径).
滚动窗写死(不扫窗长/步长): 窗=连续12个日历月, 窗起每月滚动一月, 窗起2021-01..2025-12
共60窗(末窗2025-12..2026-11); 每窗独立起算净终值(起算=1): Q1只用窗内月份的形成/持有/
换手重跑引擎(窗外换手不计), 62空槽起步只用窗内入场候选重跑. 主成本0.5%(Q1单边/62往返,
各沿原引擎口径, 不可直接比费率含义), 另三档成本0.25%/0.5%/1%全窗对照.
两段汇总写死: 段1=窗完全落在2021-2023内(窗起2021-01..2023-01, 25窗), 段2=窗完全落在
2024-2026内(窗起2024-01..2025-12, 24窗), 跨段窗(窗起2023-02..2023-12, 11窗)计入全窗
但不计入任一段; 另报两段长窗独立起算终值(段1 2021-01..2023-12/段2 2024-01..2026-11,
同独立起算口径)与全期终值作对照. 汇总量=滚动窗终值中位/p10/p90/min/max/低于1窗数与占比
(分位=np.percentile线性插值). 窗口重叠11/12、策略已看过全样本, 本项是子段稳定性测算,
非真样本外; 只判定不调参、不报过线, formal_pass=0."""
import sys, os, time, pathlib, warnings, hashlib
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pandas as pd
t0 = time.time()
W = pathlib.Path.home() / "workspace"
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()[:16]
print('SHA cache_full5_v2', sha(W/"18w-work/data/cache_full5_v2.npz"),
      'bs_aligned_v2', sha(W/"18w-work/bs_aligned_v2.npz"),
      'fin_bs', sha(W/"18w-work/data/fin_bs.csv.gz"))
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy(); isST = bs['isST'].astype(bool)
close_bs = bs['close_bs'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30")
print("ROLLDEF win_months=12 step=1mo starts=2021-01..2025-12 n_windows=60 last=2025-12..2026-11 "
      "seg1_fully_inside_2021-2023 starts=2021-01..2023-01 n=25 seg2_fully_inside_2024-2026 starts=2024-01..2025-12 n=24 "
      "cross starts=2023-02..2023-12 n=11(in_all_not_in_seg) main_cost=0.5% costs=0.25%/0.5%/1% "
      "Q1_cost=oneway_x_monthly_turnover 62_cost=roundtrip_at_exit seeds62=0-29 term62=seed_median")

# ---------- 共享面板量 (4301/4305同口径) ----------
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & (np.abs(R) <= 0.25)

idx = [t for t, x in enumerate(days) if '2021-01-04' <= x <= '2026-11-30']
months = sorted({days[t][:7] for t in idx})
assert months[0] == '2021-01' and months[-1] == '2026-11' and len(months) == 71
hold_days = {mo: [t for t in idx if days[t][:7] == mo] for mo in months}
form_day = {mo: max(t for t in range(T) if days[t][:7] < mo) for mo in months}

# ---------- PIT市值 (4301 verbatim口径) ----------
fin = pd.read_csv(W/"18w-work/data/fin_bs.csv.gz", usecols=['code','pubDate','totalShare'], dtype={'code': str})
fin['code'] = fin['code'].str.replace('.', '', regex=False)
fin = fin[fin['totalShare'] > 0].sort_values(['code','pubDate'])
sidx = {s_: i for i, s_ in enumerate(syms)}
day_ord = np.array([pd.Timestamp(x).toordinal() for x in days])
share = np.full((T, N), np.nan)
for code, g in fin.groupby('code'):
    j = sidx.get(code)
    if j is None: continue
    pub = np.array([pd.Timestamp(x).toordinal() for x in g['pubDate']]); val = g['totalShare'].values.astype(float)
    k = np.searchsorted(pub, day_ord, side='right')-1
    ok = k >= 0; share[ok, j] = val[k[ok]]
print(f"FIN rows={len(fin)} codes={fin.code.nunique()} pubDate={fin.pubDate.min()}..{fin.pubDate.max()} "
      f"syms_with_fin={int(np.isfinite(share).any(0).sum())}/{N}")
mcap = close_bs * share

# ---------- Q1形成 (4301 verbatim: 原Q1) ----------
elig_by = {}; q1_by = {}
for mo in months:
    ft = form_day[mo]
    elig = main & np.isfinite(C[ft]) & (V[ft] > 0) & (~isST[ft]) & (Cf[ft] >= 3) & np.isfinite(mcap[ft]) & (mcap[ft] > 0)
    ii = np.where(elig)[0]; order = ii[np.argsort(mcap[ft, ii])]; n1 = int(0.2*len(order))
    elig_by[mo] = ii; q1_by[mo] = order[:n1]
print(f"FUNNEL_Q1 universe_mainboard={int(main.sum())} elig_mean={np.mean([len(v) for v in elig_by.values()]):.1f} "
      f"elig_min={min(len(v) for v in elig_by.values())} elig_max={max(len(v) for v in elig_by.values())} "
      f"q1_n_mean={np.mean([len(v) for v in q1_by.values()]):.1f} formations={len(months)} hold_days={len(idx)}")

def run_q1(mos):
    """4301引擎逻辑, 限定窗内月份独立起算: 返回毛终值与窗内月度换手dict.
    净终值(cost)=毛终值 x prod_mo(1-cost*tm[mo]) (4301月末扣成本的终值等价式)."""
    rets = []; ns = []; tm = {}; pw = None; pt = None
    for mo in mos:
        mask = np.zeros(N, bool); mask[q1_by[mo]] = True
        for t in hold_days[mo]:
            m = valid[t] & mask; ns.append(int(m.sum()))
            r = float(np.mean(Rc[t, m])); rets.append(r)
            if pw is not None:
                tgt = np.where(m, 1.0/m.sum(), 0.0)
                tm[days[pt][:7]] = tm.get(days[pt][:7], 0) + 0.5*float(np.abs(pw-tgt).sum())
            w = np.zeros(N); w[m] = (1.0/m.sum())*(1+Rc[t, m])/(1+r); pw = w; pt = t
    gross = float(np.prod(1+np.array(rets)))
    return gross, tm, float(np.mean(ns))

def q1_term(mos, cost):
    gross, tm, dn = run_q1(mos)
    return gross * float(np.prod([1-cost*tm.get(mo, 0.0) for mo in mos])), gross, float(sum(tm.values())), dn

# ---------- 62信号层 (4305/4222 verbatim) ----------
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
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig62[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask62 = elig62 & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
e1 = max(i for i, x in enumerate(days) if x <= '2023-12-31')
s2 = days.index(next(x for x in days if x >= '2024-01-01'))
sig = list(range(s, e))
cn = np.array([int(mask62[t].sum()) for t in sig])
burst = [t for t in sig if int(mask62[t].sum()) > 20]
print(f"WINDOW62 {days[s]}..{days[e]} days={e-s+1} sig_days={len(sig)} seg1={days[s]}..{days[e1]} seg2={days[s2]}..{days[e]}")
print(f"FUNNEL62 cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} "
      f"cand_total={int(cn.sum())} burst_days={len(burst)} burst_cand={int(sum(int(mask62[t].sum()) for t in burst))} "
      f"elig/day median={np.median([int(elig62[t].sum()) for t in sig]):.0f}")
strat_cands = {}
for t in range(s, e):
    if int(mask62[t-1].sum()) > 20:
        continue
    ii = np.where(mask62[t-1] & traded[t] & elig62[t] & ~luS[t])[0]
    if len(ii):
        strat_cands[t] = ii
print(f"ENTRY62 entry_days={len(strat_cands)} strat_cand_total={int(sum(len(v) for v in strat_cands.values()))} "
      f"cand/entryday median={np.median([len(v) for v in strat_cands.values()]):.1f}")

# ---------- 62组合引擎 (4305逻辑, 只取终值/交易数) ----------
def run62(seed, cands, cost, s_, e_):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    ntr = 0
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
    v = cap.copy()
    for j in range(K):
        if hold[j] >= 0: v[j] = cap[j]*P[e_, hold[j]]/P[ent[j], hold[j]]
    return float(v.sum()), ntr

def term62(cost, s_, e_):
    terms, ntrs = [], []
    for sd in range(30):
        f, n = run62(sd, strat_cands, cost, s_, e_)
        terms.append(f); ntrs.append(n)
    terms = np.array(terms)
    return float(np.median(terms)), float(np.percentile(terms, 10)), float(np.percentile(terms, 90)), float(np.median(ntrs))

COSTS = [0.0025, 0.005, 0.01]

# ---------- 锚点: 全期三档成本 (Q1对4301, 62对4305) ----------
q1_full = {}
for c in COSTS:
    net, gross, turn, dn = q1_term(months, c); q1_full[c] = net
    print(f"FULL Q1 cost={c*100:.2f}% gross={gross:.4f} net={net:.4f} turnover_oneway={turn:.4f} daily_n_mean={dn:.1f}")
print(f"ANCHOR Q1 full_net_0.5pct={q1_full[0.005]:.4f} target4301=2.4461 diff={q1_full[0.005]-2.4461:+.4f} "
      f"net_0.25pct={q1_full[0.0025]:.4f} target=2.5536 diff={q1_full[0.0025]-2.5536:+.4f} "
      f"net_1pct={q1_full[0.01]:.4f} target=2.2443 diff={q1_full[0.01]-2.2443:+.4f}")
assert abs(q1_full[0.005] - 2.4461) < 0.0001, "Q1 replica failed, stop"
b62_full = {}
for c in COSTS:
    med, p10, p90, ntr = term62(c, s, e); b62_full[c] = med
    print(f"FULL 62 cost={c*100:.2f}% term_med={med:.4f} term_p10={p10:.4f} term_p90={p90:.4f} trades_med={ntr:.0f}")
print(f"ANCHOR 62 full_term_med_0.5pct={b62_full[0.005]:.4f} target4305=2.7307 diff={b62_full[0.005]-2.7307:+.4f} "
      f"term_med_0.25pct={b62_full[0.0025]:.4f} target=3.5975 diff={b62_full[0.0025]-3.5975:+.4f} "
      f"term_med_1pct={b62_full[0.01]:.4f} target=1.5725 diff={b62_full[0.01]-1.5725:+.4f}")
assert abs(b62_full[0.005] - 2.7307) < 0.0001, "62 replica failed, stop"

# ---------- 两段长窗独立起算 (三档成本) ----------
seg_mos = {'SEG1_2021-2023': [m for m in months if m <= '2023-12'],
           'SEG2_2024-2026': [m for m in months if m >= '2024-01']}
for name, mos in seg_mos.items():
    for c in COSTS:
        net, gross, turn, dn = q1_term(mos, c)
        print(f"SEGLONG Q1 {name} months={mos[0]}..{mos[-1]} n_months={len(mos)} cost={c*100:.2f}% gross={gross:.4f} net={net:.4f} turnover_oneway={turn:.4f}")
for name, (ws, we) in {'SEG1_2021-2023': (s, e1), 'SEG2_2024-2026': (s2, e)}.items():
    for c in COSTS:
        med, p10, p90, ntr = term62(c, ws, we)
        n_inst = int(sum(len(v) for t, v in strat_cands.items() if ws <= t < we))
        print(f"SEGLONG 62 {name} days={days[ws]}..{days[we]} cand={n_inst} cost={c*100:.2f}% term_med={med:.4f} term_p10={p10:.4f} term_p90={p90:.4f} trades_med={ntr:.0f}")
# Q1段终值与4301 NAV比值口径对账 (4301: 段1=净NAV(2023末)/1, 段2=净NAV(末)/净NAV(2023末))
gross_f, tm_f, _ = run_q1(months)
cf = 1.0; cf_at = {}
for mo in months:
    cf *= (1-0.005*tm_f.get(mo, 0.0)); cf_at[mo] = cf
# 毛NAV在2023-12末的相对值: 用段1毛终值
g1, _, _ = run_q1(seg_mos['SEG1_2021-2023'])
nav_seg1_ratio = g1 * cf_at['2023-12']
nav_seg2_ratio = q1_full[0.005] / nav_seg1_ratio
print(f"RECON Q1 seg_ratio_method4301 seg1={nav_seg1_ratio:.4f} target4301=1.8760 diff={nav_seg1_ratio-1.8760:+.4f} "
      f"seg2={nav_seg2_ratio:.4f} target4301=1.3039 diff={nav_seg2_ratio-1.3039:+.4f} "
      f"note=本项SEGLONG为窗内独立起算(窗外边界换手不计), 与4301全期NAV比值口径差在边界月换手成本归属")

# ---------- 12个月滚动窗 ----------
starts = months[:len(months)-11]  # 2021-01..2025-12, 60窗
assert len(starts) == 60 and starts[0] == '2021-01' and starts[-1] == '2025-12'
def scope_of(start_mo):
    end_mo = months[months.index(start_mo)+11]
    if end_mo <= '2023-12': return 'SEG1'
    if start_mo >= '2024-01': return 'SEG2'
    return 'CROSS'
roll = {'Q1': {c: [] for c in COSTS}, '62': {c: [] for c in COSTS}}  # (start, scope, term)
for st in starts:
    i = months.index(st); mos = months[i:i+12]; sc = scope_of(st)
    gross, tm, dn = run_q1(mos)
    qterms = {}
    for c in COSTS:
        qterms[c] = gross * float(np.prod([1-c*tm.get(mo, 0.0) for mo in mos]))
        roll['Q1'][c].append((st, sc, qterms[c]))
    ws, we = hold_days[mos[0]][0], hold_days[mos[-1]][-1]
    bterms = {}
    for c in COSTS:
        med, p10, p90, ntr = term62(c, ws, we)
        bterms[c] = med
        roll['62'][c].append((st, sc, med))
    print(f"WIN start={st} end={mos[-1]} scope={sc} days={days[ws]}..{days[we]} "
          f"Q1_net_0.5pct={qterms[0.005]:.4f} 62_term_med_0.5pct={bterms[0.005]:.4f}")

def summarize(tag, cost, scope, rows):
    a = np.array([x[2] for x in rows])
    below = int((a < 1).sum())
    print(f"ROLL {tag} scope={scope} cost={cost*100:.2f}% n_windows={len(a)} term_median={np.median(a):.4f} "
          f"term_p10={np.percentile(a,10):.4f} term_p90={np.percentile(a,90):.4f} term_min={a.min():.4f} term_max={a.max():.4f} "
          f"below1_n={below} below1_share={below/len(a):.4f}")
    return a
for tag in ('Q1', '62'):
    for c in COSTS:
        rows = roll[tag][c]
        summarize(tag, c, 'ALL', rows)
        for sc in ('SEG1', 'SEG2', 'CROSS'):
            summarize(tag, c, sc, [x for x in rows if x[1] == sc])
    rows05 = roll[tag][0.005]
    worst = min(rows05, key=lambda x: x[2]); best = max(rows05, key=lambda x: x[2])
    print(f"EXTREME {tag} cost=0.50% worst_start={worst[0]} scope={worst[1]} term={worst[2]:.4f} "
          f"best_start={best[0]} scope={best[1]} term={best[2]:.4f}")
# 两策略同窗对照 (0.5%): 同窗终值差与胜负计数, 仅描述
q05 = {x[0]: x[2] for x in roll['Q1'][0.005]}; b05 = {x[0]: x[2] for x in roll['62'][0.005]}
diffs = np.array([b05[st]-q05[st] for st in starts])
print(f"PAIR cost=0.50% n_windows=60 diff_62_minus_Q1_median={np.median(diffs):+.4f} diff_p10={np.percentile(diffs,10):+.4f} "
      f"diff_p90={np.percentile(diffs,90):+.4f} windows_62_gt_Q1={int((diffs>0).sum())}/60 share={float((diffs>0).mean()):.4f} "
      f"both_below1={int(sum(1 for st in starts if q05[st]<1 and b05[st]<1))} either_below1={int(sum(1 for st in starts if q05[st]<1 or b05[st]<1))}")
print("NOTE 窗口重叠11/12不独立, 低于1占比不是独立样本概率; Q1/62规格均已看过全样本(4229/4241/4301与62定稿在先), "
      "滚动窗为子段稳定性测算非真样本外; 跨段窗计入ALL不计入两段; 62每窗终值为30种子中位再跨窗汇总(双层中位)")
print("NOTE 成本口径不同不可直接比费率: Q1=单边费率x月度单边换手月末扣(首日建仓/末日清仓未扣), 62=往返成本退出时扣(期末未平仓盯市不扣卖出)")
print("NOTE 未核实: 官方退市日/退市末段归零损失(Q1持仓消失不计入均值=隐含再分配、62沿冻结引擎, 两策略终值均偏高); "
      "totalShare季报陈旧与两期股本变动; 粗复权vs精确复权; 涨跌停无法成交/停牌无法调仓/小票真实冲击与滑点未核实, "
      "0.25%/0.5%/1%为假定成本不含冲击非线性; 累计试验背景未核实(本项无新参数扫描)")
print("NOTE 只判定不调参: 不扫窗长/步长/成本/分段界, 不据滚动结果改任一策略规则; 未跑五线/奇偶分半(非新候选申报), 不报过线")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
