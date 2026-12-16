#!/usr/bin/env python3
"""HELPER 4916: W4 isolated signal-day (n=1) vs multi-signal-day (n>=2), h=1 and h=5.
Frozen W4 per SPEC_4915_4919.md. formal_pass=0 (robustness only).
Trials counted: 2 groups x 2 holding periods = 4 combos (pre-listed in HELPER_TODO).
Note: signals on multi-signal days share the same market day -> not independent;
per-trade stats for the cluster group overstate effective sample size.
"""
import hashlib
import numpy as np
import pandas as pd

DATA = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
COSTS = [0.0025, 0.005, 0.01]
HS = [1, 5]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def basket_stats(trades, cost):
    """Group by entry date, equal-weight mean net that day, compound; maxDD."""
    if len(trades) == 0:
        return dict(days=0, terminal=np.nan, maxdd=np.nan)
    net = (trades["exit"] / trades["entry"]) * (1 - cost) - 1
    daily = net.groupby(trades["date"]).mean().sort_index()
    curve = (1 + daily).cumprod()
    dd = curve / curve.cummax() - 1
    return dict(days=len(daily), terminal=float(curve.iloc[-1]), maxdd=float(dd.min()))


def weekly_t(dates, values):
    s = pd.Series(np.asarray(values, dtype=float), index=pd.DatetimeIndex(dates))
    iso = s.index.isocalendar()
    key = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    wk = s.groupby(np.asarray(key)).mean()
    n = len(wk)
    if n < 2 or wk.std(ddof=1) == 0 or pd.isna(wk.std(ddof=1)):
        return n, float(wk.mean()) if n else np.nan, np.nan
    t = wk.mean() / (wk.std(ddof=1) / np.sqrt(n))
    return n, float(wk.mean()), float(t)


def fmt(x, nd=4):
    return "nan" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{nd}f}"


