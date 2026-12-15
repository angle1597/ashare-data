# HELPER 4775: classify calendar (v2 cache) vs data-3y calendar equivalence (cont. 4770).
# Local read-only. No network, no crawl, no return test, no parameter scan.
import bisect, collections, csv, glob, gzip, os
import numpy as np

HOME = os.path.expanduser("~")
ANN_DIR = os.path.join(HOME, "workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
V2_NPZ = os.path.join(HOME, "workspace/18w-work/data/cache_full5_v2.npz")  # classify.py calendar source
DAILY_GZ = os.path.join(HOME, "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")

# calendar A: v2 cache days (classify.py TDAYS)
Z = np.load(V2_NPZ, allow_pickle=True)
calA = sorted(str(x)[:10] for x in Z["days"])
# calendar B: data-3y main-board daily date set (date column only)
calB_set = set()
with gzip.open(DAILY_GZ, "rt", encoding="utf-8") as fh:
    rd = csv.reader(fh); header = next(rd); di = header.index("date")
    for r in rd:
        calB_set.add(r[di][:10])
calB = sorted(calB_set)
print(f"[calA_v2] n={len(calA)} range={calA[0]}..{calA[-1]} dup={len(calA)-len(set(calA))}")
print(f"[calB_data3y] n={len(calB)} range={calB[0]}..{calB[-1]} dup=0 header_date_idx={di}")

lo, hi = max(calA[0], calB[0]), min(calA[-1], calB[-1])
A_ov = [d for d in calA if lo <= d <= hi]; B_ov = [d for d in calB if lo <= d <= hi]
onlyA = sorted(set(A_ov) - set(B_ov)); onlyB = sorted(set(B_ov) - set(A_ov))
print(f"[overlap] {lo}..{hi} calA_days={len(A_ov)} calB_days={len(B_ov)} "
      f"common={len(set(A_ov)&set(B_ov))} only_in_A={len(onlyA)} only_in_B={len(onlyB)}")
print(f"[overlap] only_in_A_list={onlyA}")
print(f"[overlap] only_in_B_list={onlyB}")
print(f"[head] A_before_B_start={[d for d in calA if d < calB[0]][:3]}... count={sum(d < calB[0] for d in calA)} "
      f"(A {calA[0]}..{max([d for d in calA if d < calB[0]], default='-')})")
ext = [d for d in calB if d > calA[-1]]
print(f"[extension] B_after_A_end({calA[-1]}): n={len(ext)} list={ext}")
print(f"[extension] natural_days {calA[-1]}..{calB[-1]} = "
      f"{(np.datetime64(calB[-1])-np.datetime64(calA[-1])).astype(int)}")

def bucket_sig(ts, cal):
    """Replicate classify.py bucket(): pre<09:15 / intra 09:30-15:00 / post else;
    non-trading day -> post; pre+trading -> same day else next trading day (None past end)."""
    if not ts:
        return "unknown", None
    d, tm = ts[:10], ts[11:19]
    b = "pre" if tm < "09:15:00" else ("intra" if "09:30:00" <= tm < "15:00:00" else "post")
    s = set(cal)
    if d not in s:
        b = "post"
    if b == "pre" and d in s:
        return b, d
    i = bisect.bisect_right(cal, d)
    return b, (cal[i] if i < len(cal) else None)

files = sorted(glob.glob(os.path.join(ANN_DIR, "classified/ann_classified_????.csv")))
rows = []
for f in files:
    with open(f, encoding="utf-8") as fh:
        rows += list(csv.DictReader(fh))
sub = [r for r in rows if r["category"] in ("buyback", "increase")]
print(f"[funnel] classified_all={len(rows)} buyback+increase={len(sub)} files={[os.path.basename(f) for f in files]}")

for label, s in (("all", rows), ("buyback+increase", sub)):
    # sanity: replicate stored bucket/signal_date under calA
    mism_b = mism_s = 0
    for r in s:
        b, sig = bucket_sig(r["disclose_ts"], calA)
        mism_b += b != r["bucket"]; mism_s += (sig or "") != (r["signal_date"] or "")
    # switch to calB
    chg_b = chg_s = noneA = noneB = both_none = sig_none_to_val = 0
    chg_examples = []
    for r in s:
        bA, sA = bucket_sig(r["disclose_ts"], calA)
        bB, sB = bucket_sig(r["disclose_ts"], calB)
        chg_b += bA != bB; chg_s += sA != sB
        noneA += sA is None; noneB += sB is None
        both_none += sA is None and sB is None
        sig_none_to_val += sA is None and sB is not None
        if sA != sB and len(chg_examples) < 5:
            chg_examples.append((r["code"], r["disclose_ts"], r["bucket"], sA, bB, sB))
    print(f"[simulate:{label}] n={len(s)} replicate_calA_mismatch bucket={mism_b} signal={mism_s}")
    print(f"[simulate:{label}] switch_to_calB bucket_changed={chg_b} signal_changed={chg_s} "
          f"signal_none_calA={noneA} signal_none_calB={noneB} both_none={both_none} none_to_value={sig_none_to_val}")
    print(f"[simulate:{label}] changed_examples={chg_examples}")
    # rows whose disclose date falls in non-overlap zones
    pre = sum(r["disclose_ts"][:10] < calB[0] for r in s)
    postA = sum(r["disclose_ts"][:10] > calA[-1] for r in s)
    inext = sum(calA[-1] < r["disclose_ts"][:10] <= calB[-1] for r in s)
    print(f"[simulate:{label}] disclose_before_calB_start({calB[0]})={pre} "
          f"disclose_after_calA_end({calA[-1]})={postA} disclose_in_extension={inext}")

for label, s in (("all", rows), ("buyback+increase", sub)):
    for seg, pred in (("disclose_in_overlap_2023-12-12..2026-12-08", lambda d: lo <= d <= hi),
                      ("disclose_before_overlap", lambda d: d < lo)):
        ss = [r for r in s if pred(r["disclose_ts"][:10])]
        cb = cs = 0
        for r in ss:
            bA, sA = bucket_sig(r["disclose_ts"], calA); bB, sB = bucket_sig(r["disclose_ts"], calB)
            cb += bA != bB; cs += sA != sB
        print(f"[segment:{label}:{seg}] n={len(ss)} bucket_changed={cb} signal_changed={cs}")
    # union calendar A|B (keep A head, add B extension)
    calU = sorted(set(calA) | set(calB))
    cb = cs = 0
    for r in s:
        bA, sA = bucket_sig(r["disclose_ts"], calA); bU, sU = bucket_sig(r["disclose_ts"], calU)
        cb += bA != bU; cs += sA != sU
    print(f"[union:{label}] calU_n={len(calU)} range={calU[0]}..{calU[-1]} bucket_changed_vs_A={cb} signal_changed_vs_A={cs}")

# hypothetical forward rows: disclosure dates in extension zone under each calendar
print("[forward] disclose_date -> signal calA / calB (post-market 15:00 assumed):")
for d in [calA[-1]] + ext:
    print(f"  {d} post: A={bucket_sig(d+' 15:00:00', calA)[1]} B={bucket_sig(d+' 15:00:00', calB)[1]}"
          f" | pre 08:00: A={bucket_sig(d+' 08:00:00', calA)} B={bucket_sig(d+' 08:00:00', calB)}")
print("\nreturns_tested=0 parameter_scan=0 network_calls=0 crawl_executed=0 formal_pass=0")
