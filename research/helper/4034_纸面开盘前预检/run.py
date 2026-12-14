#!/usr/bin/env python3
"""4034 纸面日报开盘前预检清单 + 今日干跑 (paper only, 不下单, formal_pass=0).

按 4016/4021/4023/4028 (+4027 isST 验收) 汇总开盘前逐项预检, 对
2026-12-15 盘前逐项实测: 能查本地数据的真查 (面板最新日/行数/isST
非空/amount/turnover 非空/三因子可计算/爆发门影子候选/账本行生成/
滑点表与判据台账文件核读), 查不了的写未核实并记 BLOCKED.
4016 本地无 ~/workspace/4016_task/, 其 14 列模板/滑点判据口径经
4021/4023/4028 引用, 本脚本核读该三项 output.txt 并标注.
判据来源: 3079 冻结规格 fail-closed F1/F2/F3 (经 4023 台账转引),
3071 爆发门候选数>20 不进槽, 4023 S/E/F/P 台账, 4028 滑点表.
go/no-go: 任一 blocking 项 FAIL/BLOCKED => NO_GO (fail-closed,
只记空仓行, 不进槽, 不下单); 不凑 PASS.
输出打印并写入同目录 output.txt; report.md 数字复制自此.
"""
import hashlib
import pathlib
import re

import numpy as np
import pandas as pd

W = pathlib.Path.home() / "workspace"
SRC = W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
OUT = pathlib.Path(__file__).resolve().parent / "output.txt"
RUN_DATE = "2026-12-15"          # 今日盘前干跑日
EXPECT_SIGNAL = "2026-12-14"     # 预期信号日 = 上一交易日
BURST_GT = 20

lines = []
def p(s=""):
    print(s); lines.append(s)

checks = []  # (id, status, blocking, evidence)
def check(cid, status, blocking, evidence):
    checks.append((cid, status, blocking))
    p(f"CHECK {cid} status={status} blocking={int(blocking)} evidence: {evidence}")

p("4034 纸面日报开盘前预检清单干跑 (paper only, 不下单)")
p(f"RUN run_date={RUN_DATE} preopen=1 expect_signal_day={EXPECT_SIGNAL} "
  f"src={SRC.name} local_4016_task_exists={int((W/'4016_task').exists())} "
  f"(4016口径经4021/4023/4028引用,标注)")

# ---------- 面板实测 ----------
df = pd.read_csv(SRC, usecols=["date", "symbol", "high", "close", "volume",
                                "amount", "isST", "turnover"],
                 dtype={"symbol": str})
days = sorted(df["date"].unique()); syms = sorted(df["symbol"].unique())
latest = days[-1]
lat = df[df["date"] == latest]
run_rows = int((df["date"] == RUN_DATE).sum())
p(f"DATA rows={len(df)} days={len(days)} {days[0]}..{latest} syms={len(syms)} "
  f"latest_day_rows={len(lat)} run_date_rows={run_rows}")

# P01 数据文件存在可读
check("P01_data_file", "PASS" if len(df) > 0 and len(days) > 0 else "FAIL", True,
      f"rows={len(df)} days={len(days)} syms={len(syms)} cols_read=8")

# P02 最新数据日/信号日 (F2 数据日期错位)
check("P02_signal_day",
      "PASS" if latest == EXPECT_SIGNAL and run_rows == 0 else "FAIL", True,
      f"latest_day={latest} expect_signal_day={EXPECT_SIGNAL} "
      f"run_date={RUN_DATE} run_date_rows={run_rows}(盘前无行,预期) "
      f"Tplus1_entry_close=未核实(盘前未到)")

# 三因子/漏斗复算 (逐字对齐 4021 冻结引擎口径)
def pivot(col):
    return (df.pivot(index="date", columns="symbol", values=col)
              .reindex(index=days, columns=syms).to_numpy(dtype=float))

C, H, V, ISST = pivot("close"), pivot("high"), pivot("volume"), pivot("isST")
T, N = len(days), len(syms)
main = np.array([s[2:5] in ("600", "601", "603", "605", "000", "001", "002", "003")
                 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf)

def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy()
    out[w:] = cs[w:] - cs[:-w]; return out

bad61 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0)   # 冻结引擎 amt 代理
amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
t = T - 1
traded_today = int((main & traded[t]).sum())

# P03 信号日成交行数 (F2: 当日成交<3000 无正式信号)
check("P03_traded_rows", "PASS" if traded_today >= 3000 else "FAIL", True,
      f"signal_day={latest} traded_today_main={traded_today} threshold>=3000 "
      f"latest_day_rows={len(lat)}")

