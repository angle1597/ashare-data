#!/usr/bin/env python3
"""461: 62 first-batch candidates (424) replayed chronologically on dual books (455 rules).
A=10000x1slot, B=100000x8slot. Order within a signal day = 424 candidates_20d.csv order
(no ranking rule in 424; reverse-order sensitivity for book A reported separately).
Paper bookkeeping only; closed=0, returns 未核实, no structure recommendation.
"""
import csv, math, os

# 455/443 fee rules (440 assumptions, account terms 未核实)
COMM, MINC, STAMP, TRANS = 0.00025, 5.00, 0.0005, 0.00001
K, ADV, F = 0.01, 50_000_000, 0.20
r2 = lambda x: round(x + 1e-9, 2)

HEADER = ("ledger_id,book,signal_date,code,name,status,entry_date,entry_price,price_kind,"
 "exit_date_plan,exit_price,book_capital,slots_total,slots_filled,slot_capital,hands,shares,"
 "buy_notional,buy_commission,buy_transfer,idle_cash,use_slot_pct,idle_pct,capital_exposure_pct,"
 "sell_notional,sell_commission,stamp_tax,sell_transfer,explicit_cost,impact_reserve,total_cost,"
 "total_per_slot_pct,total_per_notional_pct,explicit_exempt_sens,stock_return_pct,"
 "nav_return_cash_pct,nav_return_econ_pct,cash_drag_pp,fee_terms_verified,note").split(",")

# 424 candidates in listed order: (signal_date, code, name, price, price_kind, entry_date)
SIGNALS = [
    ("2026-12-03", "sz001234", "泰慕士", 20.23, "entry_open_2026-12-04", "2026-12-04"),
    ("2026-12-03", "sz002999", "天禾股份", 5.34, "entry_open_2026-12-04", "2026-12-04"),
    ("2026-12-08", "sz001234", "泰慕士", 19.96, "signal_close_proxy_pending_entry", ""),
    ("2026-12-08", "sz002999", "天禾股份", 5.24, "signal_close_proxy_pending_entry", ""),
]
BOOKS = [("A_1wan_1slot", 10000.00, 1), ("B_10wan_8slot", 100000.00, 8)]

def fill(book, cap, nslots, sig, slots_filled):
    sd, code, name, price, kind, ed = sig
    slot = cap / nslots
    hands = 0
    while True:
        n = (hands + 1) * 100 * price
        if n + max(MINC, n * COMM) + n * TRANS <= slot + 1e-9:
            hands += 1
        else:
            break
    notional = r2(hands * 100 * price)
    # 455/443 rounding: totals rounded from unrounded components (component display r2 may differ 0.01)
    bc_r, bt_r = max(MINC, notional * COMM), notional * TRANS
    bc, bt = r2(bc_r), r2(bt_r)
    idle = r2(slot - notional - bc_r - bt_r)
    sc_r, stamp_r, st_r = bc_r, notional * STAMP, bt_r  # sell assumed = buy notional (443)
    sc, stamp, st = r2(sc_r), r2(stamp_r), r2(st_r)
    explicit = r2(bc_r + bt_r + sc_r + stamp_r + st_r)
    impact = r2(2 * K * math.sqrt(notional / (F * ADV)) * notional)
    total = r2(explicit + impact)
    exempt = r2(notional * COMM * 2 + stamp_r + bt_r + st_r)
    return dict(ledger_id=f"{book}_{sd}_{code}", book=book, signal_date=sd, code=code, name=name,
        status="filled", entry_date=ed, entry_price=f"{price:.2f}", price_kind=kind,
        exit_date_plan="", exit_price="", book_capital=f"{cap:.2f}", slots_total=nslots,
        slots_filled=slots_filled, slot_capital=f"{slot:.2f}", hands=hands, shares=hands * 100,
        buy_notional=f"{notional:.2f}", buy_commission=f"{bc:.2f}", buy_transfer=f"{bt:.2f}",
        idle_cash=f"{idle:.2f}", use_slot_pct=f"{notional/slot*100:.2f}",
        idle_pct=f"{idle/slot*100:.2f}", capital_exposure_pct=f"{notional/cap*100:.2f}",
        sell_notional=f"{notional:.2f}", sell_commission=f"{sc:.2f}", stamp_tax=f"{stamp:.2f}",
        sell_transfer=f"{st:.2f}", explicit_cost=f"{explicit:.2f}", impact_reserve=f"{impact:.2f}",
        total_cost=f"{total:.2f}", total_per_slot_pct=f"{total/slot*100:.4f}",
        total_per_notional_pct=f"{total/notional*100:.4f}", explicit_exempt_sens=f"{exempt:.2f}",
        stock_return_pct="", nav_return_cash_pct="", nav_return_econ_pct="", cash_drag_pp="",
        fee_terms_verified="no", note="sell_assumed=buy_notional(成本隔离,443);exit=entry+10交易日收盘,日期未核实")

