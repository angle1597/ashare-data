#!/usr/bin/env python3
"""465: same-day candidate ordering sensitivity + preregistration (461 four rows, dual books).
Orders replayed: list(424 order) / reverse / code-asc / mktcap(UNVERIFIED: no mktcap data in
461/455/450/443 assets -> with 2 candidates/day its outcome is one of the two permutations,
reported as interval only). Fees/state machine from 455/443 via 461. Paper only, closed=0,
returns 未核实, no recommendation. Preregistered primary = code ascending, prospective only.
"""
import csv, math, os
from collections import Counter

COMM, MINC, STAMP, TRANS = 0.00025, 5.00, 0.0005, 0.00001
K, ADV, F = 0.01, 50_000_000, 0.20
r2 = lambda x: round(x + 1e-9, 2)

# 461 four rows: (signal_date, code, name, price, price_kind)
SIGNALS = [
    ("2026-12-03", "sz001234", "泰慕士", 20.23, "entry_open_2026-12-04"),
    ("2026-12-03", "sz002999", "天禾股份", 5.34, "entry_open_2026-12-04"),
    ("2026-12-08", "sz001234", "泰慕士", 19.96, "signal_close_proxy_pending_entry"),
    ("2026-12-08", "sz002999", "天禾股份", 5.24, "signal_close_proxy_pending_entry"),
]
BOOKS = [("A_1wan_1slot", 10000.00, 1), ("B_10wan_8slot", 100000.00, 8)]

def order_indices(kind):
    days = sorted({s[0] for s in SIGNALS})
    idx = []
    for d in days:
        day = [i for i, s in enumerate(SIGNALS) if s[0] == d]
        if kind == "list":      # 424 candidates_20d.csv order (461 main)
            pass
        elif kind == "reverse": # 461 sensitivity
            day = day[::-1]
        elif kind == "code_asc":  # preregistered primary: exchange+6digit lexicographic asc
            day = sorted(day, key=lambda i: SIGNALS[i][1])
        else:
            raise ValueError(kind)
        idx += day
    return idx

def fill(cap, nslots, sig):
    sd, code, name, price, kind = sig
    slot = cap / nslots
    hands = 0
    while True:
        n = (hands + 1) * 100 * price
        if n + max(MINC, n * COMM) + n * TRANS <= slot + 1e-9:
            hands += 1
        else:
            break
    notional = r2(hands * 100 * price)
    bc_r, bt_r = max(MINC, notional * COMM), notional * TRANS
    idle = r2(slot - notional - bc_r - bt_r)
    explicit = r2(bc_r + bt_r + bc_r + notional * STAMP + bt_r)
    impact = r2(2 * K * math.sqrt(notional / (F * ADV)) * notional)
    total = r2(explicit + impact)
    return dict(signal_date=sd, code=code, name=name, status="filled", hands=hands,
                notional=notional, idle=idle, idle_pct=idle / slot * 100,
                exposure=notional / cap * 100, total=total,
                total_per_slot=total / slot * 100, total_per_notional=total / notional * 100,
                buy_fees=r2(bc_r) + r2(bt_r))

def replay(kind):
    """Returns {book: (rows, agg)}; state machine dedup>occupied>filled (455), no exit in window."""
    out = {}
    for book, cap, nslots in BOOKS:
        held, filled, rows = set(), 0, []
        for i in order_indices(kind):
            sig = SIGNALS[i]
            if sig[1] in held:
                rows.append(dict(signal_date=sig[0], code=sig[1], name=sig[2],
                                 status="dedup_skip", hands=0, notional=0.0, total=0.0))
            elif filled >= nslots:
                rows.append(dict(signal_date=sig[0], code=sig[1], name=sig[2],
                                 status="occupied_skip", hands=0, notional=0.0, total=0.0))
            else:
                filled += 1; held.add(sig[1])
                rows.append(fill(cap, nslots, sig))
        f = [r for r in rows if r["status"] == "filled"]
        notional = sum(r["notional"] for r in f)
        idle_total = sum(r["idle"] for r in f) + (nslots - len(f)) * cap / nslots
        total = sum(r["total"] for r in f)
        agg = dict(filled=len(f), nslots=nslots, filled_names="+".join(r["name"] for r in f),
                   notional=notional, exposure=notional / cap * 100,
                   idle_total=idle_total, idle_pct_book=idle_total / cap * 100,
                   total=total, total_per_book=total / cap * 100,
                   total_per_filled_slot=total / (len(f) * cap / nslots) * 100 if f else 0.0,
                   nav50=(notional * 0.50 - total) / cap * 100,
                   nav10=(notional * 0.10 - total) / cap * 100,
                   nav_m10=(notional * -0.10 - total) / cap * 100,
                   counts=dict(Counter(r["status"] for r in rows)))
        out[book] = (rows, agg)
    return out

print("== 465 same-day ordering sensitivity (461 4 rows x dual books; 455 state machine, 443 fees) ==")
print("orders: list=424清单序 reverse=反序 code_asc=代码升序(预注册主规则,向前生效) "
      "mktcap=市值序(数据缺失,未核实,仅以两排列区间界定)")
