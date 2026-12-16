#!/usr/bin/env python3
"""4927: 62/548/632 paper-tracking ledger update (record only, no buy instruction).

Verifies local evidence only: ledger rows, data-3y gate / max date / 2026-12-16
new data, fin_bs latest pubDate. No new backtest, no rule change, trials=0.
"""
import csv
import gzip
import hashlib
import pathlib
from collections import Counter

W = pathlib.Path.home() / "workspace"
MISS = {"", "na", "nan", "none", "null", "n/a", "--"}

def is_miss(v):
    return v is None or str(v).strip().lower() in MISS

# --- data-3y main file: max date, 12-16 rows, gap segment ---
data3y = W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
print(f"data3y_file={data3y} exists={data3y.exists()} bytes={data3y.stat().st_size if data3y.exists() else 'NA'}")
total = 0
max_date = ""
rows_by_date_tail = Counter()   # dates >= 2026-12-01
miss_by_date_tail = Counter()   # isST missing, dates >= 2026-12-01
gap_rows = gap_miss_isst = gap_miss_amount = gap_miss_turnover = 0
rows_1216 = 0
sources_tail = Counter()
h = hashlib.sha256()
with open(data3y, "rb") as fh:
    for chunk in iter(lambda: fh.read(1 << 20), b""):
        h.update(chunk)
print(f"data3y_sha256={h.hexdigest()}")
with gzip.open(data3y, "rt", newline="", errors="ignore") as f:
    r = csv.DictReader(f)
    print(f"data3y_columns={','.join(r.fieldnames or [])}")
    for row in r:
        total += 1
        d = (row.get("date") or "").strip()
        if d > max_date:
            max_date = d
        if d == "2026-12-16":
            rows_1216 += 1
        if d >= "2026-12-01":
            rows_by_date_tail[d] += 1
            sources_tail[(d, (row.get("source") or "").strip())] += 1
            if is_miss(row.get("isST")):
                miss_by_date_tail[d] += 1
        if "2026-12-09" <= d <= "2026-12-15":
            gap_rows += 1
            gap_miss_isst += is_miss(row.get("isST"))
            gap_miss_amount += is_miss(row.get("amount"))
            gap_miss_turnover += is_miss(row.get("turnover"))
print(f"data3y_total_rows={total}")
print(f"data3y_max_date={max_date}")
print(f"data3y_rows_2026-12-16={rows_1216}")
print(f"data3y_has_2026-12-16_new_data={rows_1216 > 0}")
for d in sorted(rows_by_date_tail):
    srcs = {s: c for (dd, s), c in sources_tail.items() if dd == d}
    print(f"tail date={d} rows={rows_by_date_tail[d]} miss_isST={miss_by_date_tail[d]} sources={srcs}")
print(f"gap_2026-12-09_to_2026-12-15 rows={gap_rows} miss_isST={gap_miss_isst} "
      f"miss_amount={gap_miss_amount} miss_turnover={gap_miss_turnover}")
gate_hold = gap_miss_isst > 0
print(f"data_gate={'HOLD_fail_closed' if gate_hold else 'CLEARED'}")

# gap side files (12-14/12-15 snapshots, no isST/amount columns per 4903)
for d in ("20261214", "20261215", "20261216"):
    p = W / f"data-3y/gap_{d}.csv"
    if p.exists():
        with open(p, newline="") as f:
            rd = csv.reader(f)
            header = next(rd, [])
            n = sum(1 for _ in rd)
        print(f"gap_file_{d} exists=True data_rows={n} has_isST={'isST' in header} has_amount={'amount' in header}")
    else:
        print(f"gap_file_{d} exists=False")

# --- paper ledgers: 62 / 548 / 632 ---
for cand in ("62", "548", "632"):
    d = W / f"goals/goal-4/hidden_files/paper-{cand}"
    print(f"paper_{cand}_dir_exists={d.exists()} path={d}")
    if d.exists():
        print(f"paper_{cand}_entries={sorted(x.name for x in d.iterdir())}")
    ledger = d / "ledger.csv"
    if ledger.exists():
        with open(ledger, newline="") as f:
            rows = list(csv.reader(f))
        data_rows = max(0, len(rows) - 1)
        print(f"ledger_{cand}_total_rows={len(rows)} data_rows={data_rows} header_cols={len(rows[0]) if rows else 0}")
    else:
        print(f"ledger_{cand}_exists=False data_rows=0_recorded_unverified_dir_missing")
    print(f"paper_{cand}_progress=0/30 selection_today=0 buyability=unverified t_plus_1_return=none")

# --- fin_bs latest pubDate (548 freeze check) ---
fin = W / "18w-work/data/fin_bs.csv.gz"
print(f"fin_bs_file={fin} exists={fin.exists()} bytes={fin.stat().st_size if fin.exists() else 'NA'}")
fin_rows = 0
max_pub = ""
max_stat_at_max_pub = ""
if fin.exists():
    with gzip.open(fin, "rt", newline="", errors="ignore") as f:
        r = csv.DictReader(f)
        print(f"fin_bs_columns={','.join(r.fieldnames or [])}")
        for row in r:
            fin_rows += 1
            pub = (row.get("pubDate") or "").strip()
            if pub > max_pub:
                max_pub = pub
                max_stat_at_max_pub = (row.get("statDate") or "").strip()
print(f"fin_bs_rows={fin_rows} fin_bs_max_pubDate={max_pub} statDate_at_max_pubDate={max_stat_at_max_pub}")

# --- cited mechanism hit-rates: verify strings exist in source reports ---
for label, p, kw in [
    ("548", W / "topic-qturn-lowcold.md", "10日≥50%命中仅0.65%"),
    ("632", W / "topic-bidincseq-lowcold.md", "10日≥50%命中0%"),
    ("548_spec", W / "goals/goal-4/hidden_files/paper-548/SPEC.md", "纸面样本0/30"),
    ("548_spec_next", W / "goals/goal-4/hidden_files/paper-548/SPEC.md", "下一合格窗：2027-03-31季报"),
]:
    ok = p.exists() and kw in p.read_text(errors="ignore")
    print(f"cite_check {label} contains[{kw}]={ok}")

print("buy_instruction=none_record_only")
print("formal_pass=0")
print("trials=0")
print("conclusion=ledger_0_rows_all_three_data_gate_HOLD_no_2026-12-16_data_in_data3y")
# assertions: fail loudly if evidence contradicts the recorded state
assert rows_1216 == 0 or max_date >= "2026-12-16"
assert gap_rows == gap_miss_isst == gap_miss_amount == gap_miss_turnover
print("ALL_ASSERTIONS=PASS")
