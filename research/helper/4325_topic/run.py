#!/usr/bin/env python3
"""4325 62低市值档五线+奇偶分半判定: paper only, 只判定不选档不调参.
62低档完全沿4305: 62基线=爆发日变体(3071/3077冻结,信号层与组合引擎逐字复用4222/4305):
主板前缀,上市>=120日,价>=3,PIT isST剔除,近60日无|单日收益|>25%,
候选=20日涨幅分位>0.6+20日均成交额分位<=0.2+相对60日高回撤分位<=0.2;
T日信号,T+1收盘买(复核资格/有成交/非封涨停,T+1可执行),8槽等权,持10日收盘卖,
封跌停/停牌顺延,往返成本退出时扣;爆发日(信号日候选数>20)不进槽.
低档=入场候选实例按信号日PIT市值(fin_bs totalShare pubDate<=信号日最近一期 x close_bs)
全样本三分位最低档(4305阈值cut1全窗冻结,子段/分半不重算,<=cut1为低档).
锚点须复现: 全池0.5%成本终值中位2.7307、低档净终值中位2.4896/周t中位+2.3568(assert不过即停).
五线定义沿4241(阈值不改): L1终值中位>1.44、L2两段2021-23/2024-26均>1、L3 p10>1.0、
L4随机增量>0.2、L5重抽p10>1.0. 构造适配事前写死于此(62为30种子选票):
L1=30种子(0-29)0.5%往返成本全窗终值中位; L2=两段各自从1起算的30种子终值中位均>1;
L3=沿4241周重抽构造: 每种子净NAV周收益(ISO周一为键,周内最后交易日NAV之比)有放回重抽
500次(rng20261211)终值p10,取30种子中位(另报30种子终值p10作附带量,不作L3);
L4=低档终值中位-随机对照终值中位,随机对照沿4222主口径: 每入场日从同scope合格可买池
(elig&traded&~封涨停,且信号日PIT市值<=cut1,分半再限同奇偶)无放回随机抽与当日低档候选
同只数构成随机池,同8槽引擎/持10日/0.5%成本,30次(池种子10000-10029,引擎种子20000-20029);
L5=沿4241月重抽构造: 每种子净NAV月因子(71月)有放回重抽500次(rng20261211)终值p10,取30种子中位.
奇偶分半: 低档候选实例按候选代码末位奇/偶分两半(阈值cut1不重算),每半独立8槽引擎单独五线
(含半内随机对照与周/月重抽). 另报三scope(低档全样本/奇半/偶半)x三档往返成本
(0.25%/0.5%/1%)x窗口(全窗/2021-2023/2024-2026)终值中位(p10/p90)/回撤中位/周t中位/交易中位.
判定: in-sample分层(三分位阈值由全样本候选定,含未来信息)+纸面未验,无论机械五线是否全过
formal_pass=0: 未全过降级观察不选档救活;全过也不报过线候选. 不换分半方式、不扫阈值."""
import sys, os, time, pathlib, warnings, hashlib, datetime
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
ISST = bs['isST'].astype(float).copy(); close_bs = bs['close_bs'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 冷门引擎信号层 (4222/4305 verbatim) ----------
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
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
e1 = max(i for i, x in enumerate(days) if x <= '2023-12-31')
s2 = days.index(next(x for x in days if x >= '2024-01-01'))
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
burst = [t for t in sig if int(mask[t].sum()) > 20]
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} sig_days={len(sig)} seg1={days[s]}..{days[e1]} seg2={days[s2]}..{days[e]}")
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} cand_total={int(cn.sum())} burst_days={len(burst)} burst_cand={int(sum(int(mask[t].sum()) for t in burst))} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f}")

# ---------- PIT市值 (4305/4279 verbatim口径) ----------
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
print(f"FIN rows={len(fin)} codes={fin.code.nunique()} pubDate={fin.pubDate.min()}..{fin.pubDate.max()} syms_with_fin={int(np.isfinite(share).any(0).sum())}/{N}")
mcap = close_bs * share  # 元

