#!/usr/bin/env python3
"""2381 涨停封死可买性统计：涨停次日开盘一字封死占比与剔除的收益损失。

口径（参考2374）：cache_full5_v2 + bs_aligned_v2；主板前缀
600/601/603/605/000/001/002/003，含退市（面板内），逐日真实isST剔除
（信号日s与次日t均非ST）。事件：s日收盘涨停封死 = traded[s]、
R[s]=Cf[s]/Cf[s-1]-1>=9.5%、(H[s]-C[s])/C[s]<=0.1%；t=s+1落在
2021-01-04..2026-11-30。t分类：一字涨停（开盘涨幅O[t]/Cf[s]-1>=9.5%
且H/L/C与O差均<=0.1%，不可买）、开盘涨停非一字（涨幅>=9.5%但非一字，
可买性未核实）、可买（traded[t]、O有限>0、开盘涨幅<9.5%）、未交易/O无效。
市值：两文件均无市值/股本字段（bs_aligned仅isST/amt/close_bs），
amt为成交额（元，amt≈V*100*close_bs核对），amt/close_bs为成交股数、
非市值。故分组主用信号日s的20日均成交额在当日主板非ST交易股中的
分位五分位（流动性/规模代理，未核实为市值），并附amt/价格20日均
分位五分位对照（同样未核实）。
收益损失：假设t开盘入场（对一字组为不可得的反事实）、t+5/t+10收盘
退出，收益用截尾累乘价P=cumprod(1+Rc)（Rc为|R|>25%置0，同2374），
ent_adj=P[s]*O[t]/Cf[s]，r=P[t+h]/ent_adj-1；t+h>2026-11-30的事件
按horizon分别剔除并计数。成本0.25/0.5/1%往返在退出时扣（净均值=
毛均值-成本，两组同扣故差值不变）。
无参数搜索：1个主定义 + 2个敏感性子集（收盘涨幅>=9.5%不要求封死；
raw close>=3），不称过线。
"""
import hashlib, os, warnings
warnings.filterwarnings("ignore")
import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s)

for f in (F1, F2):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
log(f"BS_FIELDS {list(bs.files)} CACHE_FIELDS {list(d.files)} mktcap_field=NONE")
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMT = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
P = np.cumprod(1+Rc, axis=0)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"event_t={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS main_def=1 sensitivity_subsets=2 param_search=0")
log("TASK 2381 close_lu>=9.5% sealed_close_tol=0.1% one_word_gap>=9.5% "
    "one_word_tol=0.1% horizons=5,10 costs_pct=0.25,0.5,1 "
    "prefixes=600/601/603/605/000/001/002/003 size_proxy=amt20_day_pctile_UNVERIFIED")

# amt单位核对：amt/(V*100*close_bs)应≈1
mm = traded & np.isfinite(AMT) & (AMT > 0) & np.isfinite(RAW) & (RAW > 0)
ratio = (AMT/(V*100*RAW))[mm]
log(f"AMT_UNIT_CHECK amt/(V*100*close_bs) p5={np.percentile(ratio,5):.4f} "
    f"med={np.median(ratio):.4f} p95={np.percentile(ratio,95):.4f} n={int(mm.sum())}")

# ---------- 规模代理：20日均（含s）当日分位 ----------
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
valid_amt = traded & np.isfinite(AMT) & (AMT > 0)
amt20 = rsum(np.where(valid_amt, AMT, 0.0), 20)/20          # 元（缺失日按0，同2374写法）
amtp20 = rsum(np.where(valid_amt & np.isfinite(RAW) & (RAW > 0), AMT/np.where(RAW > 0, RAW, np.nan), 0.0), 20)/20
def day_pctile(x):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(main & traded[t] & ~ISST[t] & np.isfinite(x[t]) & (x[t] > 0))[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
amt_pct = day_pctile(amt20); amtp_pct = day_pctile(amtp20)

# ---------- 事件与t分类 ----------
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
open_lu = np.isfinite(open_gap) & (open_gap >= 0.095)
def _close_to_o(X):
    return np.isfinite(X) & np.isfinite(O) & (O > 0) & (np.abs(X-O)/np.where(O > 0, O, np.nan) <= 0.001)
one_word = open_lu & _close_to_o(H) & _close_to_o(L) & _close_to_o(C)
buyable = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)
open_lu_not_one = traded & np.isfinite(O) & (O > 0) & open_lu & ~one_word
not_traded_t = ~(buyable | open_lu_not_one | one_word)  # 未交易或O无效（含一字判定外）

