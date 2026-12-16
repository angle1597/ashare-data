#!/usr/bin/env python3
"""5345 资金容量估算: 按候选日成交额的1%/5%上限估算可容纳资金(5268冻结口径扩两档).
三条=62冷门burst-day(冻结3071/5017/5194: 8槽等权/持10日/T+1收盘买/候选>20爆发日不进槽)
     +548季报epsTTM负转正x低位冷票(冻结548脚本: pubDate后首交易日开盘买/持5日/单只顺序)
     +632中标后31-365日增持计划x低位冷票(冻结632脚本: 信号日开盘买/持5日/单只顺序).
只复用冻结定义逐字复算入场/出场腿,不新造过滤、不调参、不跑五线判定,formal_pass=0,纸面HOLD 0/30.
容量定义(沿5268,本项扩档): 单票可容纳 = r x min(入场日成交额, 出场日成交额), r in {1%,5%},
成交额=bs_aligned_v2.amt(元;校验 amt/(C*V) 中位~100,V为手). 入场日单边口径并列打印.
组合口径: 62每槽=组合1/8,组合容量=8x单槽容量(典型=8x中位槽;保守=8槽满仓日 8x当日最小槽);
548/632单只满仓顺序,组合容量=单票容量. 5%档由同一min成交额逐腿实算并断言=5x1%档(线性恒等,非新假设);5%参与的冲击/排队未核实,只记录算术事实.
样本: 62=30种子实际进槽腿池化(随机抽样分布); 548/632=全部可买事件(153/35对账锚),
另附30种子实际顺序取腿池化作对照. amt缺失/<=0腿只计数剔出容量分布,不改策略.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz + fin_bs.csv.gz
     + goals/goal-4/hidden_files/.../04-ann/classified/ann_classified_20??.csv (632同源)
"""
import os, bisect, datetime as _dt, glob
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
ANN = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT = bs["amt"].astype(float)  # 成交额,元
T, N = C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
# amt单位校验: V为手, amt/(C*V)应~100
_m = np.isfinite(C) & np.isfinite(AMT) & (V > 0) & (AMT > 0)
_ratio = AMT[_m] / (C[_m] * V[_m])
print(f"AMT_CHECK amt/(C*V) p25/med/p75={np.percentile(_ratio,25):.2f}/{np.median(_ratio):.2f}/"
      f"{np.percentile(_ratio,75):.2f} n={int(_m.sum())} -> amt=元,V=手")
assert 95 < np.median(_ratio) < 105

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
s = days.index("2021-01-04"); e = days.index("2026-11-30")
jdx = np.arange(N); yrs = np.array([int(x[:4]) for x in days])
code_idx = {}
for i, sym in enumerate(syms): code_idx.setdefault(sym[-6:], i)

def cap_stats(label, legs, slot_frac=1.0):
    """legs=[(en,ex,i)]; 打印漏斗+容量分布(万元). slot_frac=单槽占组合比."""
    en_amt = np.array([AMT[a, i] for a, b, i in legs], float)
    ex_amt = np.array([AMT[b, i] for a, b, i in legs], float)
    ok = np.isfinite(en_amt) & np.isfinite(ex_amt) & (en_amt > 0) & (ex_amt > 0)
    base = np.minimum(en_amt[ok], ex_amt[ok])             # min(入场,出场)成交额,元
    approx = np.array([100*min(Cf[a, i]*V[a, i], Cf[b, i]*V[b, i])
                       for (a, b, i), k in zip(legs, ok) if k], float)
    approx = approx[np.isfinite(approx) & (approx > 0)]
    q = lambda a, p: float(np.percentile(a, p)) / 1e4     # 万元
    print(f"[{label}] funnel legs={len(legs)} amt_ok={int(ok.sum())} amt_missing={int((~ok).sum())}")
    print(f"  amt_min_wan med={np.median(base)/1e4:.1f} "
          f"exit_amt_lt_entry_frac={float(np.mean(ex_amt[ok]<en_amt[ok])):.3f}")
    caps = {}
    for r in (0.01, 0.05):
        cap = r * base; cap_en = r * en_amt[ok]; cap_apx = r * approx
        caps[r] = cap
        print(f"  rate={r*100:g}% cap_single_wan p10={q(cap,10):.2f} p25={q(cap,25):.2f} med={q(cap,50):.2f} "
              f"p75={q(cap,75):.2f} p90={q(cap,90):.2f} mean={cap.mean()/1e4:.2f} min={cap.min()/1e4:.2f}")
        print(f"  rate={r*100:g}% cap_entry_only_wan p10={q(cap_en,10):.2f} p25={q(cap_en,25):.2f} med={q(cap_en,50):.2f}")
        print(f"  rate={r*100:g}% cap_crosscheck_CxVx100_wan med={q(cap_apx,50):.2f} p25={q(cap_apx,25):.2f} (近似口径对照)")
        if slot_frac < 1:
            print(f"  rate={r*100:g}% portfolio_wan(=cap/{slot_frac:g}) p10={q(cap,10)/slot_frac:.2f} "
                  f"p25={q(cap,25)/slot_frac:.2f} med_typical={q(cap,50)/slot_frac:.2f}")
        yr = np.array([yrs[a] for (a, b, i), k in zip(legs, ok) if k])
        print(f"  rate={r*100:g}% yearly_med_cap_wan " + " ".join(
            f"{y}:{np.median(cap[yr==y])/1e4:.2f}(n={int((yr==y).sum())})"
            for y in range(2021, 2027) if (yr == y).any()))
    assert np.allclose(caps[0.05], 5*caps[0.01]), "5%档 != 5x1%档"
    print(f"  scale_check med_5pct/med_1pct={np.median(caps[0.05])/np.median(caps[0.01]):.4f}")
    return caps[0.01]