# ---------- 策略入场候选 (4305 verbatim: 爆发日跳过, T+1复核) ----------
strat_cands = {}
for t in range(s, e):
    if int(mask[t-1].sum()) > 20:
        continue
    ii = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
    if len(ii):
        strat_cands[t] = ii
entry_days = sorted(strat_cands)
print(f"ENTRY entry_days={len(entry_days)} strat_cand_total={int(sum(len(v) for v in strat_cands.values()))} "
      f"cand/entryday median={np.median([len(v) for v in strat_cands.values()]):.1f}")

# ---------- 低档 (4305三分位写死, cut1全窗冻结) + 代码末位奇偶分半 ----------
inst_mcap = np.concatenate([mcap[t-1, strat_cands[t]] for t in entry_days])
ok_m = np.isfinite(inst_mcap) & (inst_mcap > 0)
cut1, cut2 = np.percentile(inst_mcap[ok_m], [100/3, 200/3])
print(f"TERCILE basis=entry_cand_instances n={len(inst_mcap)} missing={int((~ok_m).sum())} "
      f"cut1_yi={cut1/1e8:.4f} cut2_yi={cut2/1e8:.4f} "
      f"mcap_yi min={np.nanmin(inst_mcap[ok_m])/1e8:.4f} median={np.median(inst_mcap[ok_m])/1e8:.4f} max={np.nanmax(inst_mcap[ok_m])/1e8:.4f}")
last_digit = np.array([int(x[-1]) for x in syms])
groups = {'BASE': strat_cands, 'LOW': {}, 'LOW_ODD': {}, 'LOW_EVEN': {}}
low_mcap = []
for t in entry_days:
    ii = strat_cands[t]; mv = mcap[t-1, ii]
    sel = ii[np.isfinite(mv) & (mv > 0) & (mv <= cut1)]
    if len(sel):
        groups['LOW'][t] = sel
        low_mcap.extend(mcap[t-1, sel].tolist())
        for g, par in (('LOW_ODD', 1), ('LOW_EVEN', 0)):
            ss = sel[last_digit[sel] % 2 == par]
            if len(ss):
                groups[g][t] = ss
for g in ('BASE', 'LOW', 'LOW_ODD', 'LOW_EVEN'):
    c = groups[g]; n_inst = int(sum(len(v) for v in c.values()))
    extra = ''
    if g == 'LOW':
        a = np.array(low_mcap)/1e8
        extra = f" mcap_yi min={a.min():.4f} median={np.median(a):.4f} max={a.max():.4f}"
    print(f"GROUP {g} cand_instances={n_inst} share_of_entry={n_inst/len(inst_mcap):.4f} entry_days={len(c)}{extra}")
n_low = int(sum(len(v) for v in groups['LOW'].values()))
n_odd = int(sum(len(v) for v in groups['LOW_ODD'].values()))
n_even = int(sum(len(v) for v in groups['LOW_EVEN'].values()))
print(f"SPLIT_CHECK low={n_low} odd={n_odd} even={n_even} odd+even={n_odd+n_even} match={int(n_odd+n_even == n_low)}")

# ---------- 组合引擎 (4305逻辑, 返回日NAV供周/月重抽) ----------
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
    return terminal, ntr, dd, wt, len(wr), nav, wr

def monthly_factors(nav, s_, e_):
    ends = {}
    for k, t in enumerate(range(s_, e_+1)):
        ends[days[t][:7]] = nav[k]
    vals = np.array([ends[mo] for mo in sorted(ends)])
    prev = np.concatenate([[1.0], vals[:-1]])
    return vals/prev

def boot_p10(factors):
    rng = np.random.default_rng(20261211)
    draws = rng.choice(factors, size=(500, len(factors)), replace=True)
    terms = np.prod(draws, axis=1)
    return float(np.median(terms)), float(np.percentile(terms, 10))

