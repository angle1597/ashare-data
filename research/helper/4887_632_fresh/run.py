#!/usr/bin/env python3
"""4887: 632 announcement increment check (count/list only, no returns, no param scan).
632 frozen spec (prereg 2026-12-15): trigger = increase & stage=plan, excl 终止/取消,
same code prior contract title contains 中标 (excl 终止/取消/候选人/预中标/拟中标)
with prior signal_date in [t-365d, t-31d]; same-code 180d dedup;
lowcold pos60[t-1]<=0.40 and prior-20d return<=0; main board, point-in-time isST
(missing=fail-closed HOLD), prev close>=3.
Increment = Dec-2026 raw ann file vs classified history (announce<=2026-11-30).
Dec trigger date: classify signal_date if computable (calendar ends 2026-12-08),
else notice_date as provisional trigger date flagged SIGNAL_UNVERIFIED.
"""
import sys, os, glob, re, datetime as dt
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import pandas as pd

ANN_DIR = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
RAW_DEC = os.path.expanduser("~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet")
DAILY = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
sys.path.insert(0, ANN_DIR)
os.chdir(ANN_DIR)  # classify.py makedirs("classified") at import; keep it in its own dir
import classify as clf  # original match/stage_of/parse_ts/bucket, unmodified

def norm_title(t, name=""):
    t = str(t or "").strip()
    # strip em "简称:" / "简称：" prefix (4823 audit dedup口径)
    for sep in (":", "："):
        pref = f"{name}{sep}"
        if name and t.startswith(pref):
            return t[len(pref):].strip()
    return t

# --- 1. local inventory ---
cls_files = sorted(glob.glob(f"{ANN_DIR}/classified/ann_classified_20??.csv"))
rows = []
for f in cls_files:
    df = pd.read_csv(f, usecols=["code", "announce_date", "signal_date", "category", "stage", "title"],
                     dtype={"code": str})
    rows.append(df)
hist = pd.concat(rows, ignore_index=True)
hist["code"] = hist.code.astype(str).str.zfill(6)
print(f"classified_files={len(cls_files)} classified_rows={len(hist)}")
print(f"classified_announce_max={hist.announce_date.max()} classified_signal_max={hist.signal_date.max()}")
nov = hist[hist.announce_date.astype(str).str[:7] == "2026-11"]
print(f"classified_202611_rows={len(nov)} announce_max={nov.announce_date.max()} signal_max={nov.signal_date.max()}")

raw = pd.read_parquet(RAW_DEC)
raw["code"] = raw.code.astype(str).str.zfill(6)
raw["notice_date"] = raw.notice_date.astype(str).str[:10]
print(f"raw_dec_file={RAW_DEC}")
print(f"raw_dec_rows={len(raw)} notice_min={raw.notice_date.min()} notice_max={raw.notice_date.max()}")
print("raw_dec_by_date=" + ",".join(f"{k}:{v}" for k, v in raw.notice_date.value_counts().sort_index().items()))
print("raw_dec_sources=" + ",".join(f"{k}:{v}" for k, v in raw.source.value_counts().items()))
gap = raw[(raw.notice_date >= "2026-12-01") & (raw.notice_date <= "2026-12-06")]
print(f"gap_2026-12-01_to_2026-12-06_rows={len(gap)} status=UNVERIFIED_GAP")
print(f"classify_calendar_last={clf.TDAYS[-1]}")

# --- 2. historical 632 sequence (for 180d dedup state), replicate 632 script ---
prior_hist = hist[(hist.category == "contract") & hist.title.str.contains("中标", na=False)
                  & ~hist.title.str.contains("终止|取消|候选人|预中标|拟中标", na=False)]
pmap = {}
for c, sd in zip(prior_hist.code, prior_hist.signal_date.astype(str).str[:10]):
    try:
        pmap.setdefault(c, []).append(dt.date.fromisoformat(sd))
    except ValueError:
        pass
