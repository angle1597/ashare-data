#!/usr/bin/env python3
"""4305 冷门池62按市值分三档分层后各档净终值与周t: paper only, 只判定不调参.
62基线=爆发日变体(3071/3077冻结,信号层与组合引擎逐字复用4222 run.py):
主板前缀,上市>=120日,价>=3,PIT isST剔除,近60日无|单日收益|>25%,
候选=20日涨幅分位>0.6+20日均成交额分位<=0.2+相对60日高回撤分位<=0.2;
T日信号,T+1收盘买(复核资格/有成交/非封涨停,T+1可执行),8槽等权,持10日收盘卖,
封跌停/停牌顺延,往返成本退出时扣;爆发日(信号日候选数>20)不进槽.
窗口2021-01-04..2026-11-30,30种子0-29,锚点全池0.5%成本终值中位2.7307(assert).
分层写死: 入场候选实例(爆发日跳过+T+1复核后)按信号日(T) PIT市值
=fin_bs totalShare(pubDate<=信号日最近一期,4279口径) x close_bs(未复权)
全样本三分位分低/中/高三档(阈值全窗冻结,子段不重算;<=cut1低,<=cut2中,其余高),
每档候选子集独立走同一8槽引擎. 市值缺失(无fin_bs/未披露/close_bs缺失或<=0)
计数单列并单独跑一组,不并入三档、不隐瞒丢弃.
每组(全池参照/低/中/高[/缺失]) x 窗口(全窗/2021-2023/2024-2026,子段独立起算终值)
x 往返成本(0.25%/0.5%/1%) x 30种子,报终值中位(p10/p90)/净最大回撤中位/周t中位/交易中位.
日NAV=空槽现金+持仓按粗复权价P盯市(退出日扣成本后记),周t同4279: ISO周一为键,
周内最后交易日净NAV之比,t=mean/(std(ddof=1)/sqrt(n)).
in-sample分层: 即使某档好看也不报过线、不选档救活,formal_pass=0."""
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

# ---------- 冷门引擎信号层 (4222/3077 verbatim) ----------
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

# ---------- PIT市值 (4279 verbatim口径: fin_bs totalShare按pubDate PIT x close_bs) ----------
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

# 全部信号日候选市值缺失计数 (含爆发日, 漏斗完整性)
all_sig_mcap = np.concatenate([mcap[t, np.where(mask[t])[0]] for t in sig if mask[t].any()])
all_missing = int((~np.isfinite(all_sig_mcap) | (all_sig_mcap <= 0)).sum())
print(f"MCAP_ALLSIG cand={len(all_sig_mcap)} missing={all_missing} missing_share={all_missing/len(all_sig_mcap):.4f}")

# ---------- 策略入场候选 (4222 verbatim: 爆发日跳过, T+1复核) ----------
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

# ---------- 三分位分层 (写死: 入场候选实例的信号日PIT市值, 全样本三分位) ----------
inst_mcap = np.concatenate([mcap[t-1, strat_cands[t]] for t in entry_days])
ok_m = np.isfinite(inst_mcap) & (inst_mcap > 0)
cut1, cut2 = np.percentile(inst_mcap[ok_m], [100/3, 200/3])
print(f"TERCILE basis=entry_cand_instances n={len(inst_mcap)} missing={int((~ok_m).sum())} "
      f"missing_share={float((~ok_m).mean()):.4f} cut1_yi={cut1/1e8:.4f} cut2_yi={cut2/1e8:.4f} "
      f"mcap_yi min={np.nanmin(inst_mcap[ok_m])/1e8:.4f} median={np.median(inst_mcap[ok_m])/1e8:.4f} max={np.nanmax(inst_mcap[ok_m])/1e8:.4f}")
groups = {'BASE': strat_cands, 'LOW': {}, 'MID': {}, 'HIGH': {}, 'MISS': {}}
tier_mcap = {'LOW': [], 'MID': [], 'HIGH': []}
for t in entry_days:
    ii = strat_cands[t]; mv = mcap[t-1, ii]
    lab = np.where(~(np.isfinite(mv) & (mv > 0)), 'MISS',
          np.where(mv <= cut1, 'LOW', np.where(mv <= cut2, 'MID', 'HIGH')))
    for g in ('LOW','MID','HIGH','MISS'):
        sel = ii[lab == g]
        if len(sel):
            groups[g][t] = sel
            if g in tier_mcap: tier_mcap[g].extend(mv[lab == g].tolist())
for g in ('BASE','LOW','MID','HIGH','MISS'):
    c = groups[g]; n_inst = int(sum(len(v) for v in c.values()))
    extra = ''
    if g in tier_mcap and tier_mcap[g]:
        a = np.array(tier_mcap[g])/1e8
        extra = f" mcap_yi min={a.min():.4f} median={np.median(a):.4f} max={a.max():.4f}"
    print(f"GROUP {g} cand_instances={n_inst} share={n_inst/len(inst_mcap):.4f} entry_days={len(c)}{extra}")
if not groups['MISS']:
    del groups['MISS']

# ---------- 组合引擎 (4222/3077逻辑, 推广cost/窗口, 加日NAV盯市) ----------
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
print("NOTE 分层=in-sample事后分层(三分位阈值由全样本候选定), 只判定不调参不选档; 子段终值各自从1起算, 阈值不重算")
print("NOTE 成本=往返成本退出时一次性扣(62冻结口径), 非单边; 期末未平仓按收盘盯市不扣卖出成本")
print("NOTE 未核实: 粗复权(P=|R|>25%置0累乘)与精确复权差; totalShare季报陈旧/两期股本变动; close_bs与面板价口径差; 真实滑点/冲击(尤其低市值档)未核实, 0.25/0.5/1%为假定往返成本; 退市末段损失沿62引擎未单独核实")
print("NOTE 未跑五线/奇偶分半(本项为分层测算非新候选申报); 即使某档好看也不报过线")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
