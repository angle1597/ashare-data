#!/usr/bin/env python3
"""1622 W4 open-band auction executability: proxy test.

Question (from 1615): W4 buys at t open if O[t]/Cf[t-1] in [0.96,0.97].
The 09:25 call-auction price IS the open price by construction, so
auction-vs-open deviation is identically zero and not the real issue.
The executable questions are:
 (1) Pre-09:25 limit order at 0.97*Cf[t-1]: fills whenever auction
     <=0.97, including <0.96 (lower bound unenforceable in auction).
     How often, and what do those leaked fills earn vs in-band?
 (2) Wait for 09:25 print, then buy in continuous trading: fill price
     != open. Proxy slippage = first-minute / 09:34 price vs 09:30
     open, and band-classification agreement if the proxy price were
     (mis)used to judge in-band at decision time.
Data: NO true 09:15-09:25 indicative-price path / unmatched volume
locally (inventory printed below). Minute data are proxies, labelled
UNVERIFIED as auction evidence. W4 def per 1596 (strict: no LU in
prior 2 days) and 1600 frozen (only prior 1 day checked); both run.
No parameter search; bands/thresholds frozen.
"""
import os, glob, warnings
warnings.filterwarnings("ignore")
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

H = os.path.expanduser("~")
# ---------- inventory ----------
inv = [
    ("helper02_auction_snapshot_test", f"{H}/workspace/helper-02-auction/results/auction_2026-12-11_test.parquet",
     "2026-12-11 intraday pipeline test, NOT a 09:25/09:30 snapshot; first real 09:30 snapshot due 2026-12-14"),
    ("hf_backfill_auc_s00", f"{H}/workspace/.crawl-tmp/run/hf_backfill/data/hf_auc_s00.parquet",
     "1 stock (000001 SZ, auc_exact=False), auc_price := 09:30 1min bar open by construction"),
    ("hf_backfill_m5_s00", f"{H}/workspace/.crawl-tmp/run/hf_backfill/data/hf_m5_s00.parquet",
     "1 stock 5min bars"),
    ("hf_1min_expert_lane_B", f"{H}/workspace/expert-lane-B/hfdata",
     "per-stock HF 1min parquet (vessel888), ends 2026-08-07 half day"),
    ("hf_intraday_pilot73", f"{H}/workspace/helper-03-hf-intraday/hf_intraday_daily_pilot.parquet",
     "73 stocks daily aggregates incl open_px/open5_ret, 2021-01-04..2026-08-06"),
    ("tdx_auction_crawler", f"{H}/workspace/.crawl-tmp/run/auction",
     "eltdx 7709 reset in sandbox (auction.log); no rows"),
]
for name, path, note in inv:
    if os.path.isdir(path):
        n = len(glob.glob(path + "/*.parquet"))
        print(f"INVENTORY {name} dir_parquet_files={n} path={path} note={note}")
    else:
        print(f"INVENTORY {name} exists={os.path.exists(path)} "
              f"bytes={os.path.getsize(path) if os.path.exists(path) else -1} note={note}")
print("INVENTORY true_0915_0925_indicative_path=NONE_LOCAL unmatched_volume=NONE_LOCAL UNVERIFIED")

# ---------- panel + W4 candidates (1596/1600) ----------
W = f"{H}/workspace/18w-work"
cache, bsf = f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"
if not (os.path.exists(cache) and os.path.exists(bsf)):
    print("PANEL UNVERIFIED missing; inventory only"); print("DONE"); raise SystemExit
d = np.load(cache, allow_pickle=True)
O, C, Hh, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(bsf, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(Hh, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60b)/(H60b-L60b)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} window={days[s0]}..{days[e0]} main={int(main.sum())}")

def exit_ret(en, i):
    x = en + 1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    if x >= T or not np.isfinite(C[x, i]) or not np.isfinite(O[en, i]) or O[en, i] <= 0: return np.nan
    return C[x, i]/O[en, i] - 1

