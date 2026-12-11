#!/usr/bin/env python3
"""443 62 paper-cost rule: 440 cost components applied to 424 candidates.
Pure arithmetic, no market data load. Paper accounting only, no orders.
Sources (fetched via gh_pat 2026-12-12):
 440: commission 0.025%/side, min 5 yuan/order/side, stamp 0.05% sell,
      transfer 0.001%/side, impact k=1%, ADV62=50,000,000, f=20%/side.
      All fee/ADV values are 440 scenario assumptions, account terms 未核实.
 424: candidates below; entry prices are 2026-12-04 opens for 12-03 signals;
      12-08 rows pending entry, signal close used ONLY as lot-feasibility proxy.
"""
import math

COMM, MINC, STAMP, TRANS = 0.00025, 5.0, 0.0005, 0.00001
K, ADV, F = 0.01, 50_000_000, 0.20
CANDS = [  # signal, code, name, price, price_kind
    ("2026-12-03", "sz001234", "泰慕士", 20.23, "entry_open_2026-12-04"),
    ("2026-12-03", "sz002999", "天禾股份", 5.34, "entry_open_2026-12-04"),
    ("2026-12-08", "sz001234", "泰慕士", 19.96, "signal_close_proxy_pending_entry"),
    ("2026-12-08", "sz002999", "天禾股份", 5.24, "signal_close_proxy_pending_entry"),
]

def buy_fee(notional, exempt):
    comm = notional * COMM if exempt else max(MINC, notional * COMM)
    return comm, notional * TRANS

def max_hands(slot, price, exempt):
    h = int(slot // (100 * price))
    while h > 0:
        n = h * 100 * price
        c, t = buy_fee(n, exempt)
        if n + c + t <= slot + 1e-9:
            return h
        h -= 1
    return 0

print("== 443 assumptions (440, 未核实账户条款) ==")
print(f"commission={COMM*100:.4f}%/side min={MINC:.2f}yuan/order/side stamp_sell={STAMP*100:.4f}% transfer={TRANS*100:.4f}%/side")
print(f"impact k={K*100:.2f}% ADV62={ADV} f={F:.0%}/side formula= k*sqrt(notional/(f*ADV)) per side")
print("sell_notional_assumed=buy_notional (price unchanged; cost-rate isolation only)")
print("hands=max whole lots s.t. notional+buy_commission+buy_transfer <= slot")
print()
print("== 424 candidates x 62 eight-slot (slot=capital/8) ==")
for cap in (10000, 100000):
    slot = cap / 8
    print(f"-- capital={cap} slot={slot:.2f} max_price_for_1_lot~{slot/100:.2f} --")
    for sig, code, name, price, kind in CANDS:
        for exempt in (False, True):
            h = max_hands(slot, price, exempt)
            tag = "免五" if exempt else "不免五"
            if h == 0:
                print(f"{sig} {code} {name} price={price:.2f}({kind}) {tag}: hands=0 INFEASIBLE_lot "
                      f"one_lot={100*price:.2f} slot={slot:.2f} idle={slot:.2f}(100.00% slot) cost=0.00")
                continue
            n = h * 100 * price
            bc, bt = buy_fee(n, exempt)
            sc = n * COMM if exempt else max(MINC, n * COMM)
            st, strans = n * STAMP, n * TRANS
            explicit = bc + bt + sc + st + strans
            impact_side = K * math.sqrt(n / (F * ADV))
            impact_yuan = 2 * impact_side * n
            total = explicit + impact_yuan
            print(f"{sig} {code} {name} price={price:.2f}({kind}) {tag}: hands={h} shares={h*100} "
                  f"notional={n:.2f} use_slot={n/slot*100:.2f}% idle={slot-n-bc-bt:.2f} "
                  f"buy_comm={bc:.2f} sell_comm={sc:.2f} stamp={st:.2f} transfer_rt={bt+strans:.2f} "
                  f"explicit={explicit:.2f} explicit/slot={explicit/slot*100:.4f}% explicit/notional={explicit/n*100:.4f}% "
                  f"impact_rt={impact_yuan:.2f}({impact_yuan/n*100:.4f}% notional) "
                  f"total={total:.2f} total/slot={total/slot*100:.4f}% total/notional={total/n*100:.4f}%")
    print()

print("== supplementary: single-ticket whole-capital (NOT 62 eight-slot; feasibility contrast only) ==")
for cap in (10000, 100000):
    for sig, code, name, price, kind in CANDS[:2]:
        for exempt in (False, True):
            h = max_hands(cap, price, exempt)
            n = h * 100 * price
            bc, bt = buy_fee(n, exempt)
            sc = n * COMM if exempt else max(MINC, n * COMM)
            explicit = bc + bt + sc + n * STAMP + n * TRANS
            tag = "免五" if exempt else "不免五"
            print(f"cap={cap} {code} {name} price={price:.2f} {tag}: hands={h} notional={n:.2f} "
                  f"use={n/cap*100:.2f}% explicit={explicit:.2f} explicit/cap={explicit/cap*100:.4f}%")
    print()

print("== flat-tier comparison (440 central, eight-slot) ==")
print("62/10000 central_total=0.8744% explicit=0.8520% ; 62/100000 central_total=0.2027% explicit=0.1320%")
print("tiers: 0.25% / 0.5% / 1% are comparison only; paper ledger books itemised yuan, not flat tier")
print("closed_trades_424=0 returns=未核实")