def skip(book, cap, nslots, sig, status, slots_filled, note):
    sd, code, name, price, kind, ed = sig
    row = {h: "" for h in HEADER}
    row.update(ledger_id=f"{book}_{sd}_{code}", book=book, signal_date=sd, code=code, name=name,
        status=status, entry_price=f"{price:.2f}", price_kind=kind,
        book_capital=f"{cap:.2f}", slots_total=nslots, slots_filled=slots_filled,
        slot_capital=f"{cap/nslots:.2f}", hands=0, shares=0, buy_notional="0.00",
        buy_commission="0.00", buy_transfer="0.00", use_slot_pct="0.00",
        capital_exposure_pct="0.00", sell_notional="0.00", sell_commission="0.00",
        stamp_tax="0.00", sell_transfer="0.00", explicit_cost="0.00", impact_reserve="0.00",
        total_cost="0.00", total_per_slot_pct="0.0000", fee_terms_verified="no", note=note)
    return row  # idle_cash/idle_pct left blank: slot already committed, non-additive

def replay(order):
    """order: indices into SIGNALS processing order within each day (chronological by day)."""
    rows, state = [], {}
    for book, cap, nslots in BOOKS:
        held, filled = set(), 0  # holding period entry+10d: nothing exits within 12-03..12-08 window
        for i in order:
            sig = SIGNALS[i]
            if sig[1] in held:
                rows.append(skip(book, cap, nslots, sig, "dedup_skip", filled,
                                 "已持同股重复入列,不重复买(455);入场价未核实亦不影响本行"))
            elif filled >= nslots:
                rows.append(skip(book, cap, nslots, sig, "occupied_skip", filled,
                                 "槽位占用至离场,不排队不换仓(455)"))
            else:
                filled += 1; held.add(sig[1])
                rows.append(fill(book, cap, nslots, sig, filled))
        state[book] = (held, filled)
    return rows, state

def agg(rows, book, cap, nslots):
    f = [r for r in rows if r["book"] == book and r["status"] == "filled"]
    notional = sum(float(r["buy_notional"]) for r in f)
    idle_filled = sum(float(r["idle_cash"]) for r in f)
    buy_fees = sum(float(r["buy_commission"]) + float(r["buy_transfer"]) for r in f)
    total = sum(float(r["total_cost"]) for r in f)
    explicit = sum(float(r["explicit_cost"]) for r in f)
    impact = sum(float(r["impact_reserve"]) for r in f)
    unfilled_cash = (nslots - len(f)) * cap / nslots
    idle_total = idle_filled + unfilled_cash
    print(f"{book}: filled={len(f)}/{nslots}slots notional={notional:.2f} "
          f"exposure={notional/cap*100:.2f}% idle_in_filled={idle_filled:.2f} "
          f"unfilled_slot_cash={unfilled_cash:.2f} idle_total={idle_total:.2f}({idle_total/cap*100:.2f}%) "
          f"buy_fees={buy_fees:.2f} check_notional+buy_fees+idle_total={notional+buy_fees+idle_total:.2f}")
    print(f"  reserved_cost explicit={explicit:.2f} impact={impact:.2f} total={total:.2f} "
          f"total/book={total/cap*100:.4f}% total/filled_slot_capital={total/(len(f)*cap/nslots)*100:.4f}% "
          f"total/notional={total/notional*100:.4f}% (sell assumed=buy,443)")
    for ret in (0.10, 0.50, -0.10):
        nav_book = (notional * ret - total) / cap * 100
        nav_filled = (notional * ret - total) / (len(f) * cap / nslots) * 100
        print(f"  scenario stock{ret*100:+.0f}%: book_nav_econ={nav_book:+.2f}% "
              f"filled_slot_nav_econ={nav_filled:+.2f}% drag_vs_stock_filled={ret*100-nav_filled:.2f}pp "
              f"drag_vs_stock_book={ret*100-nav_book:.2f}pp (hypothetical, NOT forecast)")
    return f

