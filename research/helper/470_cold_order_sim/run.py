#!/usr/bin/env python3
"""470: 465 code-ascending rule written into dual-book same-day candidate
generation simulation (SYNTHETIC multi-candidate day, NOT real candidates).

Rule (465, frozen): within one signal day sort candidates by code
lexicographically ascending, then feed row-by-row through the 455 state
machine (dedup > occupied > filled, slot held until exit, no queue/swap);
A/B books share the same order; note must carry order_rule=code_asc_v465.
Mktcap order: PIT mktcap/float-shares data missing (465) -> 未核实, NOT enabled,
not computed here. Returns 未核实; no structure/order recommendation.

Synthetic design (all codes/names/prices/days invented for this simulation,
labelled SYNTHETIC, no real stock, no signal, no entry):
  SYNTH_DAY_1: 12 input rows = 11 unique synthetic codes + 1 duplicate of the
    smallest code; input deliberately shuffled (reverse-ish) to prove the
    sort, not input order, decides attribution. 11 unique > B's 8 empty
    slots > A's 1 empty slot, so both books hit occupied_skip.
  SYNTH_DAY_2: 3 rows while day-1 holdings still occupy all slots (no exit
    in window): a code held in both books, a code held in B only, a new
    code -> dedup vs occupied attribution differs by book, recomputable.
Fees/lot/idle arithmetic verbatim from 455/465 (443 ex-440 assumptions,
account terms 未核实): commission 0.025%/side min 5 yuan/order/side
(不免五 default), stamp 0.05% sell, transfer 0.001%/side; impact reserve
k=1% ADV=50,000,000 f=20%/side; sell_notional assumed = buy_notional
(cost isolation only, synthetic prices are not fills).
Side effects: (re)writes ledger_synth.csv (455 40 fields) and
summary_synth.csv next to this script. Paper/simulation only, no orders.
"""
import csv
import math
import os
from collections import Counter

COMM, MINC, STAMP, TRANS = 0.00025, 5.00, 0.0005, 0.00001
K, ADV, F = 0.01, 50_000_000, 0.20
ORDER_RULE = "code_asc_v465"
BOOKS = [("A_1wan_1slot", 10000.00, 1), ("B_10wan_8slot", 100000.00, 8)]
FIELDS = ("ledger_id,book,signal_date,code,name,status,entry_date,entry_price,"
          "price_kind,exit_date_plan,exit_price,book_capital,slots_total,"
          "slots_filled,slot_capital,hands,shares,buy_notional,buy_commission,"
          "buy_transfer,idle_cash,use_slot_pct,idle_pct,capital_exposure_pct,"
          "sell_notional,sell_commission,stamp_tax,sell_transfer,explicit_cost,"
          "impact_reserve,total_cost,total_per_slot_pct,total_per_notional_pct,"
          "explicit_exempt_sens,stock_return_pct,nav_return_cash_pct,"
          "nav_return_econ_pct,cash_drag_pp,fee_terms_verified,note").split(",")

# SYNTHETIC candidates: (day, code, name, synthetic_price). Input order is
# deliberately NOT code order. Prices invented round numbers, not market data.
SYNTH_INPUT = [
    ("SYNTH_DAY_1", "syn000311", "合成候选11", 14.00),
    ("SYNTH_DAY_1", "syn000207", "合成候选07", 10.00),
    ("SYNTH_DAY_1", "syn000101", "合成候选01", 6.00),
    ("SYNTH_DAY_1", "syn000310", "合成候选10", 13.00),
    ("SYNTH_DAY_1", "syn000103", "合成候选03", 8.00),
    ("SYNTH_DAY_1", "syn000309", "合成候选09", 12.00),
    ("SYNTH_DAY_1", "syn000102", "合成候选02", 7.00),
    ("SYNTH_DAY_1", "syn000308", "合成候选08", 11.00),
    ("SYNTH_DAY_1", "syn000105", "合成候选05", 9.50),
    ("SYNTH_DAY_1", "syn000101", "合成候选01", 6.00),  # duplicate row (same code)
    ("SYNTH_DAY_1", "syn000104", "合成候选04", 8.50),
    ("SYNTH_DAY_1", "syn000106", "合成候选06", 9.00),
    ("SYNTH_DAY_2", "syn000102", "合成候选02", 7.00),  # held in B only
    ("SYNTH_DAY_2", "syn000401", "合成候选12", 5.00),  # new code
    ("SYNTH_DAY_2", "syn000101", "合成候选01", 6.00),  # held in both books
]


