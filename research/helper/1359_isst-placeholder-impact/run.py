#!/usr/bin/env python3
"""1359 isST三日占位影响核查: 21只候选逐只登记最近isST与12-09~11空缺.
只登记不改规则. 读1350 signals csv + data-3y日线gz + bs_aligned_v2.npz元信息, 不联网.
"""
import csv, gzip, hashlib, os
from collections import defaultdict

BASE = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
SIG = f"{BASE}/helper-0557-1213/1350_paper-day1-dryrun/ledger_signals_dryrun.csv"
R1353 = f"{BASE}/helper-0617-1213/1353_paper-freeze-checklist/report.md"
DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
MANIFEST = os.path.expanduser("~/workspace/data-3y/manifest.md")
BS = os.path.expanduser("~/workspace/18w-work/bs_aligned_v2.npz")
OUT_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "isst_21_register.csv")
GAP = ["2026-12-09", "2026-12-10", "2026-12-11"]

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

for name, p in [("signals1350", SIG), ("report1353", R1353), ("manifest_data3y", MANIFEST)]:
    print(f"MANIFEST1359 {name} {p} sha256={sha(p)} bytes={os.path.getsize(p)}")

cands = list(csv.DictReader(open(SIG)))
print(f"CAND1359 rows={len(cands)} eps={sum(c['line']=='eps_cold' for c in cands)} "
      f"w4={sum(c['line']=='w4' for c in cands)} "
      f"pass_pit_nonst_1={sum(c['pass_pit_nonst']=='1' for c in cands)} "
      f"notes_placeholder={sum('placeholder' in c['notes'] for c in cands)}")
assert len(cands) == 21
want = {c["code"]: c for c in cands}

# 单遍扫data-3y: 全市场逐日isST空/1计数(近窗) + 21只全行 + 全市场isST翻转基率
day_rows, day_blank, day_st1 = defaultdict(int), defaultdict(int), defaultdict(int)
rows21 = defaultdict(list)
last_val = {}          # sym -> (date, isST) 最近非空
flips_2026 = flips_last60 = 0
st_rows_2026 = st_breach_2026 = 0  # isST=1且|close/prev_close-1|>5.5%: 涨跌幅辅助证据强度校验
flip_syms_2026 = set()
trading_days = []
seen_day = set()
total = 0
with gzip.open(DATA, "rt") as f:
    for r in csv.DictReader(f):
        total += 1
        d, sym, st = r["date"], r["symbol"], r["isST"].strip()
        if d not in seen_day:
            seen_day.add(d); trading_days.append(d)
        if d >= "2026-11-01":
            day_rows[d] += 1
            if st == "": day_blank[d] += 1
            elif st == "1": day_st1[d] += 1
        if sym in want:
            rows21[sym].append(r)
        if st == "1" and d >= "2026-01-01" and r["close"] and r["prev_close"]:
            st_rows_2026 += 1
            if abs(float(r["close"]) / float(r["prev_close"]) - 1) > 0.055:
                st_breach_2026 += 1
        if st != "":
            v = int(st)
            if sym in last_val and last_val[sym][1] != v:
                if d >= "2026-01-01":
                    flips_2026 += 1; flip_syms_2026.add(sym)
                if d >= "2026-09-15":  # 约近60交易日窗(日历近似, 见report标注)
                    flips_last60 += 1
            last_val[sym] = (d, v)
trading_days.sort()
print(f"DATA1359 total_rows={total} trading_days={len(trading_days)} "
      f"range={trading_days[0]}..{trading_days[-1]}")
for d in ["2026-12-04", "2026-12-07", "2026-12-08"] + GAP:
    print(f"DAY1359 date={d} rows={day_rows[d]} isST_blank={day_blank[d]} isST_1={day_st1[d]}")

# bs上游覆盖(只读元信息)
try:
    import numpy as np
    z = np.load(BS, allow_pickle=True)
    days = [str(x) for x in z["days"]]
    print(f"BS1359 file={BS} days={len(days)} range={days[0]}..{days[-1]} "
          f"isST_1_lastday={int(z['isST'][-1].sum())} syms={len(z['syms'])}")
except Exception as e:
    print(f"BS1359 unreadable err={e}")

print(f"STBREACH1359 st_rows_2026={st_rows_2026} abs_pct_over_5.5pct={st_breach_2026} "
      f"share={st_breach_2026/st_rows_2026:.4f}" if st_rows_2026 else "STBREACH1359 none")
print(f"FLIP1359 flips_2026YTD={flips_2026} flip_syms_2026YTD={len(flip_syms_2026)} "
      f"flips_since_2026-09-15={flips_last60} note=adjacent_nonblank_rows_only")

