#!/usr/bin/env python3
"""4314 T+1开盘买入 vs T+1收盘买入执行价差异对终值影响: paper only, 只判定不选优.
对象写死62(复用4305引擎,锚点2.7307): T日信号,en=T+1入场日,原口径=en收盘买
(复核资格/有成交/非封涨停),8槽等权,持10日收盘卖,封跌停/停牌顺延,
往返成本退出时一次性扣,爆发日(信号日候选数>20)不进槽.
三格: ORIG(原口径入场价=P[en]粗复权收盘) / EN_CLOSE(改en收盘价,应与ORIG逐位同)
 / EN_OPEN(改en开盘价). 其余全冻结: 候选表/种子抽选/槽位/退出日/退出价/成本不变,
只换入场价分母. 开盘粗复权价 Popen[en]=P[en-1]*O[en]/Cf[en-1]
(以信号日收盘为基,与P[en]=P[en-1]*(1+Rc[en])同基;O缺失/<=0计数并回退P[en]).
入场日NAV: 开盘格按P[en]/Popen[en]盯市(含开盘->收盘日内段),收盘格=1.
开盘封死买不进计数沿4306/4224口径 O[en]/Cf[T]-1>=9.5%(附>=9.8%/严格一字):
只计数不剔除——开盘格为纯执行价效应分解,含封死票假装开盘买进的假设,
且候选复核用了en收盘信息(elig/luS),非开盘时点可实时执行的规则,不选优.
窗口2021-01-04..2026-11-30,30种子0-29,三档往返成本0.25%/0.5%/1%,两段子段独立起算.
周t同4305/4279: ISO周一为键,周内最后交易日净NAV之比,t=mean/(std(ddof=1)/sqrt(n)).
formal_pass=0."""
import sys, os, time, pathlib, warnings, hashlib, datetime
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
      'bs_aligned_v2', sha(W/"18w-work/bs_aligned_v2.npz"))
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 冷门引擎信号层 (4305/4222 verbatim) ----------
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
# 开盘粗复权价: Popen[t]=P[t-1]*O[t]/Cf[t-1]; O缺失/<=0 -> nan(入场时回退P[t]并计数)
Popen = np.full_like(P, np.nan)
ok_o = np.isfinite(O[1:]) & (O[1:] > 0) & np.isfinite(Cf[:-1]) & (Cf[:-1] > 0)
Popen[1:] = np.where(ok_o, P[:-1]*np.where(ok_o, O[1:], np.nan)/np.where(ok_o, Cf[:-1], np.nan), np.nan)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
e1 = max(i for i, x in enumerate(days) if x <= '2023-12-31')
s2 = days.index(next(x for x in days if x >= '2024-01-01'))
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
burst = [t for t in sig if int(mask[t].sum()) > 20]
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} sig_days={len(sig)} seg1={days[s]}..{days[e1]} seg2={days[s2]}..{days[e]}")
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} cand_total={int(cn.sum())} burst_days={len(burst)} burst_cand={int(sum(int(mask[t].sum()) for t in burst))} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f}")

# ---------- 策略入场候选 (4305 verbatim: 爆发日跳过, T+1复核) ----------
strat_cands = {}
for t in range(s, e):
    if int(mask[t-1].sum()) > 20:
        continue
    ii = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
    if len(ii):
        strat_cands[t] = ii
entry_days = sorted(strat_cands)
n_base = int(sum(len(v) for v in strat_cands.values()))
print(f"ENTRY entry_days={len(entry_days)} strat_cand_total={n_base} "
      f"cand/entryday median={np.median([len(v) for v in strat_cands.values()]):.1f}")

# ---------- 开盘封死计数 (4306口径) + 入场价差分布 (候选层) ----------
def sealed_flags(t_en, ii):
    prev_c = Cf[t_en-1, ii]; o = O[t_en, ii]
    o_missing = ~(np.isfinite(o) & (o > 0) & np.isfinite(prev_c) & (prev_c > 0))
    gap = np.where(o_missing, -np.inf, o/np.where(prev_c > 0, prev_c, np.nan)-1)
    sealed95 = gap >= 0.095
    sealed98 = gap >= 0.098
    rng = (Hf[t_en, ii]-Lf[t_en, ii])/np.where(prev_c > 0, prev_c, np.nan)
    oneword = sealed95 & (rng <= 0.001)
    return sealed95, sealed98, oneword, o_missing