def sorted_candidates(rows):
    """465: per day, code lexicographic ascending; days in input-day order.
    Duplicate codes keep stable input order among themselves (same code)."""
    days = []
    for r in rows:
        if r[0] not in days:
            days.append(r[0])
    out = []
    for d in days:
        out += sorted([r for r in rows if r[0] == d], key=lambda r: r[1])
    return out


def fill_calc(slot, price):
    hands = 0
    while True:
        n = (hands + 1) * 100 * price
        if n + max(MINC, n * COMM) + n * TRANS <= slot + 1e-9:
            hands += 1
        else:
            break
    notional = hands * 100 * price
    bc, bt = max(MINC, notional * COMM), notional * TRANS
    idle = slot - notional - bc - bt
    explicit = bc + bt + max(MINC, notional * COMM) + notional * STAMP + bt
    impact = 2 * K * math.sqrt(notional / (F * ADV)) * notional
    return dict(hands=hands, notional=notional, bc=bc, bt=bt, idle=idle,
                explicit=explicit, impact=impact, total=explicit + impact)


def simulate(rows):
    """Returns {book: [ledger row dicts]}; 455 state machine, no exit in window."""
    ordered = sorted_candidates(rows)
    # day_seq: 1-based position within its day after code-asc sort
    seq, seen_day = [], {}
    for r in ordered:
        seen_day[r[0]] = seen_day.get(r[0], 0) + 1
        seq.append(seen_day[r[0]])
    out = {}
    for book, cap, nslots in BOOKS:
        slot = cap / nslots
        held, ledger = [], []  # held: codes in fill order
        for (day, code, name, price), s in zip(ordered, seq):
            held_before = list(held)
            if code in held:
                status, reason = "dedup_skip", "code_already_held"
            elif len(held) >= nslots:
                status, reason = "occupied_skip", "no_empty_slot"
            else:
                status, reason = "filled", "empty_slot_available"
                held.append(code)
            row = {f: "" for f in FIELDS}
            row.update(
                ledger_id=f"{book}_{day}_{code}_seq{s:02d}", book=book,
                signal_date=day, code=code, name=name, status=status,
                entry_price=f"{price:.2f}", price_kind="synthetic_price_not_real",
                book_capital=f"{cap:.2f}", slots_total=nslots,
                slots_filled=len(held), slot_capital=f"{slot:.2f}",
                fee_terms_verified="no",
                note=(f"order_rule={ORDER_RULE};synthetic=1;not_real_candidate;"
                      f"day_seq={s};held_before={','.join(held_before) or 'none'};"
                      f"slots_filled_before={len(held_before)}/{nslots};"
                      f"reason={reason};mktcap_order=not_enabled_unverified"))
            if status == "filled":
                c = fill_calc(slot, price)
                row.update(
                    hands=c["hands"], shares=c["hands"] * 100,
                    buy_notional=f"{c['notional']:.2f}",
                    buy_commission=f"{c['bc']:.2f}", buy_transfer=f"{c['bt']:.2f}",
                    idle_cash=f"{c['idle']:.2f}",
                    use_slot_pct=f"{c['notional']/slot*100:.2f}",
                    idle_pct=f"{c['idle']/slot*100:.2f}",
                    capital_exposure_pct=f"{c['notional']/cap*100:.2f}",
                    sell_notional=f"{c['notional']:.2f}",
                    sell_commission=f"{max(MINC, c['notional']*COMM):.2f}",
                    stamp_tax=f"{c['notional']*STAMP:.2f}",
                    sell_transfer=f"{c['notional']*TRANS:.2f}",
                    explicit_cost=f"{c['explicit']:.2f}",
                    impact_reserve=f"{c['impact']:.2f}",
                    total_cost=f"{c['total']:.2f}",
                    total_per_slot_pct=f"{c['total']/slot*100:.4f}",
                    total_per_notional_pct=f"{c['total']/c['notional']*100:.4f}")
                row["_calc"] = c
            else:
                row.update(hands=0, shares=0, buy_notional="0.00",
                           idle_cash="0.00", explicit_cost="0.00",
                           impact_reserve="0.00", total_cost="0.00")
            ledger.append(row)
        out[book] = ledger
    return ordered, out


ordered, books = simulate(SYNTH_INPUT)
print("== 470 SYNTHETIC same-day multi-candidate simulation (465 code_asc into 455 dual books) ==")
print("SYNTHETIC: all days/codes/names/prices invented for simulation; NOT real candidates, "
      "no signal, no entry, no orders")
