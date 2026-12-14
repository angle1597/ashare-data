#!/usr/bin/env python3
"""2448 baostock incremental wrapper acceptance: 1-stock probe then 10-stock small sample
2026-12-09..11, align vs daily_bs.parquet (12-09 overlap), gap_sina.csv OHLCV, bs_aligned panel.
Single attempt per query, no retry storm; 403/429/timeout -> stop and record. No full crawl,
no writes to existing data files. Writes output.txt + results.json next to this script."""
import json, os, socket, sys, time
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS = "date,code,open,high,low,close,preclose,volume,amount,turn,tradestatus,isST,pctChg"
START, END = "2026-12-09", "2026-12-11"
lines, R = [], {}
def log(s=""):
    lines.append(str(s)); print(s, flush=True)

socket.setdefaulttimeout(25)
import baostock as bs
log(f"baostock_version={getattr(bs,'__version__','?')} fields={FIELDS} window={START}..{END} adjustflag=3")

def query(code):
    t0 = time.time()
    rs = bs.query_history_k_data_plus(code, FIELDS, start_date=START, end_date=END,
                                      frequency="d", adjustflag="3")
    rows = []
    while rs.error_code == "0" and rs.next():
        rows.append(rs.get_row_data())
    return rows, rs.error_code, rs.error_msg, time.time() - t0

t0 = time.time()
lg = bs.login()
log(f"login error_code={lg.error_code} error_msg={lg.error_msg!r} sec={time.time()-t0:.2f}")
R["login"] = {"code": lg.error_code, "msg": lg.error_msg, "sec": round(time.time()-t0, 2)}
probe_ok, sample = False, []
if lg.error_code == "0":
    try:
        rows, ec, em, sec = query("sh.600000")   # probe: exactly 1 stock, 1 attempt
        log(f"PROBE sh.600000 rows={len(rows)} error_code={ec} error_msg={em!r} sec={sec:.2f}")
        for r in rows: log("PROBE_ROW " + ",".join(r))
        R["probe"] = {"rows": len(rows), "code": ec, "msg": em, "sec": round(sec, 2)}
        probe_ok = (ec == "0" and len(rows) > 0)
        if probe_ok: sample.append(("sh.600000", rows, sec))
    except Exception as e:
        log(f"PROBE_EXCEPTION {type(e).__name__}: {e} -> stop, no retry")
        R["probe"] = {"exception": f"{type(e).__name__}: {e}"}

# small sample only if probe ok: 9 more (mix sh/sz, incl ST names from daily_bs 12-09 if readable)
if probe_ok:
    extra = ["sz.000001", "sz.002415", "sh.601595", "sz.000802", "sh.600715",
             "sz.002343", "sh.603986", "sz.000858", "sh.688981"]  # last = STAR, expect maybe empty/excluded check
    for c in extra:
        try:
            rows, ec, em, sec = query(c)
            log(f"SAMPLE {c} rows={len(rows)} error_code={ec} sec={sec:.2f}")
            sample.append((c, rows, sec))
            if ec != "0":
                log(f"STOP on error_code={ec} msg={em!r}, no retry"); break
        except Exception as e:
            log(f"SAMPLE_EXCEPTION {c} {type(e).__name__}: {e} -> stop, no retry"); break
    try: bs.logout()
    except Exception: pass

df = pd.DataFrame([r for _, rows, _ in sample for r in rows], columns=FIELDS.split(",")) if sample else pd.DataFrame(columns=FIELDS.split(","))
for f in ["open","high","low","close","preclose","volume","amount","turn","pctChg"]:
    df[f] = pd.to_numeric(df[f], errors="coerce") if len(df) else df[f]
if len(df):
    df["isST"] = pd.to_numeric(df["isST"], errors="coerce")
    df["tradestatus"] = pd.to_numeric(df["tradestatus"], errors="coerce")
log(f"FUNNEL probe_ok={probe_ok} stocks_queried={len(sample)} rows_total={len(df)} "
    f"dates={sorted(df.date.unique().tolist()) if len(df) else []}")
