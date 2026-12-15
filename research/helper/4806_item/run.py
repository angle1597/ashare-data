#!/usr/bin/env python3
"""4806: 亏损/次新剔除对冷门池收益影响. Frozen approx cold pool, point-in-time, fail-closed.
Mechanism first (see report): loss-makers in a cold pool carry ST/delisting/refinancing
tail risk and no earnings anchor for a rebound buyer; sub-1y listings carry lock-up/
overhang and post-IPO valuation-reset risk. Excluding them should cut left tail if
mechanism binds; if cold-pool return is compensation for distress/neglect, exclusion
will instead remove the rebound premium. Both directions pre-stated; no threshold scan.
trial=4 combos (baseline / excl-loss / excl-new / both), no other parameter tried.
"""
import hashlib, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))  # pyarrow for parquet
import numpy as np, pandas as pd

DAILY = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
FIN = os.path.expanduser("~/workspace/ashare-data/research/data/cache_fin_bs.parquet")
COSTS = [0.0025, 0.005, 0.01]
MAIN = ("600","601","603","605","000","001","002","003")

def sha(p):
    h = hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda: f.read(1<<20), b""): h.update(b)
    return h.hexdigest()[:16]

print(f"daily_sha16={sha(DAILY)} fin_sha16={sha(FIN)}")
df = pd.read_csv(DAILY, usecols=["date","code","open","high","low","close","amount","prev_close","isST","turnover"],
                 dtype={"code":str})
df["date"] = pd.to_datetime(df["date"]); df["code"] = df["code"].str.zfill(6)
df = df.sort_values(["code","date"]).reset_index(drop=True)
print(f"daily_rows={len(df)} codes={df.code.nunique()} date_min={df.date.min().date()} date_max={df.date.max().date()}")
print(f"isST_missing_rows={int(df.isST.isna().sum())} isST_missing_from={df.loc[df.isST.isna(),'date'].min()} "
      f"amount_missing={int(df.amount.isna().sum())} turnover_missing={int(df.turnover.isna().sum())}")
gdates = np.sort(df.date.unique()); gidx = {pd.Timestamp(d):i for i,d in enumerate(gdates)}
df["gidx"] = df.date.map(gidx)
df["age_rows"] = df.groupby("code").cumcount()          # rows since first in-data row (proxy)
df["first_gidx"] = df.groupby("code")["gidx"].transform("min")
g = df.groupby("code", sort=False)
df["amt20"] = g["amount"].transform(lambda s: s.rolling(20, min_periods=20).mean())
df["turn20"] = g["turnover"].transform(lambda s: s.rolling(20, min_periods=20).mean())

# signal dates: last trading day of each ISO week, global idx>=250 burn-in
# (burn-in makes age proxy comparable: before it every incumbent looks <250 rows old)
cal = pd.DataFrame({"date": pd.to_datetime(gdates)})
cal["yw"] = cal.date.dt.isocalendar().year.astype(str)+"-"+cal.date.dt.isocalendar().week.astype(str).str.zfill(2)
sig_dates = cal.groupby("yw")["date"].max()
sig_dates = [d for d in sig_dates if gidx[pd.Timestamp(d)] >= 250]
print(f"signal_weeks={len(sig_dates)} first={sig_dates[0].date()} last={sig_dates[-1].date()} burnin_gidx>=250")

sig = df[df.date.isin(sig_dates)].copy()
funnel = {}
funnel["signal_day_rows"] = len(sig)
sig = sig[sig.code.str[:3].isin(MAIN)]; funnel["mainboard_prefix"] = len(sig)
sig = sig[np.isfinite(sig.close) & (sig.close >= 3)]; funnel["close>=3_finite"] = len(sig)
funnel["isST_missing_excluded_failclosed"] = int(sig.isST.isna().sum())
sig = sig[sig.isST == 0]; funnel["isST==0"] = len(sig)
sig = sig[np.isfinite(sig.amt20) & (sig.amt20 > 0) & np.isfinite(sig.turn20)]; funnel["amt20/turn20_present"] = len(sig)
# cold: bottom 30% amt20 AND bottom 30% turn20 within that signal day (frozen approx)
sig["amt_pct"] = sig.groupby("date")["amt20"].rank(pct=True)
sig["turn_pct"] = sig.groupby("date")["turn20"].rank(pct=True)
sig["cold"] = (sig.amt_pct <= 0.30) & (sig.turn_pct <= 0.30)
funnel["cold_pool"] = int(sig.cold.sum())
print("FUNNEL " + " ".join(f"{k}={v}" for k,v in funnel.items()))
print(f"cold_per_week_mean={sig.groupby('date').cold.sum().mean():.1f} eligible_per_week_mean={sig.groupby('date').size().mean():.1f}")

