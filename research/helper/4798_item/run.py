#!/usr/bin/env python3
"""4798: turnover-percentile x valuation-percentile double-factor weekly portfolio.

Valuation leg: point-in-time PE = close / epsTTM from cache_fin_bs.parquet
(pubDate <= signal date, latest disclosure, staleness <=270d, epsTTM>0).
No PE/PB field exists in the daily bars; PE is constructed, not fabricated.
Rule (predeclared, 1 main portfolio): weekly signal on last trading day of
ISO week; eligible = main-board (data universe, incl. delisted), isST==0
point-in-time (missing isST fail-closed -> signals end 2026-12-08),
close>=3, turnover>0, PE finite. Factor: 5d mean turnover cross-sectional
percentile <=0.20 AND PE percentile <=0.20 (low turnover x low PE).
Entry next trading row open (T+1 executable), exit close of entry+4 rows
(5 sessions). Entry sealed limit-up (open/prev_close-1>=9.8%) excluded+counted.
Exit sealed limit-down deferred to next non-sealed close within 5 rows.
Costs 0.25/0.5/1% round-trip per week: net=(1+gross)*(1-c)-1.
Control: equal-weight all eligible, same timing/cost.
Descriptive legs (turnover-only, PE-only) reported, trials counted.
Five lines: bootstrap terminal median>=2, both halves terminal>1,
bootstrap terminal p10>0.8, weekly t>2 (0.5% cost), 10d +50% hit>=1%.
Split-half (code last digit odd/even) only if five lines all pass.
Run: ~/workspace/.venv-realtime/bin/python run.py
"""
import numpy as np, pandas as pd

DAILY = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
FIN = "/home/hatch/workspace/ashare-data/research/data/cache_fin_bs.parquet"
rng = np.random.default_rng(4798)

df = pd.read_csv(DAILY, dtype={"code": str}, parse_dates=["date"])
df = df.sort_values(["code", "date"]).reset_index(drop=True)
print(f"daily rows={len(df)} codes={df.code.nunique()} {df.date.min().date()}..{df.date.max().date()}")
print(f"isST missing rows={df.isST.isna().sum()} (from {df.loc[df.isST.isna(),'date'].min()}) -> signal fail-closed cutoff 2026-12-08")

fin = pd.read_parquet(FIN)
fin["code6"] = fin["code"].str.extract(r"(\d{6})")
fin = fin[["code6", "pubDate", "epsTTM"]].copy()
fin["epsTTM"] = pd.to_numeric(fin["epsTTM"], errors="coerce")
fin = fin.dropna()
fin["pubDate"] = pd.to_datetime(fin["pubDate"])
fin = fin.sort_values(["code6", "pubDate"])
print(f"fin_bs rows={len(fin)} codes={fin.code6.nunique()} pubDate {fin.pubDate.min().date()}..{fin.pubDate.max().date()} epsTTM>0 share={(fin.epsTTM>0).mean():.3f}")

# per-stock arrays for entry/exit lookup
df["row_in_code"] = df.groupby("code").cumcount()
by_code = {c: (g["date"].values, g["open"].values, g["close"].values, g["high"].values, g["prev_close"].values)
           for c, g in df.groupby("code")}

# 5d mean turnover ending signal day
df["turn5"] = df.groupby("code")["turnover"].transform(lambda s: s.rolling(5, min_periods=5).mean())

# weekly signal dates: last trading day of each ISO week, isST known era, >=5d warmup
dates = pd.Series(sorted(df.date.unique()))
iso = dates.dt.isocalendar()
wk = pd.DataFrame({"date": dates, "y": iso.year.values, "w": iso.week.values})
sig_dates = wk.groupby(["y", "w"])["date"].max()
sig_dates = [d for d in sig_dates if pd.Timestamp("2023-12-18") <= d <= pd.Timestamp("2026-12-08")]
print(f"signal weeks={len(sig_dates)} {sig_dates[0].date()}..{sig_dates[-1].date()}")

day_map = {d: g for d, g in df.groupby("date")}
funnel = dict(signal_rows=0, isST_missing=0, isST=0, price_lt3=0, turn_na=0,
              no_fin=0, eps_nonpos=0, stale_fin=0, eligible=0, selected=0,
              entry_sealed=0, entry_missing=0, exit_deferred=0, exit_missing=0, traded=0)

def trade(code, sig_date):
    dates, op, cl, hi, pc = by_code[code]
    idx = int(np.searchsorted(dates, np.datetime64(sig_date), side="right"))
    if idx >= len(dates) or (dates[idx] - np.datetime64(sig_date)) / np.timedelta64(1, "D") > 10:
        return None, np.nan, "entry_missing"
    if np.isfinite(pc[idx]) and pc[idx] > 0 and op[idx] / pc[idx] - 1 >= 0.098:
        return None, np.nan, "entry_sealed"
    if not (op[idx] > 0):
        return None, np.nan, "entry_missing"
    j, deferred = idx + 4, False
    while True:
        if j >= len(dates):
            if len(dates) - 1 > idx:
                j = len(dates) - 1; deferred = True; break
            return None, np.nan, "exit_missing"
        sealed_down = np.isfinite(pc[j]) and pc[j] > 0 and cl[j] / pc[j] - 1 <= -0.098 and hi[j] <= pc[j] * 0.905
        if sealed_down and j < idx + 9:
            j += 1; deferred = True; continue
        break
    gross = cl[j] / op[idx] - 1
    hit = float(cl[idx + 9] / op[idx] - 1 >= 0.50) if idx + 9 < len(dates) else np.nan
    return gross, hit, ("exit_deferred" if deferred else "traded")