print(f"hist_prior_bid_rows={len(prior_hist)} hist_prior_bid_codes={len(pmap)}")
trig_hist = (hist[(hist.category == "increase") & (hist.stage == "plan")
                  & ~hist.title.str.contains("终止|取消", na=False)]
             .sort_values(["code", "signal_date"]).drop_duplicates(["code", "signal_date"]))
seq_hist = []
for _, r in trig_hist.iterrows():
    d = dt.date.fromisoformat(str(r.signal_date)[:10])
    if any(31 <= (d - d0).days <= 365 for d0 in pmap.get(r.code, [])):
        seq_hist.append((r.code, d))
keep_hist, last_keep = [], {}
for c, d in sorted(seq_hist, key=lambda x: x[1]):
    if c not in last_keep or (d - last_keep[c]).days > 180:
        keep_hist.append((c, d)); last_keep[c] = d
print(f"hist_inc_plan_dedup={len(trig_hist)} hist_sequence={len(seq_hist)} hist_seq_180d_keep={len(keep_hist)}")
print(f"hist_seq_keep_last_date={max(d for _, d in keep_hist)}")

# --- 3. Dec increment: classify raw with original rules ---
recs = []
for _, r in raw.iterrows():
    cat, allm, kw = clf.match(str(r.get("title") or ""), str(r.get("type_name") or ""))
    if cat is None:
        continue
    ts, tq = clf.parse_ts({k: ("" if pd.isna(r.get(k)) else str(r.get(k))) for k in
                           ("ei_time", "display_time", "notice_date")})
    b, sig = clf.bucket(ts)
    recs.append(dict(code=r.code, name=r.get("name"), notice_date=r.notice_date,
                     disclose_ts=ts, bucket=b, signal_date=sig, category=cat,
                     stage=clf.stage_of(str(r.get("title") or "")),
                     title=str(r.get("title") or ""), source=r.get("source")))
dec = pd.DataFrame(recs)
print(f"dec_classified_rows={len(dec)}")
print("dec_classified_by_cat=" + ",".join(f"{k}:{v}" for k, v in dec.category.value_counts().items()))
dec["norm_title"] = [norm_title(t, n) for t, n in zip(dec.title, dec.name)]
dec_dedup = dec.drop_duplicates(["code", "norm_title", "notice_date"], keep="first").copy()
print(f"dec_classified_dualsource_dedup={len(dec_dedup)}")
print("dec_dedup_by_cat=" + ",".join(f"{k}:{v}" for k, v in dec_dedup.category.value_counts().items()))

inc = dec_dedup[(dec_dedup.category == "increase") & (dec_dedup.stage == "plan")
                & ~dec_dedup.title.str.contains("终止|取消", na=False)].copy()
print(f"dec_inc_plan_dedup={len(inc)}")
bid_dec = dec_dedup[(dec_dedup.category == "contract") & dec_dedup.title.str.contains("中标", na=False)
                    & ~dec_dedup.title.str.contains("终止|取消|候选人|预中标|拟中标", na=False)]
print(f"dec_bid_rows_dedup={len(bid_dec)} note=Dec prior cannot satisfy 31d min lag for Dec trigger")

# --- 4. sequence match for Dec triggers ---
cands = []
for _, r in inc.sort_values(["notice_date", "code"]).iterrows():
    sig_ok = isinstance(r.signal_date, str) and len(r.signal_date) == 10
    t = dt.date.fromisoformat(r.signal_date if sig_ok else r.notice_date)
    priors = [d0 for d0 in pmap.get(r.code, []) if 31 <= (t - d0).days <= 365]
    rec = dict(code=r.code, name=r["name"], notice_date=r.notice_date,
               trigger_date=str(t), signal_verified=int(sig_ok),
               n_prior_bid=len(priors),
               prior_bid_latest=str(max(priors)) if priors else "",
               lag_days=(t - max(priors)).days if priors else "",
               title=r.norm_title)
    if priors:
        lk = last_keep.get(r.code)
        rec["days_since_hist_keep"] = (t - lk).days if lk else ""
        rec["pass_180d"] = int(lk is None or (t - lk).days > 180)
        cands.append(rec)
    print(f"dec_inc code={r.code} name={r['name']} notice={r.notice_date} trigger={t} signal_verified={int(sig_ok)} "
          f"prior_bid_match={len(priors)}")