# financials: latest epsTTM with pubDate <= signal date (entry is next open, so known);
# missing or stale >400d => fail-closed (treated as loss-excluded)
fin = pd.read_parquet(FIN, columns=["code","pubDate","epsTTM"])
fin["code"] = fin.code.str.extract(r"(\d{6})")[0]
fin["pubDate"] = pd.to_datetime(fin.pubDate, errors="coerce")
fin["epsTTM"] = pd.to_numeric(fin.epsTTM, errors="coerce")
fin = fin.dropna(subset=["code","pubDate"]).sort_values(["code","pubDate"])
print(f"fin_rows={len(fin)} fin_codes={fin.code.nunique()} pubDate_min={fin.pubDate.min().date()} pubDate_max={fin.pubDate.max().date()} eps_nan={int(fin.epsTTM.isna().sum())}")
sig = sig.sort_values(["date","code"])
fin = fin.sort_values("pubDate")
sig = pd.merge_asof(sig, fin.rename(columns={"pubDate":"fin_pub"}),
                    left_on="date", right_on="fin_pub", by="code", direction="backward")
sig["fin_age_d"] = (sig.date - sig.fin_pub).dt.days
sig["eps_ok"] = np.isfinite(sig.epsTTM) & (sig.fin_age_d <= 400) & (sig.epsTTM > 0)
sig["eps_missing_or_stale"] = ~(np.isfinite(sig.epsTTM) & (sig.fin_age_d <= 400))
sig["new_proxy"] = sig.age_rows < 250
cold = sig[sig.cold]
print(f"cold_eps_missing_or_stale={int(cold.eps_missing_or_stale.sum())} cold_eps<=0={int(((cold.epsTTM<=0)&~cold.eps_missing_or_stale).sum())} "
      f"cold_new_proxy={int(cold.new_proxy.sum())} cold_new_first_after_start={int((cold.new_proxy&(cold.first_gidx>0)).sum())} "
      f"cold_both_flags={int((cold.new_proxy&~cold.eps_ok).sum())}")

# forward trades: entry next row open (must be next global trading day), hold 5 rows
# inclusive (exit close at signal+5 rows), sealed limit-down exit deferred row by row.
by_code = {c: sub.reset_index(drop=True) for c, sub in df.groupby("code", sort=False)}
pos = {}
for c, sub in by_code.items():
    for i, d in enumerate(sub.date): pos[(c, d)] = i

def trades(frame):
    out, cnt = [], {"signal":len(frame),"entry_not_next_gday":0,"entry_sealed_limitup":0,
                    "entry_bad_price":0,"exit_incomplete":0,"exit_deferred_trades":0,"exit_defer_rows":0}
    for r in frame.itertuples():
        sub = by_code[r.code]; i = pos[(r.code, r.date)]
        if i+1 >= len(sub): cnt["exit_incomplete"] += 1; continue
        e = sub.iloc[i+1]
        if int(e.gidx) != int(r.gidx)+1: cnt["entry_not_next_gday"] += 1; continue
        if not (np.isfinite(e.open) and e.open > 0 and np.isfinite(e.prev_close) and e.prev_close > 0):
            cnt["entry_bad_price"] += 1; continue
        if e.open >= e.prev_close*1.099 and e.low >= e.prev_close*1.098:  # sealed limit-up, unfillable
            cnt["entry_sealed_limitup"] += 1; continue
        j = i+5; defer = 0
        while True:
            if j >= len(sub): break
            x = sub.iloc[j]
            sealed_down = (np.isfinite(x.close) and np.isfinite(x.prev_close) and x.prev_close > 0
                           and x.close <= x.prev_close*0.901 and x.high <= x.prev_close*0.902)
            if sealed_down and defer < 10: j += 1; defer += 1; continue
            break
        if j >= len(sub) or not (np.isfinite(sub.iloc[j].close) and sub.iloc[j].close > 0):
            cnt["exit_incomplete"] += 1; continue
        if defer: cnt["exit_deferred_trades"] += 1; cnt["exit_defer_rows"] += defer
        out.append((r.date, r.code, sub.iloc[j].close/e.open - 1.0,
                    bool(getattr(r,"eps_ok",True)), bool(getattr(r,"new_proxy",False))))
    return pd.DataFrame(out, columns=["date","code","gross","eps_ok","new_proxy"]), cnt

cold_tr, cold_cnt = trades(cold)
ctrl_tr, ctrl_cnt = trades(sig)   # control: eligible pool equal weight, same rules
print("COLD_EXEC " + " ".join(f"{k}={v}" for k,v in cold_cnt.items()))
print("CTRL_EXEC " + " ".join(f"{k}={v}" for k,v in ctrl_cnt.items()))

weeks = pd.DatetimeIndex(sig_dates)
def weekly(tr, mask=None):
    t = tr if mask is None else tr[mask(tr)]
    net = {c: (1+t.gross)*(1-c)-1 for c in COSTS}
    w = {c: net[c].groupby(t.date).mean().reindex(weeks).fillna(0.0) for c in COSTS}  # empty week = cash
    return t, w

