#!/usr/bin/env python3
"""HELPER_TODO #337 退市股覆盖审计: 2021至今退市主板股全部在池比例与缺失清单.
参照307口径: meta.csv status=0且outDate非空, 主板前缀600/601/603/605/000/001/002/003;
本项限定 outDate>=2021-01-01 (至今=daily_bs最大日). 分母由meta定义(Baostock口径,未公告核实),
故另做反向审计: daily/fin/面板中不在meta的代码, 查分母漏记迹象.
在池分层: (1)daily有行 (2)daily有tradestatus=1行 (3)2021-01-01..outDate内有tradestatus=1行
(4)fin_bs有行 (5)cache_full5_v2面板syms内 (6)面板2021..outDate内有有限C (7)bs_aligned_v2 syms内.
全部在池=七层交集. 无回测,无参数搜索.
复跑: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py > output.txt 2>&1
"""
import hashlib, os
import numpy as np, pandas as pd

BASE = os.environ.get("DATA_DIR", "/home/hatch/workspace/18w-work/data")
BS = os.environ.get("BS_ALIGNED", "/home/hatch/workspace/18w-work/bs_aligned_v2.npz")
MAIN = ("600", "601", "603", "605", "000", "001", "002", "003")
START = pd.Timestamp("2021-01-01")

for label, p in [("daily_bs.parquet", f"{BASE}/daily_bs.parquet"),
                 ("fin_bs.parquet", f"{BASE}/fin_bs.parquet"),
                 ("meta.csv", f"{BASE}/meta.csv"),
                 ("cache_full5_v2.npz", f"{BASE}/cache_full5_v2.npz"),
                 ("bs_aligned_v2.npz", BS)]:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""): h.update(chunk)
    print(f"INPUT_SHA256 {label} {h.hexdigest()} bytes={os.path.getsize(p)}")

meta = pd.read_csv(f"{BASE}/meta.csv", dtype={"code": str})
meta["code6"] = meta["code"].str[-6:]
meta["outDate"] = pd.to_datetime(meta["outDate"], errors="coerce")
meta["ipoDate"] = pd.to_datetime(meta["ipoDate"], errors="coerce")
print(f"meta rows={len(meta)} dup_code6={int(meta.code6.duplicated().sum())} "
      f"status_counts={meta.status.value_counts(dropna=False).to_dict()} "
      f"outDate_nonnull={int(meta.outDate.notna().sum())}")
print(f"meta status0_outDate_null={int(((meta.status==0)&meta.outDate.isna()).sum())} "
      f"status1_outDate_nonnull={int(((meta.status==1)&meta.outDate.notna()).sum())}")

d = pd.read_parquet(f"{BASE}/daily_bs.parquet",
                    columns=["date", "code", "close", "volume", "tradestatus", "isST"])
d["date"] = pd.to_datetime(d["date"]); d["code6"] = d["code"].astype(str).str[-6:]
dmin, dmax = d["date"].min(), d["date"].max()
print(f"daily rows={len(d)} codes={d.code6.nunique()} date_range={dmin.date()}..{dmax.date()}")

funnel = {"meta_total": len(meta)}
m = meta[(meta.status == 0) & meta.outDate.notna()].copy(); funnel["status0_outDate_nonnull"] = len(m)
m = m[m.code6.str[:3].isin(MAIN)].copy(); funnel["mainboard"] = len(m)
m = m[m.outDate >= START].copy(); funnel["outDate_ge_2021-01-01"] = len(m)
m = m[m.outDate <= dmax].copy(); funnel["outDate_le_daily_max"] = len(m)
print("FUNNEL", funnel)
print(f"eligible outDate range {m.outDate.min().date()}..{m.outDate.max().date()}")
print("eligible by outDate year:", m.outDate.dt.year.value_counts().sort_index().to_dict())
print("pre2021 delisted mainboard by year:",
      meta[(meta.status==0)&meta.outDate.notna()&(meta.outDate<START)]
      .outDate.dt.year.value_counts().sort_index().to_dict())

