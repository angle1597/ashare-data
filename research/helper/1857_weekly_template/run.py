"""1857 paper-tracking weekly report template generator.

Usage:
  python3 run.py --start 2026-11-23 --end 2026-11-27 [--out weekly.md]
                 [--paper-csv legs.csv] [--panel-dir ~/workspace/18w-work]

Inputs
  --start/--end : week date range (trading days inside are taken from panel).
  --paper-csv   : optional real paper legs, columns at least
                  date,code,side,price,qty[,slippage_pct,valid_flag]
                  side in {buy,sell}; absent => 0 legs, marked unverified /
                  pending 2026-12-14 (1790 recorder discipline: missing is
                  recorded, never fabricated).
Output: weekly markdown (stdout, and --out file if given) with
  62 signals (frozen mask+EW gate, 1765/1836 verbatim definitions),
  W4 signals (prior-day limit-up, none in prior 2d, 60d rel-pos<=0.5,
  next-day open -4%~-3%), paper fills / floating P&L (from --paper-csv
  marked to week-end panel close), main-board equal-weight benchmark,
  1665/1790 kill-line progress placeholder (median slippage >0.15%,
  valid legs>=30 & buy/sell>=10 & missing<=30% before any verdict).
No parameter search, no passing verdict (292 rule). Paper only.
Panel: cache_full5_v2.npz + bs_aligned_v2.npz (2020-09-28..2026-12-08).
"""
import argparse, csv, os, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

ap = argparse.ArgumentParser()
ap.add_argument("--start", default="2026-11-23")
ap.add_argument("--end", default="2026-11-27")
ap.add_argument("--out", default="")
ap.add_argument("--paper-csv", default="")
ap.add_argument("--panel-dir", default=os.path.expanduser("~/workspace/18w-work"))
a = ap.parse_args()

W = a.panel_dir
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)

def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
lo60 = np.full_like(C, np.nan); lo60[59:] = np.nanmin(sw(Lf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)

def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
mask = elig_b & (pct_within(r20, elig_b) > 0.6) & (pct_within(amt_raw, elig_b) <= 0.2) & (pct_within(off60, elig_b) <= 0.2)
relpos60 = (Cf-lo60)/np.where(hi60 > lo60, hi60-lo60, np.nan)

wk = [i for i, x in enumerate(days) if a.start <= x <= a.end]
assert wk, f"no trading days in {a.start}..{a.end} (panel {days[0]}..{days[-1]})"
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} week={days[wk[0]]}..{days[wk[-1]]} ndays={len(wk)}")

rows62, rows_w4, tot62, tot_w4 = [], [], 0, 0
for t in wk:
    codes = [syms[i] for i in np.where(mask[t-1])[0]] if above[t-1] else []
    tot62 += len(codes)
    rows62.append((days[t], days[t-1], bool(above[t-1]), int(elig_b[t-1].sum()),
                   int(mask[t-1].sum()), codes))
    # W4: t-1 limit-up sealed, no sealed LU on t-3/t-2, relpos60[t-1]<=0.5,
    # open[t]/close[t-1]-1 in [-0.04,-0.03], main-board non-ST, traded t
    gap = np.where(np.isfinite(O[t]) & (Cf[t-1] > 0), O[t]/Cf[t-1]-1, np.nan)
    w4 = (main & traded[t] & (~ISST[t]) & luS[t-1] & (~luS[t-2]) & (~luS[t-3])
          & (relpos60[t-1] <= 0.5) & (gap >= -0.04) & (gap <= -0.03))
    w4c = [(syms[i], float(gap[i])) for i in np.where(w4)[0]]
    tot_w4 += len(w4c); rows_w4.append((days[t], w4c))
    print(f"DAY {days[t]} gate={bool(above[t-1])} elig={int(elig_b[t-1].sum())} "
          f"mask={int(mask[t-1].sum())} sig62={len(codes)} w4={len(w4c)} ew_ret={mret[t]:+.4%}")
