#!/usr/bin/env python3
"""763 W4 paper-tracking log, most recent 60 signal trading days.

W4 as assigned: signal day t limit-up, no limit-up on t-1 and t-2,
60d relative position rp60=(C-minLow60)/(maxHigh60-minLow60) <= 0.5
(60 trading days incl. t); buy next trading day open only if
open/C[t] in [0.96, 0.97] (low-open 3-4%); sell close of the trading
day after entry (deferred past missing/limit-down close, as in round 28).
Note: assigned "prior 2 days no limit-up" is one day stricter than the
original round-28 W4 (only the day before the limit-up day); the
original-definition candidate count is printed as a diagnostic only.
Universe: main board prefixes 600/601/603/605/000/001/002/003,
point-in-time isST=0 on signal day, signal close>=3, tradestatus=1.
Prices are daily_bs raw prices; limit-up = close/preclose-1>=0.095.
Actual paper fills: no real paper record -> 未核实; only simulated
open/close prices are given. Paper only, no orders.
Data: ~/workspace/18w-work/data/daily_bs.parquet (override: argv[1]).
Output: paper_log.csv next to this script; summary lines to stdout.
"""
import os, sys
import numpy as np
import pandas as pd

DATA = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
    "~/workspace/18w-work/data/daily_bs.parquet")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "paper_log.csv")
MAIN = ("600", "601", "603", "605", "000", "001", "002", "003")
COST = 0.005

df = pd.read_parquet(DATA, columns=["date", "code", "open", "high", "low",
                                    "close", "preclose", "volume",
                                    "tradestatus", "isST", "pctChg"])
panel_min, panel_max = df["date"].min(), df["date"].max()
days_all = sorted(df["date"].unique())
# keep last 140 trading days: 60 signal days + 60d rp60 lookback + buffer
keep_days = days_all[-140:]
df = df[df["date"].isin(keep_days)].copy()
df["pref"] = df["code"].str[-6:].str[:3]
df = df[df["pref"].isin(MAIN)]
print(f"PANEL763 daily_bs {panel_min}..{panel_max} trading_days={len(days_all)} "
      f"rows_used={len(df)} codes_used={df['code'].nunique()}")

def pivot(col):
    return df.pivot(index="date", columns="code", values=col).reindex(keep_days)

O, H, L, C, PC = (pivot(c) for c in ["open", "high", "low", "close", "preclose"])
VOL, TS, ISST = pivot("volume"), pivot("tradestatus"), pivot("isST")
R = C / PC - 1.0
valid = C.notna() & (C > 0) & PC.notna() & (PC > 0) & (R.abs() <= 0.25)
LU = valid & (R >= 0.095)
LD = valid & (R <= -0.095)
H60 = H.rolling(60, min_periods=60).max()
L60 = L.rolling(60, min_periods=60).min()
RP60 = (C - L60) / (H60 - L60)

sig_days = keep_days[-60:]
rows = []
funnel = dict(lu=0, lu_prior2clear=0, rp_ok=0, cand=0, band=0,
              orig_cand=0, orig_band=0)