# P04 isST 非空率 (F1: 非空<3000 或最新非空日早于信号日 -> fail-closed)
isst_nonnull = int(np.isfinite(ISST[t]).sum())
isst_last_idx = max(i for i in range(T) if np.isfinite(ISST[i]).any())
missing_days = days[isst_last_idx + 1:t + 1]
check("P04_isST",
      "PASS" if isst_nonnull >= 3000 and isst_last_idx == t else "FAIL", True,
      f"signal_day_isST_nonnull={isst_nonnull}/{N} rate={isst_nonnull/N:.4f} "
      f"last_nonnull_day={days[isst_last_idx]} missing_trading_days={len(missing_days)} "
      f"missing={missing_days} threshold>=3000且最新非空=信号日 "
      f"(4027: 2026-12-09..14非空0/12766未补齐)")

# P05 amount/turnover 列可用性 (延段三字段同缺; 冻结引擎 amt20=close*volume
#     代理不读 amount 列, turnover 不入三因子 -> 列缺失记 FAIL 但非引擎阻断)
amt_nn = int(lat["amount"].notna().sum()); tov_nn = int(lat["turnover"].notna().sum())
amt_last = df.loc[df["amount"].notna(), "date"].max()
tov_last = df.loc[df["turnover"].notna(), "date"].max()
check("P05_amount_turnover",
      "PASS" if amt_nn > 0 and tov_nn > 0 else "FAIL", False,
      f"signal_day_amount_nonnull={amt_nn}/{len(lat)} turnover_nonnull={tov_nn}/{len(lat)} "
      f"amount_last_nonnull_day={amt_last} turnover_last_nonnull_day={tov_last} "
      f"note=冻结引擎amt20用close*volume代理不读amount列,turnover不入三因子,"
      f"列缺失为数据完整性FAIL非引擎阻断")

# P06 候选三因子可计算性 (r20/amt20/off60, 信号日主板成交股内有限值计数)
base = main & traded[t]
f_r20 = int((base & np.isfinite(r20[t])).sum())
f_amt = int((base & np.isfinite(amt20[t]) & (amt20[t] > 0)).sum())
f_off = int((base & np.isfinite(off60[t])).sum())
check("P06_three_factors",
      "PASS" if min(f_r20, f_amt, f_off) >= 300 else "FAIL", True,
      f"base_main_traded={int(base.sum())} r20_finite={f_r20} "
      f"amt20_finite_pos={f_amt}(close*volume代理) off60_finite={f_off} "
      f"threshold_each>=300 scope=因子本身可算,正式elig仍受P04约束")

# P07 爆发门候选数可得性 (3071: 候选>20 不进槽; 正式口径受 isST 阻断,
#     影子代理口径沿用最近非空 isST, 未核实, 仅影子清单)
def funnel(isst_ok):
    elig = (main & traded[t] & (nhist[t] >= 120) & (Cf[t] >= 3) & isst_ok[t]
            & (bad61[t] == 0) & np.isfinite(r20[t]) & np.isfinite(off60[t])
            & (amt20[t] > 0))
    ii = np.where(elig)[0]
    if len(ii) == 0:
        return elig, []
    def pct(x):
        o = np.argsort(np.argsort(x[ii])); q = np.full(N, np.nan)
        q[ii] = (o + 0.5) / len(ii); return q
    Pr, Pa, Po = pct(r20[t]), pct(amt20[t]), pct(off60[t])
    cand = elig & (Pr > 0.6) & (Pa <= 0.2) & (Po <= 0.2)
    return elig, [syms[i] for i in np.where(cand)[0]]

elig_s, cand_s = funnel(np.isfinite(ISST) & (ISST < 0.5))
ISST_proxy = pd.DataFrame(ISST).ffill().to_numpy()
elig_p, cand_p = funnel(np.isfinite(ISST_proxy) & (ISST_proxy < 0.5))
formal_burst_known = isst_nonnull >= 3000 and isst_last_idx == t
check("P07_burst_gate", "PASS" if formal_burst_known else "BLOCKED", True,
      f"formal_elig={int(elig_s.sum())} formal_candidates={len(cand_s)}"
      f"(fail-closed产物,非真实爆发计数) shadow_proxy_elig={int(elig_p.sum())} "
      f"shadow_proxy_candidates={len(cand_p)} list={cand_p} "
      f"burst_gt20_shadow={int(len(cand_p) > BURST_GT)} "
      f"正式爆发判定=未核实(isST缺失)")

# ---------- 本地台账/模板文件核读 ----------
def read_out(d):
    f = W / f"{d}_task/output.txt"
    return f.read_text(encoding="utf-8") if f.exists() else ""

o21, o23, o28 = read_out(4021), read_out(4023), read_out(4028)
def grab(txt, pat, default="未核实"):
    m = re.search(pat, txt, flags=re.M)
    return m.group(1) if m else default

# P08 纸面账本行 (4016 14 列) 可生成性: 核 4021 表头/首行列数 + 本脚本干跑生成一行
hdr = grab(o21, r"^HEADER=(.+)$", "")
row1 = grab(o21, r"^ROW1=(.+)$", "")
hdr_n = len(hdr.split("|")) if hdr else 0
row1_n = len(row1.split("|")) if row1 else 0
dry_row = [RUN_DATE, latest, f"正式{len(cand_s)}(影子代理{len(cand_p)},未核实)",
           "爆发日门正式判定未核实; isST缺失fail-closed不进槽", "—",
           "—(无进槽;T+1收盘未到)", "待/不适用(无持仓)", "空仓现金8/8槽",
           "—", "—(无平仓)", "1.000000", "未核实(0腿)",
           f"缺失fail-closed({isst_nonnull}/{N},最近非空{days[isst_last_idx]})",
           "预检NO_GO;isST/财报未核实;影子候选不进槽"]
