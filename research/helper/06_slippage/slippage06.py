#!/usr/bin/env python3
"""HELPER TODO #6: cold-stock real slippage estimate from 1-min bars.

Frozen definitions (written before running):
- Source: HF vessel888/china-a-share-1min-ohlcv (ends 2026-08-07; window
  2021-01-04..2026-08-06). Local pilot files in ~/workspace/expert-lane-B/hfdata
  (72 stocks) + cold-pool historical signal stocks: unique codes in cold D
  lag1 seed0 trades (556 codes, first-entry order, every 7th -> 80 codes,
  cold_sample_codes.csv), downloaded streaming to cache_tmp/, deleted
  after processing. 403/429 -> stop that download, record, do not bypass.
- Tier by amt20 = mean daily turnover of prior 20 trading days (shifted,
  tradable info, same concept as cold pool). Narrow log-symmetric bands
  [tier/sqrt(2), tier*sqrt(2)): 10M:[7.07,14.14)M, 30M:[21.21,42.43)M,
  100M:[70.71,141.42)M CNY. Days outside all bands excluded (funnel printed).
  Sensitivity: broad log-midpoint bins (<=17.32M / 17.32-54.77M / >54.77M).
- Filters: main-board prefixes, open_px>=3, point-in-time non-ST (v2
  bs_aligned_v2.npz isST), day turnover>0, bars 09:30..09:34 all present,
  09:30 volume>0, open < prev_close*1.095 (approx sealed-limit-up exclusion;
  ST already excluded so 10% limit applies, approx = 未核实 for special cases).
- Impact model A (literal, primary): buy CNY 50k / 200k starting 09:30,
  eat minute bars sequentially: each bar supplies up to its full turnover
  at its VWAP (turnover/volume), last bar partial at its VWAP. Window =
  first 5 bars (09:30-09:34). impact = filled VWAP / open_px - 1 (signed).
  Unfilled-in-5 recorded (fill rate); impact stats over filled only.
  NOTE: 100% participation is a lower bound, not achievable; it mostly
  measures 5-min price drift, not own-order price pressure.
- Model B (sensitivity): participation cap 10% of each bar's turnover,
  extend window to 30 bars (09:30-09:59) until filled; report fill-in-5
  rate, minutes-to-fill, impact. Also required participation to fill in
  5 min = order / open5 turnover.
- Stats per tier x amount: n stock-days, n stocks, median/p90/mean impact,
  fill rates. Split: all-sample vs cold-signal-stock subset; by period
  2021-23 vs 2024-26; by year (median, model A).
- Cost comparison: round-trip estimate = 2*(mean buy impact + half-tick
  0.005/open_px) + explicit fees 0.10% (assumption: commission+stamp duty,
  broker-dependent, 未核实). Sell-side impact assumed = buy-side (未核实).
  Compare vs 0.5% round-trip assumption of cold D (2.381x, lag1).
  NOTE: cold D actually buys/sells at CLOSE, not open+5min; open execution
  has thinner volume (open5 ~6% of day vs tail30 ~13%, item-3 pilot), so
  this is a conservative proxy for D, not a direct measurement.
- No strategy, no orders, no real money. Measurement only.
"""
import os, sys, json, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd

HOME = os.path.expanduser("~")
OUT = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("HF06_CACHE", os.path.join(OUT, "cache_tmp"))
os.makedirs(CACHE, exist_ok=True)
START, END = pd.Timestamp("2020-11-01"), pd.Timestamp("2026-08-06 23:59")  # warm-up for amt20
URL = ("https://huggingface.co/datasets/vessel888/china-a-share-1min-ohlcv"
       "/resolve/main/data/stock_1m/{ex}/{code}.parquet")
MAIN = ("600", "601", "603", "605", "000", "001", "002", "003")
ORDERS = [50_000, 200_000]
TIERS = [(10e6, "1000万档"), (30e6, "3000万档"), (100e6, "1亿档")]

USE_CACHE = "--use-cache" in sys.argv and os.path.exists(os.path.join(OUT, "per_day_impacts.parquet"))
if USE_CACHE:
    D = pd.read_parquet(os.path.join(OUT, "per_day_impacts.parquet"))
    D = D[D.date <= "2026-08-06"].copy()  # drop incomplete 2026-08-07 half day
    dl_status, errs = {}, []
    print(f"USE_CACHE per_day rows={len(D)} stocks={D.code.nunique()}", flush=True)
