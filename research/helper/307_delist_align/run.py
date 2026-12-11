#!/usr/bin/env python3
"""HELPER_TODO #307 数据复核: 退市股在v2数据中的最后交易日与实际退市日对齐抽查30只.
参照: 本地 meta.csv 的 outDate (Baostock口径退市日, 未经公告独立核实).
最后交易日: daily_bs.parquet 中 tradestatus=1 的最大 date (另报 volume>0 最大date/任意行最大date).
抽样: 主板前缀600/601/603/605/000/001/002/003, meta status=0且outDate非空且outDate<=daily最大date,
      在daily中有行; 固定种子307无放回抽30. 无回测, 无参数搜索.
复跑: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py > output.txt 2>&1
"""
import hashlib, os
import numpy as np, pandas as pd

BASE = os.environ.get("DATA_DIR", "/home/hatch/workspace/18w-work/data")
SEED = 307; N_SAMPLE = 30
MAIN = ("600","601","603","605","000","001","002","003")

for fn in ["daily_bs.parquet","fin_bs.parquet","meta.csv"]:
    p = os.path.join(BASE, fn)
    h = hashlib.sha256()
    with open(p,"rb") as f:
        for chunk in iter(lambda: f.read(1<<20), b""): h.update(chunk)
    print(f"INPUT_SHA256 {fn} {h.hexdigest()} bytes={os.path.getsize(p)}")

meta = pd.read_csv(os.path.join(BASE,"meta.csv"), dtype={"code":str})
meta["code6"] = meta["code"].str[-6:]
meta["outDate"] = pd.to_datetime(meta["outDate"], errors="coerce")
d = pd.read_parquet(os.path.join(BASE,"daily_bs.parquet"),
                    columns=["date","code","close","volume","tradestatus","isST","pctChg"])
d["date"] = pd.to_datetime(d["date"]); d["code6"] = d["code"].astype(str).str[-6:]
dmin, dmax = d["date"].min(), d["date"].max()
cal = np.sort(d["date"].unique())  # 全局交易日历(面板内)
print(f"daily rows={len(d)} codes={d.code6.nunique()} date_range={dmin.date()}..{dmax.date()} cal_days={len(cal)}")
print(f"tradestatus_counts={d.tradestatus.value_counts(dropna=False).to_dict()}")

# 每股汇总
traded = d[d.tradestatus==1]
g_last_trade = traded.groupby("code6")["date"].max()
g_last_vol = d[d.volume>0].groupby("code6")["date"].max()
g_last_row = d.groupby("code6")["date"].max()
g_n = d.groupby("code6").size()

funnel = {}
funnel["meta_total"] = len(meta)
m = meta[(meta.status==0) & meta.outDate.notna()].copy(); funnel["status0_outDate_nonnull"] = len(m)
m = m[m.code6.str[:3].isin(MAIN)].copy(); funnel["mainboard"] = len(m)
m = m[m.outDate <= dmax].copy(); funnel["outDate_le_daily_max"] = len(m)
m["last_trade"] = m.code6.map(g_last_trade); m["last_vol"] = m.code6.map(g_last_vol)
m["last_row"] = m.code6.map(g_last_row); m["n_rows"] = m.code6.map(g_n)
m = m[m.last_row.notna()].copy(); funnel["has_daily_rows"] = len(m)
print("FUNNEL", funnel)
print(f"eligible outDate range {m.outDate.min().date()}..{m.outDate.max().date()}")

def enrich(df):
    df = df.copy()
    df["gap_cal"] = (df.outDate - df.last_trade).dt.days          # outDate - 最后交易日(自然日)
    df["gap_row_cal"] = (df.outDate - df.last_row).dt.days
    # 交易日间隔: 日历中 (last_trade, outDate] 的天数; 负gap时为 -(outDate,last_trade]
    def tgap(r):
        if pd.isna(r.last_trade): return np.nan
        a = np.searchsorted(cal, np.datetime64(r.last_trade), side="right")
        b = np.searchsorted(cal, np.datetime64(r.outDate), side="right")
        return int(b - a)
    df["gap_tdays"] = df.apply(tgap, axis=1)
    df["rows_after_outDate"] = np.nan
    return df

