#!/usr/bin/env python3
"""632 provisional (previous-evening / pre-open) funnel (7271).

Gap closed: ann632_daily.funnel only judges triggers whose signal_date is
already in the daily-bar calendar. A post/intra disclosure on day D has
signal_date = next trade day, which is not in the calendar on D evening
(signal_pending=1), so the frozen funnel prints it as pending and produces
no candidate; by the time bars for the signal day exist (that evening),
recording the leg would backfill the signal-day open (7269 guard rejects,
SPEC B-grade). 632 therefore had no live path to its first formal leg.

This script judges pending increase-plan triggers the evening before /
pre-open, with the frozen definitions unchanged:
- sequence: prior contract-win (title 中标, excl 终止|取消|候选人|预中标|拟中标)
  signal_date 31..365 calendar days before trigger signal_date;
- dedup: >180 days from last kept sequence signal for the code;
- low-cold: pos60<=0.40 and ret20<=0, where the funnel computes them from
  closes up to signal-1. Provisionally signal-1 = last trade day <= disclose
  date (intra/post) or < disclose date (pre), all already in bars, so the
  provisional numbers are identical to the eventual funnel numbers
  (replay-tested in run.py), not an approximation.
- entry buyable gate (isST/prev_close/sealed open) stays at settle time
  (7270 settle_all_v2); it is unknowable pre-open and not judged here.

Signal-date uncertainty: the exact next trade day is not in any local
calendar file. Sequence/dedup are therefore judged robustly over every
possible signal date in [earliest, disclose+16d] (16d covers the longest
holiday stretch); if the verdict would flip inside that range the trigger
is boundary_hold, never a candidate. --confirm-date (operator/scan confirms
that date is the signal trade day) then emits append-ready candidates for
7269 formal_append_548_632.py, which re-checks recorded_at < signal 09:30.

Inputs: historical classified + ann_classified_increment.csv, optionally
--extra-classified CSV and/or --em-notice-date YYYY-MM-DD (fresh EM fetch via
ann632_daily.em_day/classify_rows, read-only in memory; evening disclosures
carry next-day notice_date, pre-open disclosures carry same-day notice_date;
403/429 stops, no bypass). Read-only: never writes ledger or increment.
"""
import argparse, bisect, datetime as dt, glob, importlib.util, os, sys

import pandas as pd

ANN_DIR = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
INC_CSV = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/disclosure-wiring/ann_classified_increment.csv")
ANN632 = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/disclosure-wiring/ann632_daily.py")
DAILY = os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
COLS = ["code", "signal_date", "announce_date", "disclose_ts", "bucket",
        "signal_pending", "category", "stage", "title", "art_code"]
SIGNAL_RANGE_DAYS = 16


def load_classified(extra_csvs=(), em_notice_dates=()):
    frames = []
    for f in sorted(glob.glob(os.path.join(ANN_DIR, "classified", "ann_classified_20??.csv"))):
        frames.append(pd.read_csv(f, dtype={"code": str}, keep_default_na=False))
    if os.path.exists(INC_CSV):
        frames.append(pd.read_csv(INC_CSV, dtype={"code": str}, keep_default_na=False))
    for f in extra_csvs:
        frames.append(pd.read_csv(f, dtype={"code": str}, keep_default_na=False))
    for day in em_notice_dates:
        spec = importlib.util.spec_from_file_location("ann632_daily", ANN632)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        rows = mod.em_day(dt.date.fromisoformat(day))  # 403/429 -> SystemExit stop
        cdf = mod.classify_rows(pd.DataFrame(rows))
        if len(cdf):
            frames.append(cdf)
        print(f"EM notice_date={day} classified={len(cdf)}")
    allr = pd.concat(frames, ignore_index=True)
    for c in COLS:
        if c not in allr.columns:
            allr[c] = ""
    allr = allr[COLS].copy()
    allr["code"] = allr["code"].astype(str).str.zfill(6)
    allr = allr.drop_duplicates(["art_code", "code"], keep="first")
    return allr


