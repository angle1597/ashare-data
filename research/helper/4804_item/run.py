#!/usr/bin/env python3
"""HELPER_TODO 4804: holding-period scan 3/5/10/20/40d, one frozen signal.

Frozen signal (declared before running, 1 parameter set, no sweep):
  5-trading-row return <= -8% at signal close, main-board, point-in-time
  isST=0, close>=3, signal day not sealed limit-down.
Mechanism: sharp 5-day drop = forced/liquidity selling overshoot; if a
rebound exists it should appear at short horizons and dilute as H grows.
Horizon comparison diagnostic, not a strategy candidate: all 5 horizons
reported, none selected ex post. trial=5 (multiple comparison).
Execution: signal t close -> entry next row open (T+1), exit entry+H-1
row close. Costs 0.25/0.5/1% round trip multiplicative.
Weekly equal-weight t by entry ISO week; NAIVE under overlapping holds.
Control: same eligible pool, same H, paired by entry week.
Fail-closed: missing isST on signal/entry/exit row excludes event.
Limit approx: entry sealed limit-up (low>=prev_close*1.098) excluded;
exit sealed limit-down (high<=prev_close*0.902) excluded; both counted.
"""
import numpy as np
import pandas as pd

PATH = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
HORIZONS = [3, 5, 10, 20, 40]
COSTS = [0.0025, 0.005, 0.01]
RET5_MAX = -0.08

df = pd.read_csv(PATH, dtype={"code": str},
                 usecols=["date", "code", "open", "high", "low", "close",
                          "volume", "prev_close", "isST"])
df["date"] = pd.to_datetime(df["date"])
for c in ["open", "high", "low", "close", "volume", "prev_close", "isST"]:
    df[c] = pd.to_numeric(df[c], errors="coerce").astype("float32")
df = df.sort_values(["code", "date"]).reset_index(drop=True)
print(f"rows={len(df)} codes={df['code'].nunique()} date {df['date'].min().date()}..{df['date'].max().date()}")
print("code prefixes:", sorted(df["code"].str[:3].unique()))
miss = df[df["isST"].isna()]
print(f"isST missing rows={len(miss)} dates {miss['date'].min()}..{miss['date'].max()}" if len(miss) else "isST missing rows=0")

code = df["code"].to_numpy()
def shift_np(arr, k):
    """Shift by k rows within same code (k>0 = future row), NaN across codes."""
    a = np.asarray(arr, dtype="float64")
    out = np.full(len(a), np.nan)
    if k > 0:
        out[:-k] = a[k:]
        out[:-k][code[:-k] != code[k:]] = np.nan
    else:
        j = -k
        out[j:] = a[:-j]
        out[j:][code[j:] != code[:-j]] = np.nan
    return out

def shift_date(k):
    a = df["date"].to_numpy().astype("datetime64[ns]").astype("int64").astype("float64")
    return shift_np(a, k)

close = df["close"].to_numpy("float64")
df["ret5"] = close / shift_np(close, -5) - 1
df["entry_open"] = shift_np(df["open"], 1)
df["entry_low"] = shift_np(df["low"], 1)
df["entry_prev_close"] = shift_np(df["prev_close"], 1)
df["entry_isST"] = shift_np(df["isST"], 1)
df["entry_date"] = pd.to_datetime(shift_date(1))

MAIN = ("600", "601", "603", "605", "000", "001", "002", "003")
funnel = []
base = df[df["code"].str[:3].isin(MAIN)]
funnel.append(("main-board rows", len(base)))
base = base[np.isfinite(base["ret5"])]
funnel.append(("ret5 available", len(base)))
base = base[base["isST"] == 0]
funnel.append(("signal isST=0 (missing excluded, fail-closed)", len(base)))
base = base[(base["close"] >= 3) & (base["volume"] > 0) & (base["prev_close"] > 0)]
funnel.append(("close>=3, volume>0", len(base)))
base = base[base["high"] > base["prev_close"] * 0.902]
funnel.append(("signal not sealed limit-down (eligible pool)", len(base)))
sig_mask_pool = (base["ret5"] <= RET5_MAX).to_numpy()
funnel.append((f"SIGNAL ret5<={RET5_MAX:.0%}", int(sig_mask_pool.sum())))
for name, n in funnel:
    print(f"FUNNEL {name}: {n}")