reg = []
for c in cands:
    sym, line = c["code"], c["line"]
    rs = sorted(rows21[sym], key=lambda r: r["date"])
    pre = [r for r in rs if r["date"] <= "2026-12-08" and r["isST"].strip() != ""]
    last = pre[-1] if pre else None
    gap = {d: next((r for r in rs if r["date"] == d), None) for d in GAP}
    ever_st = [r for r in rs if r["isST"].strip() == "1"]
    st_2026 = [r for r in ever_st if r["date"] >= "2026-01-01"]
    spell_start = ""
    if ever_st:
        idx = rs.index(ever_st[-1]); j = idx
        while j > 0 and rs[j-1]["isST"].strip() == "1":
            j -= 1
        spell_start = rs[j]["date"]
    # 最近20个非空isST行(12-08及以前)中=1天数
    last20 = pre[-20:]
    # 空缺三日涨跌幅(close/prev_close-1), 仅辅助登记, prev_close非官方preclose
    pcts = {}
    for d in GAP:
        r = gap[d]
        if r and r["close"] and r["prev_close"]:
            pcts[d] = float(r["close"]) / float(r["prev_close"]) - 1
    maxpct = max(pcts.values()) if pcts else None
    row = dict(
        line=line, code=sym,
        price_1211=c["price_signal_day"],
        last_isst_date=last["date"] if last else "",
        last_isst=last["isST"].strip() if last else "",
        last20_st_days=sum(r["isST"].strip() == "1" for r in last20),
        ever_st_days=len(ever_st),
        last_st_date=ever_st[-1]["date"] if ever_st else "",
        last_st_spell_start=spell_start,
        st_days_2026=len(st_2026),
        gap_rows=sum(gap[d] is not None for d in GAP),
        gap_isst_blank=sum(gap[d] is not None and gap[d]["isST"].strip() == "" for d in GAP),
        gap_source=";".join(sorted({gap[d]["source"] for d in GAP if gap[d]})),
        pct_1209=f"{pcts['2026-12-09']:.4f}" if "2026-12-09" in pcts else "",
        pct_1210=f"{pcts['2026-12-10']:.4f}" if "2026-12-10" in pcts else "",
        pct_1211=f"{pcts['2026-12-11']:.4f}" if "2026-12-11" in pcts else "",
        max_gap_pct=f"{maxpct:.4f}" if maxpct is not None else "",
        over_5pct_in_gap=int(maxpct is not None and maxpct > 0.055),
        risk="ST未知(占位)",
    )
    reg.append(row)
    print(f"REG1359 line={line} code={sym} price1211={row['price_1211']} "
          f"last_isST={row['last_isst_date']}:{row['last_isst']} last20_st_days={row['last20_st_days']} "
          f"ever_st_days={row['ever_st_days']} last_st_spell={row['last_st_spell_start'] or '-'}..{row['last_st_date'] or '-'} "
          f"st_days_2026={row['st_days_2026']} gap_rows={row['gap_rows']}/3 gap_blank={row['gap_isst_blank']}/3 "
          f"pct1209={row['pct_1209']} pct1210={row['pct_1210']} pct1211={row['pct_1211']} "
          f"max_gap_pct={row['max_gap_pct']} over5pct={row['over_5pct_in_gap']}")

with open(OUT_CSV, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(reg[0].keys())); w.writeheader(); w.writerows(reg)

n_last1 = sum(r["last_isst"] == "1" for r in reg)
n_last0 = sum(r["last_isst"] == "0" for r in reg)
n_gap_full = sum(r["gap_rows"] == 3 and r["gap_isst_blank"] == 3 for r in reg)
n_ever = sum(r["ever_st_days"] > 0 for r in reg)
n_st2026 = sum(r["st_days_2026"] > 0 for r in reg)
n_over5 = sum(r["over_5pct_in_gap"] == 1 for r in reg)
checks = [
    ("cand21", len(reg) == 21),
    ("gap_all_blank_market", all(day_blank[d] == day_rows[d] > 0 for d in GAP)),
    ("pre_gap_no_blank_1208", day_blank["2026-12-08"] == 0),
    ("all21_gap3_blank3", n_gap_full == 21),
    ("all21_last_isst_found", n_last0 + n_last1 == 21),
    ("csv_written", os.path.exists(OUT_CSV)),
]
for name, ok in checks:
    print(f"CHECK1359 {name} {'PASS' if ok else 'FAIL'}")
print(f"SUMMARY1359 cand=21 eps=1 w4=20 last_isST_1={n_last1} last_isST_0={n_last0} "
      f"gap3_blank3={n_gap_full}/21 ever_st={n_ever} st_in_2026={n_st2026} "
      f"over5pct_in_gap={n_over5} checks={sum(ok for _, ok in checks)}/{len(checks)}")
print("DONE1359")