close_lu = traded & (R >= 0.095)
sealed_close = close_lu & np.isfinite(H) & np.isfinite(C) & (C > 0) & ((H-C)/np.where(C > 0, C, np.nan) <= 0.001)

ts = np.arange(s0, e0+1); ss = ts-1
def cnt(mask_s, mask_t=None):
    m = mask_s[ss]
    if mask_t is not None: m = m & mask_t[ts]
    return int(m.sum())
base_main = np.broadcast_to(main, (T, N))
log(f"FUNNEL t_stockdays_main={cnt(base_main)} "
    f"s_traded_nonST={cnt(base_main & traded & ~ISST)} "
    f"s_close_lu_ge9.5={cnt(base_main & traded & ~ISST & close_lu)} "
    f"s_sealed_close_lu={cnt(base_main & traded & ~ISST & sealed_close)} "
    f"plus_t_nonST={cnt(base_main & traded & ~ISST & sealed_close, ~ISST)}")
ev_s = base_main & traded & ~ISST & sealed_close
ev = ev_s[ss] & ~ISST[ts]                      # 事件矩阵，行对应t=ts
ti, ii = np.where(ev); tt = ts[ti]; s_idx = tt-1
cls = np.full(len(tt), "not_traded", dtype=object)
cls[buyable[tt, ii]] = "buyable"
cls[open_lu_not_one[tt, ii]] = "open_lu_not_one"
cls[one_word[tt, ii]] = "one_word"
years = np.array([int(days[t][:4]) for t in tt])
log(f"EVENTS n={len(tt)} distinct_stocks={len(set(ii.tolist()))} "
    f"distinct_t_days={len(set(tt.tolist()))} t_range={days[tt.min()]}..{days[tt.max()]}")
for c in ("one_word", "open_lu_not_one", "buyable", "not_traded"):
    log(f"CLASS {c} n={int((cls == c).sum())} share={np.mean(cls == c):.4f}")
traded_t = cls != "not_traded"
log(f"ONEWORD_SHARE all_events={np.mean(cls == 'one_word'):.4f} "
    f"of_traded_t={np.mean(cls[traded_t] == 'one_word'):.4f} "
    f"open_lu_total_share={np.mean(np.isin(cls, ['one_word','open_lu_not_one'])):.4f}")
# 背景基率：全部主板非ST股·日（t在区间）一字占比
bg = base_main[ts] & ~ISST[ts] & ~ISST[ss] & traded[ss]
log(f"BACKGROUND main_nonST_stockdays={int(bg.sum())} "
    f"one_word_rate={float((bg & one_word[ts]).sum()/bg.sum()):.4f} "
    f"open_lu_rate={float((bg & open_lu[ts]).sum()/bg.sum()):.4f}")
log(f"OPEN_GAP_MED buyable={np.median(open_gap[tt[cls=='buyable'], ii[cls=='buyable']]):.4f} "
    f"open_lu_not_one={np.median(open_gap[tt[cls=='open_lu_not_one'], ii[cls=='open_lu_not_one']]):.4f} "
    f"one_word={np.median(open_gap[tt[cls=='one_word'], ii[cls=='one_word']]):.4f}")

