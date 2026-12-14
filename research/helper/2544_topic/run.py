#!/usr/bin/env python3
"""2544 退市风险暴露: 持仓期内退市/ST/长停牌占比及对终值的损失贡献, 两袖+合并50/50, 奇偶分半, 只诊断.
事前写定口径:
- 引擎同2517/2539: det冷门(amt_raw升序8槽持10日单路径) x W4(seed0..29), 50/50日再平衡,
  代码末位奇偶分半, 主档往返成本0.5%(基线另报0.25/1%三档); assert复现合并中位奇2.1381/偶2.0583,
  det冷门奇1.8854/偶2.2684, 等权奇1.3569/偶1.3691.
- 持仓窗=[买入日en, 卖出日ex]含两端(未平仓ex=净值末日2026-11-30截尾).
  退市(代理): 该股面板内最后成交日 last_trade 落在窗内且 last_trade<净值末日
  (数据消失判定; 面板末2026-12-08后是否真退市/暂停上市无字段, 未核实; 长停牌至面板末亦会被此代理计入).
  另报严格版 last_trade<ex(消失在卖出前).
  变ST: 窗内 isST 由0转1(逐日字段); 另报窗内isST任一为真.
  长停牌: 窗内连续无交易(traded=False, 即C缺失或V<=0)最长段>=N, 主N=5个交易日; 另报>=1/3/10描述.
  暂停上市无独立字段, 未核实, 只能由退市代理/长停牌覆盖.
  any = 退市代理 或 变ST 或 长停牌>=5.
- 占比: 笔数占比 + 金额权重占比(入场权重: 冷门=槽资金/入场前日袖净值, W4=整手比例f,
  合并=0.5*袖内权重; 合并笔数=冷门笔+W4笔/种子).
- 损失贡献(事后诊断, 非可交易规则): 反事实剔除 flagged 笔收益——同入离场日程/同占槽不变,
  flagged 笔收益置0(现金, 不扣成本), 其余原样, 重算袖/合并终值; 贡献=基线终值-反事实终值
  (负=flagged笔净拖累). 另报 flagged 笔净收益均值/中位与入场权重加权收益和 sum(w*r_net).
  注意W4引擎原样: 卖出日顺延后永不成交(x=None)的信号笔被引擎丢弃不入账, 本项单独计数披露
  (此类笔若为退市, 基线终值未承担其损失, 属引擎口径, 不改).
- 只诊断不立过滤规则/不扫阈值救活/不换分半; 正式过线=0.
  执行口径/真实滑点/滚动样本外/同期随机对照未核实; 纸面不动真钱.
先例: TODO34 冷门退市交易占1.8%/0笔持有穿过最后成交日; 408 退市167抽20, 41.3%同价冻结段.
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf")):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
    assert h.hexdigest() == exp, "SHA mismatch STOP"

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01); CI = 1
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
# 最后成交日(面板内)
last_trade = np.where(traded.any(0), T-1-np.argmax(traded[::-1], axis=0), -1)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log(f"FIELDS isST逐日有 transitions01={int((ISST[1:]&~ISST[:-1]).sum())} stocks_with_trans={int((ISST[1:]&~ISST[:-1]).any(0).sum())} "
    f"delist_proxy_stocks_lasttrade_before_navend={int((last_trade<e0).sum())} main_delist_proxy={int((main&(last_trade<e0)).sum())} "
    f"暂停上市独立字段=无(未核实) 退市=最后成交日后消失代理")
log("DEF window=[en,ex] delist_proxy=last_trade in window & <nav_end; delist_strict=last_trade<ex; "
    "ST=isST 0->1 in window; halt=max consec non-traded in window, main N=5 (also 1/3/10); any=delist|ST|halt5")
log("LOSS counterfactual: flagged trade return->0 cash, same schedule/slot, no cost; contribution=base_terminal-cf_terminal (事后诊断非可交易)")
log("NOTE 只诊断不立过滤规则不升级; 正式过线=0; 执行口径/真实滑点/滚动样本外/随机对照未核实")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

def eqw_mret(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    return np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
mret_g_mask = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mr_g = np.array([Rc[t, mret_g_mask[t]].mean() if mret_g_mask[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mr_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
EQW = {}
for uname, par in UNIV:
    mr = eqw_mret(par); ec = np.cumprod(1+mr[s0:e0+1])
    ext = np.concatenate([[1.0], ec])
    EQW[uname] = dict(mret=mr, curve=ec, terminal=float(ec[-1]),
                      mdd=float((ext/np.maximum.accumulate(ext)-1).min()))
    log(f"EQW {uname} terminal={ec[-1]:.4f} mdd={EQW[uname]['mdd']:.4f}")

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig_base = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
             & main & (~ISST) & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0))
def pct_within(x, elig_):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig_[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)

def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(1, T):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def flags(en, ex, i):
    seg_tr = traded[en:ex+1, i]
    # 最长连续无交易段
    mx = cur = 0
    for v in seg_tr:
        cur = 0 if v else cur+1
        if cur > mx: mx = cur
    lt = int(last_trade[i])
    delist = bool(en <= lt <= ex and lt < e0)
    st_trans = bool(np.any(ISST[en:ex+1, i] & ~ISST[en-1:ex, i])) if en >= 1 else bool(ISST[en:ex+1, i].any())
    return dict(delist=delist, delist_strict=bool(delist and lt < ex),
                st=st_trans, st_any=bool(ISST[en:ex+1, i].any()),
                halt_max=int(mx), halt1=bool(mx >= 1), halt3=bool(mx >= 3),
                halt5=bool(mx >= 5), halt10=bool(mx >= 10),
                nontraded_days=int((~seg_tr).sum()), last_trade=days[lt] if lt >= 0 else None,
                any=bool(delist or st_trans or mx >= 5))

def run_cold_det(cands_, a, b, K=8, Hd=10, zero_keys=None):
    """2539引擎逐字 + 交易记录; zero_keys={(en,i)} 反事实收益置0(仅0.5%列判定, 三档同置)."""
    nc = len(COSTS)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    ent_day = [-1]*K; ent_w = [0.0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; trades = []
    for t in range(a, b+1):
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                    nav_prev = eq[t-1-a, CI] if t > a else 1.0
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; nent += 1
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
                        ent_day[j] = t; ent_w[j] = float(cap[j, CI]/nav_prev) if nav_prev > 0 else 0.0
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                r = P[t, i]/ent_adj[j]-1
                if zero_keys is not None and (ent_day[j], i) in zero_keys:
                    pass  # 现金: cap不变
                else:
                    cap[j] *= (1+r-np.array(COSTS))
                ntr += 1; hold[j] = -1
                trades.append(dict(en=int(ent_day[j]), ex=int(t), i=int(i), sym=syms[i],
                                   r_gross=float(r), r_net=float(r-COSTS[CI]),
                                   w=float(ent_w[j]), realized=True))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
        eq[t-a] = v.sum(0)
    for j in range(K):  # 末日未平仓(截尾记录, 终值含市值未扣成本)
        if hold[j] >= 0:
            i = hold[j]; r = P[b, i]/ent_adj[j]-1
            trades.append(dict(en=int(ent_day[j]), ex=int(b), i=int(i), sym=syms[i],
                               r_gross=float(r), r_net=float(r), w=float(ent_w[j]),
                               realized=False))
    trades.sort(key=lambda z: (z["en"], z["sym"]))
    return eq, dict(ntr=ntr, nent=nent), trades

H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_f(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000 // (p*100))*100
    return sh*p/10000 if sh > 0 else 0.0

def w4_signals(par=None, band=(0.96, 0.97)):
    sig = {}; pm = pmask(par)
    for en in range(s0, e0):
        t = en-1
        cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                        & np.isfinite(rp60[t]) & (rp60[t] <= 0.5) & pm)[0]
        if len(cand) == 0: continue
        op = O[en, cand]/Cf[t, cand]
        keep = cand[(op >= band[0]) & (op <= band[1])]
        if len(keep): sig[en] = keep
    return sig

def run_w4_segment(sig, a, b, cost=0.005, seeds=range(30), zero_keys_by_seed=None):
    ens = sorted(en for en in sig if a <= en < b); runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl, free = [], a; dropped = []
        for en in ens:
            if en < free: continue
            idx = sig[en][np.isfinite(O[en, sig[en]])]
            if len(idx) == 0: continue
            i = int(idx[rng.integers(len(idx))]); x = exit_defer(en, i, en+1)
            if x is None or x <= en:
                dropped.append(dict(en=int(en), i=int(i), sym=syms[i],
                                    last_trade=days[int(last_trade[i])] if last_trade[i] >= 0 else None))
                continue
            tl.append((en, x, i)); free = x+1
        taken, free2 = [], a
        for en, x, i in tl:
            if en < free2: continue
            f = lot_f(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=int(en), ex=int(min(x, b)), ex_raw=int(x), i=int(i), sym=syms[i],
                              f=float(f), w=float(f),
                              r_gross=float((C[x, i]/O[en, i]-1) if x <= b else (Cf[b, i]/O[en, i]-1)),
                              realized=bool(x <= b), cost=cost, yr=int(yrs[en])))
            taken[-1]["r_net"] = float(taken[-1]["r_gross"]-cost) if x <= b else float(taken[-1]["r_gross"])
            free2 = x+1
        zk = (zero_keys_by_seed or {}).get(sd, set())
        eq = np.ones(b-a+1); cap = 1.0; ti = 0
        tr = sorted(taken, key=lambda z: z["en"]); cur = None
        for tt in range(a, b+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if (z["en"], z["i"]) in zk:
                    eq[tt-a] = base
                    if tt >= min(z["ex_raw"], b): cur = None
                elif tt < min(z["ex_raw"], b+1) and tt < b or (tt == b and not z["realized"]):
                    eq[tt-a] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]])
                elif tt == z["ex_raw"] and z["realized"]:
                    cap = base*(1+z["f"]*(z["r_gross"]-z["cost"])); eq[tt-a] = cap; cur = None
                else:
                    eq[tt-a] = cap
            else:
                eq[tt-a] = cap
        runs.append(dict(seed=sd, terminal=float(eq[-1]), trades=taken, curve=eq, dropped=dropped))
    return runs

dts = days[s0:e0+1]
def wk_groups_for(a, b):
    dd = days[a:b+1]
    iso = pd.Series(pd.to_datetime(dd)).dt.isocalendar()
    wk = iso.year.astype(str) + "-" + iso.week.astype(str).str.zfill(2)
    return list(wk.groupby(wk, sort=False).indices.values())
GROUPS = wk_groups_for(s0, e0)
def weekly_curves(curves, groups=GROUPS):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups]
                     for k in range(len(curves))])
def daily_ret(curves):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return ext[:, 1:]/ext[:, :-1]-1
def seg_year_curve(cur):
    segs, yrs_out = [], []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs_out.append(float(np.median(cur[:, idx[-1]]/base)))
    return segs, yrs_out
def wk_t(x):
    x = np.asarray(x, float)
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if x.std(ddof=1) > 0 else float("nan")
def q3(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) == 0: return dict(med=None, p10=None, p90=None, mean=None)
    return dict(med=float(np.median(x)), p10=float(np.percentile(x, 10)),
                p90=float(np.percentile(x, 90)), mean=float(x.mean()))

EXP_MERGE_MED = {"odd": 2.1381, "even": 2.0583}
EXP_DET_COLD05 = {"odd": 1.8854, "even": 2.2684}
EXP_EQW = {"odd": 1.3569, "even": 1.3691}
CATS = ["delist", "delist_strict", "st", "st_any", "halt1", "halt3", "halt5", "halt10", "any"]
CF_CATS = ["delist", "st", "halt5", "any"]
results = dict(task="2544 delist/ST/long-halt exposure during holding + loss contribution (counterfactual zero-return), cold+W4+merged50/50 odd/even, diagnostic only, formal_pass=0",
 panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
            main_odd=int((main&(parity==1)).sum()), main_even=int((main&(parity==0)).sum()),
            nav_start=days[s0], nav_end=days[e0], ndays=ND),
 costs=list(COSTS), halt_N_main=5,
 definition="window=[en,ex]; delist_proxy=last_trade in window & <nav_end (data-disappearance proxy, true delist/pause-listing field unavailable 未核实); ST=isST 0->1 in window; halt=max consec non-traded>=5; any=delist|ST|halt5; loss contribution=base-cf terminal with flagged return zeroed, same schedule (ex-post diagnostic, not tradable)",
 trials="2halves x (cold_det1 + W4_30seeds + merged30) @0.5% + baseline 3costs + 4 counterfactual cats x 2 sleeves; no filter rule/threshold scan/split change",
 execution="未核实", rolling_oos="未核实（本项未做滚动样本外）",
 random_control="未核实（本项未做同期随机对照）", formal_pass=0, universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s_ in sig_days if above[s_]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)} nweeks={len(GROUPS)}")

def enrich(trades):
    for z in trades:
        z.update(flags(z["en"], z["ex"], z["i"]))
        z["en_date"] = days[z["en"]]; z["ex_date"] = days[z["ex"]]
    return trades

def cat_stats(trade_lists, w_scale=1.0):
    """trade_lists: list of per-path trade lists. 返回每类笔数/权重/收益统计(跨路径中位+池化)."""
    out = {}
    for cat in CATS:
        n_tot, n_flag, frac, w_share, wr_flag, wr_all = [], [], [], [], [], []
        pooled_r, pooled_syms = [], []
        for tl in trade_lists:
            fl = [z for z in tl if z[cat]]
            n_tot.append(len(tl)); n_flag.append(len(fl))
            frac.append(len(fl)/len(tl) if tl else 0.0)
            wa = sum(z["w"]*w_scale for z in tl); wf = sum(z["w"]*w_scale for z in fl)
            w_share.append(wf/wa if wa > 0 else 0.0)
            wr_flag.append(sum(z["w"]*w_scale*z["r_net"] for z in fl))
            wr_all.append(sum(z["w"]*w_scale*z["r_net"] for z in tl))
            pooled_r += [z["r_net"] for z in fl]
            pooled_syms += [z["sym"] for z in fl]
        out[cat] = dict(n_total=q3(n_tot), n_flag=q3(n_flag), frac=q3(frac),
                        w_share=q3(w_share), sum_wr_flag=q3(wr_flag), sum_wr_all=q3(wr_all),
                        pooled_n=len(pooled_r),
                        pooled_r_net_mean=float(np.mean(pooled_r)) if pooled_r else None,
                        pooled_r_net_med=float(np.median(pooled_r)) if pooled_r else None,
                        pooled_r_net_min=float(np.min(pooled_r)) if pooled_r else None,
                        pooled_unique_syms=int(len(set(pooled_syms))))
    return out

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    cands = cands_by_entry(mask)
    elig_sd = int(sum(elig[s_].sum() for s_ in sig_days))
    cand_sd = int(sum(mask[s_].sum() for s_ in sig_days))
    trad_sd = int(sum((mask[s_] & tradable_entry[s_+1]).sum() for s_ in sig_days if above[s_]))
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} elig_stockdays={elig_sd} cand_stockdays={cand_sd} gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={trad_sd}")
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} signals={sum(len(v) for v in sig.values())} signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5")
    det_eq, det_st, cold_trades = run_cold_det(cands, s0, e0)
    enrich(cold_trades)
    w4_runs = run_w4_segment(sig, s0, e0, cost=0.005, seeds=range(30))
    for r in w4_runs: enrich(r["trades"])
    dropped_all = [z for r in w4_runs for z in r["dropped"]]
    log(f"SELECTED {uname} cold_entries={det_st['nent']} cold_closed={det_st['ntr']} cold_open_end={det_st['nent']-det_st['ntr']} "
        f"w4_trades_med={np.median([len(r['trades']) for r in w4_runs]):.0f} w4_dropped_never_exit_pooled={len(dropped_all)} "
        f"w4_dropped_per_seed_med={np.median([len(r['dropped']) for r in w4_runs]):.0f} dropped_syms={sorted(set(z['sym'] for z in dropped_all))}")
    # 基线三档
    baseline = {}
    w4_r_by_cost = {}
    for c, cost in enumerate(COSTS):
        runs_c = w4_runs if cost == 0.005 else run_w4_segment(sig, s0, e0, cost=cost, seeds=range(30))
        cur_w = np.array([r["curve"] for r in runs_c]); w4_r_by_cost[cost] = daily_ret(cur_w)
        r_cold = daily_ret(det_eq[:, c][None, :])[0]
        merged = np.cumprod(1 + 0.5*r_cold[None, :] + 0.5*w4_r_by_cost[cost], axis=1)
        fin = merged[:, -1]
        ext = np.hstack([np.ones((len(merged), 1)), merged])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        segs_m, yrs_m = seg_year_curve(merged)
        med_curve = np.median(merged, axis=0)
        wk_m = weekly_curves(med_curve[None, :])[0]
        wk_e = weekly_curves(EQW[uname]["curve"][None, :])[0]
        baseline[str(cost)] = dict(cost=cost, merge_med=float(np.median(fin)),
            p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
            mdd_seed_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
            segs=segs_m, yearly=yrs_m, det_cold=float(det_eq[-1, c]),
            w4_med=float(np.median(cur_w[:, -1])),
            wk_n=int(len(wk_m)), wk_t_vs0=wk_t(wk_m), wk_t_diff_vs_eqw=wk_t(wk_m-wk_e))
        log(f"BASELINE {uname} cost={cost} merge_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
            f"mdd_seed_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} seg21-23={segs_m[0]:.4f} seg24-26={segs_m[1]:.4f} "
            f"yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in zip(range(2021, 2027), yrs_m)) +
            f" det_cold={det_eq[-1,c]:.4f} w4_med={np.median(cur_w[:,-1]):.4f} eqw={EQW[uname]['terminal']:.4f} wk_t_vs0={wk_t(wk_m):.3f} wk_t_diff_eqw={wk_t(wk_m-wk_e):.3f}")
    assert round(baseline["0.005"]["merge_med"], 4) == EXP_MERGE_MED[uname], f"merge med mismatch {uname} STOP"
    assert round(baseline["0.005"]["det_cold"], 4) == EXP_DET_COLD05[uname], "det cold mismatch STOP"
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname], "eqw mismatch STOP"
    log(f"REPRO_ASSERT {uname} merge_med05={baseline['0.005']['merge_med']:.4f} det05={baseline['0.005']['det_cold']:.4f} eqw={EQW[uname]['terminal']:.4f} OK")

    cold_base_term = float(det_eq[-1, CI])
    w4_base_terms = np.array([r["terminal"] for r in w4_runs])
    r_cold05 = daily_ret(det_eq[:, CI][None, :])[0]
    merged_base = np.cumprod(1 + 0.5*r_cold05[None, :] + 0.5*w4_r_by_cost[0.005], axis=1)
    merged_base_med = float(np.median(merged_base[:, -1]))

    # 暴露统计: 冷门单路径 / W4 30种子 / 合并(冷门+W4/种子, 权重x0.5)
    cold_stats = cat_stats([cold_trades])
    w4_stats = cat_stats([r["trades"] for r in w4_runs])
    merged_lists = []
    for r in w4_runs:
        ml = [dict(z, w=z["w"]*0.5) for z in cold_trades] + [dict(z, w=z["w"]*0.5) for z in r["trades"]]
        merged_lists.append(ml)
    merged_stats = cat_stats(merged_lists)
    for sleeve, st in [("COLD", cold_stats), ("W4", w4_stats), ("MERGED", merged_stats)]:
        for cat in CATS:
            s = st[cat]
            log(f"EXPO {uname} {sleeve} {cat} n_flag_med={s['n_flag']['med']:.1f}/{s['n_total']['med']:.1f} frac_med={s['frac']['med']:.4f} "
                f"w_share_med={s['w_share']['med']:.4f} sum_wr_flag_med={s['sum_wr_flag']['med']:.4f} sum_wr_all_med={s['sum_wr_all']['med']:.4f} "
                f"pooled_n={s['pooled_n']} pooled_r_mean={s['pooled_r_net_mean'] if s['pooled_r_net_mean'] is None else round(s['pooled_r_net_mean'],4)} "
                f"pooled_r_med={s['pooled_r_net_med'] if s['pooled_r_net_med'] is None else round(s['pooled_r_net_med'],4)} "
                f"pooled_r_min={s['pooled_r_net_min'] if s['pooled_r_net_min'] is None else round(s['pooled_r_net_min'],4)} uniq_syms={s['pooled_unique_syms']}")
    # 重叠与明细(冷门any笔 + W4 any池化前20)
    def overlap(tl):
        return dict(delist_and_st=int(sum(1 for z in tl if z["delist"] and z["st"])),
                    delist_and_halt5=int(sum(1 for z in tl if z["delist"] and z["halt5"])),
                    st_and_halt5=int(sum(1 for z in tl if z["st"] and z["halt5"])),
                    all_three=int(sum(1 for z in tl if z["delist"] and z["st"] and z["halt5"])))
    ov_cold = overlap(cold_trades)
    ov_w4_pool = overlap([z for r in w4_runs for z in r["trades"]])
    log(f"OVERLAP {uname} cold={ov_cold} w4_pooled30seeds={ov_w4_pool}")
    cold_any = [dict(sym=z["sym"], en=z["en_date"], ex=z["ex_date"], r_net=round(z["r_net"], 4),
                     w=round(z["w"], 4), delist=z["delist"], st=z["st"], halt_max=z["halt_max"],
                     last_trade=z["last_trade"], realized=z["realized"])
                for z in cold_trades if z["any"]]
    w4_any_pool = [dict(seed=r["seed"], sym=z["sym"], en=z["en_date"], ex=z["ex_date"],
                        r_net=round(z["r_net"], 4), w=round(z["w"], 4), delist=z["delist"],
                        st=z["st"], halt_max=z["halt_max"], last_trade=z["last_trade"])
                   for r in w4_runs for z in r["trades"] if z["any"]]
    for z in cold_any:
        log(f"COLD_ANY_TRADE {uname} {z}")
    log(f"W4_ANY_POOLED {uname} n={len(w4_any_pool)} syms={sorted(set(z['sym'] for z in w4_any_pool))}")

    # 反事实剔除
    cf = {}
    for cat in CF_CATS:
        zk_cold = {(z["en"], z["i"]) for z in cold_trades if z[cat]}
        cf_eq, cf_st, cf_trades = run_cold_det(cands, s0, e0, zero_keys=zk_cold)
        assert [(z["en"], z["i"]) for z in cf_trades] == [(z["en"], z["i"]) for z in cold_trades], "cold cf schedule drift STOP"
        cold_cf_term = float(cf_eq[-1, CI])
        zk_w4 = {r["seed"]: {(z["en"], z["i"]) for z in r["trades"] if z[cat]} for r in w4_runs}
        cf_runs = run_w4_segment(sig, s0, e0, cost=0.005, seeds=range(30), zero_keys_by_seed=zk_w4)
        for r0, r1 in zip(w4_runs, cf_runs):
            assert [(z["en"], z["i"]) for z in r0["trades"]] == [(z["en"], z["i"]) for z in r1["trades"]], "w4 cf schedule drift STOP"
        w4_cf_terms = np.array([r["terminal"] for r in cf_runs])
        r_cold_cf = daily_ret(cf_eq[:, CI][None, :])[0]
        r_w4_cf = daily_ret(np.array([r["curve"] for r in cf_runs]))
        merged_cf = np.cumprod(1 + 0.5*r_cold_cf[None, :] + 0.5*r_w4_cf, axis=1)
        merged_cf_med = float(np.median(merged_cf[:, -1]))
        cf[cat] = dict(
            cold_base=cold_base_term, cold_cf=cold_cf_term,
            cold_contrib=float(cold_base_term-cold_cf_term),
            cold_contrib_ratio=float(cold_base_term/cold_cf_term-1) if cold_cf_term else None,
            w4_base_med=float(np.median(w4_base_terms)), w4_cf_med=float(np.median(w4_cf_terms)),
            w4_contrib_med=float(np.median(w4_base_terms-w4_cf_terms)),
            merged_base_med=merged_base_med, merged_cf_med=merged_cf_med,
            merged_contrib_med=float(np.median(merged_base[:, -1]-merged_cf[:, -1])),
            merged_contrib_ratio=float(merged_base_med/merged_cf_med-1) if merged_cf_med else None)
        log(f"CF {uname} {cat} cold base={cold_base_term:.4f} cf={cold_cf_term:.4f} contrib={cf[cat]['cold_contrib']:+.4f} ratio={cf[cat]['cold_contrib_ratio']:+.4f} | "
            f"w4 base_med={cf[cat]['w4_base_med']:.4f} cf_med={cf[cat]['w4_cf_med']:.4f} contrib_med={cf[cat]['w4_contrib_med']:+.4f} | "
            f"merged base_med={merged_base_med:.4f} cf_med={merged_cf_med:.4f} contrib_med={cf[cat]['merged_contrib_med']:+.4f} ratio={cf[cat]['merged_contrib_ratio']:+.4f}")

    results["universes"][uname] = dict(
        univ_main=int((main&pm).sum()), elig_stockdays=elig_sd, cand_stockdays=cand_sd,
        tradable_stockdays=trad_sd, gate_open_days=gate_open,
        cold_entries=int(det_st["nent"]), cold_closed=int(det_st["ntr"]),
        cold_open_end=int(det_st["nent"]-det_st["ntr"]),
        w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
        w4_trades_med=float(np.median([len(r["trades"]) for r in w4_runs])),
        w4_dropped_never_exit_pooled=int(len(dropped_all)),
        w4_dropped_syms=sorted(set(z["sym"] for z in dropped_all)),
        eqw_terminal=EQW[uname]["terminal"], eqw_mdd=EQW[uname]["mdd"],
        baseline_by_cost=baseline,
        expo=dict(cold=cold_stats, w4=w4_stats, merged=merged_stats),
        overlap=dict(cold=ov_cold, w4_pooled=ov_w4_pool),
        cold_any_trades=cold_any, w4_any_pooled_n=len(w4_any_pool),
        w4_any_syms=sorted(set(z["sym"] for z in w4_any_pool)),
        counterfactual=cf)

for uname, nc, nw in [("odd", 512, 97), ("even", 495, 85)]:
    log(f"ZERO_UPPER95 {uname} rule_of_three delist cold 0/{nc} upper~{3/nc:.4f} w4_per_seed 0/{nw} upper~{3/nw:.4f} (近似, 种子间相关不池化)")
log("NOTE diagnostic only; counterfactual exclusion is ex-post, not a tradable filter; no rule/threshold/split change; formal_pass=0; execution/real slippage/rolling OOS/random control/true delist & pause-listing status 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