else:
    # ---------- universe ----------
    pilot_files = {}
    for root, _, fs in os.walk(f"{HOME}/workspace/expert-lane-B/hfdata"):
        for f in fs:
            if f.endswith(".parquet"):
                pilot_files[f[:-8]] = os.path.join(root, f)
    cold = pd.read_csv(os.path.join(OUT, "cold_sample_codes.csv"), dtype={"code": str})
    cold["code"] = cold.code.str.zfill(6)
    cold_codes = [c for c in cold.code if c[:3] in MAIN]
    print(f"pilot local files: {len(pilot_files)}; cold sample codes: {len(cold_codes)}; "
          f"overlap: {len(set(pilot_files) & set(cold_codes))}", flush=True)

    def download(code):
        p = os.path.join(CACHE, f"{code}.parquet")
        if os.path.exists(p) and os.path.getsize(p) > 100_000:
            return code, p, "cached"
        ex = "SH" if code.startswith("6") else "SZ"
        for attempt in range(3):
            try:
                urllib.request.urlretrieve(URL.format(ex=ex, code=code), p)
                return code, p, "downloaded"
            except urllib.error.HTTPError as e:
                if e.code in (403, 429):
                    return code, None, f"HTTP{e.code}_STOP"
                time.sleep(3)
            except Exception as e:
                time.sleep(3)
                last = repr(e)[:80]
        return code, None, f"failed:{last}"

    dl_status = {}

    # ---------- v2 isST ----------
    bs = np.load(f"{HOME}/workspace/18w-work/bs_aligned_v2.npz", allow_pickle=True)
    bs_days = [str(x)[:10] for x in bs["days"]]
    bs_syms = [str(s)[-6:] for s in bs["syms"]]
    ISST = bs["isST"].astype(bool)
    day_idx = {d: i for i, d in enumerate(bs_days)}
    sym_idx = {s: i for i, s in enumerate(bs_syms)}
    print(f"v2 bs: {ISST.shape} days {bs_days[0]}..{bs_days[-1]}", flush=True)

    # ---------- per-stock processing ----------
    def process(code, path):
        df = pd.read_parquet(path, columns=["timestamp", "open", "close", "volume", "turnover"])
        df = df[(df.timestamp >= START) & (df.timestamp <= END)]
        if df.empty:
            return None
        df = df.assign(date=df.timestamp.dt.normalize(),
                       hm=df.timestamp.dt.strftime("%H:%M"))
        day_amt = df.groupby("date").turnover.sum()
        day_close = df[df.hm == "15:00"].set_index("date").close
        amt20 = day_amt.shift(1).rolling(20).mean()
        prev_close = day_close.shift(1)
        early = df[df.hm.between("09:30", "09:59")].sort_values("timestamp")
        rows = []
        for date, g in early.groupby("date", sort=True):
            if date < pd.Timestamp("2021-01-04"):
                continue
            g5 = g[g.hm <= "09:34"]
            if len(g5) < 5 or g5.hm.iloc[0] != "09:30":
                continue
            open_px = float(g5.open.iloc[0])
            da, a20 = float(day_amt.get(date, np.nan)), float(amt20.get(date, np.nan))
            pc = float(prev_close.get(date, np.nan))
            if not (np.isfinite(a20) and a20 > 0 and da > 0 and open_px >= 3):
                continue
            if np.isfinite(pc) and pc > 0 and open_px >= pc * 1.095:
                continue  # approx sealed limit-up open, cannot buy
            if float(g5.volume.iloc[0]) <= 0:
                continue
            vwap30 = (g.turnover.values / np.maximum(g.volume.values, 1)).astype(float)
            amt30 = g.turnover.values.astype(float)
            # zero-volume bars supply nothing
            amt30 = np.where(g.volume.values > 0, amt30, 0.0)
            rows.append((code, date, open_px, da, a20, float(g5.turnover.sum()),
                         vwap30, amt30))
        return rows

    all_rows, errs = [], []
    codes = sorted(set(pilot_files) | set(cold_codes))
    def work(code):
        path, downloaded = pilot_files.get(code), False
        if path is None:
            code2, path, st = download(code)
            dl_status[code] = st
            downloaded = path is not None
            if path is None:
                return code, None, st
        try:
            return code, process(code, path), None
        except Exception as e:
            return code, None, repr(e)[:100]
        finally:
            if downloaded and path and os.path.exists(path):
                os.remove(path)
    with ThreadPoolExecutor(max_workers=4) as ex:
        for k, (code, r, err) in enumerate(ex.map(work, codes)):
            if err:
                errs.append((code, err))
            elif r:
                all_rows.extend(r)
            if (k + 1) % 40 == 0:
                print(f"processed {k+1}/{len(codes)} stocks, rows={len(all_rows)}", flush=True)
    from collections import Counter
    print("download status:", dict(Counter(dl_status.values())), flush=True)
    print(f"stocks processed ok: {len(codes)-len(errs)}/{len(codes)} errs={errs}", flush=True)

    recs = []
    for code, date, open_px, da, a20, open5_amt, vwap30, amt30 in all_rows:
        dstr = date.strftime("%Y-%m-%d")
        ti, si = day_idx.get(dstr), sym_idx.get(code)
        is_st = bool(ISST[ti, si]) if ti is not None and si is not None else None
        rec = dict(code=code, date=dstr, open_px=open_px, day_amt=da, amt20=a20,
                   open5_amt=open5_amt, is_st=is_st,
                   cold_stock=code in set(cold_codes))
        for amt in ORDERS:
            # model A: 100% participation, 5 bars
            need, cost, filled = amt, 0.0, 0.0
            for j in range(min(5, len(amt30))):
                take = min(need, amt30[j])
                cost += take * vwap30[j] / open_px  # in CNY/open units
                filled += take; need -= take
                if need <= 0:
                    break
            rec[f"impA_{amt//10000}w"] = (cost / filled - 1) if filled >= amt else np.nan
            rec[f"fillA_{amt//10000}w"] = filled >= amt
            # model B: 10% participation cap, up to 30 bars
            need, cost, filled, mins = amt, 0.0, 0.0, np.nan
            for j in range(len(amt30)):
                take = min(need, 0.10 * amt30[j])
                cost += take * vwap30[j] / open_px
                filled += take; need -= take
                if need <= 0:
                    mins = j + 1
                    break
            rec[f"impB_{amt//10000}w"] = (cost / filled - 1) if filled >= amt else np.nan
            rec[f"minsB_{amt//10000}w"] = mins
            rec[f"reqpart_{amt//10000}w"] = amt / open5_amt if open5_amt > 0 else np.nan
        recs.append(rec)
    D = pd.DataFrame(recs)
    print(f"stock-days before ST/tier filter: {len(D)} stocks={D.code.nunique()} "
          f"dates {D.date.min()}..{D.date.max()}", flush=True)
    print(f"is_st unknown (not in v2): {D.is_st.isna().sum()}; ST days: {(D.is_st==True).sum()}",
          flush=True)
    D = D[D.is_st == False].copy()
    print(f"after non-ST filter: {len(D)}", flush=True)

    def tier_narrow(a20):
        for t, name in TIERS:
            if t / np.sqrt(2) <= a20 < t * np.sqrt(2):
                return name
        return None
    def tier_broad(a20):
        if a20 <= 17.32e6: return "1000万档"
        if a20 <= 54.77e6: return "3000万档"
        return "1亿档"
    D["tier"] = D.amt20.map(tier_narrow)
    D["tier_broad"] = D.amt20.map(tier_broad)
    print(f"in narrow bands: {D.tier.notna().sum()} / {len(D)} "
          f"(outside bands excluded: {D.tier.isna().sum()})", flush=True)
    D.to_parquet(os.path.join(OUT, "per_day_impacts.parquet"), index=False)


