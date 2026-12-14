#!/usr/bin/env python3
"""2438 退市前一年样本专项: 含退市股的冷门候选命中数/损失分布, 验证排雷规则 (不新增扫参)。

复用冷门 canonical (helper2394 full 口径, 0.5%终值中位 assert 2.8759):
 8槽各1/8持10日, 信号s收盘候选->t=s+1开盘入场, 大盘门above[s],
 elig=traded&nhist>=120&bad60==0&r20/off60有限&main&非ST&RAW>=3&amt_raw>0,
 候选=elig内 r20分位>0.6 & amt_raw分位<=0.2 & off60分位<=0.2,
 候选先过滤次日开盘可成交再 rng((seed,t)) 抽, 30种子, 截尾累乘价P,
 成本卖出 cap*=(1+r-cost), 成本0.25/0.5/1%并行, 净值2021-01-04..2026-11-30。
退市识别 (2382口径写定): 面板无官方退市标签; last=最后traded日(traded=isfinite(C)&V>0),
 疑似退市=cand172: last>=0 且 last<=T-61 (面板末2026-12-08前>=60交易日无交易);
 最后价冻结、无清算收益, 清算价未核实。非退市对照=主板中不在cand172者
 (含面板末仍交易/近60日停牌/从未交易, 但候选须elig故实际为可交易者)。
退市前一年窗 (写定): 交易日下标 0<=last-date<=241 (含last共242个交易日);
 候选命中按信号日s判定, 入选交易按入场日t判定 (s=t-1, 差1日, 分别明标)。
候选层假设计收益: 门开且次日可成交候选, t开盘入场, t+10收盘卖(跌停封死/停牌顺延,
 期末强制), 单笔净=r-cost (非组合收益, 候选间重叠不去重)。
入选层: 30种子实际成交逐笔净=r-cost; log贡献=sum(log(1+r-0.005))逐种子,
 占比=该组log和/全部入选log和 (槽位1/8平均的近似分解, 非终值log恒等式, 明标)。
排雷反事实 (不扫参): elig_nomine=elig_base去掉(~ISST & RAW>=3)两条, 其余elig不变,
 分位在elig_nomine内按原规则重算得mask_nomine; 对照退市前一年候选命中数,
 并分解mask_nomine退市前候选中 isST/RAW<3/两者/两者皆过(被分位重算挤出或原候选) 构成;
 另报elig层: 退市前一年 traded股票日 -> 过其余elig -> 被isST/价<3剔除数。
不新增过滤、不扫阈值、不报新过线。试验数见TRIALS行。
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
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS cold_full_30seeds_3costs_parallel + candidate_layer_1 + nomine_counterfactual_1 param_search=0 threshold_scan=0 new_filter=0")
log("NOTE 正式过线=0; 本项只审计退市前样本与排雷, 不报新过线; 清算价=未核实")

# 等权 + 大盘门 (2394原样)
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
m_eqw = main & traded & ~bad
mret = np.array([Rc[t, m_eqw[t]].mean() if m_eqw[t].any() else 0 for t in range(T)])
eqw = np.cumprod(1+mret[s0:e0+1]); ext = np.concatenate([[1.0], eqw])
eqw_mdd = float((ext/np.maximum.accumulate(ext)-1).min())
log(f"EQW terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f}")

# 冷门池构建 (2394原样)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig_rest = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
             & main & (amt_raw > 0))                       # elig去掉排雷两条
mine_ok = (~ISST) & np.isfinite(RAW) & (RAW >= 3)          # 排雷: 非ST且价>=3
elig_base = elig_rest & mine_ok
def pct_within(x, elig_):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig_[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
def make_mask(elig_):
    return elig_ & (pct_within(r20, elig_) > 0.6) & (pct_within(amt_raw, elig_) <= 0.2) \
           & (pct_within(off60, elig_) <= 0.2)
mask = make_mask(elig_base)
mask_nomine = make_mask(elig_rest)
P = np.cumprod(1+Rc, axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)

# 退市识别 (2382)
last = np.where(traded, np.arange(T)[:, None], -1).max(0)
cand172 = np.where((last >= 0) & (last <= T-61))[0]
is_del = np.zeros(N, bool); is_del[cand172] = True
never = int((last < 0).sum()); gap_recent = int(((last > T-61) & (last < T-1)).sum())
log(f"DELIST cand172={len(cand172)} never_traded={never} gap1_59d={gap_recent} "
    f"traded_last_day={int((last==T-1).sum())} last_years=" +
    ",".join(f"{y}:{sum(1 for i in cand172 if days[last[i]][:4]==y)}"
             for y in sorted(set(days[last[i]][:4] for i in cand172))))
assert len(cand172) == 172
# 退市前一年窗矩阵 pre[t,i]: i疑似退市且 0<=last[i]-t<=241
tt = np.arange(T)[:, None]
pre = is_del[None, :] & (last[None, :] - tt >= 0) & (last[None, :] - tt <= 241)
del_outside = is_del[None, :] & ~pre & (tt <= last[None, :])   # 退市股一年窗外(且未退市前)
nondel = (~is_del)[None, :] & np.ones((T, N), bool)

sig_days = list(range(s0-1, e0-1))   # 信号日s, 入场t=s+1 in [s0, e0-1]
gate_open = int(sum(1 for s in sig_days if above[s]))
def cnt(mat, rows=sig_days): return int(sum(mat[s].sum() for s in rows))
log(f"FUNNEL signal_days={len(sig_days)} gate_open={gate_open}/{len(sig_days)} "
    f"elig_stockdays={cnt(elig_base)} cand_stockdays={cnt(mask)} "
    f"gate_tradable_cand={int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
log(f"FUNNEL_NOMINE elig_rest_stockdays={cnt(elig_rest)} cand_nomine_stockdays={cnt(mask_nomine)} "
    f"gate_tradable_cand_nomine={int(sum((mask_nomine[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")

# ---------- 候选层命中与假设计收益 ----------
def cand_records(mask_):
    """门开且次日可成交候选逐条: (s, i, gross_r_10d)"""
    rec = []
    for s in sig_days:
        if not above[s]: continue
        t = s+1
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        for i in idx:
            ent = P[t-1, i]*O[t, i]/Cf[t-1, i]
            x = t+10
            while x < e0 and not (traded[x, i] and not dnS[x, i]): x += 1
            rec.append((s, int(i), float(P[x, i]/ent-1), x))
    return rec
def group_of(s, i):
    if pre[s, i]: return "pre_delist_1y"
    if is_del[i]: return "delist_outside_1y"
    return "nondelist"
def dist(label, gross):
    g = np.array(gross, float)
    if len(g) == 0:
        log(f"DIST {label} n=0"); return dict(n=0)
    out = dict(n=int(len(g)))
    parts = [f"DIST {label} n={len(g)}"]
    for c in COSTS:
        net = g - c
        out[str(c)] = dict(mean=float(net.mean()), med=float(np.median(net)),
                           p10=float(np.percentile(net, 10)), p90=float(np.percentile(net, 90)),
                           win=float((net > 0).mean()), min=float(net.min()), max=float(net.max()))
        parts.append(f"cost{c}:mean={net.mean():+.4f},med={np.median(net):+.4f},"
                     f"p10={np.percentile(net,10):+.4f},p90={np.percentile(net,90):+.4f},"
                     f"win={(net>0).mean():.3f},min={net.min():+.4f},max={net.max():+.4f}")
    log(" ".join(parts)); return out

results = {"task": "2438 退市前一年样本专项", "delist_n": int(len(cand172))}
for name, mask_ in (("CAND", mask), ("CAND_NOMINE", mask_nomine)):
    # 全部信号日命中 (不论门/可成交)
    hits_all = {g: int(sum((mask_[s] & m[s]).sum() for s in sig_days))
                for g, m in (("pre_delist_1y", pre), ("delist_outside_1y", del_outside),
                             ("nondelist", nondel))}
    codes_pre = sorted(set(syms[i] for s in sig_days for i in np.where(mask_[s] & pre[s])[0]))
    rec = cand_records(mask_)
    by_g = {}
    for g in ("pre_delist_1y", "delist_outside_1y", "nondelist"):
        by_g[g] = [r for r in rec if group_of(r[0], r[1]) == g]
    log(f"HITS {name} signalday_hits pre_delist_1y={hits_all['pre_delist_1y']} "
        f"delist_outside_1y={hits_all['delist_outside_1y']} nondelist={hits_all['nondelist']} "
        f"pre_codes={len(codes_pre)}:{','.join(codes_pre) if codes_pre else 'none'}")
    log(f"HITS {name} gate_tradable pre_delist_1y={len(by_g['pre_delist_1y'])} "
        f"delist_outside_1y={len(by_g['delist_outside_1y'])} nondelist={len(by_g['nondelist'])} "
        f"pre_share_of_gate_tradable={len(by_g['pre_delist_1y'])/max(len(rec),1):.4f}")
    results[name] = {"hits_signalday": hits_all, "pre_codes": codes_pre,
                     "gate_tradable": {g: len(by_g[g]) for g in by_g}, "dist": {}}
    for g in ("pre_delist_1y", "delist_outside_1y", "nondelist"):
        results[name]["dist"][g] = dist(f"{name} {g}", [r[2] for r in by_g[g]])
    if name == "CAND":
        for s, i, r, x in by_g["pre_delist_1y"]:
            log(f"PRE_CAND_ROW {syms[i]} signal={days[s]} entry={days[s+1]} exit={days[x]} "
                f"last_traded={days[last[i]]} days_to_last={int(last[i]-s)} gross_r={r:+.4f} "
                f"net05={r-0.005:+.4f} RAW_signal={RAW[s,i]:.2f} isST_signal={bool(ISST[s,i])}")

# 排雷分解: mask_nomine 退市前一年信号日命中构成
dec = dict(total=0, isST_only=0, price_only=0, both=0, mine_ok=0, mine_ok_also_orig_cand=0)
for s in sig_days:
    idx = np.where(mask_nomine[s] & pre[s])[0]
    for i in idx:
        dec["total"] += 1
        st, pr = bool(ISST[s, i]), not (np.isfinite(RAW[s, i]) and RAW[s, i] >= 3)
        if st and pr: dec["both"] += 1
        elif st: dec["isST_only"] += 1
        elif pr: dec["price_only"] += 1
        else:
            dec["mine_ok"] += 1
            if mask[s, i]: dec["mine_ok_also_orig_cand"] += 1
log(f"MINE_DECOMP nomine_pre_hits={dec['total']} isST_only={dec['isST_only']} price_lt3_only={dec['price_only']} "
    f"both={dec['both']} mine_ok={dec['mine_ok']} mine_ok_also_orig_cand={dec['mine_ok_also_orig_cand']} "
    f"removed_by_mine={dec['total']-dec['mine_ok']}")
results["mine_decomp"] = dec
# elig层漏斗 (退市前一年, 信号日)
pre_traded = int(sum((pre[s] & traded[s]).sum() for s in sig_days))
pre_rest = int(sum((pre[s] & elig_rest[s]).sum() for s in sig_days))
pre_elig = int(sum((pre[s] & elig_base[s]).sum() for s in sig_days))
pre_rest_st = int(sum((pre[s] & elig_rest[s] & ISST[s]).sum() for s in sig_days))
pre_rest_pr = int(sum((pre[s] & elig_rest[s] & ~(np.isfinite(RAW[s]) & (RAW[s] >= 3))).sum() for s in sig_days))
pre_codes_elig = sorted(set(syms[i] for s in sig_days for i in np.where(pre[s] & elig_base[s])[0]))
log(f"ELIG_FUNNEL_PRE traded_stockdays={pre_traded} pass_elig_rest={pre_rest} pass_elig={pre_elig} "
    f"rest_fail_isST={pre_rest_st} rest_fail_price_lt3={pre_rest_pr} "
    f"codes_ever_elig_pre={len(pre_codes_elig)}:{','.join(pre_codes_elig) if pre_codes_elig else 'none'}")
results["elig_funnel_pre"] = dict(traded=pre_traded, rest=pre_rest, elig=pre_elig,
                                  rest_fail_isST=pre_rest_st, rest_fail_price=pre_rest_pr,
                                  codes_ever_elig=pre_codes_elig)

# ---------- 入选层: 30种子实际成交 (2394引擎+逐笔记录) ----------
def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands
def run_cold(cands_, K=8, Hd=10, nsim=30):
    nc = len(COSTS); curves = []; all_trades = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        ent_day = [0]*K; eq = np.zeros((e0-s0+1, nc)); trades = []
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; ent_day[j] = t
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1
                    trades.append(dict(seed=k, en=ent_day[j], ex=t, i=int(i), r=float(r)))
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        curves.append(eq); all_trades.append(trades)
    return np.array(curves), all_trades

curves, all_trades = run_cold(cands_by_entry(mask))
terms = {c: curves[:, -1, j] for j, c in enumerate(COSTS)}
for c in COSTS:
    f = terms[c]
    log(f"COLD_FULL cost={c} med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f}")
assert abs(float(np.median(terms[0.005])) - 2.8759) < 0.00005, "2394 assert 2.8759 FAIL"
log("ASSERT cold_full_med05=2.8759 OK")
ntr = [len(x) for x in all_trades]
log(f"SELECTED trades_med={np.median(ntr):.0f} range={min(ntr)}..{max(ntr)} pooled={sum(ntr)}")

def sel_group(tr):
    if pre[tr["en"], tr["i"]]: return "pre_delist_1y"
    if is_del[tr["i"]]: return "delist_outside_1y"
    return "nondelist"
results["selected"] = {}
for g in ("pre_delist_1y", "delist_outside_1y", "nondelist"):
    pooled = [tr for trades in all_trades for tr in trades if sel_group(tr) == g]
    per_seed_n = [sum(1 for tr in trades if sel_group(tr) == g) for trades in all_trades]
    codes = sorted(set(syms[tr["i"]] for tr in pooled))
    log(f"SEL_HITS {g} pooled30={len(pooled)} per_seed_med={np.median(per_seed_n):.1f} "
        f"per_seed_range={min(per_seed_n)}..{max(per_seed_n)} codes={len(codes)}:{','.join(codes) if codes else 'none'}")
    results["selected"][g] = {"pooled": len(pooled), "per_seed_med": float(np.median(per_seed_n)),
                              "codes": codes, "dist": dist(f"SEL {g}", [tr["r"] for tr in pooled])}
    for tr in pooled:
        if g == "pre_delist_1y":
            log(f"PRE_SEL_ROW seed={tr['seed']} {syms[tr['i']]} entry={days[tr['en']]} exit={days[tr['ex']]} "
                f"last_traded={days[last[tr['i']]]} days_to_last={int(last[tr['i']]-tr['en'])} "
                f"gross_r={tr['r']:+.4f} net05={tr['r']-0.005:+.4f}")
# log贡献 (0.5%, 逐种子)
logshare = {}
for g in ("pre_delist_1y", "delist_outside_1y", "nondelist"):
    shares, sums = [], []
    for trades in all_trades:
        tot = sum(np.log(1+tr["r"]-0.005) for tr in trades)
        gs = sum(np.log(1+tr["r"]-0.005) for tr in trades if sel_group(tr) == g)
        sums.append(gs); shares.append(gs/tot if tot != 0 else np.nan)
    logshare[g] = dict(sum_med=float(np.median(sums)), share_med=float(np.median(shares)))
    log(f"LOG_CONTRIB {g} sum_log05_per_seed_med={np.median(sums):+.4f} share_of_total_log_med={np.median(shares):+.4f}")
tot_log_med = float(np.median([sum(np.log(1+tr["r"]-0.005) for tr in trades) for trades in all_trades]))
log(f"LOG_CONTRIB total sum_log05_per_seed_med={tot_log_med:+.4f} note=slot_approx_not_terminal_log_identity")
results["log_contrib"] = {**logshare, "total_sum_med": tot_log_med}
results["cold_full"] = {str(c): dict(med=float(np.median(terms[c])),
                                     p10=float(np.percentile(terms[c], 10)),
                                     p90=float(np.percentile(terms[c], 90))) for c in COSTS}
results["eqw"] = dict(terminal=float(eqw[-1]), mdd=eqw_mdd)

# P2固定表补齐: 回撤/两段/逐年/周t/随机对照 (同2394口径, 随机mask:=elig)
from scipy import stats as _st
rcurves, _rt = run_cold(cands_by_entry(elig_base))
dts = days[s0:e0+1]
_wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(_wk.groupby(_wk).indices.values())
def _weekly(cur):
    e = np.hstack([np.ones((len(cur),1)), cur])
    return np.array([[e[k][idx[-1]+1]/e[k][idx[0]]-1 for idx in GROUPS] for k in range(len(cur))])
w_eqw = _weekly(eqw[None,:])[0]
for j,c in enumerate(COSTS):
    cur = curves[:,:,j]; rcur = rcurves[:,:,j]
    e = np.hstack([np.ones((len(cur),1)), cur]); mdd=(e/np.maximum.accumulate(e,1)-1).min(1)
    segs=[]; yrs_out=[]
    for y0,y1 in [(2021,2023),(2024,2026)]:
        idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
        base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(len(cur)); segs.append(float(np.median(cur[:,idx[-1]]/base)))
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
        base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(len(cur)); yrs_out.append(float(np.median(cur[:,idx[-1]]/base)))
    w=_weekly(cur); wr=_weekly(rcur)
    t0=np.median([_st.ttest_1samp(w[k],0).statistic for k in range(len(cur))])
    te=np.median([_st.ttest_rel(w[k],w_eqw).statistic for k in range(len(cur))])
    tr=np.median([_st.ttest_rel(w[k],wr[k]).statistic for k in range(len(cur))])
    rf=rcur[:,-1]
    log(f"P2 cost={c} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
        f"yrs="+",".join(f"{2021+i}:{y:.4f}" for i,y in enumerate(yrs_out))+
        f" wk_t_vs0_med={t0:.3f} wk_t_vsEQW_med={te:.3f} wk_t_vsRAND_med={tr:.3f} nweeks={len(GROUPS)} "
        f"rand_med={np.median(rf):.4f} rand_p10={np.percentile(rf,10):.4f} rand_p90={np.percentile(rf,90):.4f} "
        f"rand_inc={np.median(terms[c])-np.median(rf):+.4f} eqw={eqw[-1]:.4f} diff_vs_eqw={np.median(terms[c])-eqw[-1]:+.4f}")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
