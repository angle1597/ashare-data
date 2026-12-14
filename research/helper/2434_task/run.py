#!/usr/bin/env python3
"""2434 财报披露窗口(季报前后10交易日)内冷门候选表现与窗口外对照, 含退市样本。
定义事前写定(不扫窗口参数): 候选入场日t距该股最近季报披露日<=10交易日为窗口内,
  >10为窗口外, 无财报记录为未知(单列, 不并入任一组)。
披露日口径: 本地fin数据 ~/workspace/18w-work/data/fin_bs.csv.gz 的pubDate
  (PIT公告日, statDate为季报期末日不用作披露日); 同股同pubDate去重(年报/Q1同日等);
  pubDate映射到>=pubDate的首个面板交易日索引disc_idx(周末/假日披露以下一交易日计),
  距离=|t-disc_idx|(交易日数), 最近者取绝对距离最小(并列取较早披露日)。
  注意: 最近披露日可为入场之后(事后分类), 故窗口内/外只取组合是诊断对照,
  不是入场时可执行的过滤规则(未来实际披露日入场时未知), 不称策略/不报过线。
冷门引擎复用2394 canonical全宇宙: 8槽各1/8持10日, 信号s收盘候选->t=s+1开盘入场,
  大盘门above[s], 候选先过滤次日开盘可成交再rng((seed,t))抽, 30种子,
  截尾累乘价P, 成本卖出cap*=(1+r-cost), 基线0.5%中位2.8759 assert。
三组组合: 基线(全部候选)/只取窗口内/只取窗口外; 随机对照=elig同门同可成交
  并按同一窗口分类过滤(基线随机=elig全部, 同2394)。成本0.25/0.5/1%并行。
候选事件层: 门开且可成交的全部候选股日, 假设同引擎入场t开盘/持10日收盘卖
  (跌停封死/停牌顺延, 期末2026-11-30强制标记), 单笔净=r-cost,
  log贡献=sum log(1+r-cost)(事件层等权假设, 非组合终值对数)。
基线入选笔层: 30种子实际入选交易按窗口分类汇总(笔数报各种子中位与池化总数)。
数据 cache_full5_v2 + bs_aligned_v2 (sha256断言同2394) + fin_bs.csv.gz(sha记录),
主板前缀600/601/603/605/000/001/002/003含退市, 逐日真实isST(point-in-time)。
试验数: 3组x2mask(策略/随机)x30种子=180条净值(3档成本并行); 窗口参数=1个固定值
  (10交易日), 参数搜索=0, 阈值扫描=0, 未分半, 不做五线判定, 不报新过线。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
FFIN = f"{W}/data/fin_bs.csv.gz"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"),
               (FFIN, "a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e")):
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
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS groups=3(baseline/in/out)x2mask(strategy/random)x30seeds=180curves "
    "costs=3parallel window=10td_fixed param_search=0 threshold_scan=0 split_half=0")
log("NOTE 正式过线=0; 窗口分类含入场后最近披露日=事后诊断, 非可执行过滤; 不报新过线")
log("DEF in=|entry_idx-nearest_disc_idx|<=10 out=>10 unknown=no_fin_record; "
    "disc_idx=first panel trading day >= pubDate(PIT公告日)")

# 等权 + 大盘门 (2394原样)
m_eqw = main & traded & ~bad
mr_eqw = np.array([Rc[t, m_eqw[t]].mean() if m_eqw[t].any() else 0 for t in range(T)])
eqw = np.cumprod(1+mr_eqw[s0:e0+1])
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
ext_eqw = np.concatenate([[1.0], eqw])
eqw_mdd = float((ext_eqw/np.maximum.accumulate(ext_eqw)-1).min())
eqw_years = {}
for y in range(2021, 2027):
    idx = [i for i in range(s0, e0+1) if yrs[i] == y]
    eqw_years[y] = float(np.prod(1+mr_eqw[idx[0]:idx[-1]+1]))
log(f"EQW terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f} years=" +
    " ".join(f"{y}={eqw_years[y]:.4f}" for y in eqw_years))

# ---------- 冷门池 (2394原样) ----------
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
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)

def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

# ---------- 财报披露日 ----------
fin = pd.read_csv(FFIN, dtype={"code": str, "pubDate": str, "statDate": str},
                  usecols=["code", "pubDate", "statDate"])
fin["c6"] = fin["code"].str[-6:]
log(f"FIN rows={len(fin)} codes={fin.c6.nunique()} pubDate={fin.pubDate.min()}..{fin.pubDate.max()} "
    f"statDate={fin.statDate.min()}..{fin.statDate.max()} "
    f"stat_months=" + ",".join(f"{k}={int(v)}" for k, v in fin.statDate.str[5:7].value_counts().sort_index().items()) +
    f" dup_code_stat={int(fin.duplicated(['c6','statDate']).sum())} "
    f"dup_code_pub={int(fin.duplicated(['c6','pubDate']).sum())}")
days_arr = np.array(days)
code_idx = {}
for i, s in enumerate(syms): code_idx.setdefault(s[-6:], i)
# signed distance to nearest disclosure (entry - disc), nan=unknown
SDIST = np.full((T, N), np.nan)
fin_codes_in_panel = 0; disc_events = 0; disc_after_panel = 0
for c6, g in fin.groupby("c6"):
    if c6 not in code_idx: continue
    fin_codes_in_panel += 1
    pubs = np.array(sorted(g["pubDate"].unique()))
    disc = np.searchsorted(days_arr, pubs)  # first trading day >= pubDate
    disc_after_panel += int((disc >= T).sum())
    disc = disc[disc < T]
    disc_events += len(disc)
    if len(disc) == 0: continue
    i = code_idx[c6]
    tt = np.arange(T)
    pos = np.searchsorted(disc, tt)
    cand = []
    # next disclosure (pos) and prev (pos-1); tie -> earlier (prev)
    nxt = np.where(pos < len(disc), disc[np.minimum(pos, len(disc)-1)], 10**9)
    prv = np.where(pos > 0, disc[np.maximum(pos-1, 0)], -10**9)
    d_nxt = nxt - tt; d_prv = tt - prv
    SDIST[:, i] = np.where(d_prv <= d_nxt, d_prv, -d_nxt)  # +after disc, -before disc
known = np.isfinite(SDIST)
in_win = known & (np.abs(SDIST) <= 10)
out_win = known & (np.abs(SDIST) > 10)
log(f"FIN_PANEL codes_in_panel={fin_codes_in_panel}/{N} codes_no_fin={N-fin_codes_in_panel} "
    f"disc_events_dedup_in_panel={disc_events} disc_after_panel_end={disc_after_panel}")

# 退市/长停牌代理: 区间内交易过但末次交易早于2026-11-30
last_traded = np.full(N, -1)
for i in range(N):
    idx = np.where(traded[s0:e0+1, i])[0]
    if len(idx): last_traded[i] = idx[-1] + s0
delist_proxy = (last_traded >= s0) & (last_traded < e0)
never_traded = last_traded < 0
log(f"DELIST_PROXY traded_in_window_but_last_before_{days[e0]}={int(delist_proxy.sum())} "
    f"never_traded_in_window={int(never_traded.sum())} "
    f"delist_proxy_with_fin={int((delist_proxy & known[e0]).sum())} "
    f"note=面板不可区分退市/长停牌, fin在退市后无新披露则距离只增")

def filter_cands(cands, keep_mat):
    out = [None]*T
    for t in range(T):
        if cands[t] is not None:
            idx = cands[t][keep_mat[t, cands[t]]]
            if len(idx): out[t] = idx
    return out

cands_all = cands_by_entry(mask)
rcands_all = cands_by_entry(elig)
GROUPS = {
    "baseline": (cands_all, rcands_all),
    "in": (filter_cands(cands_all, in_win), filter_cands(rcands_all, in_win)),
    "out": (filter_cands(cands_all, out_win), filter_cands(rcands_all, out_win)),
}
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
cand_stockdays = int(sum(mask[s].sum() for s in sig_days))
elig_stockdays = int(sum(elig[s].sum() for s in sig_days))
tradable_cands = [(t, int(i)) for t in range(s0, e0) if cands_all[t] is not None for i in cands_all[t]]
n_in = sum(1 for t, i in tradable_cands if in_win[t, i])
n_out = sum(1 for t, i in tradable_cands if out_win[t, i])
n_unk = len(tradable_cands) - n_in - n_out
log(f"FUNNEL univ_main={int(main.sum())} signal_days={len(sig_days)} gate_open={gate_open}/{len(sig_days)} "
    f"elig_stockdays={elig_stockdays} cand_stockdays={cand_stockdays} "
    f"gate_tradable_cand={len(tradable_cands)} in={n_in} out={n_out} unknown={n_unk} "
    f"in_share={n_in/len(tradable_cands):.4f} out_share={n_out/len(tradable_cands):.4f} "
    f"unknown_share={n_unk/len(tradable_cands):.4f}")
for gname, (cd, rcd) in GROUPS.items():
    log(f"FUNNEL_GROUP {gname} cand_entry_stockdays={sum(len(x) for x in cd if x is not None)} "
        f"cand_entry_days={sum(1 for x in cd if x is not None)} "
        f"rand_entry_stockdays={sum(len(x) for x in rcd if x is not None)} "
        f"rand_entry_days={sum(1 for x in rcd if x is not None)}")
# 候选中的退市代理构成
for lab, sel in (("in", in_win), ("out", out_win)):
    lst = [(t, i) for t, i in tradable_cands if sel[t, i]]
    log(f"CAND_DELIST {lab} n={len(lst)} delist_proxy={sum(1 for t,i in lst if delist_proxy[i])} "
        f"share={sum(1 for t,i in lst if delist_proxy[i])/max(len(lst),1):.4f}")

# ---------- 8槽引擎 (2394原样 + 记录交易) ----------
def run_cold(cands_, K=8, Hd=10, nsim=30):
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        ent_day = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0; trades = []; occ = 0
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
            occ += sum(1 for j in range(K) if hold[j] >= 0)
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
                    trades.append(dict(en=int(ent_day[j]), ex=int(t), i=int(i), r=float(r)))
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, trades=trades, occ=occ/(K*(e0-s0+1)),
                            n_open=int(sum(1 for j in range(K) if hold[j] >= 0))))
    return np.array(curves), stats_l

# ---------- 统一统计 ----------
dts = days[s0:e0+1]
def wk_groups():
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
GROUPS_WK = wk_groups()
def weekly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS_WK]
                     for k in range(len(curves))])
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

results = dict(task="2434 财报披露窗口内/外冷门候选对照 (窗口10交易日固定, 不扫参数)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0]),
               fin=dict(rows=int(len(fin)), codes=int(fin.c6.nunique()),
                        pub_min=str(fin.pubDate.min()), pub_max=str(fin.pubDate.max()),
                        codes_in_panel=int(fin_codes_in_panel),
                        disc_events=int(disc_events)),
               funnel=dict(elig_stockdays=elig_stockdays, cand_stockdays=cand_stockdays,
                           gate_open=gate_open, signal_days=len(sig_days),
                           gate_tradable_cand=len(tradable_cands), n_in=n_in,
                           n_out=n_out, n_unknown=n_unk),
               delist_proxy=int(delist_proxy.sum()),
               costs=list(COSTS), nweeks=len(GROUPS_WK),
               trials="3groups x2mask x30seeds=180curves, 3costs parallel; window=10 fixed; no param search",
               eqw=dict(terminal=float(eqw[-1]), mdd=eqw_mdd,
                        years={str(y): eqw_years[y] for y in eqw_years}),
               rolling_oos="未核实（本项未做滚动样本外）", groups={})

w_eqw = weekly(eqw[None, :])[0]
for gname, (cd, rcd) in GROUPS.items():
    curves, st = run_cold(cd)
    rcurves, rst = run_cold(rcd)
    by = {c: curves[:, :, i] for i, c in enumerate(COSTS)}
    rby = {c: rcurves[:, :, i] for i, c in enumerate(COSTS)}
    log(f"SELECTED {gname} trades_med={np.median([x['ntr'] for x in st]):.0f} "
        f"trades_range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
        f"rand_trades_med={np.median([x['ntr'] for x in rst]):.0f} "
        f"occ_med={np.median([x['occ'] for x in st]):.4f} "
        f"rand_occ_med={np.median([x['occ'] for x in rst]):.4f} "
        f"open_slots_med={np.median([x['n_open'] for x in st]):.0f}")
    rec = dict(trades_med=float(np.median([x["ntr"] for x in st])),
               trades_min=int(min(x["ntr"] for x in st)),
               trades_max=int(max(x["ntr"] for x in st)),
               rand_trades_med=float(np.median([x["ntr"] for x in rst])),
               occ_med=float(np.median([x["occ"] for x in st])), costs={})
    for cost in COSTS:
        cur = by[cost]; fin_v = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly(cur); wr = weekly(rby[cost])
        t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
        te = [stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(cur))]
        tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))]
        segs, yrs_out = seg_year_curve(cur)
        rfin = rby[cost][:, -1]
        r = dict(med=float(np.median(fin_v)), p10=float(np.percentile(fin_v, 10)),
                 p90=float(np.percentile(fin_v, 90)),
                 mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                 segs=segs, yrs=yrs_out,
                 wk_t_vs0_med=float(np.median(t0)),
                 wk_t_vsEQW_med=float(np.median(te)),
                 wk_t_vsEQW_p10=float(np.percentile(te, 10)),
                 wk_t_vsEQW_p90=float(np.percentile(te, 90)),
                 eqw_terminal=float(eqw[-1]),
                 diff_vs_eqw=float(np.median(fin_v)-eqw[-1]),
                 ratio_vs_eqw=float(np.median(fin_v)/eqw[-1]),
                 rand_med=float(np.median(rfin)),
                 rand_p10=float(np.percentile(rfin, 10)),
                 rand_p90=float(np.percentile(rfin, 90)),
                 rand_inc=float(np.median(fin_v)-np.median(rfin)),
                 wk_t_vsRAND_med=float(np.median(tr)))
        rec["costs"][str(cost)] = r
        log(f"GROUP {gname} cost={cost} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} "
            f"mdd_med={r['mdd_med']:.4f} mdd_worst={r['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={r['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={r['wk_t_vsEQW_med']:.3f} "
            f"wk_t_vsEQW_p10={r['wk_t_vsEQW_p10']:.3f} wk_t_vsEQW_p90={r['wk_t_vsEQW_p90']:.3f} "
            f"eqw={r['eqw_terminal']:.4f} diff_vs_eqw={r['diff_vs_eqw']:+.4f} ratio_vs_eqw={r['ratio_vs_eqw']:.4f} "
            f"rand_med={r['rand_med']:.4f} rand_p10={r['rand_p10']:.4f} rand_p90={r['rand_p90']:.4f} "
            f"rand_inc={r['rand_inc']:+.4f} wk_t_vsRAND_med={r['wk_t_vsRAND_med']:.3f}")
    results["groups"][gname] = rec
    if gname == "baseline":
        base_med05 = rec["costs"]["0.005"]["med"]
        log(f"ASSERT baseline_med_0.5pct={base_med05:.4f} expected=2.8759")
        assert round(base_med05, 4) == 2.8759, "baseline mismatch STOP"
        base_stats = st

# ---------- 候选事件层 ----------
def event_return(t, i, Hd=10):
    ent = P[t-1, i]*O[t, i]/Cf[t-1, i]
    x = t + Hd
    while x < e0 and not (traded[x, i] and not dnS[x, i]):
        x += 1
    x = min(x, e0)
    return float(P[x, i]/ent - 1), x

def trade_stats(pairs, label):
    """pairs: list of (en, i, r). 报三档净均值/中位/胜率/log贡献 + 两段(0.5%)。"""
    out = {}
    if not pairs:
        log(f"{label} n=0"); return out
    r = np.array([p[2] for p in pairs]); en = np.array([p[0] for p in pairs])
    yr = yrs[en]
    for cost in COSTS:
        net = r - cost
        out[str(cost)] = dict(n=int(len(r)), net_mean=float(net.mean()),
                              net_med=float(np.median(net)),
                              win=float(np.mean(net > 0)),
                              log_sum=float(np.sum(np.log(np.maximum(1+net, 1e-12)))),
                              log_mean=float(np.mean(np.log(np.maximum(1+net, 1e-12)))))
    seg = {}
    for lab, m in (("2021-23", yr <= 2023), ("2024-26", yr >= 2024)):
        if m.any():
            net = r[m] - 0.005
            seg[lab] = dict(n=int(m.sum()), net_mean=float(net.mean()),
                            net_med=float(np.median(net)), win=float(np.mean(net > 0)),
                            log_sum=float(np.sum(np.log(np.maximum(1+net, 1e-12)))))
    out["seg05"] = seg
    a, b, c = out["0.0025"], out["0.005"], out["0.01"]
    log(f"{label} n={len(r)} gross_mean={r.mean():+.4f} gross_med={np.median(r):+.4f} "
        f"net025_mean={a['net_mean']:+.4f} net025_med={a['net_med']:+.4f} win025={a['win']:.4f} log025={a['log_sum']:+.4f} "
        f"net05_mean={b['net_mean']:+.4f} net05_med={b['net_med']:+.4f} win05={b['win']:.4f} log05={b['log_sum']:+.4f} log05_mean={b['log_mean']:+.4f} "
        f"net1_mean={c['net_mean']:+.4f} net1_med={c['net_med']:+.4f} win1={c['win']:.4f} log1={c['log_sum']:+.4f} "
        f"seg21-23_n={seg.get('2021-23',{}).get('n',0)} seg21-23_net05_mean={seg.get('2021-23',{}).get('net_mean',float('nan')):+.4f} "
        f"seg21-23_win05={seg.get('2021-23',{}).get('win',float('nan')):.4f} seg21-23_log05={seg.get('2021-23',{}).get('log_sum',float('nan')):+.4f} "
        f"seg24-26_n={seg.get('2024-26',{}).get('n',0)} seg24-26_net05_mean={seg.get('2024-26',{}).get('net_mean',float('nan')):+.4f} "
        f"seg24-26_win05={seg.get('2024-26',{}).get('win',float('nan')):.4f} seg24-26_log05={seg.get('2024-26',{}).get('log_sum',float('nan')):+.4f}")
    return out

ev_pairs = {"in": [], "out": [], "unknown": [], "in_before": [], "in_after": []}
for t, i in tradable_cands:
    r, x = event_return(t, i)
    if in_win[t, i]:
        ev_pairs["in"].append((t, i, r))
        ev_pairs["in_before" if SDIST[t, i] < 0 else "in_after"].append((t, i, r))
    elif out_win[t, i]:
        ev_pairs["out"].append((t, i, r))
    else:
        ev_pairs["unknown"].append((t, i, r))
results["event_candidates"] = {}
for k in ("in", "out", "unknown", "in_before", "in_after"):
    results["event_candidates"][k] = trade_stats(ev_pairs[k], f"EVENT_CAND {k}")
# log贡献占比 (0.5%, in+out)
li = results["event_candidates"]["in"]["0.005"]["log_sum"]
lo = results["event_candidates"]["out"]["0.005"]["log_sum"]
log(f"EVENT_LOG_SHARE05 in={li:+.4f} out={lo:+.4f} in_share_of_inplusout={li/(li+lo):.4f} "
    f"note=事件层等权假设log和, 非8槽组合终值对数")

# ---------- 基线入选笔层 ----------
sel_pairs = {"in": [], "out": [], "unknown": []}
per_seed = {"in": [], "out": [], "unknown": []}
per_seed_log05 = {"in": [], "out": []}
for st_ in base_stats:
    cnt = {"in": 0, "out": 0, "unknown": 0}; lg = {"in": 0.0, "out": 0.0}
    for tr_ in st_["trades"]:
        t, i, r = tr_["en"], tr_["i"], tr_["r"]
        k = "in" if in_win[t, i] else ("out" if out_win[t, i] else "unknown")
        sel_pairs[k].append((t, i, r)); cnt[k] += 1
        if k in lg: lg[k] += float(np.log(max(1+r-0.005, 1e-12)))
    for k in cnt: per_seed[k].append(cnt[k])
    for k in lg: per_seed_log05[k].append(lg[k])
results["selected_baseline"] = {}
for k in ("in", "out", "unknown"):
    log(f"SELECTED_CLASS {k} per_seed_med={np.median(per_seed[k]):.0f} "
        f"per_seed_range={min(per_seed[k])}..{max(per_seed[k])} pooled={len(sel_pairs[k])}")
    results["selected_baseline"][k] = trade_stats(sel_pairs[k], f"SELECTED_TRADE {k}")
for k in ("in", "out"):
    log(f"SELECTED_LOG05_PERSEED {k} med={np.median(per_seed_log05[k]):+.4f} "
        f"p10={np.percentile(per_seed_log05[k],10):+.4f} p90={np.percentile(per_seed_log05[k],90):+.4f} "
        f"note=单种子入选笔log(1+r-0.5%)和, 8槽终值=槽终值均值故不等于log终值")

log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
