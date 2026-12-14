#!/usr/bin/env python3
"""2387 市值分组检验: 主线策略收益是否只靠微盘。

本地股本文件核查: 面板 cache_full5_v2 只有 O/C/H/L/V+days+syms,
bs_aligned_v2 只有 isST/amt/close_bs+days+syms, 无股本/市值字段。
但本地另有 ~/workspace/18w-work/data/fin_bs.csv.gz (BaoStock财务,
code/pubDate/statDate/.../totalShare/liqaShare), 故可做真市值:
市值 = totalShare(信号日及之前最近 pubDate 的披露值, point-in-time)
       * close_bs[信号日] (原始价)。流通市值 liqaShare 同法附报。
另有 ashare-data/research/data/cache_float.pkl (2356只单值快照, 无日期)
时点未核实, 不用。
同时按任务要求做代理分组 (明确不是市值): 20日均成交额 amt_raw
(AMTBS/100 的20日均, 2374写法) 与信号日原始价 close_bs。
分组: 每个信号日, 在当日主板 & traded & 非ST & 该指标有限>0 的
全主板横截面内按指标五分位 (Q1最小..Q5最大, (rank+0.5)/n 分箱),
逐笔按其信号日分位归组。冷门池信号日 s=t-1; W4 信号日 t-1=en-1。
逐笔口径:
 冷门池 canonical (2374 run.py): elig/mask/above[s]门/次日开盘可成交/
  8槽先入场后退出/持10日顺延/P截尾累乘价收益, seed0-29 全部逐笔汇总
  (同一信号可被多种子重复计入, 注明), 净收益=gross-0.5%往返成本。
 W4 (2380定义, 原格): t-1涨停且t-2未涨停, rp60[t-1]<=0.5, 主板/valid/
  非ST/Cf>=3, en开盘 O/Cf[t-1] in [0.96,0.97], en+1收盘卖顺延;
  主表=事件层全部信号逐笔 (净=C[ex]/O[en]-1-0.5%), 附报单只篮子
  seed0-29 成交逐笔汇总 (2380引擎: 1万100股整手两遍式lot0,
  逐笔净收益不含lot权重, lot f 另记)。
贡献占比 = 该分位 sum(净收益)/全部分位 sum(净收益) (等权逐笔口径,
非组合复利贡献; 分母为负/近零时占比失真, 同时报 sum 本身)。
区间 2021-01-04..2026-11-30。无参数搜索, 不称过线。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1, F2 = f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"
FFIN = f"{W}/data/fin_bs.csv.gz"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

for f in (F1, F2, FFIN):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
log(f"PANEL_KEYS cache={list(d.files)} bs={list(bs.files)} (无股本/市值字段)")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]}")

# ---------- 股本 PIT 对齐: totalShare/liqaShare, pubDate<=信号日最近披露 ----------
fin = pd.read_csv(FFIN, usecols=["code","pubDate","statDate","totalShare","liqaShare"])
fin["sym"] = fin.code.str.replace(".", "", regex=False)
log(f"FIN rows={len(fin)} codes={fin.code.nunique()} pubDate={fin.pubDate.min()}..{fin.pubDate.max()} "
    f"statDate={fin.statDate.min()}..{fin.statDate.max()} totalShare_null={fin.totalShare.isna().mean():.4f}")
sym_idx = {s: i for i, s in enumerate(syms)}
day_idx = {x: i for i, x in enumerate(days)}
fin = fin[fin.sym.isin(sym_idx)].copy()
log(f"FIN_IN_PANEL rows={len(fin)} codes={fin.sym.nunique()}/{N}")
# 每只股票: 按 pubDate 排序, 对每个交易日取 pubDate<=day 的最后一条
TS = np.full((T, N), np.nan); LQ = np.full((T, N), np.nan)
days_arr = np.array(days)
for sym, g in fin.groupby("sym"):
    i = sym_idx[sym]
    g = g.sort_values("pubDate")
    pos = np.searchsorted(g.pubDate.values, days_arr, side="right") - 1
    ok = pos >= 0
    TS[ok, i] = g.totalShare.values[pos[ok]]
    LQ[ok, i] = g.liqaShare.values[pos[ok]]
CAP = TS * RAW          # 总市值 (元), RAW=close_bs 原始价
CAPF = LQ * RAW         # 流通市值
CAPF = np.where(CAPF > 0, CAPF, np.nan)
cov = np.isfinite(CAP[s0:e0+1]) & main & traded[s0:e0+1] & ~ISST[s0:e0+1]
den = main & traded[s0:e0+1] & ~ISST[s0:e0+1]
log(f"CAP_COVERAGE window main&traded&nonST stockdays={int(den.sum())} with_cap={int(cov.sum())} "
    f"rate={cov.sum()/den.sum():.4f}")

# ---------- 指标与五分位 (信号日横截面, 全主板 traded 非ST) ----------
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
METRICS = {"mktcap": CAP, "floatcap": CAPF, "amt20": amt_raw, "price": RAW}
def quintiles(x):
    Q = np.full((T, N), -1, dtype=int)
    for t in range(T):
        idx = np.where(main & traded[t] & ~ISST[t] & np.isfinite(x[t]) & (x[t] > 0))[0]
        if len(idx) < 100: continue
        o = np.argsort(np.argsort(x[t, idx]))
        Q[t, idx] = np.minimum((o*5)//len(idx), 4)
    return Q
QUINT = {k: quintiles(v) for k, v in METRICS.items()}
# 各分位指标中位水平 (信号日横截面分位内中位, 全窗平均) 供读数
for k, x in METRICS.items():
    meds = []
    for q in range(5):
        vals = x[s0:e0+1][QUINT[k][s0:e0+1] == q]
        meds.append(float(np.nanmedian(vals)))
    log(f"QUINTILE_LEVEL {k} medians_Q1_Q5=" + ",".join(f"{m:.4g}" for m in meds))

# ---------- 冷门池 canonical (2374) ----------
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
bad60 = rsum(bad, 61)
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
        & main & (~ISST) & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0))
def pct_within(x, elig_):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig_[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
       & (pct_within(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m_eq = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_eq[t]].mean() if m_eq[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)
cands = [None]*T
for t in range(s0, e0):
    if not above[t-1]: continue
    idx = np.where(mask[t-1] & tradable_entry[t])[0]
    if len(idx): cands[t] = idx

def cold_trades(seed):
    K, Hd = 8, 10
    hold = [-1]*K; ent = [0]*K; ent_adj = [0.0]*K; exd = [0]*K; out = []
    for t in range(s0, e0+1):
        if t < e0 and cands[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands[t] if int(i) not in held]
                rng = np.random.default_rng((seed, t)); rng.shuffle(cl)
                for j, i in zip(free, cl):
                    hold[j] = i; ent[j] = t; exd[j] = t+Hd
                    ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                r = P[t, i]/ent_adj[j]-1
                out.append(dict(seed=seed, sig=ent[j]-1, en=ent[j], ex=t, i=i,
                                gross=float(r), net=float(r-0.005)))
                hold[j] = -1
    return out

cold_all = [tr for sd in range(30) for tr in cold_trades(sd)]
cold0 = [tr for tr in cold_all if tr["seed"] == 0]
log(f"COLD trades_pooled_seed0_29={len(cold_all)} seed0={len(cold0)} "
    f"per_seed_med={np.median([sum(1 for tr in cold_all if tr['seed']==sd) for sd in range(30)]):.0f} "
    f"net_mean={np.mean([t['net'] for t in cold_all]):.4f} net_med={np.median([t['net'] for t in cold_all]):.4f}")

# ---------- W4 (2380原格) ----------
valid = np.isfinite(C) & ~bad
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)
w4_sig = {}
for en in range(s0+1, e0):
    t = en-1
    cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                    & np.isfinite(rp60[t]) & (rp60[t] <= 0.5))[0]
    if len(cand) == 0: continue
    op = O[en, cand]/Cf[t, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep): w4_sig[en] = keep
def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
w4_event = []
for en, idx in sorted(w4_sig.items()):
    for i in idx:
        x = exit_defer(en, int(i), en+1)
        if x is None or x <= en: continue
        r = C[x, i]/O[en, i]-1
        w4_event.append(dict(seed=-1, sig=en-1, en=en, ex=x, i=int(i),
                             gross=float(r), net=float(r-0.005)))
log(f"W4 signals={sum(len(v) for v in w4_sig.values())} signal_days={len(w4_sig)} "
    f"event_trades={len(w4_event)} net_mean={np.mean([t['net'] for t in w4_event]):.4f} "
    f"net_med={np.median([t['net'] for t in w4_event]):.4f}")
# W4 篮子 seed0-29 (2380引擎)
def lot_f(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000 // (p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
w4_basket = []
for sd in range(30):
    rng = np.random.default_rng(sd); tl = []; free = s0
    for en in sorted(w4_sig):
        if en < free: continue
        idx = w4_sig[en][np.isfinite(O[en, w4_sig[en]])]
        if len(idx) == 0: continue
        i = int(idx[rng.integers(len(idx))])
        x = exit_defer(en, i, en+1)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    free2 = s0
    for en, x, i in tl:
        if en < free2: continue
        f = lot_f(O[en, i])
        if f <= 0: continue
        r = C[x, i]/O[en, i]-1
        w4_basket.append(dict(seed=sd, sig=en-1, en=en, ex=x, i=i, lot_f=float(f),
                              gross=float(r), net=float(r-0.005)))
        free2 = x+1
log(f"W4 basket_trades_pooled_seed0_29={len(w4_basket)} "
    f"net_mean={np.mean([t['net'] for t in w4_basket]):.4f}")

# ---------- 分组汇总 ----------
def group_table(name, trades):
    out = {}
    for metric in METRICS:
        Q = QUINT[metric]
        rows = []
        tot_net = sum(t["net"] for t in trades if Q[t["sig"], t["i"]] >= 0)
        n_missing = sum(1 for t in trades if Q[t["sig"], t["i"]] < 0)
        for q in range(5):
            sub = [t for t in trades if Q[t["sig"], t["i"]] == q]
            if sub:
                net = np.array([t["net"] for t in sub])
                capv = CAP[[t["sig"] for t in sub], [t["i"] for t in sub]]
                rows.append(dict(q=q+1, n=len(sub), share_n=len(sub)/len(trades),
                                 mean=float(net.mean()), med=float(np.median(net)),
                                 win=float((net > 0).mean()), sum_net=float(net.sum()),
                                 contrib=float(net.sum()/tot_net) if tot_net != 0 else None,
                                 cap_med_yi=float(np.nanmedian(capv)/1e8) if np.isfinite(capv).any() else None))
            else:
                rows.append(dict(q=q+1, n=0, share_n=0.0, mean=None, med=None, win=None,
                                 sum_net=0.0, contrib=0.0, cap_med_yi=None))
        out[metric] = dict(rows=rows, n_missing=int(n_missing), tot_net=float(tot_net))
        log(f"GROUP {name} by={metric} n={len(trades)} missing={n_missing} tot_net_sum={tot_net:.4f}")
        for r in rows:
            if r["n"]:
                log(f"  Q{r['q']} n={r['n']} share={r['share_n']:.3f} mean={r['mean']:+.4f} "
                    f"med={r['med']:+.4f} win={r['win']:.3f} sum={r['sum_net']:+.4f} "
                    f"contrib={r['contrib']:+.3f} cap_med_yi={r['cap_med_yi']:.1f}")
            else:
                log(f"  Q{r['q']} n=0")
    return out

res = {}
res["cold_pooled"] = group_table("cold_pooled_seed0_29", cold_all)
res["cold_seed0"] = group_table("cold_seed0", cold0)
res["w4_event"] = group_table("w4_event", w4_event)
res["w4_basket"] = group_table("w4_basket_seed0_29", w4_basket)

# 微盘集中度速记: Q1+Q2 笔数占比/贡献 (真市值)
def conc(tab):
    rows = tab["mktcap"]["rows"]
    return dict(n_share_q12=sum(r["share_n"] for r in rows[:2]),
                contrib_q12=sum(r["contrib"] or 0 for r in rows[:2]),
                contrib_q1=rows[0]["contrib"], mean_q1=rows[0]["mean"],
                mean_q5=rows[4]["mean"], n_q5=rows[4]["n"])
for k in res:
    c = conc(res[k]); res[k]["conc_mktcap"] = c
    log(f"CONC {k} mktcap Q1Q2_n_share={c['n_share_q12']:.3f} Q1Q2_contrib={c['contrib_q12']:+.3f} "
        f"Q1_contrib={c['contrib_q1']:+.3f} mean_Q1={c['mean_q1']:+.4f} mean_Q5={c['mean_q5']:+.4f} n_Q5={c['n_q5']}")

results = dict(
    cap_source="fin_bs.csv.gz totalShare PIT(pubDate<=信号日)*close_bs[信号日]; "
               "面板本身无股本/市值字段; cache_float.pkl无日期未用(时点未核实)",
    quintile_universe="信号日主板&traded&非ST&指标有限>0横截面五分位 Q1最小..Q5最大",
    contrib_def="sum(净收益,0.5%成本)/全部sum(净收益), 等权逐笔, 非组合复利贡献",
    n=dict(cold_pooled=len(cold_all), cold_seed0=len(cold0),
           w4_event=len(w4_event), w4_basket=len(w4_basket)),
    tables=res)
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
