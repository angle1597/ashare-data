#!/usr/bin/env python3
"""4859: 落表 4854 isST补齐结果 + 回填 + 重跑可执行性计数 (续4854/4849).
Local files only; no network; no return test.
Adoption rule (pre-fixed, 沿4854): a source fills a group only if local and it
carries point-in-time (code, entry_date) isST or name-as-of-that-date covering
that group. Carry-forward, undated snapshots, partial pools, unreadable files
do NOT count. Filled groups are backfilled, then 4849 executability verdicts
are re-counted; unfilled groups stay fail-closed. Asserts reconcile vs 4849/4854.
"""
import csv, gzip, hashlib, importlib.util, os
from collections import Counter

HOME = os.path.expanduser("~")
ENTRY = f"{HOME}/workspace/goals/goal-4/hidden_files/helper-0627-1216/4834_item/entry_list.csv"
DAILY = f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
GAPS = [f"{HOME}/workspace/data-3y/gap_sina.csv",
        f"{HOME}/workspace/data-3y/gap_20261214.csv",
        f"{HOME}/workspace/data-3y/gap_20261215.csv"]
BAKS = [DAILY + ".bak-20261211", DAILY + ".bak-20261214"]
NPZS = [f"{HOME}/workspace/18w-work/bs_aligned_v2.npz",
        f"{HOME}/workspace/18w-work/bs_aligned_9y.npz"]
META = f"{HOME}/workspace/18w-work/data/meta.csv"
PARQUETS = [f"{HOME}/workspace/18w-work/data/daily_bs.parquet",
            f"{HOME}/workspace/.crawl-tmp/run/zt/data/zt_2026.parquet",
            f"{HOME}/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet",
            f"{HOME}/workspace/.crawl-tmp/run/hot/data/hot_2026.parquet",
            f"{HOME}/workspace/.crawl-tmp/run/margin/data/margin_2026.parquet"]

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

print(f"entry_list={ENTRY} sha256={sha(ENTRY)}")
rows = list(csv.DictReader(open(ENTRY)))
verified = [r for r in rows if r["status"] == "verified"]
groups = sorted({(r["code"], r["class"], r["signal_date"]) for r in verified})
print(f"[funnel] rows={len(rows)} verified={len(verified)} D_groups={len(groups)}")

# scan daily: calendar + entry-window rows
cal, daily_row, dec = set(), {}, Counter()
total = 0
with gzip.open(DAILY, "rt") as f:
    for r in csv.DictReader(f):
        total += 1
        cal.add(r["date"])
        if r["date"] >= "2026-12-01":
            dec[(r["date"], r["source"], "empty" if r["isST"] == "" else r["isST"])] += 1
            daily_row[(r["code"], r["date"])] = r
cal = sorted(cal)
print(f"[daily] rows={total} max_date={cal[-1]} has_2026-12-16={'2026-12-16' in cal}")
for k in sorted(dec): print(f"[daily_dec] date={k[0]} source={k[1]} isST={k[2]} rows={dec[k]}")

def next_day(d):
    for c in cal:
        if c > d: return c
    return None

mapped, hold = [], []
for code, cls, sig in groups:
    e = next_day(sig)
    (mapped if e else hold).append((code, cls, sig, e))
present = [g for g in mapped if (g[0], g[3]) in daily_row]
absent = [g for g in mapped if (g[0], g[3]) not in daily_row]
isst = Counter(daily_row[(g[0], g[3])]["isST"] or "empty" for g in present)
empty113 = [g for g in present if daily_row[(g[0], g[3])]["isST"] == ""]
print(f"[replicate4849] mapped={len(mapped)} hold={len(hold)} present={len(present)} "
      f"absent={len(absent)} isST={dict(sorted(isst.items()))} empty_groups={len(empty113)}")
print(f"[empty_by_entry] {dict(sorted(Counter(g[3] for g in empty113).items()))}")
print(f"[empty_by_class] {dict(sorted(Counter(g[1] for g in empty113).items()))}")
empty_codes = sorted({g[0] for g in empty113})
print(f"[empty] unique_codes={len(empty_codes)} entry_dates={sorted({g[3] for g in empty113})}")
assert (len(mapped), len(hold), len(present), len(absent)) == (121, 20, 117, 4)
assert isst == Counter({"empty": 113, "0": 3, "1": 1}), isst
assert Counter(g[3] for g in empty113) == Counter(
    {"2026-12-09": 28, "2026-12-10": 14, "2026-12-11": 23,
     "2026-12-14": 15, "2026-12-15": 33})
assert Counter(g[1] for g in empty113) == Counter(
    {"buyback": 41, "contract": 20, "ctrl_change": 13, "increase": 20, "restructure": 19})
assert len(empty_codes) == 106
print("[assert_4849_funnel] match=True")