if len(df):
    for d, g in df.groupby("date"):
        log(f"DAY {d} rows={len(g)} amount_nonnull={g.amount.notna().sum()} isST_nonnull={g.isST.notna().sum()} "
            f"ST={int((g.isST==1).sum())} preclose_nonnull={g.preclose.notna().sum()} turn_nonnull={g.turn.notna().sum()} "
            f"tradestatus1={int((g.tradestatus==1).sum())}")
    # amount unit: amount/(volume*close) ~1 => amount yuan & volume shares; ~100 => volume lots
    g = df[(df.volume > 0) & (df.amount > 0)].copy()
    g["ratio"] = g.amount / (g.volume * g.close)
    log(f"AMOUNT_UNIT n={len(g)} amount/(volume*close) median={g.ratio.median():.4f} "
        f"min={g.ratio.min():.4f} max={g.ratio.max():.4f} (=>amount yuan, volume shares if ~1)")
    R["amount_ratio_median"] = round(float(g.ratio.median()), 4) if len(g) else None
    # preclose vs prior close within window
    df = df.sort_values(["code", "date"]); df["prev_close"] = df.groupby("code").close.shift(1)
    g2 = df.dropna(subset=["prev_close"])
    log(f"PRECLOSE_VS_PREVCLOSE n={len(g2)} diff_gt_0.005={int((abs(g2.preclose-g2.prev_close)>0.005).sum())} "
        f"max_abs_diff={abs(g2.preclose-g2.prev_close).max():.4f}")

    # overlap vs daily_bs 12-09 (existing raw) + panel bs_aligned 12-08 amount/isST scale
    try:
        old = pd.read_parquet(os.path.expanduser("~/workspace/18w-work/data/daily_bs.parquet"),
                              columns=["date","code","close","preclose","volume","amount","turn","isST"])
        old = old[old.date.astype(str).str[:10] == "2026-12-09"]
        m = df[df.date == "2026-12-09"].merge(old, on="code", suffixes=("_new", "_old"))
        log(f"OVERLAP daily_bs 2026-12-09 matched={len(m)}")
        for f in ["close", "preclose", "amount", "isST", "turn"]:
            d = (m[f+"_new"] - m[f+"_old"]).abs()
            log(f"OVERLAP {f} exact={int((d<1e-6).sum())}/{len(m)} max_abs_diff={d.max():.6f}")
        R["overlap_matched"] = len(m)
    except Exception as e:
        log(f"OVERLAP_UNVERIFIED {type(e).__name__}: {e}")
    # vs sina gap OHLCV 12-09..11 (unadjusted close check)
    try:
        sina = pd.read_csv(os.path.expanduser("~/workspace/data-3y/gap_sina.csv"), dtype={"symbol": str})
        sina["code"] = sina.symbol.str[:2] + "." + sina.symbol.str[2:]
        m = df.merge(sina, on=["date", "code"], suffixes=("_bs", "_sina"))
        log(f"SINA matched={len(m)}")
        for f in ["open", "high", "low", "close"]:
            d = (m[f+"_bs"] - m[f+"_sina"]).abs()
            log(f"SINA {f} exact={int((d<0.005).sum())}/{len(m)} max_abs_diff={d.max():.4f}")
        d = (m.volume - m.volume_shares).abs()
        log(f"SINA volume_vs_volume_shares exact={int((d<1).sum())}/{len(m)} max_abs_diff={d.max():.0f}")
        d = (m.preclose - m.prev_close).abs()
        log(f"SINA preclose_vs_prev_close exact={int((d<0.005).sum())}/{len(m)} max_abs_diff={d.max():.4f} "
            f"(diffs = official ex-rights preclose, expected possible)")
        R["sina_matched"] = len(m)
    except Exception as e:
        log(f"SINA_UNVERIFIED {type(e).__name__}: {e}")
    # panel cache scale: bs_aligned amt (yuan per 03_align_bs docstring) last day vs daily_bs same day
    try:
        z = np.load(os.path.expanduser("~/workspace/18w-work/bs_aligned.npz"), allow_pickle=True)
        days = [str(x)[:10] for x in z["days"]]; syms = [str(s) for s in z["syms"]]
        log(f"PANEL bs_aligned days={days[0]}..{days[-1]} syms={len(syms)} amt_finite_lastday={int(np.isfinite(z['amt'][-1]).sum())} "
            f"isST_lastday={int(z['isST'][-1].sum())} amt_sh600000_lastday={float(z['amt'][-1][syms.index('sh600000')]):.2f}")
        R["panel_last_day"] = days[-1]
    except Exception as e:
        log(f"PANEL_UNVERIFIED {type(e).__name__}: {e}")
    secs = [s for _, _, s in sample]
    per = float(np.median(secs))
    log(f"TIMING per_stock_query_sec median={per:.2f} min={min(secs):.2f} max={max(secs):.2f} n={len(secs)}")
    for n_univ in (3397, 3446):
        log(f"ESTIMATE universe={n_univ} serial_min={per*n_univ/60:.1f} "
            f"(parallel speedup unverified: baostock session concurrency not tested)")
    R["per_stock_sec_median"] = round(per, 2)
    df.to_csv(os.path.join(HERE, "sample_20261209_11.csv"), index=False)
    log("SAVED sample_20261209_11.csv (small sample only, not merged into any data file)")