portfolios = {"double": [], "control_ew": [], "turn_only": [], "pe_only": []}
hits, hits_n = 0, 0
sel_sizes = []
for sd in sig_dates:
    day = day_map[sd].copy()
    funnel["signal_rows"] += len(day)
    funnel["isST_missing"] += int(day.isST.isna().sum())
    n0 = len(day); day = day[day.isST == 0]; funnel["isST"] += n0 - len(day) - int(day.isST.isna().sum()) if False else 0
    funnel["isST"] += n0 - len(day)
    n0 = len(day); day = day[day.close >= 3]; funnel["price_lt3"] += n0 - len(day)
    n0 = len(day); day = day[day.turn5.notna() & (day.turn5 > 0)]; funnel["turn_na"] += n0 - len(day)
    # point-in-time epsTTM: merge_asof per code
    m = pd.merge_asof(day.sort_values("date"), fin.rename(columns={"code6": "code"}).sort_values("pubDate"),
                      left_on="date", right_on="pubDate", by="code", direction="backward")
    funnel["no_fin"] += int(m.epsTTM.isna().sum())
    m = m[m.epsTTM.notna()]
    funnel["eps_nonpos"] += int((m.epsTTM <= 0).sum())
    m = m[m.epsTTM > 0]
    stale = (m.date - m.pubDate).dt.days > 270
    funnel["stale_fin"] += int(stale.sum()); m = m[~stale]
    m["pe"] = m.close / m.epsTTM
    m = m[np.isfinite(m.pe) & (m.pe > 0)]
    funnel["eligible"] += len(m)
    if len(m) < 100:
        print(f"SKIP week {sd.date()} eligible={len(m)}")
        continue
    m["turn_pct"] = m.turn5.rank(pct=True)
    m["pe_pct"] = m.pe.rank(pct=True)
    picks = {"double": m[(m.turn_pct <= 0.20) & (m.pe_pct <= 0.20)],
             "control_ew": m,
             "turn_only": m[m.turn_pct <= 0.20],
             "pe_only": m[m.pe_pct <= 0.20]}
    sel_sizes.append(len(picks["double"]))
    funnel["selected"] += len(picks["double"])
    for name, p in picks.items():
        rets = []
        for code in p.code:
            gross, hit, status = trade(code, sd)
            if name == "double":
                if status in funnel: funnel[status] += 1
                if gross is not None and np.isfinite(hit):
                    hits += hit; hits_n += 1
            if gross is not None:
                rets.append(gross)
        portfolios[name].append((sd, float(np.mean(rets)) if rets else np.nan, len(rets)))

print("FUNNEL", funnel)
print("nan weeks double:", [(str(d.date()),n) for d,g,n in portfolios["double"] if not np.isfinite(g)], "total appended", len(portfolios["double"]))
print(f"selected/week mean={np.mean(sel_sizes):.1f} min={min(sel_sizes)} max={max(sel_sizes)}")
print(f"10d+50% hit: {int(hits)}/{hits_n} = {hits/max(hits_n,1):.4%}")

def stats(name, rows, cost=0.005):
    r = np.array([(1 + g) * (1 - cost) - 1 for _, g, _ in rows if np.isfinite(g)])
    term = float(np.prod(1 + r))
    t = float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))) if len(r) > 1 else np.nan
    half = len(r) // 2
    t1, t2 = float(np.prod(1 + r[:half])), float(np.prod(1 + r[half:]))
    boot = np.prod(1 + rng.choice(r, size=(2000, len(r)), replace=True), axis=1)
    print(f"{name} cost={cost:.3%}: weeks={len(r)} weekly_mean={r.mean():.4%} t={t:.2f} "
          f"terminal={term:.4f} half1={t1:.4f} half2={t2:.4f} boot_med={np.median(boot):.4f} boot_p10={np.percentile(boot,10):.4f}")
    return dict(r=r, term=term, t=t, t1=t1, t2=t2, med=float(np.median(boot)), p10=float(np.percentile(boot, 10)))

res = {}
for name, rows in portfolios.items():
    for c in (0.0025, 0.005, 0.01):
        s = stats(name, rows, c)
        if c == 0.005: res[name] = s

d = res["double"]; hit_rate = hits / max(hits_n, 1)
lines = {"boot_med>=2": d["med"] >= 2, "both_halves>1": d["t1"] > 1 and d["t2"] > 1,
         "boot_p10>0.8": d["p10"] > 0.8, "weekly_t>2": d["t"] > 2, "hit10>=1%": hit_rate >= 0.01}
print("FIVE_LINES", lines, "all=", all(lines.values()))
if all(lines.values()):
    print("SPLIT-HALF required (not implemented inline; five lines passed -> rerun needed)")
    print("formal_pass=PENDING_SPLIT_HALF")
else:
    print("formal_pass=0 (five lines not all passed; no split-half, no threshold scan)")
print("trials: 1 main double-factor portfolio + 2 descriptive legs + 1 control = 4 portfolios, 1 parameter set (20/20 percentiles predeclared)")