# ---------------- 62 冷门 burst-day (5194 引擎逐字, 只记录腿) ----------------
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMTp = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMTp, 20)/20  # 分位口径沿冻结(单位不影响分位)
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20] - 1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
cands = [None]*T; burst = 0; cand_tot = 0
for t in range(s, e):
    if int(mask[t-1].sum()) > 20: burst += 1; continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    cand_tot += len(idx)
    if len(idx): cands[t] = idx
print(f"[62] funnel signal_days={e-s} burst_days={burst} buyable_cand_legs={cand_tot} "
      f"elig_med_day={int(np.median(elig[s:e].sum(1)))}")
legs62 = []; full8_min = []; ntr = []
for k in range(30):
    rng = np.random.default_rng(k); hold = [-1]*8; ent = [0]*8; exd = [0]*8; ntl = 0
    for t in range(s, e+1):
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                legs62.append((ent[j], t, i)); hold[j] = -1; ntl += 1
        if t < e and cands[t] is not None:
            free = [j for j in range(8) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [i for i in cands[t] if i not in held]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t + 10
        if all(h >= 0 for h in hold):  # 8槽满仓日: 当日组合容量=8x最小槽容量(用各腿全程min口径)
            caps = []
            for j in range(8):
                i = hold[j]; ex = min(exd[j], e)
                a = [AMT[ent[j], i], AMT[ex, i]]
                if all(np.isfinite(a)) and min(a) > 0: caps.append(0.01*min(a))
            if len(caps) == 8: full8_min.append(8*min(caps))
    ntr.append(ntl)
print(f"[62] slot_sim seeds=30 trades_med={np.median(ntr):.0f} pooled_legs={len(legs62)}")
assert np.median(ntr) == 911, "62 replica trades_med != 911 (5194 anchor)"
cap62 = cap_stats("62 burst-day 8槽", legs62, slot_frac=1/8)
f8 = np.array(full8_min)  # 1%档; 5%档逐日=5x(同一min成交额)
for r, mult in ((0.01, 1), (0.05, 5)):
    g = mult * f8
    print(f"[62] rate={r*100:g}% portfolio_full8days_wan n_dayseeds={len(g)} p10={np.percentile(g,10)/1e4:.2f} "
          f"p25={np.percentile(g,25)/1e4:.2f} med={np.median(g)/1e4:.2f} (8x当日最小槽,保守绑定口径)")

# ---------------- 548 / 632 共用: pos60低位冷票 + defer + build(冻结逐字) ----------------
pos60 = np.full((T, N), np.nan)
for j0 in range(0, N, 512):
    w = sw(Cf[:, j0:j0+512], 60, axis=0)
    mn = np.nanmin(w, axis=2); mx = np.nanmax(w, axis=2)
    pos60[59:, j0:j0+512] = np.where(mx > mn, (Cf[59:, j0:j0+512]-mn)/np.where(mx > mn, mx-mn, np.nan), np.nan)
_sell = np.isfinite(C) & (R > -0.095)
_next = np.full((T, N), T-1, dtype=np.int32); _nxt = np.full(N, T-1, dtype=np.int32)
for _t in range(T-1, -1, -1):
    _nxt = np.where(_sell[_t], _t, _nxt); _next[_t] = _nxt
def defer(ex):
    ex = np.minimum(_next[np.minimum(ex, T-1), jdx], np.minimum(ex+60, T-1))
    return ex, (ex < T) & np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)
