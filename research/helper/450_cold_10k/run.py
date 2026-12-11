#!/usr/bin/env python3
"""450 62 one-wan structure alternatives: 1/2/4 slots vs 8-slot (10k & 100k).

Pure arithmetic under 443 rules; paper accounting only, no orders.
443 rules (440 assumptions, account terms 未核实):
  commission 0.025%/side, min 5 yuan/order/side (default 不免五; 免五 sensitivity),
  stamp 0.05% sell, transfer 0.001%/side,
  impact reserve k=1%, ADV=50,000,000, f=20%/side, per-side k*sqrt(n/(f*ADV)).
  hands = max whole lots s.t. notional+buy_commission+buy_transfer <= slot;
  slots do not borrow/merge; unfilled_lot cash stays idle in slot.
424 candidates/prices as in 443: 12-03 rows use 2026-12-04 entry opens
(real prices); 12-08 rows pending entry, signal close ONLY as lot proxy.
Sell notional assumed = buy notional (cost-rate isolation only).
Scope: cost / whole-lot feasibility ONLY. Fewer slots = more concentration;
this script makes no diversification or strategy recommendation.
"""
import math

COMM, MINC, STAMP, TRANS = 0.00025, 5.0, 0.0005, 0.00001
K, ADV, F = 0.01, 50_000_000, 0.20
CANDS = [
    ("2026-12-03", "sz001234", "泰慕士", 20.23, "entry_open_2026-12-04"),
    ("2026-12-03", "sz002999", "天禾股份", 5.34, "entry_open_2026-12-04"),
    ("2026-12-08", "sz001234", "泰慕士", 19.96, "signal_close_proxy_pending_entry"),
    ("2026-12-08", "sz002999", "天禾股份", 5.24, "signal_close_proxy_pending_entry"),
]
STRUCTS = [(10000, 1), (10000, 2), (10000, 4), (10000, 8), (100000, 8)]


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


def calc(slot, price, exempt):
    h = max_hands(slot, price, exempt)
    if h == 0:
        return dict(hands=0)
    n = h * 100 * price
    bc, bt = buy_fee(n, exempt)
    sc = n * COMM if exempt else max(MINC, n * COMM)
    explicit = bc + bt + sc + n * STAMP + n * TRANS
    impact = 2 * K * math.sqrt(n / (F * ADV)) * n
    return dict(hands=h, notional=n, idle=slot - n - bc - bt,
                bc=bc, sc=sc, explicit=explicit, impact=impact,
                total=explicit + impact)


print("== 450 assumptions (443 rules; 440 fee/ADV assumptions, account terms 未核实) ==")
print(f"commission={COMM*100:.4f}%/side min={MINC:.2f}yuan/order/side stamp_sell={STAMP*100:.4f}% transfer={TRANS*100:.4f}%/side")
print(f"impact k={K*100:.2f}% ADV={ADV} f={F:.0%}/side formula=k*sqrt(notional/(f*ADV)) per side")
print("sell_notional_assumed=buy_notional; hands=max whole lots s.t. notional+buy_comm+buy_transfer<=slot")
print(f"min_commission_binds_below_notional={MINC/COMM:.0f} yuan/side (all 10k slots and 100k/8 slot=12500 bind; 免五 removes it)")
print()

print("== structure thresholds (arithmetic, price-independent) ==")
for cap, slots in STRUCTS:
    slot = cap / slots
    # fully-utilised floor: notional=slot, min commission both sides
    floor_explicit = 2 * MINC + slot * (STAMP + 2 * TRANS)
    floor_exempt = slot * (2 * COMM + STAMP + 2 * TRANS)
    print(f"cap={cap} slots={slots} slot={slot:.2f} max_price_1lot~{slot/100:.2f} "
          f"floor_explicit/slot_不免五={floor_explicit/slot*100:.4f}% floor_explicit/slot_免五={floor_exempt/slot*100:.4f}% "
          f"min_comm_roundtrip/slot={2*MINC/slot*100:.4f}%")
print()

print("== 424 candidates x structures (default 不免五 first, 免五 sensitivity) ==")
for cap, slots in STRUCTS:
    slot = cap / slots
    print(f"-- capital={cap} slots={slots} slot={slot:.2f} --")
    for sig, code, name, price, kind in CANDS:
        for exempt in (False, True):
            tag = "免五" if exempt else "不免五"
            r = calc(slot, price, exempt)
            if r["hands"] == 0:
                print(f"{sig} {code} {name} price={price:.2f}({kind}) {tag}: hands=0 INFEASIBLE_lot "
                      f"one_lot={100*price:.2f} slot={slot:.2f} idle={slot:.2f}(100.00% slot) cost=0.00")
                continue
            n = r["notional"]
            print(f"{sig} {code} {name} price={price:.2f}({kind}) {tag}: hands={r['hands']} shares={r['hands']*100} "
                  f"notional={n:.2f} use_slot={n/slot*100:.2f}% idle={r['idle']:.2f}({r['idle']/slot*100:.2f}% slot) "
                  f"buy_comm={r['bc']:.2f} sell_comm={r['sc']:.2f} "
                  f"explicit={r['explicit']:.2f} explicit/slot={r['explicit']/slot*100:.4f}% explicit/notional={r['explicit']/n*100:.4f}% "
                  f"impact_rt={r['impact']:.2f}({r['impact']/n*100:.4f}% notional) "
                  f"total={r['total']:.2f} total/slot={r['total']/slot*100:.4f}% total/notional={r['total']/n*100:.4f}%")
    print()

print("== summary: 2026-12-03 real entry prices only, 不免五 (443 default ledger) ==")
print("struct | candidate | hands | use_slot% | idle% | explicit/slot% | total/slot% | total/notional% | vs 100k/8 total/slot(pp)")
base = {}
for sig, code, name, price, kind in CANDS[:2]:
    r = calc(100000 / 8, price, False)
    base[code] = r["total"] / (100000 / 8) * 100
for cap, slots in STRUCTS:
    slot = cap / slots
    for sig, code, name, price, kind in CANDS[:2]:
        r = calc(slot, price, False)
        if r["hands"] == 0:
            print(f"{cap}/{slots}slot | {name} {price:.2f} | 0 INFEASIBLE | 0.00 | 100.00 | - | - | - | -")
        else:
            print(f"{cap}/{slots}slot | {name} {price:.2f} | {r['hands']} | {r['notional']/slot*100:.2f} | "
                  f"{r['idle']/slot*100:.2f} | {r['explicit']/slot*100:.4f} | {r['total']/slot*100:.4f} | "
                  f"{r['total']/r['notional']*100:.4f} | {r['total']/slot*100-base[code]:+.4f}")
print()

print("== flat-tier read-across (total/slot, 不免五, 12-03 prices; tiers are comparison only) ==")
for cap, slots in STRUCTS:
    slot = cap / slots
    cells = []
    for sig, code, name, price, kind in CANDS[:2]:
        r = calc(slot, price, False)
        cells.append(f"{name}={'INFEASIBLE' if r['hands']==0 else format(r['total']/slot*100,'.4f')+'%'}")
    print(f"{cap}/{slots}slot slot={slot:.2f}: " + " ".join(cells) + " | tiers 0.25%/0.5%/1%")
print("closed_trades_424=0 returns=未核实; concentration/diversification effect=未核实 (not tested here)")
