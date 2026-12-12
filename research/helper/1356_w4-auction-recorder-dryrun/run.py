#!/usr/bin/env python3
"""1356 W4 auction (09:25) recorder dry-run.

Reads the 20 W4 candidates from 1350 ledger_signals_dryrun.csv and rehearses
the 1345-spec 09:25 recording flow: fill open_price/open_ratio/pass_open_band/
selected/reject_reason, derive lots/shares/fill_fraction_f for in-band names,
and audit which recorder fields have no data source.

PROXY (explicitly NOT a real auction print): entry day 2026-12-14 has not
happened, so each candidate's most recent historical open ratio
O[2026-12-11]/Cf[2026-12-10] from the helper942 panel is injected as the
simulated auction ratio; proxy_open_price = proxy_ratio * prev_close(1350).
This only exercises recorder math/plumbing. It is NOT a forecast of the
2026-12-14 open and must never be written into the real paper ledger.
W4 frozen rule (1340/1345, engine helper981): prev-day limit-up, no limit-up
the day before that (LU[en-1] & ~LU[en-2]), rp60<=0.5, entry-day open ratio
in [0.960,0.970] inclusive -> buy at open, sell next-day close.
Paper only, no orders, no network, 0 new params.
"""
import csv, hashlib, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SIG1350 = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-0557-1213/"
    "1350_paper-day1-dryrun/ledger_signals_dryrun.csv")
SPEC_DIR = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-0557-1213/"
    "1345_paper-ledger-spec")
PANEL = os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz")
BS = os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz")
SIG_DAY, ENTRY_DAY = "2026-12-11", "2026-12-14"
BAND_LO, BAND_HI, NOTIONAL = 0.960, 0.970, 10000.0

RECORDER_COLS = [
    "entry_date", "signal_date", "code", "name", "prev_close", "rp60",
    "band_low_price", "band_high_price", "auction_time", "auction_price",
    "auction_volume", "open_ratio", "pass_open_band", "reject_reason",
    "selected", "selection_rank", "rng_seed", "lots", "shares",
    "fill_fraction_f", "source", "fetched_at", "data_status", "notes"]


def sha(f):
    return hashlib.sha256(open(f, "rb").read()).hexdigest()


def judge(open_price, prev_close):
    """1345 band judgement. Returns (ratio, pass, reject_reason)."""
    if open_price is None or not np.isfinite(open_price) or open_price <= 0:
        return None, 0, "no_open_price"
    ratio = open_price / prev_close
    if BAND_LO <= ratio <= BAND_HI:
        return ratio, 1, ""
    return ratio, 0, "open_out_of_band"


