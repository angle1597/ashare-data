#!/usr/bin/env python3
"""5342 滑点/成本0.25/0.5/1%敏感性汇总: 已交付策略三档成本终值中位对照.
只汇总审计, formal_pass=0, 不改冻结/不立过滤/不报过线候选.
三主线同引擎复算(选股/进出时点不随成本变, 成本=往返比例加性扣除):
 62冷门burst-day: 冻结3071/5017/5194引擎逐字(8槽等权/T+1收盘买/持10日/爆发日不进槽,
   cap槽*=(1+r-cost), r=截尾收益累积比), 30种子0-29.
 548季报epsTTM负转正x低位冷票 / 632中标后31-365日增持x低位冷票:
   冻结548/632脚本定义(5268逐字复用腿生成), 单只1万整手顺序不重叠,
   篮子因子=1+f*(r-cost), f=整手投入比, r=出场收盘/入场开盘-1, 30种子0-29.
附: R2公告窄口A/B(5266已交付, 已淘汰)三档成本@入场滑点0, 从5266 output.txt解析打印.
锚assert: 62@0.5%=2.7307/trades_med911/burst42; 548可买153/@0.5%=1.9259/@1%=1.6865;
 632可买35/@0.5%=1.5274/@1%=1.3511. 任一锚不过即停.
依赖本地缓存 cache_full5_v2.npz + bs_aligned_v2.npz + fin_bs.csv.gz + 公告分类CSV + 5266 output.txt
"""
import os, bisect, datetime as _dt, glob, re
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
ANN = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified")
COSTS = [0.0025, 0.005, 0.01]
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30 costs=0.25/0.5/1% round-trip additive")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
s = days.index("2021-01-04"); e = days.index("2026-11-30")
jdx = np.arange(N); yrs = np.array([int(x[:4]) for x in days])
code_idx = {}
for i, sym in enumerate(syms): code_idx.setdefault(sym[-6:], i)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out

# ---------- 62 burst-day (5194引擎逐字, 仅三档成本) ----------
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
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
P = np.cumprod(1+Rc, axis=0)
def run62(start="2021-01-04", end="2026-11-30"):
    ss = days.index(next(x for x in days if x >= start)); ee = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T; burst = 0
    for t in range(ss, ee):
        if int(mask[t-1].sum()) > 20: burst += 1; continue
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    fin = np.zeros((30, 3)); mdd = np.zeros((30, 3)); ntr = np.zeros(30)
    for k in range(30):
        rng = np.random.default_rng(k); cap = np.full((8, 3), 1/8)
        hold = [-1]*8; ent = [0]*8; exd = [0]*8; eq = np.zeros((ee-ss+1, 3)); ntl = 0
        for t in range(ss, ee+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == ee):
                    r = P[t, i]/P[ent[j], i] - 1; cap[j] *= (1 + r - np.array(COSTS)); hold[j] = -1; ntl += 1
            if t < ee and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t + 10
            v = cap.copy()
            for j in range(8):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-ss] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk - 1).min(0); ntr[k] = ntl
    return fin, mdd, ntr, burst, ee-ss
def show62(tag, o):
    fin, mdd, ntr, burst, sig = o
    print(f"[62 {tag}] burst_days={burst}/{sig} trades_med={np.median(ntr):.0f}")
    for ci, c in enumerate(COSTS):
        f = fin[:, ci]
        print(f"  cost{c*100:.2f}% med={np.median(f):.4f} p10={np.percentile(f,10):.4f} "
              f"p90={np.percentile(f,90):.4f} mdd_med={np.median(mdd[:,ci]):.4f}")
    return [float(np.median(fin[:, ci])) for ci in range(3)]