sig_dates = base["date"].to_numpy()[sig_mask_pool]
print(f"signal dates {pd.Timestamp(sig_dates.min()).date()}..{pd.Timestamp(sig_dates.max()).date()} "
      f"codes={base['code'].to_numpy()[sig_mask_pool].__len__()} events, unique codes={len(set(base['code'].to_numpy()[sig_mask_pool]))}")
mid = base["date"].min() + (base["date"].max() - base["date"].min()) / 2
print(f"half split at signal date {mid.date()} (half1 < split <= half2)")

# arrays over pool rows (positions in df needed for exit shifts)
pos = base.index.to_numpy()
pool = {
    "date": base["date"].to_numpy(),
    "entry_date": base["entry_date"].to_numpy(),
    "entry_open": base["entry_open"].to_numpy(),
    "entry_low": base["entry_low"].to_numpy(),
    "entry_prev_close": base["entry_prev_close"].to_numpy(),
    "entry_isST": base["entry_isST"].to_numpy(),
    "code": base["code"].to_numpy(),
}
del df, base

def weekly(vals, entry_dates):
    wk_key = pd.Series(entry_dates).dt.strftime("%G-W%V").to_numpy()
    s = pd.Series(vals).groupby(wk_key).mean()
    n = len(s)
    t = s.mean() / (s.std(ddof=1) / np.sqrt(n)) if n > 1 and s.std(ddof=1) > 0 else np.nan
    return s.mean(), t, n, s

def fmt(x, pct=True):
    return "nan" if pd.isna(x) else (f"{x*100:+.3f}%" if pct else f"{x:+.2f}")

# reload only exit-needed columns once, as arrays
raw = pd.read_csv(PATH, dtype={"code": str}, usecols=["date", "code", "high", "close", "prev_close", "isST"])
raw["date"] = pd.to_datetime(raw["date"])
raw = raw.sort_values(["code", "date"]).reset_index(drop=True)
assert (raw["code"].to_numpy() == code).all()
exit_src = {c: pd.to_numeric(raw[c], errors="coerce").to_numpy("float64")
            for c in ["high", "close", "prev_close", "isST"]}
exit_date_src = raw["date"].to_numpy().astype("datetime64[ns]").astype("int64").astype("float64")
del raw