def group_table(name, keys, order):
    log(f"GROUP {name} (share within group; one_word/open_lu_not_one/buyable/not_traded)")
    for k in order:
        m = keys == k
        if m.sum() == 0:
            log(f"  {name}={k} n=0"); continue
        log(f"  {name}={k} n={int(m.sum())} one_word={np.mean(cls[m]=='one_word'):.4f} "
            f"({int((cls[m]=='one_word').sum())}) open_lu_not_one={np.mean(cls[m]=='open_lu_not_one'):.4f} "
            f"buyable={np.mean(cls[m]=='buyable'):.4f} not_traded={np.mean(cls[m]=='not_traded'):.4f}")

group_table("year_t", years, list(range(2021, 2027)))
def quint(pct):
    q = np.full(len(tt), "NA", dtype=object)
    v = pct[s_idx, ii]
    for lo, hi, lab in [(0,.2,"Q1_small"),(.2,.4,"Q2"),(.4,.6,"Q3"),(.6,.8,"Q4"),(.8,1.01,"Q5_large")]:
        q[np.isfinite(v) & (v >= lo) & (v < hi)] = lab
    return q
group_table("amt20_pctile_UNVERIFIED_mktcap_proxy", quint(amt_pct),
            ["Q1_small","Q2","Q3","Q4","Q5_large","NA"])
group_table("amt_per_price20_pctile_UNVERIFIED", quint(amtp_pct),
            ["Q1_small","Q2","Q3","Q4","Q5_large","NA"])
seg = np.where(years <= 2023, "2021-23", "2024-26")
group_table("segment", seg, ["2021-23", "2024-26"])

# ---------- 后续收益与剔除损失 ----------
def fwd(h):
    ok = (tt + h <= e0) & traded_t
    r = np.full(len(tt), np.nan)
    ent_adj = P[s_idx, ii]*O[tt, ii]/Cf[s_idx, ii]
    r[ok] = P[tt[ok]+h, ii[ok]]/ent_adj[ok]-1
    return r, ok

def stat_line(tag, r, m):
    x = r[m & np.isfinite(r)]
    if len(x) == 0:
        log(f"{tag} n=0"); return None
    log(f"{tag} n={len(x)} mean={x.mean():+.4f} med={np.median(x):+.4f} "
        f"win={np.mean(x > 0):.4f} p10={np.percentile(x,10):+.4f} p90={np.percentile(x,90):+.4f} "
        f"net_mean_cost025={x.mean()-COSTS[0]:+.4f} net_mean_cost05={x.mean()-COSTS[1]:+.4f} "
        f"net_mean_cost1={x.mean()-COSTS[2]:+.4f}")
    return x