ew_week = float(np.prod(1+mret[wk])-1)
print(f"WEEK ew_mainboard={ew_week:+.4%} sig62_total={tot62} w4_total={tot_w4}")

# paper legs (optional real input; absent = 0 legs, never fabricated)
legs = []
if a.paper_csv and os.path.exists(a.paper_csv):
    with open(a.paper_csv, newline="") as f:
        legs = [r for r in csv.DictReader(f) if a.start <= r.get("date", "") <= a.end]
print(f"PAPER legs_in_week={len(legs)} source={a.paper_csv or 'none'}")
sym_idx = {s: i for i, s in enumerate(syms)}
pos, realized = {}, 0.0
for r in legs:
    q = float(r.get("qty") or 0); p = float(r.get("price") or 0); code = r.get("code", "")
    if r.get("side") == "buy":
        pos[code] = pos.get(code, (0, 0.0)); oq, oc = pos[code]
        pos[code] = (oq+q, oc+q*p)
    elif r.get("side") == "sell" and code in pos and pos[code][0] > 0:
        oq, oc = pos[code]; avg = oc/oq; realized += q*(p-avg)
        pos[code] = (oq-q, oc-q*avg)
float_rows, float_tot = [], 0.0
for code, (q, cost) in sorted(pos.items()):
    if q <= 0: continue
    i = sym_idx.get(code); last = float(RAW[wk[-1], i]) if i is not None else float("nan")
    fl = q*last-cost; float_tot += fl
    float_rows.append((code, q, cost/q if q else float("nan"), last, fl))
slips = [float(r["slippage_pct"]) for r in legs if r.get("slippage_pct") not in (None, "")]
valid = sum(1 for r in legs if str(r.get("valid_flag", "1")) == "1")
buys = sum(1 for r in legs if r.get("side") == "buy"); sells = len(legs)-buys
med_slip = float(np.median(slips)) if slips else None
print(f"PAPER buys={buys} sells={sells} valid={valid} realized={realized:.2f} "
      f"float={float_tot:.2f} open_pos={len(float_rows)} med_slip_pct={med_slip}")

def codes_str(codes, cap=20):
    return ", ".join(codes[:cap]) + (f" …(+{len(codes)-cap})" if len(codes) > cap else "") if codes else "—"

md = []
md.append(f"# 纸面跟踪周报 {days[wk[0]]} ~ {days[wk[-1]]}（{len(wk)}个交易日）\n")
md.append("> 模板生成器1857自动汇总；纸面只记账、不动真钱、不报过线（292门槛：无分半验证不宣称候选）。"
          "无真实纸面数据处标未核实/待2026-12-14，不编。\n")
md.append("## 1. 本周信号\n")
md.append("### 62冻结单票冷门（信号t-1、gate=等权净值>MA20、mask三条件，1765/1836口径）\n")
md.append("| 入场日 | 信号日 | gate | elig只数 | mask只数 | 可入场信号（gate开才计） |")
md.append("|---|---|---|---|---|---|")
for dt, sdt, g, el, mk, codes in rows62:
    md.append(f"| {dt} | {sdt} | {'开' if g else '关'} | {el} | {mk} | {len(codes)}：{codes_str(codes)} |")
md.append(f"\n本周62可入场信号合计 **{tot62}** 只次（槽位占用/随机抽1结果以1836台账为准，本表只记信号池）。\n")
md.append("### W4涨停次日低开反弹（前日封死涨停、前2日无封死、60日相对位置≤0.5、次日开盘-4%~-3%）\n")
md.append("| 买入日（开盘） | 信号只数 | 代码（开盘缺口） |")
md.append("|---|---|---|")
for dt, w4c in rows_w4:
    md.append(f"| {dt} | {len(w4c)} | " + (", ".join(f"{c}({g:+.2%})" for c, g in w4c) or "—") + " |")