def prior_map(allr):
    prior = allr[(allr.category == "contract")
                 & allr.title.str.contains("中标", na=False)
                 & ~allr.title.str.contains("终止|取消|候选人|预中标|拟中标", na=False)
                 & (allr.signal_date != "")]
    pmap = {}
    for c, sd in zip(prior.code, prior.signal_date):
        pmap.setdefault(c, []).append(dt.date.fromisoformat(sd))
    return pmap


def historical_keep(allr, pmap):
    """Frozen funnel sequence+dedup over known-signal triggers. Returns
    (seq list, keep list) of (code, signal_date str)."""
    trig = allr[(allr.category == "increase") & (allr.stage == "plan")
                & ~allr.title.str.contains("终止|取消", na=False)
                & (allr.signal_date != "")]
    trig = trig.sort_values(["code", "signal_date"]).drop_duplicates(["code", "signal_date"])
    seq = []
    for _, row in trig.iterrows():
        d = dt.date.fromisoformat(row.signal_date)
        if any(31 <= (d - d0).days <= 365 for d0 in pmap.get(row.code, [])):
            seq.append((row.code, row.signal_date))
    keep, last = [], {}
    for c, sd in seq:
        d = dt.date.fromisoformat(sd)
        if c not in last or (d - last[c]).days > 180:
            keep.append((c, sd))
            last[c] = d
    return seq, keep


def lowcold(bars_by_code, cal, code, base_date):
    """Frozen low-cold at signal-1 = base_date. Returns (pos60, ret20) or None."""
    b = bisect.bisect_right(cal, base_date) - 1
    if b < 60 or cal[b] != base_date:
        return None
    g = bars_by_code.get(code)
    if g is None:
        return None
    cf = g.reindex(cal)["close"].ffill()
    if pd.isna(cf.iloc[b]) or pd.isna(cf.iloc[b - 20]):
        return None
    w = cf.iloc[b - 59:b + 1]  # funnel window cf[t-60:t], t=b+1
    mn, mx = w.min(), w.max()
    if not mx > mn:
        return None
    pos60 = (cf.iloc[b] - mn) / (mx - mn)
    ret20 = cf.iloc[b] / cf.iloc[b - 20] - 1  # funnel cf[t-1]/cf[t-21]-1
    return float(pos60), float(ret20)


def judge_pending(allr, bars_by_code, cal):
    pmap = prior_map(allr)
    _, keep = historical_keep(allr, pmap)
    last_keep = {}
    for c, sd in keep:
        last_keep[c] = max(last_keep.get(c, sd), sd)
    pend = allr[(allr.category == "increase") & (allr.stage == "plan")
                & ~allr.title.str.contains("终止|取消", na=False)
                & (allr.signal_date == "")]
    pend = pend.sort_values(["disclose_ts", "code"])
    results, batch_kept = [], set()
    for _, r in pend.iterrows():
        code, ts = r.code, str(r.disclose_ts)
        d_date = dt.date.fromisoformat(ts[:10])
        pre = ts[11:19] < "09:15:00"
        # signal-1: pre -> last trade day before disclose date;
        # intra/post -> last trade day on/before disclose date.
        if pre:
            i = bisect.bisect_left(cal, ts[:10]) - 1
        else:
            i = bisect.bisect_right(cal, ts[:10]) - 1
        base = cal[i] if i >= 0 else None
        earliest = d_date if pre else d_date + dt.timedelta(days=1)
        latest = d_date + dt.timedelta(days=SIGNAL_RANGE_DAYS)
        sig_range = [earliest + dt.timedelta(days=k)
                     for k in range((latest - earliest).days + 1)]
        rec = dict(code=code, disclose_ts=ts, bucket=r.bucket, base_date=base,
                   signal_earliest=str(earliest), title=r.title)
        seq_ok = [any(31 <= (s - d0).days <= 365 for d0 in pmap.get(code, []))
                  for s in sig_range]
        if not any(seq_ok):
            rec["verdict"] = "drop_sequence"
        elif not all(seq_ok):
            rec["verdict"] = "boundary_hold_sequence"
        else:
            lk = last_keep.get(code)
            if lk and all((s - dt.date.fromisoformat(lk)).days <= 180 for s in sig_range):
                rec["verdict"] = "drop_dedup180"
                rec["last_keep"] = lk
            elif lk and not all((s - dt.date.fromisoformat(lk)).days > 180 for s in sig_range):
                rec["verdict"] = "boundary_hold_dedup180"
                rec["last_keep"] = lk
            elif code in batch_kept:
                rec["verdict"] = "drop_dedup_batch"
            else:
                lc = lowcold(bars_by_code, cal, code, base) if base else None
                if lc is None:
                    rec["verdict"] = "unjudgeable_bars"
                else:
                    rec["pos60"], rec["ret20"] = round(lc[0], 4), round(lc[1], 4)
                    if lc[0] <= 0.40 and lc[1] <= 0:
                        rec["verdict"] = "candidate"
                        batch_kept.add(code)
                    else:
                        rec["verdict"] = "drop_lowcold"
        results.append(rec)
    return results, keep