# ---- offline alignment check on EXISTING raw output (daily_bs to 12-09) ----
# Runs regardless: verifies field calibres vs panel cache; does NOT prove incremental fetch works.
log("== OFFLINE alignment (existing daily_bs.parquet, not new fetch) ==")
try:
    codes = ["sh.600000","sz.000001","sz.002415","sh.601595","sz.000802","sh.600715","sz.002343","sh.603986","sz.000858"]
    old = pd.read_parquet(os.path.expanduser("~/workspace/18w-work/data/daily_bs.parquet"))
    old["date"] = old.date.astype(str).str[:10]
    g = old[old.code.isin(codes) & old.date.isin(["2026-12-08", "2026-12-09"])].sort_values(["code", "date"])
    log(f"OFFLINE sample rows={len(g)} codes={g.code.nunique()} dates={sorted(g.date.unique().tolist())}")
    for _, r in g.iterrows():
        log(f"OFFLINE_ROW {r.date} {r.code} close={r.close} preclose={r.preclose} volume={r.volume:.0f} "
            f"amount={r.amount:.2f} turn={r.turn} isST={r.isST} tradestatus={r.tradestatus}")
    gg = g[(g.volume > 0) & (g.amount > 0)].copy(); gg["ratio"] = gg.amount / (gg.volume * gg.close)
    log(f"OFFLINE AMOUNT_UNIT n={len(gg)} amount/(volume*close) median={gg.ratio.median():.4f} "
        f"min={gg.ratio.min():.4f} max={gg.ratio.max():.4f} (=>amount yuan, volume shares)")
    sina = pd.read_csv(os.path.expanduser("~/workspace/data-3y/gap_sina.csv"), dtype={"symbol": str})
    sina["code"] = sina.symbol.str[:2] + "." + sina.symbol.str[2:]
    m = g.merge(sina, on=["date", "code"], suffixes=("_bs", "_sina"))
    log(f"OFFLINE SINA matched={len(m)} (sina gap starts 2026-12-09)")
    for f in ["open", "high", "low", "close"]:
        d = (m[f+"_bs"] - m[f+"_sina"]).abs()
        log(f"OFFLINE SINA {f} exact={int((d<0.005).sum())}/{len(m)} max_abs_diff={d.max():.4f}")
    d = (m.volume - m.volume_shares).abs()
    log(f"OFFLINE SINA volume_vs_volume_shares exact={int((d<1).sum())}/{len(m)} max_abs_diff={d.max():.0f}")
    d = (m.preclose - m.prev_close).abs()
    log(f"OFFLINE SINA preclose_vs_prev_close exact={int((d<0.005).sum())}/{len(m)} max_abs_diff={d.max():.4f}")
    z = np.load(os.path.expanduser("~/workspace/18w-work/bs_aligned.npz"), allow_pickle=True)
    days = [str(x)[:10] for x in z["days"]]; syms = [str(s) for s in z["syms"]]
    log(f"OFFLINE PANEL bs_aligned days={days[0]}..{days[-1]} syms={len(syms)} "
        f"amt_finite_lastday={int(np.isfinite(z['amt'][-1]).sum())} isST_lastday={int(z['isST'][-1].sum())}")
    g8 = g[g.date == days[-1]]
    ok_amt = ok_st = 0
    for _, r in g8.iterrows():
        j = syms.index(r.code.replace(".", ""))
        ok_amt += int(abs(float(z["amt"][-1][j]) - r.amount) < max(1.0, abs(r.amount) * 1e-5))  # float32 panel
        ok_st += int(bool(z["isST"][-1][j]) == bool(r.isST))
    log(f"OFFLINE PANEL lastday={days[-1]} sample={len(g8)} amt_match={ok_amt}/{len(g8)} isST_match={ok_st}/{len(g8)} "
        f"(panel amt = baostock amount yuan, isST bool; panel has NO preclose/turn columns)")
    day9 = old[old.date == "2026-12-09"]
    log(f"OFFLINE DAILY_BS 2026-12-09 rows={len(day9)} amount_nonnull={day9.amount.notna().sum()} "
        f"isST_nonnull={day9.isST.notna().sum()} ST={int((day9.isST==1).sum())} preclose_nonnull={day9.preclose.notna().sum()} "
        f"turn_nonnull={day9.turn.notna().sum()}")
    R["offline"] = {"sample_rows": len(g), "amount_ratio_median": round(float(gg.ratio.median()), 4),
                    "sina_matched": len(m), "panel_last_day": days[-1],
                    "panel_amt_match": f"{ok_amt}/{len(g8)}", "panel_isST_match": f"{ok_st}/{len(g8)}"}
except Exception as e:
    log(f"OFFLINE_UNVERIFIED {type(e).__name__}: {e}")
log("TIMING full-mainboard incremental: UNVERIFIED (probe blocked, no per-stock sec measured; "
    "serial formula = per_stock_sec x 3397, parallel session concurrency untested)")

R["probe_ok"] = probe_ok; R["stocks_queried"] = len(sample); R["rows_total"] = len(df)
log(f"RESULT probe_ok={probe_ok} stocks={len(sample)} rows={len(df)}")
with open(os.path.join(HERE, "output.txt"), "w") as f: f.write("\n".join(lines) + "\n")
with open(os.path.join(HERE, "results.json"), "w") as f: json.dump(R, f, ensure_ascii=False, indent=1)