# ---------- 三档成本 x 两段 (+全窗) : 低档三scope ----------
windows = [('FULL', s, e), ('2021-2023', s, e1), ('2024-2026', s2, e)]
costs = [0.0025, 0.005, 0.01]
results = {}
navs_full05 = {}
for g in ('LOW', 'LOW_ODD', 'LOW_EVEN'):
    cands = groups[g]
    for wname, ws, we in windows:
        n_inst = int(sum(len(v) for t, v in cands.items() if ws <= t < we))
        n_days = int(sum(1 for t in cands if ws <= t < we))
        for cost in costs:
            terms, ntrs, dds, wts, nw = [], [], [], [], 0
            for sd in range(30):
                f, n, dd, wt, nw, nav, wr = run(sd, cands, cost, ws, we)
                terms.append(f); ntrs.append(n); dds.append(dd); wts.append(wt)
                if wname == 'FULL' and cost == 0.005:
                    navs_full05.setdefault(g, []).append((nav, wr))
            terms, dds, wts = np.array(terms), np.array(dds), np.array(wts)
            results[(g, wname, cost)] = dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                                             wt_med=float(np.median(wts)), terms=terms)
            print(f"ROW {g} {wname} cost={cost*100:.2f}% cand={n_inst} entry_days={n_days} "
                  f"term_med={np.median(terms):.4f} term_p10={np.percentile(terms,10):.4f} term_p90={np.percentile(terms,90):.4f} "
                  f"term_min={terms.min():.4f} term_max={terms.max():.4f} "
                  f"maxDD_med={np.median(dds):.4f} weekly_t_med={np.median(wts):+.4f} n_weeks={nw} trades_med={np.median(ntrs):.0f}")

# ---------- 锚点: 全池2.7307 / 低档2.4896+周t+2.3568 ----------
base_terms = np.array([run(sd, groups['BASE'], 0.005, s, e)[0] for sd in range(30)])
anchor_base = float(np.median(base_terms))
anchor_low = results[('LOW', 'FULL', 0.005)]['med']
anchor_low_wt = results[('LOW', 'FULL', 0.005)]['wt_med']
print(f"ANCHOR base_full_cost0.5 term_med={anchor_base:.4f} target=2.7307 diff={anchor_base-2.7307:+.4f}")
print(f"ANCHOR low_full_cost0.5 term_med={anchor_low:.4f} target=2.4896 diff={anchor_low-2.4896:+.4f} "
      f"weekly_t_med={anchor_low_wt:+.4f} target=+2.3568 diff={anchor_low_wt-2.3568:+.4f}")
assert abs(anchor_base - 2.7307) < 0.0001, "62 full-pool replica failed, stop"
assert abs(anchor_low - 2.4896) < 0.0001 and abs(anchor_low_wt - 2.3568) < 0.0001, "4305 low-tier replica failed, stop"

# ---------- L4随机对照 (4222主口径, 同scope低市值合格可买池) ----------
def random_control(g):
    cands = groups[g]
    par = {'LOW': None, 'LOW_ODD': 1, 'LOW_EVEN': 0}[g]
    pools = {}
    for t in sorted(cands):
        mv = mcap[t-1]
        ok = elig[t] & traded[t] & ~luS[t] & np.isfinite(mv) & (mv > 0) & (mv <= cut1)
        if par is not None:
            ok = ok & (last_digit % 2 == par)
        pools[t] = np.where(ok)[0]
    pool_sizes = np.array([len(pools[t]) for t in pools])
    short = int(sum(1 for t in pools if len(pools[t]) < len(cands[t])))
    terms, ntrs = [], []
    for i in range(30):
        rng_pool = np.random.default_rng(10000+i)
        rcands = {}
        for t in sorted(cands):
            pool = pools[t]; k = min(len(cands[t]), len(pool))
            if k:
                rcands[t] = rng_pool.choice(pool, size=k, replace=False)
        f, n, dd, wt, nw, nav, wr = run(20000+i, rcands, 0.005, s, e)
        terms.append(f); ntrs.append(n)
    terms = np.array(terms)
    print(f"RANDOM {g} reps=30 pool/day median={np.median(pool_sizes):.0f} min={pool_sizes.min()} max={pool_sizes.max()} "
          f"short_days={short} term_med={np.median(terms):.4f} term_p10={np.percentile(terms,10):.4f} "
          f"term_p90={np.percentile(terms,90):.4f} term_min={terms.min():.4f} term_max={terms.max():.4f} trades_med={np.median(ntrs):.0f}")
    return float(np.median(terms))

