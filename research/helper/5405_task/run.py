#!/usr/bin/env python3
"""5405 资金容量估算: 62/548/632候选入场日, 单票仓位=总资金/槽位 <= 入场日成交额5%.
槽位: 62冻结8槽; 548/632冻结篮子=单槽顺序全仓(CAP=1万, 持仓期不新开, 原脚本basket()),
另报8槽等分敏感性(非冻结). 62另报候选实例层敏感性.
成交额: bs_aligned_v2 amt(元,实额); 缺失/<=0回退 C*V*100(V为手)并计数明说代理.
cache_full5_9y.npz无amt/isST字段, 无法复现冻结入场, 故用同宇宙v2+bs(至2026-12-08);
入场窗<=2026-11-30, 不触2026-12-09后amount缺口. 只审计, formal_pass=0.
复跑: python3 ~/workspace/5405_task/run.py
"""
import bisect, datetime as dt, glob
from pathlib import Path
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
W = Path.home() / "workspace"; DATA = W / "18w-work/data"
ANN = W / "goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified"
d = np.load(DATA / "cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
ISST = bs['isST'].astype(float); BS_AMT = bs['amt'].astype(float); T, N = C.shape
print(f"DATA panel_v2 T={T} N={N} {days[0]}..{days[-1]} amt_field=bs.amt(yuan) fallback=C*V*100(proxy)")
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
nhist = np.cumsum(traded, 0); P = np.cumprod(1+Rc, axis=0)
code_idx = {}
for i, s in enumerate(syms): code_idx.setdefault(s[-6:], i)
day_idx = {x: i for i, x in enumerate(days)}
s = days.index('2021-01-04'); e = days.index('2026-11-30')

def amt_at(t, i):
    a = BS_AMT[t, i]
    if np.isfinite(a) and a > 0: return float(a), 0
    return float(Cf[t, i]*np.nan_to_num(V[t, i])*100.0), 1

def capacity(label, events, slots):
    """events=[(entry_t, stock_i)]; 报成交额分布/中位容量(总资金)/三档可成交比例."""
    amts, nproxy = [], 0
    for t, i in events:
        a, p = amt_at(t, i); amts.append(a); nproxy += p
    amts = np.array(amts); cap_total = slots*0.05*amts  # 总资金上限/事件
    print(f"EVENTS {label} n={len(events)} entry_days={len(set(t for t,_ in events))} "
          f"range={days[min(t for t,_ in events)]}..{days[max(t for t,_ in events)]} amt_proxy_fallback={nproxy}")
    print(f"AMT_WAN {label} p10={np.percentile(amts,10)/1e4:.1f} med={np.median(amts)/1e4:.1f} "
          f"p90={np.percentile(amts,90)/1e4:.1f} min={amts.min()/1e4:.1f}")
    print(f"CAP_TOTAL_WAN {label} slots={slots} p10={np.percentile(cap_total,10)/1e4:.1f} "
          f"med={np.median(cap_total)/1e4:.1f} p90={np.percentile(cap_total,90)/1e4:.1f}")
    for tot_wan in (100, 500, 1000):
        ok = tot_wan*1e4/slots <= 0.05*amts
        print(f"TRADABLE {label} slots={slots} total_wan={tot_wan} per_stock_wan={tot_wan/slots:.1f} "
              f"share={ok.mean():.4f} ok={int(ok.sum())}/{len(ok)}")
    # 逐年中位成交额(万)
    yrs = {}
    for (t, _), a in zip(events, amts): yrs.setdefault(days[t][:4], []).append(a/1e4)
    print(f"AMT_MED_WAN_BY_YEAR {label} " + " ".join(f"{y}:{np.median(v):.0f}(n{len(v)})" for y, v in sorted(yrs.items())))
    return amts

# ---------- 62: 冻结引擎(4103/4136逐字口径), 8槽, 爆发日>20不进槽 ----------
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan)
import warnings
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
elig62 = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig62[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); Pp[t, ii] = (o+0.5)/len(ii)
    return Pp