def load_bars(path=DAILY):
    bars = pd.read_csv(path, dtype={"code": str})
    bars["code"] = bars["code"].str.zfill(6)
    cal = sorted(bars["date"].unique())
    by_code = {c: g.set_index("date") for c, g in bars.groupby("code")}
    return bars, cal, by_code


def confirm_candidates(cands, confirm_date, recorded):
    rows, rejects = [], []
    for r in cands:
        sig = confirm_date
        d_date = r["disclose_ts"][:10]
        pre = r["disclose_ts"][11:19] < "09:15:00"
        if sig <= r["base_date"] or (pre and sig != d_date) or (not pre and sig <= d_date):
            rejects.append((r["code"], f"confirm_date {sig} inconsistent disclose {r['disclose_ts']}"))
        elif recorded >= dt.datetime.fromisoformat(sig + " 09:30"):
            rejects.append((r["code"], f"late recorded_at={recorded} deadline={sig} 09:30"))
        else:
            rows.append(dict(line="632", signal_date=sig, code=r["code"],
                             note=f"provisional7271;base={r['base_date']};"
                                  f"pos60={r['pos60']};ret20={r['ret20']}"))
    return rows, rejects


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--extra-classified", action="append", default=[])
    ap.add_argument("--em-notice-date", action="append", default=[])
    ap.add_argument("--confirm-date", default=None,
                    help="confirmed signal trade day YYYY-MM-DD; emits candidates")
    ap.add_argument("--candidates-out", default=None)
    ap.add_argument("--recorded-at", default=None)
    a = ap.parse_args()
    allr = load_classified(a.extra_classified, a.em_notice_date)
    bars, cal, by_code = load_bars()
    results, keep = judge_pending(allr, by_code, cal)
    print(f"PROV632 classified={len(allr)} daily_maxdate={cal[-1]} "
          f"hist_keep={len(keep)} pending_triggers={len(results)}")
    for r in results:
        print(f"PROV632 {r['verdict']} {r['code']} disclose={r['disclose_ts']} "
              f"bucket={r['bucket']} base={r['base_date']} "
              f"pos60={r.get('pos60')} ret20={r.get('ret20')} "
              f"signal>={r['signal_earliest']} title={r['title'][:50]}")
    cands = [r for r in results if r["verdict"] == "candidate"]
    print(f"PROV632 candidates={len(cands)} {[r['code'] for r in cands]}")
    if a.confirm_date:
        recorded = (dt.datetime.fromisoformat(a.recorded_at) if a.recorded_at
                    else dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).replace(tzinfo=None))
        rows, rejects = confirm_candidates(cands, a.confirm_date, recorded)
        for code, why in rejects:
            print(f"PROV632 CONFIRM_REJECT {code} {why}")
        if rows and a.candidates_out:
            pd.DataFrame(rows).to_csv(a.candidates_out, index=False)
            print(f"PROV632 candidates_out={a.candidates_out} rows={len(rows)}")
        elif rows:
            print("PROV632 confirmed rows (no --candidates-out):", rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