# ---------- 五线判定 (0.5%往返成本) ----------
mech = {}
for g in ('LOW', 'LOW_ODD', 'LOW_EVEN'):
    l1 = results[(g, 'FULL', 0.005)]['med']
    seed_p10 = results[(g, 'FULL', 0.005)]['p10']
    seg1 = results[(g, '2021-2023', 0.005)]['med']
    seg2 = results[(g, '2024-2026', 0.005)]['med']
    w_p10s, w_meds, m_p10s, m_meds = [], [], [], []
    for nav, wr in navs_full05[g]:
        wm, wp = boot_p10(1+wr); w_meds.append(wm); w_p10s.append(wp)
        mf = monthly_factors(nav, s, e)
        mm, mp = boot_p10(mf); m_meds.append(mm); m_p10s.append(mp)
    l3 = float(np.median(w_p10s)); l5 = float(np.median(m_p10s))
    rand_med = random_control(g)
    l4 = l1 - rand_med
    lines = [l1 > 1.44, seg1 > 1 and seg2 > 1, l3 > 1.0, l4 > 0.2, l5 > 1.0]
    mech[g] = lines
    print(f"BOOT {g} weekly500 p10_med30={l3:.4f} p10_min30={min(w_p10s):.4f} p10_max30={max(w_p10s):.4f} "
          f"boot_med_med30={np.median(w_meds):.4f} monthly500 p10_med30={l5:.4f} p10_min30={min(m_p10s):.4f} "
          f"p10_max30={max(m_p10s):.4f} boot_med_med30={np.median(m_meds):.4f} monthly_factors={len(mf)}")
    print(f"FIVELINE {g} L1_term_med={l1:.4f}>1.44:{int(lines[0])} "
          f"L2_seg21-23={seg1:.4f} seg24-26={seg2:.4f} both>1:{int(lines[1])} "
          f"L3_weeklyboot_p10={l3:.4f}>1:{int(lines[2])} seed_p10_aux={seed_p10:.4f} "
          f"L4_rand_med={rand_med:.4f} rand_inc={l4:+.4f}>0.2:{int(lines[3])} "
          f"L5_monthlyboot_p10={l5:.4f}>1:{int(lines[4])} score={sum(lines)}/5")

mech_all = int(all(all(v) for v in mech.values()))
print(f"MECH_ALL_PASS full_and_halves={mech_all} "
      f"scores=" + " ".join(f"{g}:{sum(mech[g])}/5" for g in ('LOW', 'LOW_ODD', 'LOW_EVEN')))
print("NOTE 五线阈值沿4241(中位>1.44/两段均>1/p10>1/随机增量>0.2/重抽p10>1); L3=周收益重抽500 p10的30种子中位(沿4241构造), L5=月因子重抽500 p10的30种子中位, L4随机对照沿4222主口径同scope低市值合格可买池同只数30次; 构造适配已在docstring事前写死, 阈值未改")
print("NOTE in-sample分层(三分位阈值由全样本候选定,含未来信息)+纸面未验: 无论机械五线是否全过formal_pass=0, 未全过降级观察不选档救活, 全过也不报过线候选; 不换分半方式、不扫阈值")
print("NOTE 成本=往返成本退出时一次性扣(62冻结口径), 非单边; 期末未平仓按收盘盯市不扣卖出成本; 子段终值各自从1起算, cut1不重算")
print("NOTE 未核实: 粗复权(P=|R|>25%置0累乘)与精确复权差; totalShare季报陈旧/两期股本变动; close_bs与面板价口径差; 真实滑点/冲击(尤其低市值档)未核实, 0.25/0.5/1%为假定往返成本; 退市末段损失沿62引擎未单独核实; 周/月重抽未保留日历相关性")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