# ---------- aggregation ----------
def agg(sub, label):
    out = []
    for _, tname in TIERS:
        s = sub[sub.tier == tname]
        for amt in ORDERS:
            w = amt // 10000
            ia, ib = s[f"impA_{w}w"].dropna(), s[f"impB_{w}w"].dropna()
            out.append(dict(
                sample=label, tier=tname, order_cny=amt,
                n_days=len(s), n_stocks=s.code.nunique(),
                amt20_med_m=float(s.amt20.median() / 1e6) if len(s) else np.nan,
                open5_amt_med_m=float(s.open5_amt.median() / 1e6) if len(s) else np.nan,
                open_px_med=float(s.open_px.median()) if len(s) else np.nan,
                fillA_rate=float(s[f"fillA_{w}w"].mean()) if len(s) else np.nan,
                impA_med=float(ia.median()), impA_p90=float(ia.quantile(.9)),
                impA_mean=float(ia.mean()), impA_p10=float(ia.quantile(.1)),
                reqpart_med=float(s[f"reqpart_{w}w"].median()),
                reqpart_p90=float(s[f"reqpart_{w}w"].quantile(.9)),
                fillB30_rate=float(s[f"impB_{w}w"].notna().mean()) if len(s) else np.nan,
                minsB_med=float(s[f"minsB_{w}w"].median()),
                minsB_p90=float(s[f"minsB_{w}w"].quantile(.9)),
                impB_med=float(ib.median()), impB_p90=float(ib.quantile(.9)),
                impB_mean=float(ib.mean()),
            ))
    return out

rows = agg(D, "all")
rows += agg(D[D.cold_stock], "cold_signal_stocks")
res = pd.DataFrame(rows)
pd.set_option("display.width", 250)
for label in ("all", "cold_signal_stocks"):
    print(f"\n=== {label} (narrow bands) ===")
    print(res[res["sample"] == label].to_string(index=False,
          float_format=lambda x: f"{x:.5f}"))