med62 = show62("FULL", run62())
assert abs(med62[1] - 2.7307) < 5e-4 and abs(med62[0] - 3.5975) < 5e-4 and abs(med62[2] - 1.5725) < 5e-4, med62
print(f"ANCHOR 62 med 0.25/0.5/1% = {med62[0]:.4f}/{med62[1]:.4f}/{med62[2]:.4f} (5194: 3.5975/2.7307/1.5725)")
show62("SEG2021-23", run62(end="2023-12-29"))
show62("SEG2024-26", run62(start="2024-01-02"))
for y in range(2021, 2027):
    fin, *_ = run62(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    print(f"[62 YEAR {y}] " + " ".join(f"cost{c*100:.2f}% med={np.median(fin[:,ci]):.4f}" for ci, c in enumerate(COSTS)))

# ---------- 548/632 共用 build (5268逐字) + 篮子三档 ----------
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
def basket(label, by):
    """30种子顺序不重叠取腿(与成本无关), 三档成本篮子终值/分段/逐年/回撤."""
    runs = []
    for seed in range(30):
        rng = np.random.default_rng(seed); free = -1; taken = []
        for t in sorted(by):
            if t <= free: continue
            en, ex, i = by[t][int(rng.integers(len(by[t])))]
            o = O[en, i]; sh = int(10000//(o*100))*100
            taken.append(dict(en=en, ex=ex, i=i, f=sh*o/10000.0, r=C[ex, i]/o - 1, yr=int(yrs[en])))
            free = ex
        runs.append(taken)
    meds = []
    print(f"[{label}] buyable={sum(len(v) for v in by.values())} days={len(by)} "
          f"taken_med={np.median([len(r) for r in runs]):.0f} hold0={sum(1 for r in runs for x in r if x['ex']==x['en'])}")
    for c in COSTS:
        terms, mdds = [], []
        for taken in runs:
            eq = np.cumprod([1 + x['f']*(x['r'] - c) for x in taken]) if taken else np.array([1.0])
            eq = np.concatenate([[1.0], eq]); terms.append(eq[-1])
            mdds.append(float((eq/np.maximum.accumulate(eq) - 1).min()))
        terms = np.array(terms); meds.append(float(np.median(terms)))
        def seg(pred):
            vals = []
            for taken in runs:
                fac = [1 + x['f']*(x['r'] - c) for x in taken if pred(x['yr'])]
                vals.append(float(np.prod(fac)) if fac else np.nan)
            return float(np.nanmedian(vals))
        print(f"  cost{c*100:.2f}% med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} "
              f"p90={np.percentile(terms,90):.4f} mdd_med={np.median(mdds):.4f} "
              f"seg21-23={seg(lambda y: y<=2023):.4f} seg24-26={seg(lambda y: y>=2024):.4f}")
        if c == 0.005:
            print(f"  yearly@0.5% " + " ".join(f"{y}:{seg(lambda yy, y=y: yy==y):.4f}" for y in range(2021, 2027)))
    return meds

# 548
fin_df = pd.read_csv(f"{W}/data/fin_bs.csv.gz", dtype={'code': str})
fin_df = fin_df.dropna(subset=['epsTTM', 'pubDate', 'statDate'])
fin_df['statDate'] = pd.to_datetime(fin_df.statDate); fin_df['pubDate'] = pd.to_datetime(fin_df.pubDate)
fin_df = fin_df.sort_values(['code', 'statDate', 'pubDate']).drop_duplicates(subset=['code', 'statDate'], keep='first')
fin_df['eps_prev'] = fin_df.groupby('code').epsTTM.shift(1)
m548 = fin_df[(fin_df.statDate.dt.month.isin([3, 6, 9])) & (fin_df.epsTTM > 0) & (fin_df.eps_prev < 0)]
m548 = m548.sort_values('pubDate').drop_duplicates(subset=['code', 'statDate'], keep='first')
allr = pd.DataFrame({'code': m548.code.str[-6:], 'sd': m548.pubDate.dt.strftime('%Y-%m-%d')}).sort_values(['code', 'sd'])
keep, last = [], {}
for c_, sd in zip(allr.code, allr.sd):
    dd = _dt.date.fromisoformat(sd)
    if c_ not in last or (dd-last[c_]).days > 180: keep.append((c_, sd)); last[c_] = dd
inc = np.zeros((T, N), bool); n_map = 0
for code, sd in keep:
    bi = bisect.bisect_right(days, sd)
    if bi >= T or code not in code_idx: continue
    inc[bi, code_idx[code]] = True; n_map += 1
sig548 = inc.copy(); sig548[:s] = False; sig548[e+1:] = False
pos60C = np.full((T, N), np.nan)
for j0 in range(0, N, 512):
    w = sw(C[:, j0:j0+512], 60, axis=0)
    mn = np.nanmin(w, axis=2); mx = np.nanmax(w, axis=2)
    pos60C[59:, j0:j0+512] = np.where(mx > mn, (C[59:, j0:j0+512]-mn)/np.where(mx > mn, mx-mn, np.nan), np.nan)
lowcold = np.zeros((T, N), bool)
lowcold[61:] = (pos60C[60:-1] <= 0.40) & (Cf[60:-1]/Cf[40:-21] - 1 <= 0)
print(f"[548] funnel raw={len(allr)} dedup180={len(keep)} mapped={n_map} window={int(sig548.sum())} lowcold={int((sig548&lowcold).sum())}")
by548, sk548 = build(sig548 & lowcold)
print(f"[548] skips={sk548}")
assert sum(len(v) for v in by548.values()) == 153
med548 = basket("548 epsTTM负转正", by548)
assert abs(med548[1] - 1.9259) < 5e-4 and abs(med548[2] - 1.6865) < 5e-4, med548
print(f"ANCHOR 548 med 0.5/1% = {med548[1]:.4f}/{med548[2]:.4f} (冻结: 1.9259/1.6865); 0.25%为本项新算={med548[0]:.4f}")

# 632
rows = [pd.read_csv(f, usecols=['code', 'signal_date', 'category', 'stage', 'title'], dtype={'code': str})
        for f in sorted(glob.glob(f"{ANN}/ann_classified_20??.csv"))]
allr6 = pd.concat(rows, ignore_index=True)
allr6['code'] = allr6.code.astype(str).str.zfill(6); allr6['signal_date'] = allr6.signal_date.astype(str).str[:10]
prior = allr6[(allr6.category == 'contract') & (allr6.title.str.contains('中标', na=False))
              & (~allr6.title.str.contains('终止|取消|候选人|预中标|拟中标', na=False))]
pmap = {}
for c_, sd in zip(prior.code, prior.signal_date): pmap.setdefault(c_, []).append(_dt.date.fromisoformat(sd))
trig = allr6[(allr6.category == 'increase') & (allr6.stage == 'plan')
             & (~allr6.title.str.contains('终止|取消', na=False))] \
       .sort_values(['code', 'signal_date']).drop_duplicates(['code', 'signal_date'])
seq = [(r.code, r.signal_date) for r in trig.itertuples()
       if any(31 <= (_dt.date.fromisoformat(r.signal_date)-d0).days <= 365 for d0 in pmap.get(r.code, []))]
keep6, last = [], {}
for c_, sd in seq:
    dd = _dt.date.fromisoformat(sd)
    if c_ not in last or (dd-last[c_]).days > 180: keep6.append((c_, sd)); last[c_] = dd
day_idx = {x: i for i, x in enumerate(days)}
inc6 = np.zeros((T, N), bool); n_before = 0
for code, sd in keep6:
    if sd not in day_idx or code not in code_idx: continue
    t, i = day_idx[sd], code_idx[code]
    if t < 61 or not (np.isfinite(pos60[t-1, i]) and pos60[t-1, i] <= 0.40 and Cf[t-1, i]/Cf[t-21, i] - 1 <= 0): continue
    n_before += 1; inc6[t, i] = True
sig632 = inc6.copy(); sig632[:s] = False; sig632[e+1:] = False
print(f"[632] funnel inc_plan={len(trig)} sequence={len(seq)} dedup180={len(keep6)} lowcold={n_before} window={int(sig632.sum())}")
by632, sk632 = build(sig632)
print(f"[632] skips={sk632}")
assert sum(len(v) for v in by632.values()) == 35
med632 = basket("632 中标后增持", by632)
assert abs(med632[1] - 1.5274) < 5e-4 and abs(med632[2] - 1.3511) < 5e-4, med632
print(f"ANCHOR 632 med 0.5/1% = {med632[1]:.4f}/{med632[2]:.4f} (冻结: 1.5274/1.3511); 0.25%为本项新算={med632[0]:.4f}")

# ---------- 汇总对照 + 衰减 ----------
print("\nSUMMARY terminal_median cost0.25/0.5/1% (round-trip additive, selection/entry/exit frozen)")
for lab, meds, n_note in (("62 burst-day 8槽持10日", med62, "trades_med911/种子"),
                          ("548 epsTTM负转正 单只持5日", med548, "buyable153"),
                          ("632 中标后增持 单只持5日", med632, "buyable35")):
    print(f"  {lab} [{n_note}] {meds[0]:.4f} / {meds[1]:.4f} / {meds[2]:.4f} | "
          f"0.25->0.5 {(meds[1]/meds[0]-1)*100:+.2f}% 0.5->1 {(meds[2]/meds[1]-1)*100:+.2f}% "
          f"0.25->1 {(meds[2]/meds[0]-1)*100:+.2f}% | @1%仍>1.44={meds[2]>1.44}")
# 附: R2公告窄口(5266已交付/已淘汰) 解析其output.txt滑点0行
p5266 = os.path.expanduser("~/workspace/5266_task/output.txt")
txt = open(p5266).read()
for cat in ("ctrl_change", "earn_up"):
    blk = txt.split(f"== {cat} ==")[1]
    vals = []
    for cost in ("0.25", "0.50", "1.00"):
        m = re.search(rf"^{cost} 0\.0 \| ([\d.]+)", blk, re.M)
        vals.append(float(m.group(1)))
    print(f"  R2-{cat} (5266, slip0, 已淘汰) {vals[0]:.4f} / {vals[1]:.4f} / {vals[2]:.4f} | "
          f"0.25->1 {(vals[2]/vals[0]-1)*100:+.2f}%")
print("NOTE cost here = round-trip additive deduction per trade (f*(r-cost) or slot (1+r-cost)); "
      "extra entry/exit slippage beyond cost = 未核实 (62另见5194额外滑点档, R2另见5266滑点档); "
      "三主线纸面HOLD 0/30, 真实滑点无样本")
print("trials: 新增策略格0 (三主线x三档为冻结定义成本敏感性复算, 548/632的0.25%档为新算诊断不升格); 全局累计未核实")
formal_pass = 0
assert formal_pass == 0
print("formal_pass=0 (只汇总审计; 不改冻结/不报过线候选)")
print("DONE 5342")