# --- 各池代码集 ---
daily_codes = set(d.code6)
fin = pd.read_parquet(f"{BASE}/fin_bs.parquet", columns=["code"])
fin_codes = set(fin.code.astype(str).str[-6:])
z = np.load(f"{BASE}/cache_full5_v2.npz")
panel_syms = [str(s)[-6:] for s in z["syms"]]; panel_days = pd.to_datetime(z["days"])
panel_C = z["C"]; panel_idx = {c: j for j, c in enumerate(panel_syms)}
zb = np.load(BS); bs_syms = [str(s)[-6:] for s in zb["syms"]]
print(f"pool sizes daily={len(daily_codes)} fin={len(fin_codes)} "
      f"panel_v2={len(panel_syms)}(T={len(panel_days)},{panel_days.min().date()}..{panel_days.max().date()}) "
      f"bs_aligned_v2={len(bs_syms)} panel_eq_bs_syms={panel_syms==bs_syms}")

# --- daily 逐股汇总 ---
g_n = d.groupby("code6").size()
g_first = d.groupby("code6")["date"].min(); g_last_row = d.groupby("code6")["date"].max()
tr = d[d.tradestatus == 1]
g_ntr = tr.groupby("code6").size(); g_last_tr = tr.groupby("code6")["date"].max()
tr21 = tr[tr.date >= START]
g_ntr21 = tr21.groupby("code6").size()
# 2021..outDate 内成交行: 先按股取2021后成交日, 再与outDate比较(逐股,176只)
tr21_dates = tr21.groupby("code6")["date"].apply(lambda s: np.sort(s.values))

rows = []
for _, r in m.sort_values(["outDate", "code6"]).iterrows():
    c = r.code6
    dates21 = tr21_dates.get(c, np.array([], dtype="datetime64[ns]"))
    n_tr_21_out = int((dates21 <= np.datetime64(r.outDate)).sum()) if len(dates21) else 0
    # 面板 2021..outDate 有限C天数
    if c in panel_idx:
        col = panel_C[:, panel_idx[c]]
        mask = np.asarray((panel_days >= START) & (panel_days <= r.outDate))
        n_panel_C = int(np.isfinite(col[mask]).sum())
        n_panel_C_all = int(np.isfinite(col).sum())
        last_panel = panel_days[np.isfinite(col)].max() if np.isfinite(col).any() else pd.NaT
    else:
        n_panel_C = n_panel_C_all = 0; last_panel = pd.NaT
    rows.append(dict(code=c, name=r["name"], outDate=r.outDate,
        in_daily=c in daily_codes, n_rows=int(g_n.get(c, 0)),
        first_row=g_first.get(c, pd.NaT), last_row=g_last_row.get(c, pd.NaT),
        n_traded=int(g_ntr.get(c, 0)), last_trade=g_last_tr.get(c, pd.NaT),
        n_traded_2021_to_out=n_tr_21_out,
        in_fin=c in fin_codes, in_panel=c in panel_idx,
        n_panel_C_2021_to_out=n_panel_C, n_panel_C_all=n_panel_C_all,
        last_panel_C=last_panel, in_bs=c in set(bs_syms)))
a = pd.DataFrame(rows)
a["layer_daily"] = a.in_daily & (a.n_rows > 0)
a["layer_traded"] = a.n_traded > 0
a["layer_traded21"] = a.n_traded_2021_to_out > 0
a["layer_fin"] = a.in_fin
a["layer_panel"] = a.in_panel
a["layer_panelC21"] = a.n_panel_C_2021_to_out > 0
a["layer_bs"] = a.in_bs
LAYERS = ["layer_daily", "layer_traded", "layer_traded21", "layer_fin",
          "layer_panel", "layer_panelC21", "layer_bs"]