def main():
    print("HELPER 4916 W4 isolated (n=1/day) vs cluster (n>=2/day), h=1,5")
    print(f"data={DATA}")
    print(f"sha256={sha256(DATA)}")
    df = pd.read_csv(DATA, parse_dates=["date"], dtype={"code": str})
    print(f"rows={len(df)} codes={df['code'].nunique()} "
          f"range={df['date'].min().date()}..{df['date'].max().date()} "
          f"isST_missing={int(df['isST'].isna().sum())}")
    df = df.sort_values(["code", "date"]).reset_index(drop=True)
    g = df.groupby("code", sort=False)
    df["ret_close"] = df["close"] / df["prev_close"] - 1
    df["limit"] = (df["ret_close"] >= 0.098).astype(float)
    for k in (1, 2, 3):
        df[f"limit_m{k}"] = g["limit"].shift(k)
    roll_max = g["close"].transform(lambda s: s.rolling(60, min_periods=60).max())
    roll_min = g["close"].transform(lambda s: s.rolling(60, min_periods=60).min())
    df["pos60"] = (df["close"] - roll_min) / (roll_max - roll_min)
    df["pos60_m1"] = df.groupby("code", sort=False)["pos60"].shift(1)
    df["gap"] = df["open"] / df["prev_close"] - 1
    df["idx_in_code"] = g.cumcount()

    # ---- funnel ----
    print("\nFUNNEL")
    s1 = df[(df["limit_m1"] == 1) & (df["limit_m2"] == 0) & (df["limit_m3"] == 0)]
    print(f"stage1 t-1 limit-approx(>=9.8%), t-2/t-3 no limit: {len(s1)}")
    s2 = s1[s1["pos60_m1"] <= 0.5]
    print(f"stage2 pos60(t-1)<=0.5 (NaN dropped, nan_in_stage1={int(s1['pos60_m1'].isna().sum())}): {len(s2)}")
    s3 = s2[(s2["gap"] >= -0.04) & (s2["gap"] <= -0.03)]
    print(f"stage3 open_gap in [-4%,-3%]: {len(s3)}")
    s4 = s3[(s3["isST"] == 0) & (s3["open"] >= 3)]
    print(f"stage4 entry isST==0 (missing fail-closed, missing_in_stage3={int(s3['isST'].isna().sum())}) "
          f"and open>=3: {len(s4)}")
    sig = s4.copy()
    assert len(sig) == 111, f"FINAL expected 111, got {len(sig)}"
    print(f"FINAL={len(sig)} (assert 111 OK) signal_days={sig['date'].nunique()} "
          f"range={sig['date'].min().date()}..{sig['date'].max().date()}")
    per_day = sig.groupby("date").size()
    print(f"signals_per_day distribution: {per_day.value_counts().sort_index().to_dict()}")
    sig["n_day"] = sig["date"].map(per_day)
    sig["group"] = np.where(sig["n_day"] == 1, "isolated", "cluster")
    for grp in ("isolated", "cluster"):
        sub = sig[sig["group"] == grp]
        print(f"group {grp}: trades={len(sub)} days={sub['date'].nunique()}")

    # ---- per-code arrays for exits ----
    code_arrays = {}
    for code, sub in df.groupby("code", sort=False):
        code_arrays[code] = (sub["close"].to_numpy(), sub["ret_close"].to_numpy())

    def exits_for(h):
        rows, deferred_trades, defer_days, drops = [], 0, 0, 0
        for _, r in sig.iterrows():
            closes, rets = code_arrays[r["code"]]
            j = int(r["idx_in_code"]) + h
            d = 0
            while j < len(closes) and rets[j] <= -0.098 and d < 5:
                j += 1
                d += 1
            if j >= len(closes) or rets[j] <= -0.098:
                drops += 1
                continue
            if d > 0:
                deferred_trades += 1
                defer_days += d
            rows.append(dict(date=r["date"], code=r["code"], group=r["group"],
                             n_day=int(r["n_day"]), entry=float(r["open"]),
                             exit=float(closes[j]), defer=d))
        return pd.DataFrame(rows), deferred_trades, defer_days, drops

    # ---- control: eligible mainboard mean gross open t -> close t+h, per date ----
    controls = {}
    for h in HS:
        fwd = df.groupby("code", sort=False)["close"].shift(-h)
        gross = fwd / df["open"] - 1
        elig = (df["isST"] == 0) & (df["open"] >= 3)
        controls[h] = gross[elig].groupby(df.loc[elig, "date"]).mean()

    print("\nTRIALS: 2 groups x 2 holding periods = 4 combos (pre-listed, no threshold scan)")
    print("NOTE cluster signals share entry days -> not independent; effective n closer to days than trades.")

    results = {}
    for h in HS:
        trades, def_tr, def_days, drops = exits_for(h)
        print(f"\n=== h={h} (exit close t+{h}, limit-down deferral max +5) ===")
        print(f"trades_with_exit={len(trades)} deferred_trades={def_tr} defer_days_total={def_days} drops={drops}")
        results[h] = trades
        for grp in ("isolated", "cluster"):
            tr = trades[trades["group"] == grp].copy()
            tr["gross"] = tr["exit"] / tr["entry"] - 1
            tr["net05"] = (tr["exit"] / tr["entry"]) * (1 - 0.005) - 1
            print(f"\n-- {grp} h={h}: trades={len(tr)} days={tr['date'].nunique()} "
                  f"range={tr['date'].min().date()}..{tr['date'].max().date()}")
            for cost in COSTS:
                b = basket_stats(tr, cost)
                print(f"   cost={cost*100:.2f}% basket_days={b['days']} "
                      f"basket_terminal={fmt(b['terminal'])} maxDD={fmt(b['maxdd'])}")
            print(f"   per-trade net0.5%: mean={fmt(tr['net05'].mean())} median={fmt(tr['net05'].median())} "
                  f"p10={fmt(tr['net05'].quantile(0.10))} p90={fmt(tr['net05'].quantile(0.90))} "
                  f"winrate={fmt((tr['net05'] > 0).mean())}")
            nwk, wkmean, tval = weekly_t(tr["date"], tr["net05"])
            print(f"   weekly t (net0.5%): n_weeks={nwk} weekly_mean={fmt(wkmean)} t={fmt(tval,3)}")
            # control weighted by signals that day (trades included in this h sample)
            ctrl = controls[h]
            cnt = tr.groupby("date").size()
            cvals = ctrl.reindex(cnt.index)
            ok = cvals.notna()
            ctrl_w = float((cvals[ok] * cnt[ok]).sum() / cnt[ok].sum()) if ok.any() else np.nan
            print(f"   control gross (eligible mean, signal-weighted, no deferral, approx): {fmt(ctrl_w)} "
                  f"control_dates_used={int(ok.sum())}/{len(cnt)}")
            print(f"   diff per-trade gross-control={fmt(tr['gross'].mean() - ctrl_w)} "
                  f"net0.5-control={fmt(tr['net05'].mean() - ctrl_w)}")
            # weekly diff: weekly signal gross mean - weekly signal-weighted control
            tr2 = tr.copy()
            tr2["ctrl"] = tr2["date"].map(ctrl)
            tr2 = tr2.dropna(subset=["ctrl"])
            nwk2, wkdiff, tdiff = weekly_t(tr2["date"], tr2["gross"] - tr2["ctrl"])
            print(f"   weekly diff t (gross-control, approx): n_weeks={nwk2} weekly_mean_diff={fmt(wkdiff)} t={fmt(tdiff,3)}")
            # segments + yearly at 0.5%
            for label, mask in [("2024", tr["date"].dt.year == 2024),
                                ("2025-26", tr["date"].dt.year >= 2025),
                                ("2025", tr["date"].dt.year == 2025),
                                ("2026", tr["date"].dt.year == 2026)]:
                sub = tr[mask]
                if len(sub) == 0:
                    print(f"   seg {label}: trades=0")
                    continue
                b = basket_stats(sub, 0.005)
                print(f"   seg {label}: trades={len(sub)} days={sub['date'].nunique()} "
                      f"basket_terminal@0.5%={fmt(b['terminal'])} maxDD={fmt(b['maxdd'])} "
                      f"per-trade mean net0.5%={fmt(sub['net05'].mean())} "
                      f"median={fmt(sub['net05'].median())} winrate={fmt((sub['net05']>0).mean())}")

        # direct isolated vs cluster contrast
        iso = trades[trades["group"] == "isolated"].copy()
        clu = trades[trades["group"] == "cluster"].copy()
        for d in (iso, clu):
            d["net05"] = (d["exit"] / d["entry"]) * (1 - 0.005) - 1
        print(f"\n-- contrast h={h} net0.5% per-trade mean: isolated={fmt(iso['net05'].mean())} "
              f"cluster={fmt(clu['net05'].mean())} diff(iso-clu)={fmt(iso['net05'].mean()-clu['net05'].mean())}")
        # weekly paired diff (weeks containing both groups), approx, non-independent within cluster days
        def wk_series(d):
            s = pd.Series(d["net05"].to_numpy(), index=pd.DatetimeIndex(d["date"]))
            iso_idx = s.index.isocalendar()
            key = iso_idx["year"].astype(str) + "-W" + iso_idx["week"].astype(str).str.zfill(2)
            return s.groupby(np.asarray(key)).mean()
        wi, wc = wk_series(iso), wk_series(clu)
        both = wi.index.intersection(wc.index)
        if len(both) >= 2:
            diff = wi[both] - wc[both]
            tval = diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))) if diff.std(ddof=1) > 0 else np.nan
            print(f"   weekly paired diff (iso-clu, weeks with both): n_weeks={len(both)} "
                  f"mean_diff={fmt(diff.mean())} t={fmt(tval,3)} (approx; cluster trades non-independent)")
        else:
            print(f"   weekly paired diff: HOLD (weeks with both={len(both)})")

    print("\nSEGMENTS NOTE: data starts 2023-12-12, 2021-23 segment impossible/HOLD; "
          "2024 left-truncated by pos60 warm-up. Rolling OOS: HOLD.")
    print("Universe: mainboard file as given; delisted inclusion / true seal unverified (limit approx by close>=9.8%).")
    print("formal_pass=0")


if __name__ == "__main__":
    main()