print(f"dec_sequence_match={len(cands)}")
# descriptive boundary check: signal_date unverified after 2026-12-08, shift trigger +-3d
for shift in (-3, 3):
    n = 0
    for _, r in inc.iterrows():
        sig_ok = isinstance(r.signal_date, str) and len(r.signal_date) == 10
        t = dt.date.fromisoformat(r.signal_date if sig_ok else r.notice_date) + dt.timedelta(days=shift)
        if any(31 <= (t - d0).days <= 365 for d0 in pmap.get(r.code, [])):
            n += 1
    print(f"dec_sequence_match_trigger_shift_{shift:+d}d={n}")
for c in cands:
    print(f"SEQ code={c['code']} name={c['name']} notice={c['notice_date']} trigger={c['trigger_date']} "
          f"signal_verified={c['signal_verified']} prior_bid_latest={c['prior_bid_latest']} "
          f"lag_days={c['lag_days']} days_since_hist_keep={c['days_since_hist_keep']} pass_180d={c['pass_180d']} "
          f"title={c['title']}")

# --- 5. lowcold / isST / price check for sequence matches (count only) ---
seq_pass = [c for c in cands if c["pass_180d"]]
print(f"dec_sequence_pass_180d={len(seq_pass)}")
if seq_pass:
    codes = sorted({c["code"] for c in seq_pass})
    chunks = []
    for ch in pd.read_csv(DAILY, usecols=["date", "code", "close", "isST"], dtype={"code": str},
                          chunksize=400000):
        ch["code"] = ch.code.astype(str).str.zfill(6)
        sub = ch[ch.code.isin(codes)]
        if len(sub):
            chunks.append(sub)
    daily = pd.concat(chunks, ignore_index=True).sort_values(["code", "date"])
    print(f"daily_file_rows_for_codes={len(daily)} daily_date_max={daily.date.max()}")
    for c in seq_pass:
        g = daily[(daily.code == c["code"]) & (daily.date < c["trigger_date"])].tail(61)
        if len(g) < 61:
            print(f"LOWCOLD code={c['code']} status=HOLD_INSUFFICIENT_DAILY rows_before={len(g)}")
            c["lowcold"] = "HOLD"; continue
        closes = g.close.astype(float).tolist()
        last60, prev_close = closes[-60:], closes[-1]
        pos60 = (prev_close - min(last60)) / (max(last60) - min(last60)) if max(last60) > min(last60) else float("nan")
        ret20 = closes[-1] / closes[-21] - 1
        isst = g.isST.iloc[-1]
        isst_missing = pd.isna(isst) or str(isst).strip() == ""
        print(f"LOWCOLD code={c['code']} prev_date={g.date.iloc[-1]} prev_close={prev_close:.3f} "
              f"pos60={pos60:.4f} ret20={ret20:.4f} isST_prev={'MISSING' if isst_missing else isst} "
              f"price_ge3={int(prev_close >= 3)} lowcold_pass={int(pos60 <= 0.40 and ret20 <= 0)}")
        c["lowcold"] = int(pos60 <= 0.40 and ret20 <= 0)
        c["isst_missing"] = int(isst_missing)
        c["prev_close"] = prev_close
    eligible = [c for c in seq_pass if c.get("lowcold") == 1 and not c.get("isst_missing", 1)
                and c.get("prev_close", 0) >= 3]
    hold = [c for c in seq_pass if c.get("lowcold") == 1 and (c.get("isst_missing", 1) or c.get("prev_close", 0) < 3)]
    print(f"dec_new_paper_candidates={len(eligible)} dec_lowcold_pass_but_hold={len(hold)}")
    for c in eligible:
        print(f"PAPER_CANDIDATE code={c['code']} trigger={c['trigger_date']} signal_verified={c['signal_verified']}")
else:
    print("dec_new_paper_candidates=0 dec_lowcold_pass_but_hold=0")
print("formal_pass=0 strategy_return_tested=0 booked=0")