for label, prior2 in [("strict1596_prior2", True), ("frozen1600_prior1", False)]:
    rows = []  # (t,i,op_ratio)
    for t in range(max(3, s0), e0):
        c = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
            & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5) & np.isfinite(O[t]) & (O[t] > 0)
        if prior2: c &= ~LU[t-3]
        for i in np.where(c)[0]:
            rows.append((t, int(i), O[t, i]/Cf[t-1, i]))
    op = np.array([r[2] for r in rows])
    grp = {"below_0.96_leak": op < 0.96, "inband_0.96_0.97": (op >= 0.96) & (op <= 0.97),
           "above_0.97_nofill": op > 0.97}
    print(f"W4 {label} candidates={len(rows)} cand_days={len(set(r[0] for r in rows))}")
    for g, m in grp.items():
        rets = np.array([exit_ret(rows[k][0], rows[k][1]) for k in np.where(m)[0]])
        rets = rets[np.isfinite(rets)]
        print(f"W4 {label} {g} n={int(m.sum())} share_cand={m.mean():.4f} "
              f"op_med={np.median(op[m]):.4f} op_p10={np.percentile(op[m],10):.4f} op_p90={np.percentile(op[m],90):.4f} "
              f"exit_nextclose_ret_n={len(rets)} mean={rets.mean():.4f} med={np.median(rets):.4f} "
              f"win={np.mean(rets>0):.4f} gross_no_cost")
    nb, ni = int(grp["below_0.96_leak"].sum()), int(grp["inband_0.96_0.97"].sum())
    print(f"W4 {label} limit097_auction_fills={nb+ni} leak_share_of_fills={nb/(nb+ni):.4f} "
          f"inband_share_cand={ni/len(rows):.4f}")
    fm = grp["below_0.96_leak"] | grp["inband_0.96_0.97"]
    frets = np.array([exit_ret(rows[k][0], rows[k][1]) for k in np.where(fm)[0]])
    frets = frets[np.isfinite(frets)]
    print(f"W4 {label} limit097_all_fills_blended n={len(frets)} exit_ret_mean={frets.mean():.4f} "
          f"med={np.median(frets):.4f} win={np.mean(frets>0):.4f} gross_no_cost_single_slot_ignored")
    # near-boundary density: how much mass within +-0.2pp of edges (tick/indicative noise flips)
    for edge in (0.96, 0.97):
        print(f"W4 {label} near_edge_{edge} within_0.002={int((np.abs(op-edge)<=0.002).sum())} "
              f"within_0.005={int((np.abs(op-edge)<=0.005).sum())}")

# ---------- identity: auc_price vs daily open ratio (000001) ----------
try:
    import pandas as pd
    auc = pd.read_parquet(f"{H}/workspace/.crawl-tmp/run/hf_backfill/data/hf_auc_s00.parquet")
    j = syms.index("sz000001"); didx = {d_: k for k, d_ in enumerate(days)}
    devs = []
    for _, r in auc.iterrows():
        t = didx.get(str(r["date"])[:10])
        if t and t > 0 and np.isfinite(O[t, j]):
            # raw auc vs raw prev close unavailable in panel; compare gap ratios:
            # auc[t]/auc_prevclose proxied by auc[t]/close_bs[t-1]
            cb = float(bs["close_bs"][t-1, j])
            if cb > 0: devs.append(r["auc_price"]/cb - O[t, j]/Cf[t-1, j])
    devs = np.array(devs)
    print(f"IDENTITY 000001 auc_gap_minus_panel_open_gap n={len(devs)} med={np.median(devs):.6f} "
          f"p90abs={np.percentile(np.abs(devs),90):.6f} maxabs={np.abs(devs).max():.6f} "
          f"share_abs_le_0.001={np.mean(np.abs(devs)<=0.001):.4f} SZ_auc_exact=False")
except Exception as ex:
    print(f"IDENTITY UNVERIFIED {type(ex).__name__}: {ex}")