assert len(dry_row) == 14
p("DRY_HEADER=" + hdr)
p("DRY_ROW=" + "|".join(dry_row))
check("P08_ledger_row_14col",
      "PASS" if hdr_n == 14 and row1_n == 14 and len(dry_row) == 14 else "FAIL",
      True,
      f"4016_header_cols={hdr_n}(经4021引用,本地4016_task不存在) "
      f"4021_row1_cols={row1_n} dry_row_cols={len(dry_row)} "
      f"nav=1.000000 formal_entries=0")

# P09 滑点表 (4028) 就绪
f28 = grab(o28, r"FIELDS_N=(\d+)"); prog28 = grab(o28, r"REAL_PROGRESS=(\S+)")
assert28 = grab(o28, r"ALL_ASSERT_PASS=(\d+)")
check("P09_slippage_table",
      "PASS" if f28 == "13" and assert28 == "1" else "FAIL", False,
      f"4028_fields_n={f28} dryrun_assert_pass={assert28} "
      f"real_progress={prog28} median=未核实 verdict=NOT_JUDGEABLE")

# P10 判据台账 (4023) 就绪与进度
crit23 = grab(o23, r"CRITERIA_N=(\d+)"); legs23 = grab(o23, r"PAPER_LEGS=(\S+)")
closed23 = grab(o23, r"CLOSED_TRADES=(\S+)")
sj23 = grab(o23, r"SLIPPAGE_JUDGEABLE=(\d+)"); ej23 = grab(o23, r"EVAL_JUDGEABLE=(\d+)")
check("P10_criteria_ledger",
      "PASS" if crit23 == "18" else "FAIL", False,
      f"4023_criteria_n={crit23} paper_legs={legs23} closed_trades={closed23} "
      f"slippage_judgeable={sj23} eval_judgeable={ej23} "
      f"note=台账就绪,判据本身0/30与0/80不可判")

# P11 成本公式口径一致性 (4023 缺口9: 4016 vs 3079 差 0.000500, 未裁定)
diff23 = grab(o23, r"COST_FORMULA_DIFF=([0-9.]+)")
check("P11_cost_formula", "PASS" if diff23 == "0.000000" else "BLOCKED", False,
      f"cost_formula_diff={diff23}(4016与3079,4023缺口9只登记未裁定) "
      f"impact=今日无进槽无平仓不影响空仓行,第一笔入账前须裁定")

# P12 输入文件 sha256 一致性 (F3: 与昨日冲突停记账; 本地无昨日哈希基线)
h = hashlib.sha256()
with open(SRC, "rb") as fh:
    for chunk in iter(lambda: fh.read(1 << 20), b""):
        h.update(chunk)
sha = h.hexdigest()
prior_sha_hits = sum(len(re.findall(r"[0-9a-f]{64}", o)) for o in (o21, o23, o28))
check("P12_input_sha256", "BLOCKED" if prior_sha_hits == 0 else "PASS", False,
      f"panel_sha256={sha} prior_hash_baseline_in_4021_4023_4028={prior_sha_hits} "
      f"F3冲突核对=未核实(无昨日基线,今日哈希留档供明日比对)")

# P13 是否下单 (恒否)
order_placed = 0
check("P13_no_order", "PASS" if order_placed == 0 else "FAIL", True,
      f"order_placed={order_placed} paper_only=1 real_money=0")

# ---------- 汇总 go/no-go ----------
n_pass = sum(1 for _, s, _ in checks if s == "PASS")
n_fail = sum(1 for _, s, _ in checks if s == "FAIL")
n_blocked = sum(1 for _, s, _ in checks if s == "BLOCKED")
blocking_bad = [c for c, s, b in checks if b and s != "PASS"]
go = "GO" if not blocking_bad else "NO_GO"
p(f"SUMMARY run_date={RUN_DATE} signal_day={latest} checks_n={len(checks)} "
  f"pass={n_pass} fail={n_fail} blocked={n_blocked} "
  f"blocking_not_pass={blocking_bad} go_no_go={go} "
  f"formal_candidates={len(cand_s)} shadow_proxy_candidates={len(cand_p)} "
  f"isST_nonnull={isst_nonnull}/{N} nav=1.000000 paper_legs=0/30 "
  f"order_placed=0 formal_pass=0")
p("NOTE NO_GO=fail-closed只记空仓行不进槽不下单; 影子代理候选不进正式账本"
  "不计净值, isST补齐后不得回填已BLOCKED日; 未核实项见各CHECK evidence")
p("formal_pass=0")
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
