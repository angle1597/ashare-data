#!/usr/bin/env python3
"""2409 冷门候选前向纸面预注册表（冻结清单 + 最近可得候选试填）。

不改规则/不扫阈值/不换分半: 选股口径复用 2394 冷门62 canonical 八槽 +
2406 确定性 amt_raw 升序取票(纸面可执行版) + 2407 五万元整手主模型。
本脚本只做: (1) 校验冻结数据 sha 并按冻结口径算最近信号日候选漏斗;
(2) 用最近可完整计算的信号日试填一行纸面台账(入场价跨源时明标未核实);
(3) 从 2404-2407 results.json 原样打印历史锚(P2 表数字源)。
参数搜索=0。纸面 only, 不动真钱、不下单。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace")
F1 = f"{W}/18w-work/data/cache_full5_v2.npz"
F2 = f"{W}/18w-work/bs_aligned_v2.npz"
CSV3Y = f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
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
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)

# 大盘门 above[s]: 全主板等权水平 > 20日均线 (2394 原定义)
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma20 = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma20

# 冷门池 (2394 原样)
Hf = np.where(np.isfinite(H), H, Cf)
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
def pct_row(x, t):
    idx = np.where(elig[t])[0]
    p = np.full(N, np.nan)
    if len(idx) >= 300:
        o = np.argsort(np.argsort(x[t, idx])); p[idx] = (o+0.5)/len(idx)
    return p, idx

log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}")
log("FREEZE capital=50000 slots=8 slot0=6250 hold=10d select=amt_raw_asc(2406) "
    "lot=100 zero_share_occupied_to_exit(2407_main) param_search=0 paper_only=1")

# 最近 10 个信号日漏斗 (冻结面板内)
log("FUNNEL_LAST10 signal_day gate_above elig cand_mask")
cand_cache = {}
for s in range(T-10, T):
    pr, idx = pct_row(r20, s); pa, _ = pct_row(amt_raw, s); po, _ = pct_row(off60, s)
    cand = elig[s] & (pr > 0.6) & (pa <= 0.2) & (po <= 0.2)
    cand_cache[s] = (cand, pr, pa, po)
    log(f"FUNNEL {days[s]} gate={int(above[s])} elig={int(elig[s].sum())} cand={int(cand.sum())}")

# 试填: 最近可完整计算信号日 s = 面板末日; 入场 t=s+1 不在冻结面板内
s = T-1
cand, pr, pa, po = cand_cache[s]
cidx = np.where(cand)[0]
order = sorted(cidx, key=lambda i: (amt_raw[s, i], syms[i]))  # 2406 确定性序
log(f"TRIAL signal_day={days[s]} gate_above={int(above[s])} elig={int(elig[s].sum())} "
    f"cand={len(cidx)} entry_day=next_trading_day(not_in_frozen_panel)")

# 3y 补数文件: 查 12-09..11 缺口与试填入场开盘(跨源, 未核实复权/官方preclose)
cols = ["date","code","symbol","open","close","prev_close","amount","isST","source"]
parts = []
for ch in pd.read_csv(CSV3Y, usecols=cols, chunksize=400000, dtype={"code": str}):
    parts.append(ch[ch["date"] >= "2026-12-07"])
recent = pd.concat(parts, ignore_index=True)
for dt, g in recent.groupby("date"):
    log(f"CSV3Y {dt} rows={len(g)} amount_missing={int(g['amount'].isna().sum())} "
        f"isST_missing={int(g['isST'].isna().sum())} sources={sorted(g['source'].unique())}")
log(f"CSV3Y max_date={recent['date'].max()} has_2026-12-14={bool((recent['date']=='2026-12-14').any())}")
nxt = recent[recent["date"] == "2026-12-09"].set_index("symbol")

log("TRIAL_FILL slot code raw_close_s amt_raw_s r20_pct amt_pct off60_pct "
    "entry_open_2026-12-09(csv3y_cross_source) gap_vs_raw_close_s shares@6250 util")
for slot, i in enumerate(order[:8], 1):
    code = syms[i][-6:]
    sym3 = [k for k in nxt.index if k[-6:] == code]
    if sym3:
        op = float(nxt.loc[sym3[0], "open"]); gap = op/RAW[s, i]-1
        shares = int(6250//(op*100))*100; util = shares*op/6250
        log(f"TRIAL_FILL slot={slot} code={code} raw_close_s={RAW[s,i]:.4f} "
            f"amt_raw_s={amt_raw[s,i]:.1f} r20_pct={pr[i]:.4f} amt_pct={pa[i]:.4f} "
            f"off60_pct={po[i]:.4f} entry_open={op:.4f} gap={gap:+.4%} "
            f"shares={shares} util={util:.4f} tradable_gap_lt_9.5pct={int(gap < 0.095)}")
    else:
        log(f"TRIAL_FILL slot={slot} code={code} entry_open=未核实(no_row_2026-12-09)")
if len(order) > 8:
    log(f"TRIAL_FILL reserve_candidates={len(order)-8} codes="
        + ",".join(syms[i][-6:] for i in order[8:]))
log("NOTE trial assumes all 8 slots empty at start; entry price cross-source "
    "(csv3y unadjusted open vs frozen RAW close), official preclose 未核实; "
    "2026-12-11 signal cannot be computed frozen: amount/isST missing 12-09..11; "
    "2026-12-14 open 未核实 (no local row)")

# 历史锚: 从既有 results.json 原样打印 (P2 表数字源, 不重跑回测)
def load(n): return json.load(open(f"{W}/helper{n}/results.json"))
j05, j06, j07 = load(2405), load(2406), load(2407)
for c in ("0.0025", "0.005", "0.01"):
    a = j07["univ"]["full"]["lot"][f"50000_{c}"]
    log(f"HIST_2407_5W_LOT cost={c} med={a['med']:.4f} p10={a['p10']:.4f} p90={a['p90']:.4f} "
        f"mdd_med={a['mdd_med']:.4f} mdd_worst={a['mdd_worst']:.4f} "
        f"segs={a['segs'][0]:.4f}/{a['segs'][1]:.4f} "
        f"yrs=" + "/".join(f"{y:.4f}" for y in a["yrs"]) +
        f" wk_t_vs0={a['wk_t_vs0_med']:.3f} wk_t_vsEQW={a['wk_t_vsEQW_med']:.3f} "
        f"eqw={a['eqw_terminal']:.4f} diff={a['med']-a['eqw_terminal']:+.4f} "
        f"loss_vs_frac={a['loss_vs_frac_med_pct']:.2f}% zero_frac={a['zero_frac_med']:.4%} "
        f"util_mean={a['util_mean_med']:.4f} n_opp_med={a['n_opp_med']:.0f}")
for c in ("0.0025", "0.005", "0.01"):
    a = j06["universes"]["full"]["costs"][c]
    log(f"HIST_2406_DET cost={c} terminal={a['det_terminal']:.4f} mdd={a['mdd']:.4f} "
        f"segs={a['segs'][0]:.4f}/{a['segs'][1]:.4f} wk_t_vs0={a['wk_t_vs0']:.3f} "
        f"wk_t_vsEQW={a['wk_t_vsEQW']:.3f} randctrl_med={a['randctrl_med']:.4f} "
        f"rand_inc={a['rand_inc']:+.4f} wk_t_vsRANDCTRL_med={a['wk_t_vsRANDCTRL_med']:.3f}")
log(f"HIST_2406 det_trades={j06['universes']['full']['det_trades']} "
    f"boot_p10={j06['universes']['full']['boot_p10']:.4f} five_pass_full={j06['universes']['full']['five_pass']}")
log(f"HIST_2405 funnel_full={j05['univ']['full']['funnel']} nweeks={j05['nweeks']}")
log("HIST_2404 rolling_oos_halves: odd splice=1.3238 eqw=1.1152 wk_t_vsEQW=0.413 p=0.6804; "
    "even splice=1.9874 eqw=1.1252 wk_t_vsEQW=1.774 p=0.0782 (from 2404 report; full-univ rolling 未核实)")
log("HIST_2394 halves five_lines: odd 5/5 med05=1.8033; even 5/5 med05=2.2007 (from 2394 report)")
log("TRIALS preregistration_only=1 param_search=0 threshold_scan=0 split_change=0")

with open(f"{HERE}/output.txt", "w") as fh: fh.write("\n".join(LINES)+"\n")
json.dump({"task": "2409 forward paper preregistration",
           "trial_signal_day": days[s], "gate_above": bool(above[s]),
           "elig": int(elig[s].sum()), "cand_codes_amt_asc": [syms[i][-6:] for i in order],
           "csv3y_max_date": str(recent["date"].max())},
          open(f"{HERE}/results.json", "w"), ensure_ascii=False, indent=1)