a["all_layers"] = a[LAYERS].all(axis=1)
N = len(a)
print(f"\nCOVERAGE denominator={N}")
for L in LAYERS + ["all_layers"]:
    k = int(a[L].sum())
    print(f"  {L}: {k}/{N} share={k/N:.4f} missing={N-k}")
print("\nCOVERAGE by outDate year (all_layers / n):")
for y, sub in a.groupby(a.outDate.dt.year):
    print(f"  {y}: all={int(sub.all_layers.sum())}/{len(sub)} "
          f"traded21={int(sub.layer_traded21.sum())}/{len(sub)} panelC21={int(sub.layer_panelC21.sum())}/{len(sub)}")

print("\nMISSING_LIST any layer missing:")
miss = a[~a.all_layers]
if len(miss) == 0:
    print("  (none)")
else:
    for _, r in miss.iterrows():
        bad = [L for L in LAYERS if not r[L]]
        print(f"  {r.code} {r['name']} outDate={r.outDate.date()} missing_layers={bad} "
              f"n_rows={r.n_rows} n_traded={r.n_traded} n_traded_2021_to_out={r.n_traded_2021_to_out} "
              f"last_trade={r.last_trade} n_panel_C_2021_to_out={r.n_panel_C_2021_to_out}")

print("\nTHIN_LIST n_traded_2021_to_out<=30 (在池但2021后几乎无成交):")
thin = a[a.n_traded_2021_to_out <= 30].sort_values(["n_traded_2021_to_out", "code"])
for _, r in thin.iterrows():
    print(f"  {r.code} {r['name']} outDate={r.outDate.date()} n_traded_2021_to_out={r.n_traded_2021_to_out} "
          f"last_trade={str(r.last_trade)[:10]} n_panel_C_2021_to_out={r.n_panel_C_2021_to_out} n_rows={r.n_rows}")
print(f"thin count={len(thin)} n_traded_2021_to_out describe: "
      f"min={a.n_traded_2021_to_out.min()} p25={a.n_traded_2021_to_out.quantile(.25)} "
      f"median={a.n_traded_2021_to_out.median()} max={a.n_traded_2021_to_out.max()}")
print(f"n_rows min={a.n_rows.min()} median={a.n_rows.median()} max={a.n_rows.max()}; "
      f"last_row_after_outDate={int((a.last_row>a.outDate).sum())} "
      f"last_trade_after_outDate={int((a.last_trade>a.outDate).sum())}")

# --- 反向审计: 各池不在meta的代码(分母漏记迹象) ---
meta_codes = set(meta.code6)
print("\nREVERSE_AUDIT codes in pool but not in meta:")
for label, codes in [("daily", daily_codes), ("fin", fin_codes),
                     ("panel_v2", set(panel_syms)), ("bs_aligned_v2", set(bs_syms))]:
    extra = sorted(codes - meta_codes)
    print(f"  {label}: extra={len(extra)} {extra}")
print(f"meta not in daily={sorted(meta_codes-daily_codes)} meta not in fin={sorted(meta_codes-fin_codes)} "
      f"meta not in panel={sorted(meta_codes-set(panel_syms))}")
extra_panel = sorted(set(panel_syms) - meta_codes)
if extra_panel:
    fin_counts = {c: int(np.isfinite(panel_C[:, panel_idx[c]]).sum()) for c in extra_panel}
    print(f"panel extra finite-C counts: nonzero={sum(v>0 for v in fin_counts.values())}/{len(extra_panel)} "
          f"max={max(fin_counts.values())} (全零=面板窗2020-09-28起无行情的占位列, 非2021后退市漏记证据)")
print("NOTE 分母=meta.csv status0/outDate(Baostock口径,未经公告独立核实); 本地无独立退市名录, "
      "meta本身漏记2021后退市股的可能性未核实, 反向审计仅查本地各池互差; 未爬新源.")