for wname, ws, we in [('FULL', s, e), ('2021-2023', s, e1), ('2024-2026', s2, e)]:
    n = n95 = n98 = now_ = nom = 0; sealed_days = 0
    gaps, intra, ratio = [], [], []
    for t in entry_days:
        if not (ws <= t < we): continue
        ii = strat_cands[t]
        s95, s98, ow, om = sealed_flags(t, ii)
        n += len(ii); n95 += int(s95.sum()); n98 += int(s98.sum()); now_ += int(ow.sum()); nom += int(om.sum())
        sealed_days += int(s95.any())
        ok = ~om
        gaps.extend((O[t, ii[ok]]/Cf[t-1, ii[ok]]-1).tolist())
        intra.extend((Cf[t, ii[ok]]/O[t, ii[ok]]-1).tolist())
        ratio.extend((P[t, ii[ok]]/Popen[t, ii[ok]]).tolist())
    gaps, intra, ratio = map(np.array, (gaps, intra, ratio))
    print(f"SEALED {wname} entry_cand={n} open_sealed95={n95} share={n95/n:.4%} sealed98={n98} share98={n98/n:.4%} "
          f"oneword={now_} o_missing={nom} sealed_entry_days={sealed_days}")
    print(f"ENTRYPRICE {wname} n={len(gaps)} gap_Tclose_to_enopen median={np.median(gaps):+.4%} mean={np.mean(gaps):+.4%} "
          f"intra_en_open_to_close median={np.median(intra):+.4%} mean={np.mean(intra):+.4%} "
          f"share_intra_pos={np.mean(intra > 0):.4f} close_over_open_adj median={np.median(ratio):.4f} mean={np.mean(ratio):.4f}")

# ---------- 组合引擎 (4305逻辑, 入场价模式 ORIG/EN_CLOSE=P[en], EN_OPEN=Popen[en]) ----------
week_key = []
for x in days:
    dt = datetime.date.fromisoformat(x)
    week_key.append((dt - datetime.timedelta(days=dt.weekday())).isoformat())
o_fallback = [0]
def run(seed, cands, cost, s_, e_, mode):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    ent_px = np.ones(K)
    ntr = 0; nav = np.empty(e_-s_+1); picked = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                cap[j] *= (P[t, i]/ent_px[j] - cost); hold[j] = -1; ntr += 1
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [i for i in cands[t] if i not in held]
                if cl:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; picked.append((t, int(i)))
                        if mode == 'EN_OPEN':
                            px = Popen[t, i]
                            if not (np.isfinite(px) and px > 0):
                                px = P[t, i]; o_fallback[0] += 1
                            ent_px[j] = px
                        else:
                            ent_px[j] = P[t, i]
        nav[t-s_] = sum(cap[j] if hold[j] < 0 else cap[j]*P[t, hold[j]]/ent_px[j] for j in range(K))
    v = cap.copy()
    for j in range(K):
        if hold[j] >= 0: v[j] = cap[j]*P[e_, hold[j]]/ent_px[j]
    terminal = float(v.sum())
    assert abs(nav[-1] - terminal) < 1e-9
    nav1 = np.concatenate([[1.0], nav])
    dd = float((nav1/np.maximum.accumulate(nav1) - 1).min())
    wk = {}
    for k, t in enumerate(range(s_, e_+1)):
        wk[week_key[t]] = nav[k]
    wv = np.array([wk[k] for k in sorted(wk)]); wr = wv[1:]/wv[:-1]-1
    wt = float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr)))) if len(wr) > 1 and wr.std(ddof=1) > 0 else float('nan')
    return terminal, ntr, dd, wt, len(wr), picked