def stats(name, tr, mask=None):
    t, w = weekly(tr, mask); w5 = w[0.005]
    term = {c: float(np.prod(1+w[c])) for c in COSTS}
    nav = np.cumprod(1+w5.values); dd = float(np.min(nav/np.maximum.accumulate(nav)-1))
    tt = float(w5.mean()/(w5.std(ddof=1)/np.sqrt(len(w5)))) if w5.std(ddof=1) > 0 else float("nan")
    half = len(w5)//2
    seg = (float(np.prod(1+w5.values[:half])), float(np.prod(1+w5.values[half:])))
    yr = {int(y): float(np.prod(1+v.values)) for y, v in w5.groupby(w5.index.year)}
    rng = np.random.default_rng(42)
    boot = np.prod(1+rng.choice(w5.values, size=(2000, len(w5)), replace=True), axis=1)
    bp10 = float(np.percentile(boot, 10))
    net5 = (1+t.gross)*0.995-1
    print(f"{name}: trades={len(t)} weeks_nonempty={int((w5!=0).sum())}/{len(w5)} "
          f"term_0.25%={term[0.0025]:.4f} term_0.5%={term[0.005]:.4f} term_1%={term[0.01]:.4f} "
          f"maxDD_0.5%={dd:.4f} weekly_mean={w5.mean():.5f} weekly_t={tt:.3f} weekly_win={float((w5>0).mean()):.3f} "
          f"trade_mean_net0.5={net5.mean():.5f} trade_median_net0.5={net5.median():.5f} "
          f"seg_first={seg[0]:.4f} seg_second={seg[1]:.4f} boot_p10={bp10:.4f} "
          f"yearly=" + ",".join(f"{y}:{v:.4f}" for y,v in yr.items()))
    return {"term":term,"dd":dd,"t":tt,"seg":seg,"bp10":bp10,"w5":w5,"n":len(t)}

res = {}
res["baseline"]   = stats("baseline_cold", cold_tr)
res["excl_loss"]  = stats("excl_loss", cold_tr, lambda t: t.eps_ok)
res["excl_new"]   = stats("excl_new", cold_tr, lambda t: ~t.new_proxy)
res["excl_both"]  = stats("excl_both", cold_tr, lambda t: t.eps_ok & ~t.new_proxy)
res["control"]    = stats("control_eligible_eqw", ctrl_tr)
for k in ["baseline","excl_loss","excl_new","excl_both"]:
    d = res[k]["w5"] - res["control"]["w5"]
    dt = float(d.mean()/(d.std(ddof=1)/np.sqrt(len(d)))) if d.std(ddof=1) > 0 else float("nan")
    print(f"paired_vs_control {k}: weekly_diff_mean={d.mean():.5f} t={dt:.3f} term_ratio={res[k]['term'][0.005]/res['control']['term'][0.005]:.4f}")
# excluded subsets (diagnostic, trade level)
for name, m in [("loss_excluded_subset", ~cold_tr.eps_ok), ("new_excluded_subset", cold_tr.new_proxy)]:
    s = (1+cold_tr.loc[m,"gross"])*0.995-1
    print(f"{name}: n={int(m.sum())} mean_net0.5={s.mean():.5f} median_net0.5={s.median():.5f} win={float((s>0).mean()):.3f}")

# five lines (adapted, declared): 1 term0.5>1.44 2 both segments>1 3 weekly t>2
# 4 term0.5 > control term0.5 + 0.20  5 bootstrap p10>1 ; then odd/even code-last-digit halves
def five(s):
    return [s["term"][0.005] > 1.44, s["seg"][0] > 1 and s["seg"][1] > 1, s["t"] > 2,
            s["term"][0.005] > res["control"]["term"][0.005] + 0.20, s["bp10"] > 1]
masks = {"baseline":None, "excl_loss":lambda t:t.eps_ok, "excl_new":lambda t:~t.new_proxy,
         "excl_both":lambda t:t.eps_ok & ~t.new_proxy}
for k, m in masks.items():
    fl = five(res[k]); print(f"FIVE {k}: {''.join('1' if x else '0' for x in fl)} pass={int(all(fl))}")
    if all(fl):
        for parity in [0,1]:
            mm = (lambda m,parity: (lambda t: (t.code.str[-1].astype(int)%2==parity) if m is None
                                    else (m(t) & (t.code.str[-1].astype(int)%2==parity))))(m,parity)
            hs = stats(f"{k}_half_parity{parity}", cold_tr, mm)
            print(f"FIVE_HALF {k} parity={parity}: {''.join('1' if x else '0' for x in five(hs))} pass={int(all(five(hs)))}")
print("trial=4 combos; formal_pass=1 only if a combo passes five lines AND both odd/even halves")
print("note: prices as-is in file, adjustment status unverified; new_proxy left-censored, unverified vs true listing date")