for H in HORIZONS:
    k = H  # exit row = signal + H (entry=signal+1, exit=entry+H-1)
    ex_close = shift_np(exit_src["close"], k)[pos]
    ex_high = shift_np(exit_src["high"], k)[pos]
    ex_pc = shift_np(exit_src["prev_close"], k)[pos]
    ex_isst = shift_np(exit_src["isST"], k)[pos]
    ex_date = shift_np(exit_date_src, k)[pos]

    def executable(mask):
        c = {"start": int(mask.sum())}
        m = mask & np.isfinite(pool["entry_open"]) & (pool["entry_open"] > 0) \
            & np.isfinite(ex_close) & (ex_close > 0)
        c["entry+exit rows exist"] = int(m.sum())
        m &= np.isfinite(pool["entry_isST"]) & np.isfinite(ex_isst)
        c["entry/exit isST present (fail-closed)"] = int(m.sum())
        m &= pool["entry_isST"] == 0
        c["entry isST=0"] = int(m.sum())
        sealed_lu = m & (pool["entry_low"] >= pool["entry_prev_close"] * 1.098)
        c["entry sealed limit-up excluded"] = int(sealed_lu.sum())
        m &= ~sealed_lu
        sealed_ld = m & (ex_high <= ex_pc * 0.902)
        c["exit sealed limit-down excluded"] = int(sealed_ld.sum())
        m &= ~sealed_ld
        c["kept"] = int(m.sum())
        return m, c

    sm, sc = executable(sig_mask_pool)
    pm, pc = executable(np.ones(len(pos), bool))
    print(f"\n=== H={H} ===")
    print("signal funnel:", sc)
    print("pool funnel:", pc)
    gap_e = (pool["entry_date"][sm] - pool["date"][sm]).astype("timedelta64[D]").astype(int)
    gap_x = ((ex_date[sm] - pool["entry_date"][sm].astype("datetime64[ns]").astype("int64"))
             / 86400e9).astype(int)
    print(f"entry gap>7cal days: {(gap_e>7).sum()}  exit-entry span>{2*H+7}cal days: {(gap_x>2*H+7).sum()} (suspension-spanning rows)")
    gross_s = ex_close[sm] / pool["entry_open"][sm] - 1
    gross_p = ex_close[pm] / pool["entry_open"][pm] - 1
    gm, gt, gn, _ = weekly(gross_s, pool["entry_date"][sm])
    print(f"gross weekly mean {fmt(gm)} naive-t {fmt(gt,False)} weeks={gn} events={int(sm.sum())}")
    for cost in COSTS:
        net_s = (1 + gross_s) * (1 - cost) - 1
        net_p = (1 + gross_p) * (1 - cost) - 1
        m, t, n, wk = weekly(net_s, pool["entry_date"][sm])
        pmean, pt, pn, pwk = weekly(net_p, pool["entry_date"][pm])
        both = pd.concat([wk, pwk], axis=1, join="inner").dropna()
        exc = both.iloc[:, 0] - both.iloc[:, 1]
        et = exc.mean() / (exc.std(ddof=1) / np.sqrt(len(exc))) if len(exc) > 1 else np.nan
        print(f"cost {cost:.2%}: signal weekly net {fmt(m)} naive-t {fmt(t,False)} | "
              f"pool weekly net {fmt(pmean)} naive-t {fmt(pt,False)} | excess {fmt(exc.mean())} naive-t {fmt(et,False)} paired_weeks={len(exc)}")
    ev = (1 + gross_s) * (1 - 0.005) - 1
    print(f"event net@0.5%: mean {fmt(ev.mean())} median {fmt(np.median(ev))} hit>0 {(ev>0).mean()*100:.2f}% hit>=+50% {(ev>=0.5).mean()*100:.3f}%")
    sdates = pool["date"][sm]
    for label, part in [("half1", sdates < np.datetime64(mid)), ("half2", sdates >= np.datetime64(mid))]:
        m, t, n, _ = weekly(ev[part], pool["entry_date"][sm][part])
        print(f"  {label}: events={int(part.sum())} weekly net@0.5% {fmt(m)} naive-t {fmt(t,False)} weeks={n}")
    years = pd.Series(sdates).dt.year.to_numpy()
    for yr in sorted(set(years)):
        part = years == yr
        m, t, n, _ = weekly(ev[part], pool["entry_date"][sm][part])
        print(f"  year {yr}: events={int(part.sum())} weekly net@0.5% {fmt(m)} naive-t {fmt(t,False)} weeks={n}")
    last = np.array([int(c[-1]) % 2 for c in pool["code"][sm]])
    for label, part in [("odd", last == 1), ("even", last == 0)]:
        m, t, n, _ = weekly(ev[part], pool["entry_date"][sm][part])
        print(f"  code-last-{label}: events={int(part.sum())} weekly net@0.5% {fmt(m)} naive-t {fmt(t,False)} weeks={n}")

print("\ntrial=5 horizons (multiple comparison; do not quote best alone)")
print("formal_pass=0 (horizon diagnostic, no candidate declared; overlapping-horizon t naive)")