md.append(f"\n本周W4信号合计 **{tot_w4}** 只次（09:25竞价可执行性未核实，1790 U1）。\n")
md.append("## 2. 纸面成交与盈亏\n")
if legs:
    md.append("| 日期 | 代码 | 方向 | 价格 | 股数 | 滑点% | valid |")
    md.append("|---|---|---|---|---|---|---|")
    for r in legs:
        md.append(f"| {r.get('date','')} | {r.get('code','')} | {r.get('side','')} | {r.get('price','')} | "
                  f"{r.get('qty','')} | {r.get('slippage_pct','未核实')} | {r.get('valid_flag','未核实')} |")
    md.append(f"\n已实现盈亏（未扣费）{realized:+.2f} 元；周末未平仓浮盈（周末原始价标记、未扣费）{float_tot:+.2f} 元。\n")
    if float_rows:
        md.append("| 持仓代码 | 股数 | 均价 | 周末原始价 | 浮盈元 |")
        md.append("|---|---|---|---|---|")
        for code, q, avg, last, fl in float_rows:
            md.append(f"| {code} | {q:.0f} | {avg:.3f} | {last:.3f} | {fl:+.2f} |")
else:
    md.append("本周纸面成交 **0笔**：真实纸面记录未核实/待2026-12-14起按1790记录器开记"
              "（--paper-csv 传入腿表后本节自动填充成交/已实现/浮盈）。1836台账持仓为面板口径模拟、"
              "非真实纸面成交，不计入本节。\n")
md.append("## 3. 与指数对照（主板等权）\n")
md.append("| 日期 | 主板等权日收益 | 等权净值 | gate(>MA20) |")
md.append("|---|---|---|---|")
for t in wk:
    md.append(f"| {days[t]} | {mret[t]:+.4%} | {lvl[t]:.4f} | {'开' if above[t] else '关'} |")
md.append(f"\n本周主板等权 **{ew_week:+.4%}**（无成本、|r|>25%日剔除、停牌不计，1765口径）；"
          f"纸面组合本周收益 {'未核实（无真实成交）' if not legs else '见第2节'}，超额未核实。\n")
md.append("## 4. 判死线进度（1665/1790，占位）\n")
md.append("| 项 | 当前 | 门槛 | 状态 |")
md.append("|---|---|---|---|")
md.append(f"| 有效腿 | {valid}（买{buys}/卖{sells}） | ≥30且买/卖各≥10 | {'达门槛' if valid>=30 and buys>=10 and sells>=10 else '未达，只记录不判定'} |")
md.append(f"| 滑点中位 | {f'{med_slip:.4f}%' if med_slip is not None else '未核实（0腿）'} | >0.15%严格大于才降级 | 未判定 |")
md.append("| 缺失率 | 未核实（无腿表分母） | ≤30% | 待12-14 |")
md.append("| 冻结九项A/B、竞价09:25/首分钟源 | PENDING/UNVERIFIED（1790） | 12-14开盘前冻结 | 待裁定 |")
md.append("\n## 5. 下周待办占位\n")
md.append("- [ ] 逐日记62/W4信号与纸面腿（missing纪律：源不通记missing+原因，不编价）\n"
          "- [ ] 周末重跑本模板并与1836台账核对持仓/计划离场日\n"
          "- [ ] 判死线满30腿前只记录不判定；任何过线宣称须先过代码末位奇偶分半（292门槛）\n")
text = "\n".join(md) + "\n"
print("===WEEKLY_MD_BEGIN===")
print(text, end="")
print("===WEEKLY_MD_END===")
if a.out:
    with open(a.out, "w") as f: f.write(text)
    print(f"WROTE {a.out}")
checks = [len(wk) > 0, tot62 == sum(len(r[5]) for r in rows62),
          tot_w4 == sum(len(r[1]) for r in rows_w4), np.isfinite(ew_week)]
print(f"CHECKS {sum(checks)}/{len(checks)} {'PASS' if all(checks) else 'FAIL'}")
sys.exit(0 if all(checks) else 1)
