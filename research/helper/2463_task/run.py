#!/usr/bin/env python3
"""2463 amt最低尾band1候选特征画像与band5对照(价格/ST邻近/停牌/退市邻近), 只画像不删档.
复用2458候选口径: elig内 r20分位>0.6 且 off60分位<=0.2 且 amt_raw分位 band1=(0,0.04] / band5=(0.16,0.20]
(分位在各宇宙full/odd/even elig内重算); elig=traded,nhist>=120,bad60==0,r20/off60有限,主板,~isST,raw close_bs>=3,amt_raw>0.
画像单位=信号日s候选股票日(2458同: s in [2020-12-31..2026-11-26]即s0-1..e0-2, 共1430信号日);
另报门开且次日可成交子集的退出延迟(2458单笔事件同口径). 候选数assert对2458: full 811/2270, odd 431/1181, even 404/1112.
特征事前写定(固定窗60/250面板日, 固定价桶3.6/4/5/10元, 不扫阈值):
 价格: raw close_bs[s] 分布, <3.6/<4/<5/<10占比(elig已>=3), 距3元线 RAW/3-1;
 amt_raw(20日均成交额/100, 引擎单位)与r20/off60/nhist分布(对照组可比性);
 ST邻近: 当前ST已被elig剔除; 过去60/250日曾ST占比、此前曾ST占比、距上次ST天数(有史者中位);
   未来60/250日内转ST占比(事后诊断, 含未来信息, 不可交易; 分母限s+窗<T可完整观测者);
 停牌: 非traded(~(C有限&V>0))为停牌代理; 过去60/250日非traded天数分布与>=5/>=20占比;
   未来10/60日非traded天数(事后, 分母限可完整观测); 门开可成交事件退出延迟x-(t+10)分布;
 退市邻近: 真实退市日不在数据内(未核实), 用末次traded日last_i代理: last_i-s<=60/<=250占比
   (分母限s+窗<T), 末60面板日无成交(last_i<=T-61)占比, days_to_last中位(右删失, 只作量级);
 集中度: 不同股票数, 每股候选次数中位/最大, 出现>=5次股票贡献占比, 单股最高占比, 逐年候选数.
只描述band1-band5差, 不做显著性推断(事件按股/日聚类), 不删档不改规则不选档不报新过线不判五线.
试验数: 2档x3宇宙画像 + 退出延迟2x3; 参数搜索=0 阈值扫描=0 删档规则测试=0.
P2参照: 读../helper2458/results.json的band1/band5全格数值入results.json[p2_ref](报告P2表同源复制).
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
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
UNIV = [("full", None), ("odd", 1), ("even", 0)]
BANDS = {"band1": (0.0, 0.04), "band5": (0.16, 0.20)}
EXPECT_CAND = {("band1","full"):811, ("band5","full"):2270, ("band1","odd"):431,
               ("band5","odd"):1181, ("band1","even"):404, ("band5","even"):1112}
EXPECT_TRAD = {("band1","full"):547, ("band5","full"):1568, ("band1","odd"):272,
               ("band5","odd"):829, ("band1","even"):287, ("band5","even"):781}
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]}")
log(f"PARITY odd={int((parity==1).sum())} even={int((parity==0).sum())}")
log("TRIALS profile 2bands(band1,band5)x3univ + exit_delay 2x3; param_search=0 threshold_scan=0 deletion_rule_test=0")
log("NOTE 只画像不删档不改规则不选档; 未来ST/停牌/退市邻近为事后诊断含未来信息不可交易; 不报新过线不判五线")

# 大盘门(同2458, 仅用于门开可成交子集/退出延迟)
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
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
elig_base = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
             & main & (~ISST) & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0))
def pct_within(x, elig_):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig_[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
log(f"SIGNAL_DAYS {len(sig_days)} {days[sig_days[0]]}..{days[sig_days[-1]]} gate_open={gate_open}/{len(sig_days)}")

# ---- 特征矩阵(与宇宙无关, 逐股票日) ----
not_traded = ~traded
def win_sum(x, w, direction):
    """past: [s-w, s-1] 之和; future: [s+1, s+w] 之和. 边界外按0(分母另行限可观测)."""
    cs = np.vstack([np.zeros((1, N)), np.cumsum(x, 0, dtype=float)])  # cs[k]=sum x[:k]
    out = np.zeros((T, N))
    idx = np.arange(T)
    if direction == "past":
        lo = np.maximum(idx-w, 0); out = cs[idx] - cs[lo]
    else:
        hi = np.minimum(idx+1+w, T); out = cs[hi] - cs[idx+1]
    return out
st_past60 = win_sum(ISST, 60, "past"); st_past250 = win_sum(ISST, 250, "past")
st_fut60 = win_sum(ISST, 60, "future"); st_fut250 = win_sum(ISST, 250, "future")
st_ever_before = np.vstack([np.zeros((1, N), bool), np.maximum.accumulate(ISST, 0)[:-1]])
# 距上次ST天数: 无史=-1
last_st = np.full((T, N), -1, dtype=int); cur = np.full(N, -10**9)
for t in range(T):
    last_st[t] = np.where(cur > -10**8, t-cur, -1)
    cur = np.where(ISST[t], t, cur)
nt_past60 = win_sum(not_traded, 60, "past"); nt_past250 = win_sum(not_traded, 250, "past")
nt_fut10 = win_sum(not_traded, 10, "future"); nt_fut60 = win_sum(not_traded, 60, "future")
# 末次traded日
last_idx = np.full(N, -1)
for i in range(N):
    w = np.where(traded[:, i])[0]
    if len(w): last_idx[i] = w[-1]
stopped60 = last_idx <= T-61  # 末60面板日无成交: 退市样代理(真实退市日未核实)
log(f"DELIST_PROXY stocks_last_trade_le_T-61={int(stopped60.sum())}/{N} last_day={days[-1]} T-61={days[T-61]}")

def dist(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) == 0: return dict(n=0)
    return dict(n=int(len(v)), med=float(np.median(v)), p10=float(np.percentile(v, 10)),
                p90=float(np.percentile(v, 90)), mean=float(v.mean()))
def share(mask):
    mask = np.asarray(mask, bool)
    return dict(n=int(len(mask)), k=int(mask.sum()), frac=float(mask.mean()) if len(mask) else None)

results = dict(task="2463 amt最低尾band1候选特征画像与band5对照 价格/ST邻近/停牌/退市邻近 只画像不删档",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0],
                          odd=int((parity == 1).sum()), even=int((parity == 0).sum())),
               trials="profile 2bands x3univ + exit_delay 2x3; no param search; no threshold scan; no deletion rule test",
               note="未来ST/停牌/退市邻近为事后诊断(含未来信息,不可交易); 真实退市日未核实,用末次traded代理; 不删档不改规则不报新过线",
               rolling_oos="未核实（本项未做滚动样本外）",
               profiles={})

for uname, par in UNIV:
    pm = np.ones(N, bool) if par is None else (parity == par)
    elig = elig_base & pm[None, :]
    pr, pa, po = pct_within(r20, elig), pct_within(amt_raw, elig), pct_within(off60, elig)
    for bname, (lo, hi) in BANDS.items():
        mask = elig & (pr > 0.6) & (pa > lo) & (pa <= hi) & (po <= 0.2)
        ss, ii = [], []
        for s in sig_days:
            idx = np.where(mask[s])[0]
            ss += [s]*len(idx); ii += list(idx)
        ss = np.array(ss); ii = np.array(ii)
        cand = len(ss)
        trad = int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))
        log(f"FUNNEL {bname} {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
            f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} cand_stockdays={cand} "
            f"gate_open_days={gate_open}/{len(sig_days)} gate_tradable_stockdays={trad}")
        assert cand == EXPECT_CAND[(bname, uname)], f"cand mismatch {bname} {uname} {cand}"
        assert trad == EXPECT_TRAD[(bname, uname)], f"trad mismatch {bname} {uname} {trad}"
        # 退出延迟(门开可成交事件, 同2458单笔离场)
        delays = []
        for s in sig_days:
            if not above[s]: continue
            t = s+1
            for i in np.where(mask[s] & tradable_entry[t])[0]:
                x = t+10
                while x < e0 and not (traded[x, i] and not dnS[x, i]): x += 1
                if x > e0: x = e0
                delays.append(x-(t+10))
        delays = np.array(delays)
        assert len(delays) == trad
        price = RAW[ss, ii]
        fut60_ok = ss+60 < T; fut250_ok = ss+250 < T; fut10_ok = ss+10 < T
        dlast = last_idx[ii]-ss
        cnt_per_stock = pd.Series(ii).value_counts()
        prof = dict(
            cand_stockdays=cand, gate_tradable_stockdays=trad,
            elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
            distinct_stocks=int(len(cnt_per_stock)),
            per_stock_med=float(cnt_per_stock.median()), per_stock_max=int(cnt_per_stock.max()),
            top_stock_share=float(cnt_per_stock.max()/cand),
            share_from_ge5_stocks=float(cnt_per_stock[cnt_per_stock >= 5].sum()/cand),
            by_year={str(y): int((yrs[ss] == y).sum()) for y in range(2021, 2027)},
            by_year_share={str(y): float((yrs[ss] == y).mean()) for y in range(2021, 2027)},
            amt_pct=dist(pa[ss, ii]), amt_raw=dist(amt_raw[ss, ii]),
            amt_yi_med=float(np.median(amt_raw[ss, ii])/1e6),
            r20=dist(r20[ss, ii]), off60=dist(off60[ss, ii]), nhist=dist(nhist[ss, ii]),
            price=dist(price), dist_to_3=dist(price/3-1),
            price_lt36=share(price < 3.6), price_lt4=share(price < 4),
            price_lt5=share(price < 5), price_lt10=share(price < 10),
            st_past60=share(st_past60[ss, ii] > 0), st_past250=share(st_past250[ss, ii] > 0),
            st_ever_before=share(st_ever_before[ss, ii]),
            days_since_st=dist(last_st[ss, ii][last_st[ss, ii] >= 0]),
            st_fut60=share(st_fut60[ss[fut60_ok], ii[fut60_ok]] > 0),
            st_fut250=share(st_fut250[ss[fut250_ok], ii[fut250_ok]] > 0),
            nt_past60=dist(nt_past60[ss, ii]), nt_past60_ge5=share(nt_past60[ss, ii] >= 5),
            nt_past250=dist(nt_past250[ss, ii]), nt_past250_ge20=share(nt_past250[ss, ii] >= 20),
            nt_fut10=dist(nt_fut10[ss[fut10_ok], ii[fut10_ok]]),
            nt_fut10_any=share(nt_fut10[ss[fut10_ok], ii[fut10_ok]] > 0),
            nt_fut60=dist(nt_fut60[ss[fut60_ok], ii[fut60_ok]]),
            nt_fut60_ge5=share(nt_fut60[ss[fut60_ok], ii[fut60_ok]] >= 5),
            exit_delay=dist(delays), exit_delay_gt0=share(delays > 0),
            exit_delay_ge5=share(delays >= 5), exit_delay_max=int(delays.max()),
            delist_le60=share(dlast[fut60_ok] <= 60),
            delist_le250=share(dlast[fut250_ok] <= 250),
            stopped60_stock=share(stopped60[ii]),
            days_to_last=dist(dlast),
        )
        results["profiles"].setdefault(bname, {})[uname] = prof
        p = prof
        log(f"PROFILE {bname} {uname} cand={cand} distinct={p['distinct_stocks']} per_stock_med={p['per_stock_med']:.1f} "
            f"per_stock_max={p['per_stock_max']} top_share={p['top_stock_share']:.4f} ge5_share={p['share_from_ge5_stocks']:.4f} "
            f"by_year=" + ",".join(f"{y}:{p['by_year'][str(y)]}({p['by_year_share'][str(y)]:.4f})" for y in range(2021, 2027)))
        log(f"PROFILE {bname} {uname} amt_pct_med={p['amt_pct']['med']:.4f} amt_raw_med={p['amt_raw']['med']:.1f} "
            f"amt_raw_p10={p['amt_raw']['p10']:.1f} amt_raw_p90={p['amt_raw']['p90']:.1f} amt_yi_med={p['amt_yi_med']:.4f} "
            f"r20_med={p['r20']['med']:+.4f} off60_med={p['off60']['med']:+.4f} nhist_med={p['nhist']['med']:.0f}")
        log(f"PROFILE {bname} {uname} price_med={p['price']['med']:.2f} price_p10={p['price']['p10']:.2f} price_p90={p['price']['p90']:.2f} "
            f"price_mean={p['price']['mean']:.2f} dist3_med={p['dist_to_3']['med']:+.4f} "
            f"lt3.6={p['price_lt36']['frac']:.4f}({p['price_lt36']['k']}) lt4={p['price_lt4']['frac']:.4f}({p['price_lt4']['k']}) "
            f"lt5={p['price_lt5']['frac']:.4f}({p['price_lt5']['k']}) lt10={p['price_lt10']['frac']:.4f}({p['price_lt10']['k']})")
        log(f"PROFILE {bname} {uname} st_past60={p['st_past60']['frac']:.4f}({p['st_past60']['k']}) "
            f"st_past250={p['st_past250']['frac']:.4f}({p['st_past250']['k']}) st_ever_before={p['st_ever_before']['frac']:.4f}({p['st_ever_before']['k']}) "
            f"days_since_st_med={p['days_since_st'].get('med', float('nan')):.0f}(n={p['days_since_st']['n']}) "
            f"st_fut60={p['st_fut60']['frac']:.4f}({p['st_fut60']['k']}/{p['st_fut60']['n']}) "
            f"st_fut250={p['st_fut250']['frac']:.4f}({p['st_fut250']['k']}/{p['st_fut250']['n']})")
        log(f"PROFILE {bname} {uname} nt_past60_med={p['nt_past60']['med']:.0f} nt_past60_mean={p['nt_past60']['mean']:.2f} "
            f"nt_past60_ge5={p['nt_past60_ge5']['frac']:.4f}({p['nt_past60_ge5']['k']}) "
            f"nt_past250_med={p['nt_past250']['med']:.0f} nt_past250_mean={p['nt_past250']['mean']:.2f} "
            f"nt_past250_ge20={p['nt_past250_ge20']['frac']:.4f}({p['nt_past250_ge20']['k']}) "
            f"nt_fut10_mean={p['nt_fut10']['mean']:.2f}(n={p['nt_fut10']['n']}) nt_fut10_any={p['nt_fut10_any']['frac']:.4f}({p['nt_fut10_any']['k']}/{p['nt_fut10_any']['n']}) "
            f"nt_fut60_mean={p['nt_fut60']['mean']:.2f}(n={p['nt_fut60']['n']}) nt_fut60_ge5={p['nt_fut60_ge5']['frac']:.4f}({p['nt_fut60_ge5']['k']}/{p['nt_fut60_ge5']['n']})")
        log(f"PROFILE {bname} {uname} exit_delay_med={p['exit_delay']['med']:.0f} exit_delay_mean={p['exit_delay']['mean']:.2f} "
            f"exit_delay_gt0={p['exit_delay_gt0']['frac']:.4f}({p['exit_delay_gt0']['k']}/{p['exit_delay_gt0']['n']}) "
            f"exit_delay_ge5={p['exit_delay_ge5']['frac']:.4f}({p['exit_delay_ge5']['k']}) exit_delay_max={p['exit_delay_max']}")
        log(f"PROFILE {bname} {uname} delist_le60={p['delist_le60']['frac']:.4f}({p['delist_le60']['k']}/{p['delist_le60']['n']}) "
            f"delist_le250={p['delist_le250']['frac']:.4f}({p['delist_le250']['k']}/{p['delist_le250']['n']}) "
            f"stopped60_stock={p['stopped60_stock']['frac']:.4f}({p['stopped60_stock']['k']}) "
            f"days_to_last_med={p['days_to_last']['med']:.0f} days_to_last_p10={p['days_to_last']['p10']:.0f}")

# band1-band5 差(描述性)
KEYS_FRAC = ["price_lt36","price_lt4","price_lt5","price_lt10","st_past60","st_past250",
             "st_ever_before","st_fut60","st_fut250","nt_past60_ge5","nt_past250_ge20",
             "nt_fut10_any","nt_fut60_ge5","exit_delay_gt0","exit_delay_ge5",
             "delist_le60","delist_le250","stopped60_stock"]
for uname, _ in UNIV:
    a = results["profiles"]["band1"][uname]; b = results["profiles"]["band5"][uname]
    log(f"DIFF band1-band5 {uname} price_med {a['price']['med']:.2f} vs {b['price']['med']:.2f} d={a['price']['med']-b['price']['med']:+.2f} "
        f"amt_raw_med {a['amt_raw']['med']:.1f} vs {b['amt_raw']['med']:.1f} ratio={a['amt_raw']['med']/b['amt_raw']['med']:.4f}")
    for k in KEYS_FRAC:
        log(f"DIFF band1-band5 {uname} {k} {a[k]['frac']:.4f} vs {b[k]['frac']:.4f} d_pp={(a[k]['frac']-b[k]['frac'])*100:+.2f}")
    log(f"DIFF band1-band5 {uname} nt_past60_mean {a['nt_past60']['mean']:.2f} vs {b['nt_past60']['mean']:.2f} "
        f"nt_fut10_mean {a['nt_fut10']['mean']:.2f} vs {b['nt_fut10']['mean']:.2f} "
        f"exit_delay_mean {a['exit_delay']['mean']:.2f} vs {b['exit_delay']['mean']:.2f} "
        f"r20_med {a['r20']['med']:+.4f} vs {b['r20']['med']:+.4f} off60_med {a['off60']['med']:+.4f} vs {b['off60']['med']:+.4f}")

# P2参照(2458 band1/band5, 报告P2表同源)
p2458 = os.path.expanduser("~/workspace/helper2458/results.json")
if os.path.exists(p2458):
    r58 = json.load(open(p2458))
    results["p2_ref"] = {b: r58["variants"][b] for b in ("baseline", "band1", "band5")}
    results["p2_ref_eqw"] = r58["eqw"]; results["p2_ref_nweeks"] = r58["nweeks"]
    for b in ("band1", "band5"):
        for uname, _ in UNIV:
            assert r58["variants"][b][uname]["cand_stockdays"] == EXPECT_CAND[(b, uname)]
    log("P2_REF loaded helper2458/results.json baseline/band1/band5 cand assert OK")
else:
    log("P2_REF helper2458/results.json NOT FOUND 未核实")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