m = enrich(m)
# outDate之后仍有行数(全eligible, 向量化近似: last_row>outDate计数 + 逐股精确仅抽样)
print(f"POPULATION n={len(m)} last_trade_missing={int(m.last_trade.isna().sum())} "
      f"last_row_after_outDate={int((m.last_row>m.outDate).sum())} "
      f"last_trade_after_outDate={int((m.last_trade>m.outDate).sum())} "
      f"last_trade_eq_outDate={int((m.last_trade==m.outDate).sum())}")
print(f"POP last_row_eq_outDate={int((m.last_row==m.outDate).sum())} last_row_before_outDate={int((m.last_row<m.outDate).sum())}")
print("POP gap_cal describe:\n", m.gap_cal.describe(percentiles=[.1,.25,.5,.75,.9,.95]).to_string())
print("POP gap_tdays value_counts(top15):", m.gap_tdays.value_counts().sort_index().head(15).to_dict())
print("POP gap_tdays>20:", int((m.gap_tdays>20).sum()), " gap_tdays<0:", int((m.gap_tdays<0).sum()))

sample = m.sample(n=N_SAMPLE, random_state=SEED).sort_values("code6").copy()
print(f"\nSAMPLE seed={SEED} n={len(sample)} codes={sample.code6.tolist()}")

rows = []
for _, r in sample.iterrows():
    sub = d[d.code6==r.code6].sort_values("date")
    after_out = int((sub.date > r.outDate).sum())
    tail = sub[sub.date > r.last_trade] if pd.notna(r.last_trade) else sub.iloc[0:0]
    last_tr = sub[sub.date==r.last_trade]
    rows.append(dict(code=r.code6, name=r["name"], outDate=str(r.outDate.date()),
        last_trade=str(r.last_trade.date()) if pd.notna(r.last_trade) else "NA",
        last_vol=str(r.last_vol.date()) if pd.notna(r.last_vol) else "NA",
        last_row=str(r.last_row.date()), gap_cal=int(r.gap_cal) if pd.notna(r.gap_cal) else None,
        gap_tdays=int(r.gap_tdays) if pd.notna(r.gap_tdays) else None,
        tail_rows=len(tail), tail_susp=int((tail.tradestatus==0).sum()) if len(tail) else 0,
        rows_after_outDate=after_out,
        last_close=float(last_tr.close.iloc[-1]) if len(last_tr) else None,
        last_pctChg=float(last_tr.pctChg.iloc[-1]) if len(last_tr) else None,
        last_isST=int(last_tr.isST.iloc[-1]) if len(last_tr) else None))
s = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(s.to_string(index=False))
print("\nSAMPLE_SUMMARY")
print(f"gap_cal: min={s.gap_cal.min()} p25={s.gap_cal.quantile(.25)} median={s.gap_cal.median()} "
      f"p75={s.gap_cal.quantile(.75)} max={s.gap_cal.max()} mean={s.gap_cal.mean():.2f}")
print(f"gap_tdays: min={s.gap_tdays.min()} median={s.gap_tdays.median()} max={s.gap_tdays.max()} "
      f"counts={s.gap_tdays.value_counts().sort_index().to_dict()}")
print(f"gap_tdays in [0,5]: {int(s.gap_tdays.between(0,5).sum())}/30  gap_tdays>20: {int((s.gap_tdays>20).sum())}/30  "
      f"gap_tdays<0: {int((s.gap_tdays<0).sum())}/30")
print(f"tail_rows: median={s.tail_rows.median()} max={s.tail_rows.max()} nonzero={int((s.tail_rows>0).sum())}/30 "
      f"tail_all_suspended={int(((s.tail_rows>0)&(s.tail_rows==s.tail_susp)).sum())}")
print(f"rows_after_outDate total={int(s.rows_after_outDate.sum())} stocks={int((s.rows_after_outDate>0).sum())}/30")
print(f"sample_last_row_eq_outDate={int((s.last_row==s.outDate).sum())}/30")
print(f"last_trade_eq_last_vol={int((s.last_trade==s.last_vol).sum())}/30 last_isST1={int((s.last_isST==1).sum())}/30")
print(f"last_close median={s.last_close.median():.3f} min={s.last_close.min():.3f} max={s.last_close.max():.3f}")
print("WORST gap_tdays:\n", s.nlargest(5,"gap_tdays")[["code","name","outDate","last_trade","gap_cal","gap_tdays","tail_rows"]].to_string(index=False))
print("NOTE outDate为本地meta.csv参照(Baostock口径), 未用公告独立核实; 未爬新源.")