# --- replicate 4854 source audit; collect adoptable point-in-time fills ---
fills = {}  # (code, entry_date) -> isST value, adoptable sources only
for bak in BAKS:
    if not os.path.exists(bak):
        print(f"[src_bak] {bak} MISSING fills_groups=0"); continue
    c, got = Counter(), {}
    with gzip.open(bak, "rt") as f:
        for r in csv.DictReader(f):
            if r["date"] >= "2026-12-09":
                c[(r["date"], "empty" if r["isST"] == "" else "filled")] += 1
                if r["isST"] != "":
                    got[(r["code"], r["date"])] = r["isST"]
    n = sum(1 for g in empty113 if (g[0], g[3]) in got)
    print(f"[src_bak] {os.path.basename(bak)} size={os.path.getsize(bak)} "
          f"dec09plus={dict(sorted(c.items()))} fills_groups={n}")
    assert n == 0
for gpath in GAPS:
    with open(gpath) as f:
        rd = csv.DictReader(f); hdr = rd.fieldnames
        dates = Counter(r["date"] for r in rd)
    print(f"[src_gap] {os.path.basename(gpath)} header={hdr} dates={dict(sorted(dates.items()))} "
          f"has_isST={'isST' in hdr} fills_groups=0")
    assert "isST" not in hdr
import numpy as np
for p in NPZS:
    z = np.load(p, allow_pickle=True)
    days = [str(d) for d in z["days"]]; syms = [str(s) for s in z["syms"]]
    sym2i = {s[-6:]: i for i, s in enumerate(syms)}
    day2i = {d: i for i, d in enumerate(days)}
    pit = [g for g in empty113 if g[3] in day2i and g[0] in sym2i]
    for g in pit:
        fills[(g[0], g[3])] = "1" if bool(z["isST"][day2i[g[3]], sym2i[g[0]]]) else "0"
    last = days[-1]; li = len(days) - 1
    cf = Counter()
    for g in empty113:
        cf[f"lastday_isST_{bool(z['isST'][li, sym2i[g[0]]])}" if g[0] in sym2i
           else "code_absent"] += 1
    print(f"[src_npz] {os.path.basename(p)} days={days[0]}..{last} n_days={len(days)} "
          f"n_syms={len(syms)} pit_fill_groups={len(pit)} "
          f"carryforward_from_{last}={dict(sorted(cf.items()))} "
          f"adopted={len(pit)}(point-in-time only; carry-forward not adopted)")
    assert len(pit) == 0 and cf == Counter({"lastday_isST_False": 108, "lastday_isST_True": 5})
with open(META) as f:
    rd = csv.DictReader(f); hdr = rd.fieldnames; meta = list(rd)
name = {r["code"][-6:]: r["name"] for r in meta}
st_name = [c for c in empty_codes if "ST" in name.get(c, "")]
missing = [c for c in empty_codes if c not in name]
print(f"[src_meta] header={hdr} rows={len(meta)} "
      f"empty_codes_in_meta={len(empty_codes)-len(missing)}/{len(empty_codes)} "
      f"ST_in_name_codes={len(st_name)} {st_name} adopted=0(no as-of date field)")
assert st_name == ["000010", "600079", "600530", "600730"] and not missing
engines = {m: bool(importlib.util.find_spec(m)) for m in
           ["pyarrow", "fastparquet", "duckdb", "polars"]}
print(f"[parquet_engines] {engines}")
for p in PARQUETS:
    if os.path.exists(p):
        print(f"[src_parquet] {p} size={os.path.getsize(p)} readable={any(engines.values())} "
              f"pit_fill_groups=UNVERIFIED adopted=0")
    else:
        print(f"[src_parquet] {p} MISSING pit_fill_groups=UNVERIFIED adopted=0")
assert not any(engines.values()), "parquet engine now present: re-audit required, do not assume"

# --- 落表: backfill table (filled -> backfilled; unfilled -> fail-closed) ---
filled_groups = [g for g in empty113 if (g[0], g[3]) in fills]
unfilled = [g for g in empty113 if (g[0], g[3]) not in fills]
print(f"[backfill_table] empty_groups=113 filled={len(filled_groups)} "
      f"backfilled={len(filled_groups)} unfilled_fail_closed={len(unfilled)}")
for d in sorted({g[3] for g in empty113}):
    sub = [g for g in empty113 if g[3] == d]
    print(f"[backfill_by_entry] entry={d} empty={len(sub)} "
          f"filled={sum(1 for g in sub if (g[0], g[3]) in fills)} "
          f"fail_closed={sum(1 for g in sub if (g[0], g[3]) not in fills)}")
for c in sorted({g[1] for g in empty113}):
    sub = [g for g in empty113 if g[1] == c]
    print(f"[backfill_by_class] class={c} empty={len(sub)} "
          f"filled={sum(1 for g in sub if (g[0], g[3]) in fills)} "
          f"fail_closed={sum(1 for g in sub if (g[0], g[3]) not in fills)}")