def build(sig, hold=5):
    by = {}; sk = dict(no_open=0, st_en=0, sealed=0, lot0=0, exit_void=0, lowprice=0)
    for t in [t for t in range(s, e+1) if sig[t].any()]:
        ex_tgt = t + hold - 1
        if ex_tgt >= T: continue
        ex_all, ok = defer(np.full(N, ex_tgt, dtype=np.int32)); lst = []
        for i in np.where(sig[t])[0]:
            o = O[t, i]
            if not np.isfinite(o) or o <= 0: sk['no_open'] += 1; continue
            if ISST[t, i]: sk['st_en'] += 1; continue
            if Cf[t-1, i] < 3: sk['lowprice'] += 1; continue
            if o >= 1.095*Cf[t-1, i]: sk['sealed'] += 1; continue
            if int(10000//(o*100))*100 <= 0: sk['lot0'] += 1; continue
            if not ok[i]: sk['exit_void'] += 1; continue
            lst.append((t, int(ex_all[i]), int(i)))
        if lst: by[t] = lst
    return by, sk
def taken_legs(by):
    """30种子单只顺序不重叠实际取腿池化(冻结basket力学)."""
    out = []
    for seed in range(30):
        rng = np.random.default_rng(seed); free = -1
        for t in sorted(by):
            if t <= free: continue
            tr = by[t][int(rng.integers(len(by[t])))]
            out.append(tr); free = tr[1]
    return out

# 548: fin_bs epsTTM负转正(3/6/9月) -> pubDate后首交易日开盘买
fin = pd.read_csv(f"{W}/data/fin_bs.csv.gz", dtype={'code': str})
fin = fin.dropna(subset=['epsTTM', 'pubDate', 'statDate'])
fin['statDate'] = pd.to_datetime(fin.statDate); fin['pubDate'] = pd.to_datetime(fin.pubDate)
fin = fin.sort_values(['code', 'statDate', 'pubDate']).drop_duplicates(subset=['code', 'statDate'], keep='first')
fin['eps_prev'] = fin.groupby('code').epsTTM.shift(1)
m548 = fin[(fin.statDate.dt.month.isin([3, 6, 9])) & (fin.epsTTM > 0) & (fin.eps_prev < 0)]
m548 = m548.sort_values('pubDate').drop_duplicates(subset=['code', 'statDate'], keep='first')
allr = pd.DataFrame({'code': m548.code.str[-6:], 'sd': m548.pubDate.dt.strftime('%Y-%m-%d')}) \
         .sort_values(['code', 'sd'])
keep, last = [], {}
for c, sd in zip(allr.code, allr.sd):
    dd = _dt.date.fromisoformat(sd)
    if c not in last or (dd-last[c]).days > 180: keep.append((c, sd)); last[c] = dd
inc = np.zeros((T, N), bool); n_map = 0
for code, sd in keep:
    bi = bisect.bisect_right(days, sd)
    if bi >= T or code not in code_idx: continue
    inc[bi, code_idx[code]] = True; n_map += 1
sig548 = inc.copy(); sig548[:s] = False; sig548[e+1:] = False
# 548冻结pos60用C(非Cf)算,逐字复刻原脚本(632用Cf版,见上)
pos60C = np.full((T, N), np.nan)
for j0 in range(0, N, 512):
    w = sw(C[:, j0:j0+512], 60, axis=0)
    mn = np.nanmin(w, axis=2); mx = np.nanmax(w, axis=2)
    pos60C[59:, j0:j0+512] = np.where(mx > mn, (C[59:, j0:j0+512]-mn)/np.where(mx > mn, mx-mn, np.nan), np.nan)
lowcold = np.zeros((T, N), bool)
lowcold[61:] = (pos60C[60:-1] <= 0.40) & (Cf[60:-1]/Cf[40:-21] - 1 <= 0)
print(f"[548] funnel raw={len(allr)} dedup180={len(keep)} mapped={n_map} "
      f"window={int(sig548.sum())} lowcold={int((sig548&lowcold).sum())}")
sig548 = sig548 & lowcold
by548, sk548 = build(sig548)
legs548 = [x for v in by548.values() for x in v]
print(f"[548] buyable={len(legs548)} days={len(by548)} skips={sk548}")
assert len(legs548) == 153, f"548 replica buyable={len(legs548)} != 153 anchor"
cap548 = cap_stats("548 epsTTM负转正 单只", legs548)
cap_stats("548 taken30seeds对照", taken_legs(by548))

# 632: 中标后31-365日内增持plan -> 信号日开盘买
rows = [pd.read_csv(f, usecols=['code', 'signal_date', 'category', 'stage', 'title'], dtype={'code': str})
        for f in sorted(glob.glob(f"{ANN}/ann_classified_20??.csv"))]
allr6 = pd.concat(rows, ignore_index=True)
allr6['code'] = allr6.code.astype(str).str.zfill(6); allr6['signal_date'] = allr6.signal_date.astype(str).str[:10]
prior = allr6[(allr6.category == 'contract') & (allr6.title.str.contains('中标', na=False))
              & (~allr6.title.str.contains('终止|取消|候选人|预中标|拟中标', na=False))]
pmap = {}
for c, sd in zip(prior.code, prior.signal_date): pmap.setdefault(c, []).append(_dt.date.fromisoformat(sd))
trig = allr6[(allr6.category == 'increase') & (allr6.stage == 'plan')
             & (~allr6.title.str.contains('终止|取消', na=False))] \
       .sort_values(['code', 'signal_date']).drop_duplicates(['code', 'signal_date'])
seq = [(r.code, r.signal_date) for r in trig.itertuples()
       if any(31 <= (_dt.date.fromisoformat(r.signal_date)-d0).days <= 365
              for d0 in pmap.get(r.code, []))]
keep6, last = [], {}
for c, sd in seq:
    dd = _dt.date.fromisoformat(sd)
    if c not in last or (dd-last[c]).days > 180: keep6.append((c, sd)); last[c] = dd
day_idx = {x: i for i, x in enumerate(days)}
inc6 = np.zeros((T, N), bool); n_before = 0
for code, sd in keep6:
    if sd not in day_idx or code not in code_idx: continue
    t, i = day_idx[sd], code_idx[code]
    if t < 61 or not (np.isfinite(pos60[t-1, i]) and pos60[t-1, i] <= 0.40
                      and Cf[t-1, i]/Cf[t-21, i] - 1 <= 0): continue
    n_before += 1; inc6[t, i] = True
sig632 = inc6.copy(); sig632[:s] = False; sig632[e+1:] = False
print(f"[632] funnel inc_plan={len(trig)} sequence={len(seq)} dedup180={len(keep6)} "
      f"lowcold={n_before} window={int(sig632.sum())}")
by632, sk632 = build(sig632)
legs632 = [x for v in by632.values() for x in v]
print(f"[632] buyable={len(legs632)} days={len(by632)} skips={sk632}")
assert len(legs632) == 35, f"632 replica buyable={len(legs632)} != 35 anchor"
cap632 = cap_stats("632 中标后增持 单只", legs632)
cap_stats("632 taken30seeds对照", taken_legs(by632))

# 纸面1万语境: 1万占中位单票容量的参与率 / 中位容量是1万的倍数
for lab, cap, stake in (("62单槽(组合1万->槽1250元)", cap62, 1250),
                        ("548单只1万", cap548, 10000), ("632单只1万", cap632, 10000)):
    print(f"[PAPER] {lab} med_cap_wan_1pct={np.median(cap)/1e4:.2f} med_cap_wan_5pct={5*np.median(cap)/1e4:.2f} "
          f"1pct_cap=stake x{np.median(cap)/stake:.1f} 5pct_cap=stake x{5*np.median(cap)/stake:.1f}; "
          f"stake_participation_at_med_amt={stake/(np.median(cap)/0.01)*100:.4f}%")
print("NOTE capacity is arithmetic at 1%/5% participation on entry/exit-day amount; "
      "intraday/queue/impact at 1% and especially 5% = 未核实; paper HOLD 0/30 all three")
formal_pass = 0
assert formal_pass == 0
print("formal_pass=0 (只估容量;不改冻结/不立过滤/新增试验0,不报过线)")