print(f"order_rule={ORDER_RULE} (465 frozen: per-day code lexicographic asc, then 455 "
      "dedup>occupied>filled, no queue/swap; A/B same order)")
print("mktcap_order: 未核实 (no PIT mktcap/float-shares data, 465) -> not enabled, not computed")
print(f"input_rows={len(SYNTH_INPUT)} day1_rows=12 (11 unique + 1 duplicate) day2_rows=3; "
      "unique_day1=11 > B empty slots 8 > A empty slots 1")
print("input_order_day1=" + ",".join(r[1] for r in SYNTH_INPUT if r[0] == "SYNTH_DAY_1"))
print("sorted_order_day1=" + ",".join(r[1] for r in ordered if r[0] == "SYNTH_DAY_1"))
print("sorted_order_day2=" + ",".join(r[1] for r in ordered if r[0] == "SYNTH_DAY_2"))

summary = []
for book, cap, nslots in BOOKS:
    rows = books[book]
    print(f"\n-- {book} cap={cap:.2f} slots={nslots} slot={cap/nslots:.2f}")
    for r in rows:
        extra = (f"hands={r['hands']} notional={r['buy_notional']} idle={r['idle_cash']}"
                 f"({r['idle_pct']}%) exposure={r['capital_exposure_pct']}% "
                 f"total={r['total_cost']} total/slot={r['total_per_slot_pct']}% "
                 f"total/notional={r['total_per_notional_pct']}%"
                 if r["status"] == "filled" else "hands=0 cost=0.00")
        print(f"  {r['signal_date']} seq={r['note'].split('day_seq=')[1].split(';')[0]} "
              f"{r['code']} {r['name']} {r['status']} {extra} note={r['note']}")
    f = [r for r in rows if r["status"] == "filled"]
    notional = sum(r["_calc"]["notional"] for r in f)
    idle_total = sum(r["_calc"]["idle"] for r in f) + (nslots - len(f)) * cap / nslots
    total = sum(r["_calc"]["total"] for r in f)
    counts = Counter(r["status"] for r in rows)
    counts1 = Counter(r["status"] for r in rows if r["signal_date"] == "SYNTH_DAY_1")
    counts2 = Counter(r["status"] for r in rows if r["signal_date"] == "SYNTH_DAY_2")
    agg = dict(book=book, filled_codes="+".join(r["code"] for r in f),
               filled=len(f), slots=nslots, notional=notional,
               exposure=notional / cap * 100, idle_total=idle_total,
               idle_pct=idle_total / cap * 100, total=total,
               total_per_book=total / cap * 100,
               total_per_filled_slot=total / (len(f) * cap / nslots) * 100,
               tps_min=min(float(r["total_per_slot_pct"]) for r in f),
               tps_max=max(float(r["total_per_slot_pct"]) for r in f),
               counts=dict(counts), counts_day1=dict(counts1), counts_day2=dict(counts2))
    summary.append(agg)
    print(f"  {book} AGG filled={agg['filled']}/{nslots} codes={agg['filled_codes']} "
          f"notional={notional:.2f} exposure={agg['exposure']:.2f}% "
          f"idle_total={idle_total:.2f}({agg['idle_pct']:.2f}%) total={total:.2f} "
          f"total/book={agg['total_per_book']:.4f}% "
          f"total/filled_slot={agg['total_per_filled_slot']:.4f}% "
          f"total/slot_range={agg['tps_min']:.4f}%-{agg['tps_max']:.4f}% counts={agg['counts']}")
    print(f"  {book} counts_day1={agg['counts_day1']} counts_day2={agg['counts_day2']}")

# attribution recompute check: filled must be exactly the smallest unique codes
day1_unique_sorted = sorted({r[1] for r in SYNTH_INPUT if r[0] == "SYNTH_DAY_1"})
print(f"\nday1_unique_sorted={','.join(day1_unique_sorted)}")
for (book, cap, nslots), agg in zip(BOOKS, summary):
    print(f"{book}: filled==smallest_{nslots}_unique_codes="
          f"{agg['filled_codes'].split('+') == day1_unique_sorted[:nslots]}; "
          f"occupied_day1_codes="
          f"{','.join(r['code'] for r in books[book] if r['signal_date']=='SYNTH_DAY_1' and r['status']=='occupied_skip')}; "
          f"dedup_codes_all="
          f"{','.join(r['signal_date']+':'+r['code'] for r in books[book] if r['status']=='dedup_skip')}")