windows = [('FULL', s, e), ('2021-2023', s, e1), ('2024-2026', s2, e)]
costs = [0.0025, 0.005, 0.01]
modes = ['ORIG', 'EN_CLOSE', 'EN_OPEN']
res = {}
for wname, ws, we in windows:
    n_inst = int(sum(len(v) for t, v in strat_cands.items() if ws <= t < we))
    n_days = int(sum(1 for t in strat_cands if ws <= t < we))
    for cost in costs:
        pick_stats = []
        for mode in modes:
            terms, ntrs, dds, wts, nw = [], [], [], [], 0
            for sd in range(30):
                f, n, dd, wt, nw, picked = run(sd, strat_cands, cost, ws, we, mode)
                if mode == 'ORIG' and cost == 0.005:
                    xi = np.array([Cf[tt, ii]/O[tt, ii]-1 for tt, ii in picked])
                    pick_stats.append((len(picked), xi.mean(), np.log1p(xi).mean()))
                terms.append(f); ntrs.append(n); dds.append(dd); wts.append(wt)
            terms, dds, wts = np.array(terms), np.array(dds), np.array(wts)
            res[(mode, wname, cost)] = dict(terms=terms, dd=np.median(dds), wt=np.median(wts),
                                            ntr=np.median(ntrs))
            print(f"ROW {mode} {wname} cost={cost*100:.2f}% cand={n_inst} entry_days={n_days} "
                  f"term_med={np.median(terms):.4f} term_p10={np.percentile(terms,10):.4f} term_p90={np.percentile(terms,90):.4f} "
                  f"term_min={terms.min():.4f} term_max={terms.max():.4f} "
                  f"maxDD_med={np.median(dds):.4f} weekly_t_med={np.median(wts):+.4f} n_weeks={nw} trades_med={np.median(ntrs):.0f}")
        if pick_stats:
            ps = np.array(pick_stats)
            print(f"PICKED {wname} picks_med={np.median(ps[:,0]):.0f} intra_en_open_to_close_mean_med={np.median(ps[:,1]):+.4%} "
                  f"intra_logmean_med={np.median(ps[:,2]):+.4%} (30种子入选交易, 三格同选)")
        # 差: EN_OPEN-EN_CLOSE (同候选同种子抽选, 配对) 与 EN_CLOSE-ORIG 对账
        oc, oo, og = res[('EN_CLOSE', wname, cost)], res[('EN_OPEN', wname, cost)], res[('ORIG', wname, cost)]
        paired_ratio = oo['terms']/oc['terms']; paired_diff = oo['terms']-oc['terms']
        print(f"DIFF {wname} cost={cost*100:.2f}% open_minus_close_term_med={np.median(oo['terms'])-np.median(oc['terms']):+.4f} "
              f"term_ratio_med={np.median(oo['terms'])/np.median(oc['terms']):.4f} "
              f"paired_ratio_med={np.median(paired_ratio):.4f} paired_ratio_p10={np.percentile(paired_ratio,10):.4f} paired_ratio_p90={np.percentile(paired_ratio,90):.4f} "
              f"paired_diff_med={np.median(paired_diff):+.4f} share_seeds_open_gt_close={np.mean(oo['terms'] > oc['terms']):.4f} "
              f"maxDD_diff={oo['dd']-oc['dd']:+.4f} weekly_t_diff={oo['wt']-oc['wt']:+.4f} "
              f"close_minus_orig_term_med={np.median(oc['terms'])-np.median(og['terms']):+.4f} trades_open={oo['ntr']:.0f} trades_close={oc['ntr']:.0f}")

anchor = float(np.median(res[('ORIG', 'FULL', 0.005)]['terms']))
print(f"ANCHOR orig_full_cost0.5 term_med={anchor:.4f} target=2.7307 diff={anchor-2.7307:+.4f}")
assert abs(anchor - 2.7307) < 0.0001, "62 replica failed, stop"
print(f"O_FALLBACK en_open_entry_px_fallback_to_close_count={o_fallback[0]} (all windows/costs/seeds runs)")
print("NOTE 三格同候选表同种子抽选同退出, 差=纯入场价效应; ORIG与EN_CLOSE同为P[en]应逐位同")
print("NOTE 开盘格含假设: 封死票假装开盘买进(只计数不剔除)+候选复核用en收盘信息(elig/luS), 非开盘时点可实时执行规则; 只判定不选优不据此改入场时点")
print("NOTE 成本=往返成本退出时一次性扣(62冻结口径), 非单边; 期末未平仓按收盘盯市不扣卖出成本; 子段终值各自从1起算")
print("NOTE 未核实: 面板O/C复权口径差与除权日gap/Popen失真; 粗复权(P=|R|>25%置0累乘)与精确复权差; 开盘竞价真实可成交价/排队/冲击滑点未核实, O为日线开盘价代理; 封死为日线代理(竞价封单/盘中开板后可买性未核实); 退市末段损失沿62引擎未单独核实")
print("NOTE 未跑五线/奇偶分半(本项为执行价测算非新候选申报); 即使某格好看也不报过线")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