def main():
    # ---- read 1350 candidates (real read, asserted) ----
    with open(SIG1350, newline="") as f:
        rows1350 = list(csv.DictReader(f))
    cand = [r for r in rows1350 if r["line"] == "w4"]
    assert len(cand) == 20, len(cand)
    assert all(r["date"] == SIG_DAY for r in cand)
    assert all(r["open_price"] == "" and r["open_ratio"] == ""
               and r["pass_open_band"] == "" and r["selected"] == ""
               for r in cand), "1350 auction fields must start blank"
    print(f"INPUT1356 sig1350={SIG1350} sha256={sha(SIG1350)} "
          f"rows={len(rows1350)} w4_candidates={len(cand)} "
          f"auction_fields_blank_in_1350=20/20")

    # ---- panel: historical open proxy + field inventory ----
    d = np.load(PANEL, allow_pickle=False)
    b = np.load(BS, allow_pickle=False)
    days = [str(x)[:10] for x in d["days"]]
    syms = [str(s) for s in d["syms"]]
    s = days.index(SIG_DAY)
    assert s == len(days) - 1
    O, C = d["O"].astype(float), d["C"].astype(float)
    Cf = C.copy()
    for t in range(1, len(days)):
        Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
    print(f"PANEL1356 {days[0]}..{days[-1]} T={len(days)} N={len(syms)} "
          f"signal_idx={s} prev_day={days[s-1]}")
    print(f"MANIFEST1356 {PANEL} sha256={sha(PANEL)} bytes={os.path.getsize(PANEL)}")
    print(f"MANIFEST1356 {BS} sha256={sha(BS)} bytes={os.path.getsize(BS)}")
    print(f"FIELDS1356 panel_keys={list(d.files)} bs_keys={list(b.files)} "
          f"auction_specific_fields=none(no auction_time/auction_volume/"
          f"bid_ask/unmatched/name/suspension_flag)")
    print("PROXY1356 proxy_ratio=O[2026-12-11]/Cf[2026-12-10] per candidate; "
          "proxy_open_price=proxy_ratio*prev_close_1350; "
          "NOT_real_auction NOT_forecast NOT_for_real_ledger")

    # ---- recorder dry-run per candidate ----
    idx = {x: i for i, x in enumerate(syms)}
    out_rows, buckets = [], {"lt096": 0, "band": 0, "gt097_le100": 0,
                             "gt100": 0, "no_open": 0}
    for r in cand:
        code, pc, rp60 = r["code"], float(r["prev_close"]), float(r["rp60"])
        i = idx[code]
        assert abs(Cf[s, i] - pc) < 1e-9, (code, Cf[s, i], pc)  # 1350 vs panel
        hist_open, hist_prev = O[s, i], Cf[s - 1, i]
        proxy_ratio = (hist_open / hist_prev
                       if np.isfinite(hist_open) and hist_open > 0 else None)
        proxy_price = proxy_ratio * pc if proxy_ratio else None
        ratio, passed, reason = judge(proxy_price, pc)
        if ratio is None:
            buckets["no_open"] += 1
        elif ratio < BAND_LO:
            buckets["lt096"] += 1
        elif ratio <= BAND_HI:
            buckets["band"] += 1
        elif ratio <= 1.0:
            buckets["gt097_le100"] += 1
        else:
            buckets["gt100"] += 1
        lots = shares = f_frac = ""
        if passed:
            lots = int(NOTIONAL // (proxy_price * 100))
            shares = lots * 100
            f_frac = f"{shares * proxy_price / NOTIONAL:.4f}"
        # tick granularity inside the band (0.01 tick assumed, unverified)
        tick_lo = math.ceil(BAND_LO * pc * 100 - 1e-9)
        tick_hi = math.floor(BAND_HI * pc * 100 + 1e-9)
        out_rows.append({
            "entry_date": ENTRY_DAY, "signal_date": SIG_DAY, "code": code,
            "name": "", "prev_close": f"{pc:.4f}", "rp60": f"{rp60:.4f}",
            "band_low_price": f"{BAND_LO * pc:.4f}",
            "band_high_price": f"{BAND_HI * pc:.4f}",
            "auction_time": "", "auction_price": f"{proxy_price:.4f}",
            "auction_volume": "", "open_ratio": f"{ratio:.4f}",
            "pass_open_band": passed, "reject_reason": reason,
            "selected": "", "selection_rank": "", "rng_seed": "",
            "lots": lots, "shares": shares, "fill_fraction_f": f_frac,
            "source": "DRYRUN_PROXY_hist_open_2026-12-11",
            "fetched_at": "", "data_status": "dryrun_proxy",
            "notes": (f"hist_open={hist_open:.4f} hist_prev_close={hist_prev:.4f} "
                      f"band_tick_prices={max(tick_hi - tick_lo + 1, 0)}; "
                      f"name/isST-placeholder unverified")})
        print(f"REC1356 code={code} prev_close={pc:.4f} rp60={rp60:.4f} "
              f"band=[{BAND_LO*pc:.4f},{BAND_HI*pc:.4f}] "
              f"band_tick_prices={max(tick_hi-tick_lo+1,0)} "
              f"hist_open={hist_open:.4f} hist_prev_close={hist_prev:.4f} "
              f"proxy_ratio={ratio:.4f} proxy_open={proxy_price:.4f} "
              f"pass_open_band={passed} reject_reason={reason or '-'} "
              f"lots={lots if lots!='' else '-'} f={f_frac or '-'}")

    n_band = buckets["band"]
    print(f"DIST1356 n=20 lt096={buckets['lt096']} band096_097={n_band} "
          f"gt097_le100={buckets['gt097_le100']} gt100={buckets['gt100']} "
          f"no_open={buckets['no_open']} "
          f"proxy_fill={n_band}/20={n_band/20:.4f} "
          f"(proxy only; 1340 hist fill=93/3764=0.0247 for reference)")

    # ---- selection step (1345 sec.4): rng_seed not frozen ----
    if n_band == 0:
        sel_note = "0 in band under proxy -> selected all blank/0, no draw needed"
    elif n_band == 1:
        sel_note = "1 in band under proxy -> that name selected=1, no draw needed"
        for r in out_rows:
            if r["pass_open_band"] == 1:
                r["selected"] = 1
    else:
        sel_note = (f"{n_band} in band under proxy -> single-ticket pick needs "
                    f"pre-registered rng_seed (unfrozen, unverified); "
                    f"selected left blank, recorder must BLOCK not improvise")
    print(f"SELECT1356 in_band={n_band} {sel_note}")

    # ---- boundary unit checks of judge() (synthetic, labelled) ----
    checks = [(0.9599, 0), (0.9600, 1), (0.9650, 1), (0.9700, 1),
              (0.9701, 0), (None, 0), (0.0, 0)]
    for ratio_in, expect in checks:
        px = None if ratio_in is None else ratio_in * 10.0
        _, got, reason = judge(px, 10.0)
        assert got == expect, (ratio_in, got, expect)
        print(f"UNIT1356 synthetic_ratio={ratio_in} pass={got} "
              f"reject_reason={reason or '-'} expect={expect} OK")
    print("UNIT1356 band inclusive both ends [0.960,0.970]; missing/zero open "
          "-> no_open_price (1345 enum); recorder must judge on raw price, "
          "not 4dp-rounded ratio (rounding can flip boundary)")

    # ---- write recorder template (blank auction fields) + proxy-filled ----
    tmpl = [{**r, "auction_price": "", "open_ratio": "", "pass_open_band": "",
             "selected": "", "reject_reason": "", "lots": "", "shares": "",
             "fill_fraction_f": "", "source": "", "data_status": "",
             "notes": "prefilled from 1350; fill at 09:25 auction"}
            for r in out_rows]
    for fn, data in [("recorder_template.csv", tmpl),
                     ("recorder_dryrun_proxy.csv", out_rows)]:
        with open(os.path.join(HERE, fn), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=RECORDER_COLS)
            w.writeheader(); w.writerows(data)
        print(f"WRITE1356 {fn} rows={len(data)} cols={len(RECORDER_COLS)}")

    # ---- field-gap audit vs 1345 templates ----
    def header(name):
        with open(os.path.join(SPEC_DIR, name)) as f:
            return next(csv.reader(f))
    sig_cols, trd_cols, day_cols = (header("template_signals.csv"),
                                    header("template_trades.csv"),
                                    header("template_daily.csv"))
    print(f"TEMPLATES1356 signals={len(sig_cols)} trades={len(trd_cols)} "
          f"daily={len(day_cols)} (1345)")
    gaps = [
        ("signals.open_price/open_ratio/pass_open_band",
         "fillable_at_0925_if_feed_ok; no live feed wired yet, source unfrozen"),
        ("signals.selected/reject_reason",
         "derivable; selected BLOCKED if >=2 in band until rng_seed frozen"),
        ("signals.name", "GAP no source in panel/data-3y (1350: 0/21)"),
        ("signals.pass_pit_nonst", "placeholder isST 2026-12-09..11 unverified"),
        ("trades.entry_price/entry_ratio/lots/shares/fill_fraction_f",
         "derivable from auction_price+10000 notional (f=0 if price>100)"),
        ("trades.rng_seed/selection_rank/candidates_that_day/chosen_flag",
         "GAP rng_seed unfrozen; rest derivable at 09:25"),
        ("trades.exit_due_date", "GAP needs trading calendar (next trading day)"),
        ("daily.w4_band_events_today/w4_signal_day",
         "derivable at 09:25 from recorder count"),
        ("daily.w4_position_code_eod",
         "ambiguous blank pending-vs-none (1350); needs enum fix in 1345"),
        ("recorder.auction_time/auction_volume/fetched_at/source_snapshot",
         "GAP panel has daily OHLCV only; no auction print/volume/timestamp "
         "fields, snapshot naming unfrozen (1345 sec.7)"),
        ("recorder.suspension/sealed_limit_on_entry_day",
         "GAP no entry-day suspension flag in panel; no_open_price is only "
         "proxy, cannot distinguish suspension vs feed failure"),
        ("recorder.fetch_failure_403_429",
         "must stop+record per rules; failure处置人 unfrozen"),
    ]
    for field, status in gaps:
        print(f"GAP1356 {field} :: {status}")
    print(f"SUMMARY1356 candidates=20 proxy_in_band={n_band} "
          f"dist=lt096:{buckets['lt096']},band:{n_band},"
          f"gt097_le100:{buckets['gt097_le100']},gt100:{buckets['gt100']},"
          f"no_open:{buckets['no_open']} gaps_listed={len(gaps)} "
          f"trials=0 new params, paper only, no repo push, TODO untouched")
    print("DONE1356")


if __name__ == "__main__":
    main()