for t in sig_days:
    i = keep_days.index(t)
    base = LU.iloc[i] & (ISST.iloc[i] == 0) & (C.iloc[i] >= 3) & (TS.iloc[i] == 1)
    prior2 = ~LU.iloc[i - 1] & ~LU.iloc[i - 2]
    rp_ok = RP60.iloc[i].notna() & (RP60.iloc[i] <= 0.5)
    cand_mask = base & prior2 & rp_ok
    orig_mask = base & (~LU.iloc[i - 1]) & rp_ok  # round-28 definition
    funnel["lu"] += int(base.sum())
    funnel["lu_prior2clear"] += int((base & prior2).sum())
    funnel["rp_ok"] += int((base & rp_ok).sum())
    funnel["cand"] += int(cand_mask.sum())
    funnel["orig_cand"] += int(orig_mask.sum())
    en = keep_days[i + 1] if i + 1 < len(keep_days) else None
    if en is not None:
        op_ratio_all = O.loc[en] / C.loc[t]
        funnel["orig_band"] += int((orig_mask & (op_ratio_all >= 0.96)
                                     & (op_ratio_all <= 0.97)).sum())
    cands = list(C.columns[cand_mask.fillna(False)])
    if not cands:
        rows.append(dict(signal_date=t, entry_date=en or "待定(面板外)", code="",
                         signal_close="", signal_pct="", rp60="",
                         lu_t_1="", lu_t_2="", entry_open="",
                         entry_open_chg_pct="", in_band_3_4pct="",
                         executability="无候选(当日无信号)",
                         sim_buy_price="", actual_buy_price="未核实",
                         sell_date="", sim_sell_price="", actual_sell_price="未核实",
                         gross_ret_pct="", net_ret_pct_cost0p5="",
                         status="no_candidate"))
        continue
    for code in cands:
        sc = float(C.loc[t, code])
        row = dict(signal_date=t, entry_date=en or "待定(面板外)", code=code,
                   signal_close=round(sc, 4),
                   signal_pct=round(float(R.loc[t, code]) * 100, 3),
                   rp60=round(float(RP60.loc[t, code]), 4),
                   lu_t_1=int(bool(LU.iloc[i - 1][code])),
                   lu_t_2=int(bool(LU.iloc[i - 2][code])),
                   entry_open="", entry_open_chg_pct="", in_band_3_4pct="",
                   executability="", sim_buy_price="", actual_buy_price="未核实",
                   sell_date="", sim_sell_price="", actual_sell_price="未核实",
                   gross_ret_pct="", net_ret_pct_cost0p5="", status="")
        if en is None:
            row.update(executability="待核实(次日不在面板内)", status="pending_entry")
            rows.append(row); continue
        eo = O.loc[en, code] if code in O.columns else np.nan
        ets = TS.loc[en, code]; evol = VOL.loc[en, code]
        if not np.isfinite(eo):
            row.update(executability="不可成交/待核实(次日无开盘价,停牌或缺行未核实)",
                       status="no_entry_open")
            rows.append(row); continue
        ratio = float(eo) / sc
        in_band = 0.96 <= ratio <= 0.97
        row.update(entry_open=round(float(eo), 4),
                   entry_open_chg_pct=round((ratio - 1) * 100, 3),
                   in_band_3_4pct=int(in_band))
        if not in_band:
            row.update(executability="不触发(开盘不在低开3-4%带)", status="not_in_band")
            rows.append(row); continue
        funnel["band"] += 1
        if not (ets == 1 and np.isfinite(evol) and evol > 0):
            row.update(executability="带内但可成交性未核实(次日tradestatus/volume异常)",
                       status="band_unverified")
            rows.append(row); continue
        row.update(executability="可成交(模拟:次日开盘价;实际成交未核实)",
                   sim_buy_price=round(float(eo), 4), status="filled_sim")
        # sell close of day after entry, defer past missing/limit-down close
        j = i + 2
        while j < len(keep_days):
            d = keep_days[j]
            cval = C.loc[d, code]
            if np.isfinite(cval) and not bool(LD.loc[d, code]):
                gross = float(cval) / float(eo) - 1
                row.update(sell_date=d, sim_sell_price=round(float(cval), 4),
                           gross_ret_pct=round(gross * 100, 3),
                           net_ret_pct_cost0p5=round((gross - COST) * 100, 3),
                           status="completed_sim" if j == i + 2 else "completed_sim_deferred")
                break
            j += 1
        else:
            row.update(sell_date="待定(面板外)", status="pending_exit")
        rows.append(row)

log = pd.DataFrame(rows)
log.to_csv(OUT, index=False)
print(f"FUNNEL763 signal_window={sig_days[0]}..{sig_days[-1]} days={len(sig_days)} "
      f"lu_nonST_price3={funnel['lu']} prior2clear={funnel['lu_prior2clear']} "
      f"rp60le0p5={funnel['rp_ok']} candidates={funnel['cand']} band={funnel['band']}")
print(f"ORIG763 round28_def(only_day_before_LU_clear) candidates={funnel['orig_cand']} "
      f"band={funnel['orig_band']} (diagnostic only, assigned def is stricter)")
cand_rows = log[log["code"] != ""]
print(f"DAYS763 no_candidate_days={int((log['status']=='no_candidate').sum())} "
      f"candidate_days={cand_rows['signal_date'].nunique()} "
      f"band_days={log.loc[log['in_band_3_4pct']==1,'signal_date'].nunique()}")
print("STATUS763 " + " ".join(f"{k}={v}" for k, v in
                               log["status"].value_counts().sort_index().items()))
done = log[log["status"].str.startswith("completed_sim")].copy()
if len(done):
    for cost in (0.0025, 0.005, 0.01):
        net = done["gross_ret_pct"] / 100 - cost
        print(f"NET763 cost={cost:.4f} n={len(done)} mean={net.mean()*100:+.3f}% "
              f"median={net.median()*100:+.3f}% win={(net>0).mean()*100:.1f}% "
              f"min={net.min()*100:+.3f}% max={net.max()*100:+.3f}%")
    for _, r in done.iterrows():
        print(f"TRADE763 signal={r['signal_date']} code={r['code']} entry={r['entry_date']} "
              f"open_chg={r['entry_open_chg_pct']:+.3f}% buy_sim={r['sim_buy_price']} "
              f"sell={r['sell_date']} sell_sim={r['sim_sell_price']} "
              f"net0p5={r['net_ret_pct_cost0p5']:+.3f}%")
else:
    print("NET763 no completed simulated trades in window")
pend = log[log["status"].str.startswith("pending")]
for _, r in pend.iterrows():
    print(f"PENDING763 signal={r['signal_date']} code={r['code']} status={r['status']} "
          f"entry_open_chg={r['entry_open_chg_pct']}")
print("ACTUAL763 actual paper fills: 未核实 (no real paper record; simulated prices only)")
print(f"CSV763 {OUT} rows={len(log)}")
print("DONE763")