print("== 461 dual-book replay of 424 first batch (455 rules; fees/ADV 440 assumptions 未核实) ==")
print("424: signal_days=20 2026-11-11..2026-12-08 gate_open=4/20 listed=4rows/2syms closed=0")
print("order within day = 424 candidates_20d.csv order (泰慕士 before 天禾股份); 424 has no ranking rule")
print("holding: entry 2026-12-04 +10 trading days; 12-08 signal is inside holding window, no exit yet")
rows, state = replay([0, 1, 2, 3])
for r in rows:
    extra = (f"hands={r['hands']} notional={r['buy_notional']} idle={r['idle_cash']}({r['idle_pct']}%) "
             f"exposure={r['capital_exposure_pct']}% total={r['total_cost']} "
             f"total/slot={r['total_per_slot_pct']}% total/notional={r['total_per_notional_pct']}%"
             if r["status"] == "filled" else f"hands=0 cost=0.00 note={r['note']}")
    print(f"{r['book']} {r['signal_date']} {r['code']} {r['name']} status={r['status']} "
          f"price={r['entry_price']}({r['price_kind']}) slots_filled={r['slots_filled']} {extra}")
print("\n== book aggregates after replay (as of 2026-12-08 signal, pre-exit) ==")
fa = agg(rows, *BOOKS[0]); fb = agg(rows, *BOOKS[1])
from collections import Counter
print("status_counts:", dict(Counter((r["book"], r["status"]) for r in rows)))

print("\n== sensitivity: book A reverse order within day (天禾股份 first) - order is NOT in 424 ==")
rows_rev, _ = replay([1, 0, 3, 2])
for r in rows_rev:
    if r["book"].startswith("A_"):
        print(f"A_rev {r['signal_date']} {r['name']} status={r['status']} hands={r['hands']} "
              f"idle_pct={r['idle_pct'] or '-'} total/slot={r['total_per_slot_pct']}%")
agg(rows_rev, *BOOKS[0])

# write csv (main order only)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dual_replay.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=HEADER); w.writeheader(); w.writerows(rows)
print(f"\nWROTE dual_replay.csv rows={len(rows)} fields={len(HEADER)}")

print("\n== self-tests ==")
# test1: filled rows reproduce 455 published cells
exp = {("A_1wan_1slot", "sz001234"): (4, "19.03", "0.1881"),
       ("B_10wan_8slot", "sz001234"): (6, "2.86", "0.1982"),
       ("B_10wan_8slot", "sz002999"): (23, "1.70", "0.2000")}
ok = all(any(r["book"] == b and r["code"] == c and r["status"] == "filled" and r["hands"] == h
             and r["idle_pct"] == ip and r["total_per_slot_pct"] == tp for r in rows)
         for (b, c), (h, ip, tp) in exp.items())
print("test1 reproduce_455_filled_cells:", "PASS" if ok else "FAIL")
# test2: invariants on filled rows + book cash identity
ok2 = all(abs(float(r["buy_notional"]) + float(r["buy_commission"]) + float(r["buy_transfer"])
              + float(r["idle_cash"]) - float(r["slot_capital"])) <= 0.02
          and abs(float(r["explicit_cost"]) + float(r["impact_reserve"])
                  - float(r["total_cost"])) <= 0.02
          for r in rows if r["status"] == "filled")
print("test2 ledger_invariants_filled:", "PASS" if ok2 else "FAIL")
# test3: status logic counts
c = Counter((r["book"], r["status"]) for r in rows)
ok3 = (c[("A_1wan_1slot", "filled")] == 1 and c[("A_1wan_1slot", "occupied_skip")] == 2
       and c[("A_1wan_1slot", "dedup_skip")] == 1 and c[("B_10wan_8slot", "filled")] == 2
       and c[("B_10wan_8slot", "dedup_skip")] == 2)
print("test3 status_counts A=1filled/2occupied/1dedup B=2filled/2dedup:", "PASS" if ok3 else "FAIL")
# test4: csv header == 455 template header (if present), ids unique
tmpl = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-20261212-0707/"
                          "455_cold_1slot_ledger/ledger_template.csv")
if os.path.exists(tmpl):
    with open(tmpl) as fh:
        ok4 = next(csv.reader(fh)) == HEADER
    print("test4 header_matches_455_template_40fields:", "PASS" if ok4 else "FAIL")
else:
    print("test4 header_matches_455_template: SKIP (template not found, 未核实)")
print("test5 ids_unique:", "PASS" if len({r['ledger_id'] for r in rows}) == len(rows) else "FAIL")
print("closed=0 returns=未核实; 12-08 entry prices 未核实 but both rows are skips in both books,")
print("so replay bookkeeping does not depend on them; no structure recommendation")