# ---------- minute proxy: post-09:25 decision slippage + band agreement ----------
# 18-stock 1min: dev vs 09:30 open for 09:30 close, 09:31 open/close, 09:34 close.
try:
    import pandas as pd
    recs = []
    for f in sorted(glob.glob(f"{H}/workspace/expert-lane-B/hfdata/*.parquet")):
        df = pd.read_parquet(f, columns=["symbol","exchange","timestamp","open","close","volume"])
        df["date"] = df["timestamp"].dt.strftime("%Y-%m-%d")
        df["hm"] = df["timestamp"].dt.strftime("%H:%M")
        df = df[(df["date"] >= "2021-01-04") & (df["date"] <= "2026-08-06")]
        piv_o = df.pivot_table(index="date", columns="hm", values="open", aggfunc="first")
        piv_c = df.pivot_table(index="date", columns="hm", values="close", aggfunc="first")
        need = ["09:30", "09:31", "09:34"]
        if not all(c in piv_o.columns for c in need): continue
        prev_c = piv_c["15:00"].shift(1) if "15:00" in piv_c.columns else None
        out = pd.DataFrame({
            "code": os.path.basename(f)[:6], "ex": df["exchange"].iloc[0],
            "o930": piv_o["09:30"], "c930": piv_c["09:30"],
            "o931": piv_o["09:31"], "c931": piv_c["09:31"], "c934": piv_c["09:34"],
            "prev_c": prev_c}).dropna()
        out = out[(out["o930"] > 0) & (out["prev_c"] > 0)]
        recs.append(out.reset_index())
    m = pd.concat(recs, ignore_index=True)
    m["gap"] = m["o930"]/m["prev_c"]
    for col in ["c930", "o931", "c931", "c934"]:
        m["dev_"+col] = m[col]/m["o930"] - 1
    def summ(tag, sub):
        print(f"MINPROXY {tag} n={len(sub)} stocks={sub['code'].nunique()}")
        for col in ["c930", "o931", "c931", "c934"]:
            dv = sub["dev_"+col]
            print(f"MINPROXY {tag} {col}_vs_o930 med={dv.median():.5f} mean={dv.mean():.5f} "
                  f"p10={dv.quantile(.1):.5f} p90={dv.quantile(.9):.5f} medabs={dv.abs().median():.5f} "
                  f"share_abs_gt_0.005={np.mean(dv.abs()>0.005):.4f}")
        # band agreement using proxy price ratio (proxy/prev_c) vs true gap in [0.96,0.97]
        true_in = (sub["gap"] >= 0.96) & (sub["gap"] <= 0.97)
        for col in ["o931", "c934"]:
            pr = sub[col]/sub["prev_c"]; pin = (pr >= 0.96) & (pr <= 0.97)
            print(f"MINPROXY {tag} band_agree_{col} agree={np.mean(pin==true_in):.4f} "
                  f"true_in_n={int(true_in.sum())} proxy_in_n={int(pin.sum())} "
                  f"false_in={int((pin&~true_in).sum())} false_out={int((~pin&true_in).sum())} "
                  f"recall={np.mean(pin[true_in]) if true_in.sum() else float('nan'):.4f}")
    summ("all_stockdays", m)
    summ("gap_inband_0.96_0.97", m[(m["gap"] >= 0.96) & (m["gap"] <= 0.97)])
    summ("gap_0.94_0.99_near", m[(m["gap"] >= 0.94) & (m["gap"] <= 0.99)])
    for ex in ["SH", "SZ"]:
        summ(f"ex_{ex}_inband", m[(m["ex"] == ex) & (m["gap"] >= 0.96) & (m["gap"] <= 0.97)])
    # prev-day LU subset within these 18 stocks (prev close/prevprev close)
    m = m.sort_values(["code", "date"])
    m["prev_ret"] = m.groupby("code")["prev_c"].pct_change()
    summ("prevLU_ge9.5pct", m[m["prev_ret"] >= 0.095])
    summ("prevLU_and_gap_0.94_0.99", m[(m["prev_ret"] >= 0.095) & (m["gap"] >= 0.94) & (m["gap"] <= 0.99)])
except Exception as ex:
    print(f"MINPROXY UNVERIFIED {type(ex).__name__}: {ex}")

# pilot 73: 09:34 close proxy via open5_ret
try:
    import pandas as pd
    p = pd.read_parquet(f"{H}/workspace/helper-03-hf-intraday/hf_intraday_daily_pilot.parquet")
    p = p.sort_values(["code", "date"])
    p["prev_c"] = p.groupby("code")["close_px"].shift(1)
    p = p.dropna(subset=["prev_c"]); p = p[(p["open_px"] > 0) & (p["prev_c"] > 0)]
    p["gap"] = p["open_px"]/p["prev_c"]
    p["proxy934"] = p["open_px"]*(1+p["open5_ret"])
    for tag, sub in [("all", p), ("inband", p[(p["gap"]>=0.96)&(p["gap"]<=0.97)]),
                     ("near_0.94_0.99", p[(p["gap"]>=0.94)&(p["gap"]<=0.99)])]:
        dv = sub["open5_ret"]; true_in = (sub["gap"]>=0.96)&(sub["gap"]<=0.97)
        pr = sub["proxy934"]/sub["prev_c"]; pin = (pr>=0.96)&(pr<=0.97)
        print(f"PILOT73 {tag} n={len(sub)} stocks={sub['code'].nunique()} open5ret_med={dv.median():.5f} "
              f"medabs={dv.abs().median():.5f} p10={dv.quantile(.1):.5f} p90={dv.quantile(.9):.5f} "
              f"band_agree_c934={np.mean(pin==true_in):.4f} true_in_n={int(true_in.sum())} "
              f"false_in={int((pin&~true_in).sum())} false_out={int((~pin&true_in).sum())} "
              f"recall={np.mean(pin[true_in]) if true_in.sum() else float('nan'):.4f}")
except Exception as ex:
    print(f"PILOT73 UNVERIFIED {type(ex).__name__}: {ex}")

print("NOTE auction_price_equals_open_by_construction deviation_identically_0_not_evidence")
print("NOTE minute_proxy_is_post_auction_continuous_slippage NOT_0925_indicative_path UNVERIFIED")
print("DONE")