for h in (5, 10):
    r, ok = fwd(h)
    log(f"FWD h={h} valid={int(ok.sum())} excluded_horizon_end={int((traded_t & (tt+h > e0)).sum())} "
        f"excluded_not_traded_t={int((~traded_t).sum())} "
        f"exit_not_traded={int((~traded[tt[ok]+h, ii[ok]]).sum())}")
    xs = {c: stat_line(f"FWD{h} {c}", r, cls == c) for c in
          ("buyable", "open_lu_not_one", "one_word")}
    b, ow = xs["buyable"], xs["one_word"]
    pool = stat_line(f"FWD{h} pooled_all_traded_t_hypothetical", r, traded_t)
    excl_ow = stat_line(f"FWD{h} pooled_excl_one_word_buyable_plus_openlu", r,
                        np.isin(cls, ["buyable", "open_lu_not_one"]))
    log(f"FWD{h} EXCL_ONEWORD_ONLY pooled_all_minus_excl_oneword_mean={pool.mean()-excl_ow.mean():+.4f} "
        f"excl_oneword_minus_buyable_mean={excl_ow.mean()-b.mean():+.4f}")
    log(f"FWD{h} DIFF one_word_minus_buyable mean={ow.mean()-b.mean():+.4f} "
        f"med={np.median(ow)-np.median(b):+.4f}")
    log(f"FWD{h} EXCLUSION_LOSS pooled_mean_minus_buyable_mean={pool.mean()-b.mean():+.4f} "
        f"pooled_med_minus_buyable_med={np.median(pool)-np.median(b):+.4f} "
        f"one_word_share_of_valid={len(ow)/len(pool):.4f} "
        f"contribution_share_x_diff={len(ow)/len(pool)*(ow.mean()-b.mean()):+.4f}")
    # 按年/两段差值（均值）
    for lab, m in [(str(y), years == y) for y in range(2021, 2027)] + \
                  [("2021-23", seg == "2021-23"), ("2024-26", seg == "2024-26")]:
        rb = r[m & (cls == "buyable")]; ro = r[m & (cls == "one_word")]
        rb, ro = rb[np.isfinite(rb)], ro[np.isfinite(ro)]
        if len(rb) and len(ro):
            log(f"FWD{h} YEAR {lab} n_buy={len(rb)} mean_buy={rb.mean():+.4f} "
                f"n_one={len(ro)} mean_one={ro.mean():+.4f} diff={ro.mean()-rb.mean():+.4f} "
                f"med_buy={np.median(rb):+.4f} med_one={np.median(ro):+.4f}")
    # 按amt20五分位差值
    q = quint(amt_pct)
    for lab in ["Q1_small","Q2","Q3","Q4","Q5_large"]:
        m = q == lab
        rb = r[m & (cls == "buyable")]; ro = r[m & (cls == "one_word")]
        rb, ro = rb[np.isfinite(rb)], ro[np.isfinite(ro)]
        if len(rb) and len(ro):
            log(f"FWD{h} AMTQ {lab} n_buy={len(rb)} mean_buy={rb.mean():+.4f} "
                f"n_one={len(ro)} mean_one={ro.mean():+.4f} diff={ro.mean()-rb.mean():+.4f}")
    # 周聚合差值t（同周两组均值差，缓解同日聚集；仍有重叠持有期相关）
    wk = np.array([days[t][:4] + "-" + str(np.datetime64(days[t], "W")) for t in tt])
    diffs = []
    for w in sorted(set(wk.tolist())):
        m = wk == w
        rb = r[m & (cls == "buyable")]; ro = r[m & (cls == "one_word")]
        rb, ro = rb[np.isfinite(rb)], ro[np.isfinite(ro)]
        if len(rb) >= 3 and len(ro) >= 3:
            diffs.append(ro.mean()-rb.mean())
    diffs = np.array(diffs)
    if len(diffs) > 2:
        tstat = stats.ttest_1samp(diffs, 0).statistic
        log(f"FWD{h} WEEKLY_DIFF weeks={len(diffs)} mean_weekly_diff={diffs.mean():+.4f} "
            f"med_weekly_diff={np.median(diffs):+.4f} t={tstat:.3f} "
            f"share_weeks_positive={np.mean(diffs > 0):.4f}")

# ---------- 敏感性子集（只计数+一字率+h10差值） ----------
def subset(tag, ev_s2):
    ev2 = ev_s2[ss] & ~ISST[ts]
    a, bidx = np.where(ev2); t2 = ts[a]
    ow = one_word[t2, bidx]; by = buyable[t2, bidx]
    log(f"SENS {tag} n={len(t2)} one_word_share={ow.mean() if len(t2) else float('nan'):.4f} "
        f"buyable_share={by.mean() if len(t2) else float('nan'):.4f}")
subset("close_lu_no_sealed_req", base_main & traded & ~ISST & close_lu)
subset("close_lu_not_sealed_only", base_main & traded & ~ISST & close_lu & ~sealed_close)
subset("raw_close_ge3", ev_s & np.isfinite(RAW) & (RAW >= 3))

log("NOTE one_word组收益为假设开盘可买的反事实、实际不可得; open_lu_not_one可买性未核实"
    "(排队成交未知); 市值字段缺失, 分组为成交额代理未核实; 未做奇偶分半, 不称过线候选; "
    "事件重叠/同日聚集使逐笔t不可用, 只报周聚合差值t")

with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt")