print("mktcap check: no 市值/股本 field in 461/455/450/443 assets (grep, see report) -> 未核实")
results = {}
for kind in ("list", "reverse", "code_asc"):
    results[kind] = replay(kind)
    print(f"\n-- order={kind} seq={[SIGNALS[i][2] for i in order_indices(kind)]}")
    for book, cap, nslots in BOOKS:
        rows, a = results[kind][book]
        for r in rows:
            extra = (f"hands={r['hands']} notional={r['notional']:.2f} idle={r['idle']:.2f}"
                     f"({r['idle_pct']:.2f}%) exposure={r['exposure']:.2f}% total={r['total']:.2f} "
                     f"total/slot={r['total_per_slot']:.4f}% total/notional={r['total_per_notional']:.4f}%"
                     if r["status"] == "filled" else "hands=0 cost=0.00")
            print(f"  {book} {r['signal_date']} {r['code']} {r['name']} {r['status']} {extra}")
        print(f"  {book} AGG filled={a['filled']}/{a['nslots']}({a['filled_names']}) "
              f"notional={a['notional']:.2f} exposure={a['exposure']:.2f}% "
              f"idle_total={a['idle_total']:.2f}({a['idle_pct_book']:.2f}%) total={a['total']:.2f} "
              f"total/book={a['total_per_book']:.4f}% total/filled_slot={a['total_per_filled_slot']:.4f}% "
              f"counts={a['counts']}")
        print(f"  {book} SCEN(hypothetical,NOT forecast) stock+50% book_nav={a['nav50']:+.2f}% "
              f"stock+10% book_nav={a['nav10']:+.2f}% stock-10% book_nav={a['nav_m10']:+.2f}%")

print("\n== differences: reverse - list (461反序差异量化) ==")
for book, cap, nslots in BOOKS:
    a, b = results["list"][book][1], results["reverse"][book][1]
    print(f"{book}: filled {a['filled_names']}->{b['filled_names']} "
          f"d_notional={b['notional']-a['notional']:+.2f} d_exposure={b['exposure']-a['exposure']:+.2f}pp "
          f"d_idle_total={b['idle_total']-a['idle_total']:+.2f} d_idle_pct={b['idle_pct_book']-a['idle_pct_book']:+.2f}pp "
          f"d_total={b['total']-a['total']:+.2f} d_total/book={b['total_per_book']-a['total_per_book']:+.4f}pp "
          f"d_nav50={b['nav50']-a['nav50']:+.2f}pp d_nav10={b['nav10']-a['nav10']:+.2f}pp "
          f"d_nav-10={b['nav_m10']-a['nav_m10']:+.2f}pp counts {a['counts']}->{b['counts']}")

print("\n== code_asc vs list ==")
for book, cap, nslots in BOOKS:
    same = results["code_asc"][book][1] == results["list"][book][1]
    print(f"{book}: code_asc aggregates identical to list = {same} "
          f"(sz001234<sz002999,本批重合是巧合,非优劣证据)")

print("\n== mktcap order: 未核实 (no PIT mktcap/float-shares data in source assets) ==")
print("with 2 candidates/day, mktcap asc/desc is exactly one of list/reverse permutations; "
      "which one is 未核实, so A-book outcome is bounded by the two rows above, B-book invariant either way")

# csv summary
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "order_summary.csv")
with open(out, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["order", "book", "filled_names", "filled", "slots", "notional", "exposure_pct",
                "idle_total", "idle_pct_book", "total_cost", "total_per_book_pct",
                "total_per_filled_slot_pct", "nav50_book_pct", "nav10_book_pct", "nav_m10_book_pct",
                "status_counts"])
    for kind in ("list", "reverse", "code_asc"):
        for book, cap, nslots in BOOKS:
            a = results[kind][book][1]
            w.writerow([kind, book, a["filled_names"], a["filled"], a["nslots"],
                        f"{a['notional']:.2f}", f"{a['exposure']:.2f}", f"{a['idle_total']:.2f}",
                        f"{a['idle_pct_book']:.2f}", f"{a['total']:.2f}", f"{a['total_per_book']:.4f}",
                        f"{a['total_per_filled_slot']:.4f}", f"{a['nav50']:.2f}", f"{a['nav10']:.2f}",
                        f"{a['nav_m10']:.2f}", str(a["counts"])])
    w.writerow(["mktcap", "both", "未核实", "", "", "", "", "", "", "", "", "", "", "", "",
                "no mktcap data in 461/455/450/443; bounded by list/reverse"])
print(f"\nWROTE order_summary.csv rows=7")

print("\n== self-tests ==")
a = results["list"]["A_1wan_1slot"][1]; b = results["list"]["B_10wan_8slot"][1]
close = lambda x, y: abs(x - y) < 0.005
print("test1 list reproduces 461 A (8092.00/80.92%/18.81) and B (24420.00/24.42%/49.77):",
      "PASS" if close(a["notional"], 8092.00) and close(a["total"], 18.81)
      and close(b["notional"], 24420.00) and close(b["total"], 49.77) else "FAIL")
r = results["reverse"]["A_1wan_1slot"][1]
print("test2 reverse reproduces 461 A_rev (9612.00/96.12%/20.96):",
      "PASS" if close(r["notional"], 9612.00) and close(r["total"], 20.96) else "FAIL")
num = lambda d: {k: v for k, v in d.items() if k != "filled_names"}
print("test3 B-book numeric aggregates order-invariant (list==reverse==code_asc):",
      "PASS" if num(results["list"]["B_10wan_8slot"][1]) == num(results["reverse"]["B_10wan_8slot"][1])
      == num(results["code_asc"]["B_10wan_8slot"][1]) else "FAIL")
print("test4 code_asc==list this batch (sz001234<sz002999):",
      "PASS" if all(results["code_asc"][bk][1] == results["list"][bk][1] for bk, _, _ in BOOKS) else "FAIL")
print("test5 cash identity filled rows (notional+buy_fees+idle=slot, tol 0.02):",
      "PASS" if all(abs(row["notional"] + row["buy_fees"] + row["idle"] - cap / nslots) <= 0.02
                    for kind in results for bk, cap, nslots in BOOKS
                    for row in results[kind][bk][0] if row["status"] == "filled") else "FAIL")
print("closed=0 returns=未核实; ordering chosen on determinism/data-availability only, "
      "prospective from next batch; no recommendation")