here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "ledger_synth.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=FIELDS)
    w.writeheader()
    for book, _, _ in BOOKS:
        for r in books[book]:
            w.writerow({k: r[k] for k in FIELDS})
with open(os.path.join(here, "summary_synth.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["book", "filled", "slots", "filled_codes", "notional", "exposure_pct",
                 "idle_total", "idle_pct_book", "total_cost", "total_per_book_pct",
                 "total_per_filled_slot_pct", "total_per_slot_min_pct",
                 "total_per_slot_max_pct", "status_counts", "counts_day1", "counts_day2",
                 "order_rule", "synthetic"])
    for a in summary:
        w.writerow([a["book"], a["filled"], a["slots"], a["filled_codes"],
                    f"{a['notional']:.2f}", f"{a['exposure']:.2f}",
                    f"{a['idle_total']:.2f}", f"{a['idle_pct']:.2f}",
                    f"{a['total']:.2f}", f"{a['total_per_book']:.4f}",
                    f"{a['total_per_filled_slot']:.4f}", f"{a['tps_min']:.4f}",
                    f"{a['tps_max']:.4f}", str(a["counts"]), str(a["counts_day1"]),
                    str(a["counts_day2"]), ORDER_RULE, "1_not_real_candidate"])
print(f"\nWROTE ledger_synth.csv rows={sum(len(v) for v in books.values())} fields={len(FIELDS)}; "
      f"summary_synth.csv rows={len(summary)}")

print("\n== self-tests ==")
# test1: within-day input shuffle invariance (reverse rows inside each day,
# day order kept -> same per-book status seq; 465 sort must erase input order)
shuffled = ([r for r in SYNTH_INPUT if r[0] == "SYNTH_DAY_1"][::-1]
            + [r for r in SYNTH_INPUT if r[0] == "SYNTH_DAY_2"][::-1])
_, books_rev = simulate(shuffled)
key = lambda rows: [(r["signal_date"], r["code"], r["status"]) for r in rows]
print("test1 shuffle_invariance (within-day reversed input, same sorted attribution):",
      "PASS" if all(key(books[b]) == key(books_rev[b]) for b, _, _ in BOOKS) else "FAIL")
# test2: counts day1/day2 per book
exp = {"A_1wan_1slot": ({"filled": 1, "occupied_skip": 10, "dedup_skip": 1},
                        {"dedup_skip": 1, "occupied_skip": 2}),
       "B_10wan_8slot": ({"filled": 8, "occupied_skip": 3, "dedup_skip": 1},
                         {"dedup_skip": 2, "occupied_skip": 1})}
print("test2 status counts (A day1 1/10/1, day2 dedup1/occ2; B day1 8/3/1, day2 dedup2/occ1):",
      "PASS" if all(summary[i]["counts_day1"] == exp[b][0]
                    and summary[i]["counts_day2"] == exp[b][1]
                    for i, (b, _, _) in enumerate(BOOKS)) else "FAIL")
# test3: dedup priority over occupied (duplicate of held code while book full -> dedup, not occupied)
dup = [r for b, _, _ in BOOKS for r in books[b]
       if r["signal_date"] == "SYNTH_DAY_1" and r["code"] == "syn000101"]
print("test3 dedup>occupied (syn000101 rows: filled+dedup in both books):",
      "PASS" if sorted(r["status"] for r in dup) ==
      ["dedup_skip", "dedup_skip", "filled", "filled"] else "FAIL")
# test4: every note carries order_rule + synthetic label; ledger ids unique
allrows = [r for b, _, _ in BOOKS for r in books[b]]
print("test4 note order_rule=code_asc_v465 + synthetic=1 on all rows, ids unique:",
      "PASS" if all(f"order_rule={ORDER_RULE}" in r["note"] and "synthetic=1" in r["note"]
                    for r in allrows)
      and len({r["ledger_id"] for r in allrows}) == len(allrows) else "FAIL")
# test5: cash identity on filled rows
print("test5 cash identity filled rows (notional+buy_fees+idle=slot, tol 0.02):",
      "PASS" if all(abs(float(r["buy_notional"]) + float(r["buy_commission"])
                        + float(r["buy_transfer"]) + float(r["idle_cash"])
                        - float(r["slot_capital"])) <= 0.02
                    for r in allrows if r["status"] == "filled") else "FAIL")
print("closed=0 returns=未核实; synthetic simulation only; mktcap order 未核实/not enabled; "
      "no recommendation")