# broad-band sensitivity (all)
Db = D.copy(); Db["tier"] = Db.tier_broad
res_b = pd.DataFrame(agg(Db, "all_broad"))
print("\n=== all (broad bins sensitivity) ===")
print(res_b.to_string(index=False, float_format=lambda x: f"{x:.5f}"))

# period split + yearly (model A median/mean, all)
D["period"] = np.where(D.date < "2024-01-01", "2021-23", "2024-26")
per = []
for p in ("2021-23", "2024-26"):
    per += agg(D[D.period == p], p)
res_p = pd.DataFrame(per)
print("\n=== period split (narrow) ===")
print(res_p[["sample", "tier", "order_cny", "n_days", "impA_med", "impA_p90",
             "impA_mean", "reqpart_med"]].to_string(index=False,
             float_format=lambda x: f"{x:.5f}"))

D["year"] = D.date.str[:4]
yr = (D[D.tier.notna()].groupby(["year", "tier"])
      .agg(n=("code", "size"), impA5_med=("impA_5w", "median"),
           impA20_med=("impA_20w", "median"), impA20_mean=("impA_20w", "mean"),
           reqpart20_med=("reqpart_20w", "median")).reset_index())
print("\n=== yearly (narrow, model A) ===")
print(yr.to_string(index=False, float_format=lambda x: f"{x:.5f}"))


# cold entry-day subset check (sampled stocks only; entry=open of buy-close day)
_ref = os.path.join(OUT, "cold_trades_seed0_ref.csv")
if os.path.exists(_ref):
    tr = pd.read_csv(_ref); tr["code"] = tr.sym.str[-6:]
    m = tr.merge(D, left_on=["code", "entry"], right_on=["code", "date"], how="inner")
    print(f"\n=== cold entry-day subset: {len(m)} of {len(tr)} seed0 trades matched ===")
    print(m.groupby("tier").agg(n=("code", "size"), impA5_med=("impA_5w", "median"),
          impA20_med=("impA_20w", "median"),
          impA20_p90=("impA_20w", lambda x: x.quantile(.9)),
          impA20_mean=("impA_20w", "mean"),
          req20_med=("reqpart_20w", "median")).to_string(
          float_format=lambda x: f"{x:.5f}"))

# round-trip cost estimate vs 0.5%
print("\n=== round-trip cost estimate: 2*(mean impA + half-tick) + 0.10% fees "
      "(assumptions in docstring) ===")
cost_rows = []
for _, r in res[res["sample"] == "all"].iterrows():
    half_tick = 0.005 / r.open_px_med
    rt_mean = 2 * (r.impA_mean + half_tick) + 0.0010
    rt_med = 2 * (r.impA_med + half_tick) + 0.0010
    rt_p90 = 2 * (r.impA_p90 + half_tick) + 0.0010
    rtB_mean = 2 * (r.impB_mean + half_tick) + 0.0010
    cost_rows.append(dict(tier=r.tier, order_cny=r.order_cny,
                          half_tick=half_tick, rt_mean=rt_mean, rt_med=rt_med,
                          rt_p90=rt_p90, rtB_mean=rtB_mean))
    print(f"{r.tier} order={r.order_cny}: half_tick={half_tick:.5f} "
          f"RT(mean impA)={rt_mean:.5f} RT(med)={rt_med:.5f} RT(p90)={rt_p90:.5f} "
          f"RT(mean impB 10%cap)={rtB_mean:.5f}  vs 0.00500")
cost = pd.DataFrame(cost_rows)

res_all = pd.concat([res, res_b, res_p], ignore_index=True)
res_all.to_csv(os.path.join(OUT, "slippage_summary.csv"), index=False)
yr.to_csv(os.path.join(OUT, "slippage_by_year.csv"), index=False)
cost.to_csv(os.path.join(OUT, "roundtrip_cost_estimate.csv"), index=False)
meta = dict(stocks_total=int(D.code.nunique()), stock_days_nonST=int(len(D)),
            in_narrow=int(D.tier.notna().sum()),
            date_min=str(D.date.min()), date_max=str(D.date.max()),
            cold_sample_codes=int(D.loc[D.cold_stock,"code"].nunique()),
            download_failures={k: v for k, v in dl_status.items()
                               if v not in ("downloaded", "cached")},
            process_errors=errs)
json.dump({"meta": meta, "summary": res_all.to_dict("records"),
           "roundtrip": cost.to_dict("records")},
          open(os.path.join(OUT, "results.json"), "w"), ensure_ascii=False, indent=1)
print("\nMETA", json.dumps(meta, ensure_ascii=False))
print("DONE")