assert len(filled_groups) == 0 and len(unfilled) == 113, "does not replicate 4854 adopted=0/113"
print("[assert_4854_adopted] adopted_fill_groups=0/113 match=True")

# --- rerun 4849 executability counting after backfill ---
def fnum(v):
    try: return float(v)
    except (TypeError, ValueError): return None

flags, verdicts = Counter(), Counter()
pass_groups = []
for code, cls, sig, entry in mapped:
    if (code, entry) not in daily_row:
        verdicts["ABSENT_ROW_HOLD"] += 1; continue
    r = daily_row[(code, entry)]
    isst_v = fills.get((code, entry), r["isST"])  # backfilled value if any
    o, h, l, c = (fnum(r[k]) for k in ("open", "high", "low", "close"))
    vol, prev = fnum(r["volume"]), fnum(r["prev_close"])
    bad_ohlc = None in (o, h, l, c) or min(o, h, l, c) <= 0
    bad_prev = prev is None or prev <= 0
    lim_up = round(prev * 1.10, 2) if not bad_prev else None
    lim_dn = round(prev * 0.90, 2) if not bad_prev else None
    one_word_up = (not bad_ohlc and not bad_prev and o == h == l == c
                   and c >= lim_up - 0.005)
    close_up = (not bad_ohlc and not bad_prev and not one_word_up
                and c >= lim_up - 0.005)
    open_up_opened = (not bad_ohlc and not bad_prev and o >= lim_up - 0.005 and l < o)
    one_word_dn = (not bad_ohlc and not bad_prev and o == h == l == c
                   and c <= lim_dn + 0.005)
    zero_vol = vol is None or vol <= 0
    flat = (not bad_ohlc and o == h == l == c and not one_word_up and not one_word_dn)
    for k, v in [("one_word_limitup_proxy", one_word_up),
                 ("close_at_limitup_proxy", close_up),
                 ("open_at_limitup_opened_proxy", open_up_opened),
                 ("one_word_limitdown_proxy", one_word_dn),
                 ("susp_proxy_zero_vol", zero_vol),
                 ("susp_proxy_flat_one_word", flat),
                 ("ohlc_missing_or_nonpos", bad_ohlc),
                 ("prev_close_missing_or_nonpos", bad_prev),
                 ("amount_missing", r["amount"] == ""),
                 ("turnover_missing", r["turnover"] == "")]:
        if v: flags[k] += 1
    if isst_v == "1":
        verdicts["EXCLUDE_real_ST"] += 1
    elif isst_v == "":
        verdicts["HOLD_isST_fail_closed"] += 1
    elif one_word_up:
        verdicts["EXCLUDE_one_word_limitup_proxy"] += 1
    elif zero_vol or bad_ohlc or bad_prev:
        verdicts["HOLD_data_invalid"] += 1
    else:
        verdicts["PASS_precheck_isST0"] += 1
        pass_groups.append((code, cls, sig, entry))
print(f"[rerun_flags] present={len(present)} {dict(sorted(flags.items()))}")
print(f"[rerun_verdict] mapped={len(mapped)} {dict(sorted(verdicts.items()))} "
      f"hold_isolated={len(hold)}")
print(f"[rerun_pass] pass_precheck={len(pass_groups)} {pass_groups}")
assert verdicts == Counter({"ABSENT_ROW_HOLD": 4, "EXCLUDE_real_ST": 1,
                            "HOLD_isST_fail_closed": 113, "PASS_precheck_isST0": 3}), verdicts
assert flags.get("one_word_limitup_proxy", 0) == 0
assert flags.get("close_at_limitup_proxy", 0) == 1
assert flags.get("susp_proxy_zero_vol", 0) == 0
assert flags.get("amount_missing", 0) == 113 and flags.get("turnover_missing", 0) == 113
assert pass_groups == [("001239", "restructure", "2026-12-07", "2026-12-08"),
                       ("001365", "increase", "2026-12-07", "2026-12-08"),
                       ("002146", "increase", "2026-12-07", "2026-12-08")] or \
       sorted(pass_groups) == sorted([("001365", "increase", "2026-12-07", "2026-12-08"),
                                      ("002146", "increase", "2026-12-07", "2026-12-08"),
                                      ("001239", "restructure", "2026-12-07", "2026-12-08")])
print("[assert_4849_verdict] match=True (PASS=3 HOLD_isST=113 EXCLUDE_ST=1 ABSENT=4, "
      "one_word_up=0 close_up=1 zero_vol=0)")
print("[verdict] filled=0/113 backfilled=0 fail_closed_kept=113 pass_precheck_kept=3 "
      "formal_pass=0 (no return test; split-half not applicable, no pass claimed)")