mask = elig62 & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
cand_v = {}
for t in range(s, e):
    if int(mask[t-1].sum()) > 20: continue
    ii = np.where(mask[t-1] & traded[t] & elig62[t] & ~luS[t])[0]
    if len(ii): cand_v[t] = ii
cand62 = [(t, int(j)) for t in sorted(cand_v) for j in cand_v[t]]
def run62(seed, cost=0.005):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); entries = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                cap[j] *= (1 + P[t, i]/P[ent[j], i]-1-cost); hold[j] = -1
        if t < e and t in cand_v:
            free = [j for j in range(K) if hold[j] < 0]; held = set(h for h in hold if h >= 0)
            cl = [i for i in cand_v[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; entries.append((t, int(i)))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq[-1], entries
terms, pooled = [], []
for sd in range(30):
    term, entries = run62(sd); terms.append(term); pooled += entries
print(f"REPLICA62 median_term={np.median(terms):.4f} target=2.7307 pooled={len(pooled)}")
assert abs(np.median(terms)-2.7307) < 0.00005, "62 replica failed, stop"
uniq62 = sorted(set(pooled))
print(f"FUNNEL62 candidate_instances={len(cand62)} trades_unique={len(uniq62)} trades_pooled={len(pooled)}")
capacity("62_trades_unique", uniq62, 8)
capacity("62_candidates_sens", cand62, 8)

# ---------- 通用: 低位冷票 pos60 + 可买过滤(548/632原脚本口径) ----------
def pos60_of(Cx):
    pos = np.full((T, N), np.nan)
    for j0 in range(0, N, 512):
        w = sw(Cx[:, j0:j0+512], 60, axis=0)
        mn = np.nanmin(w, axis=2); mx = np.nanmax(w, axis=2)
        pos[59:, j0:j0+512] = np.where(mx > mn, (Cx[59:, j0:j0+512]-mn)/np.where(mx > mn, mx-mn, np.nan), np.nan)
    return pos
_sell = np.isfinite(C) & (R > -0.095); jdx = np.arange(N)
_next = np.full((T, N), T-1, dtype=np.int32); _nxt = np.full(N, T-1, dtype=np.int32)
for _t in range(T-1, -1, -1):
    _nxt = np.where(_sell[_t], _t, _nxt); _next[_t] = _nxt
def buyable(sig, hold=5):
    ev = []
    for t in range(s, e+1):
        if not sig[t].any() or t+hold-1 >= T: continue
        ex_tgt = t+hold-1
        ex_all = np.minimum(_next[np.minimum(ex_tgt, T-1), jdx], np.minimum(ex_tgt+60, T-1))
        ok = (ex_all < T) & np.isfinite(C[ex_all, jdx]) & (R[ex_all, jdx] > -0.095)
        for i in np.where(sig[t])[0]:
            o = O[t, i]
            if not np.isfinite(o) or o <= 0: continue
            if ISST[t, i] >= 0.5: continue
            if Cf[t-1, i] < 3: continue
            if o >= 1.095*Cf[t-1, i]: continue
            if int(10000//(o*100))*100 <= 0: continue
            if not ok[i]: continue
            ev.append((t, int(i)))
    return ev

# ---------- 548: 季报epsTTM负转正 x 低位冷票, 入场=pubDate后首交易日开盘 ----------
fin = pd.read_csv(DATA / "fin_bs.csv.gz", dtype={'code': str}).dropna(subset=['epsTTM', 'pubDate', 'statDate'])
fin['statDate'] = pd.to_datetime(fin.statDate); fin['pubDate'] = pd.to_datetime(fin.pubDate)
fin = fin.sort_values(['code', 'statDate', 'pubDate']).drop_duplicates(subset=['code', 'statDate'], keep='first')
fin['eps_prev'] = fin.groupby('code').epsTTM.shift(1)
m = fin[(fin.statDate.dt.month.isin([3, 6, 9])) & (fin.epsTTM > 0) & (fin.eps_prev < 0)]
m = m.sort_values('pubDate').drop_duplicates(subset=['code', 'statDate'], keep='first')
allr = sorted(zip(m.code.str[-6:], m.pubDate.dt.strftime('%Y-%m-%d')), key=lambda x: (x[0], x[1]))
keep, last = [], {}
for c, sd_ in allr:
    dd = dt.date.fromisoformat(sd_)
    if c not in last or (dd-last[c]).days > 180: keep.append((c, sd_)); last[c] = dd
inc = np.zeros((T, N), bool)
for code, sd_ in keep:
    bi = bisect.bisect_right(days, sd_)
    if bi < T and code in code_idx: inc[bi, code_idx[code]] = True
pos60 = pos60_of(C)
lowcold = np.zeros((T, N), bool); lowcold[61:] = (pos60[60:-1] <= 0.40) & (Cf[60:-1]/Cf[40:-21]-1 <= 0)
sig548 = inc & lowcold; sig548[:s] = False; sig548[e+1:] = False
ev548 = buyable(sig548)
print(f"FUNNEL548 signal={int(sig548.sum())} buyable={len(ev548)} target=153")
assert len(ev548) == 153, "548 buyable != 153, stop"
capacity("548_buyable", ev548, 1)
capacity("548_buyable_sens8", ev548, 8)

# ---------- 632: 中标后31-365日增持plan x 低位冷票, 入场=signal_date开盘 ----------
rows = [pd.read_csv(f, usecols=['code', 'signal_date', 'category', 'stage', 'title'], dtype={'code': str})
        for f in sorted(glob.glob(str(ANN / "ann_classified_20??.csv")))]
allr2 = pd.concat(rows, ignore_index=True)
allr2['code'] = allr2.code.astype(str).str.zfill(6); allr2['signal_date'] = allr2.signal_date.astype(str).str[:10]
prior = allr2[(allr2.category == 'contract') & allr2.title.str.contains('中标', na=False)
              & ~allr2.title.str.contains('终止|取消|候选人|预中标|拟中标', na=False)]
pmap = {}
for c, sd_ in zip(prior.code, prior.signal_date): pmap.setdefault(c, []).append(dt.date.fromisoformat(sd_))
trig = allr2[(allr2.category == 'increase') & (allr2.stage == 'plan')
             & ~allr2.title.str.contains('终止|取消', na=False)].sort_values(['code', 'signal_date']).drop_duplicates(['code', 'signal_date'])
seq = [(r.code, r.signal_date) for r in trig.itertuples()
       if any(31 <= (dt.date.fromisoformat(r.signal_date)-d0).days <= 365 for d0 in pmap.get(r.code, []))]
keep, last = [], {}
for c, sd_ in seq:
    dd = dt.date.fromisoformat(sd_)
    if c not in last or (dd-last[c]).days > 180: keep.append((c, sd_)); last[c] = dd
pos60f = pos60_of(Cf)
inc = np.zeros((T, N), bool)
for code, sd_ in keep:
    if sd_ not in day_idx or code not in code_idx: continue
    t, i = day_idx[sd_], code_idx[code]
    if t < 61 or not (np.isfinite(pos60f[t-1, i]) and pos60f[t-1, i] <= 0.40 and Cf[t-1, i]/Cf[t-21, i]-1 <= 0): continue
    inc[t, i] = True
sig632 = inc; sig632[:s] = False; sig632[e+1:] = False
ev632 = buyable(sig632)
print(f"FUNNEL632 signal={int(sig632.sum())} buyable={len(ev632)} target=35")
assert len(ev632) == 35, "632 buyable != 35, stop"
capacity("632_buyable", ev632, 1)
capacity("632_buyable_sens8", ev632, 8)
print("NOTE capacity=entry-day amount only; exit-day/execution impact unverified; 5% is task-given cap, not measured slippage")
print("formal_pass=0")
