#!/usr/bin/env python3
"""HELPER 285: transaction-cost realism for 50k / 200k CNY single-stock.

ALL rates below are EXPLICIT ASSUMPTIONS for sensitivity analysis.
They are NOT verified current statutory/broker rates (未核实).
Do not cite them as current rates. Verify against broker statement /
exchange & tax notices before any real-money use (paper only here).

Assumed baseline:
  stamp duty: 0.05% on SELL only (assumption, 未核实)
  commission: 0.025% (万2.5) each side, minimum 5 CNY per order (assumption, 未核实)
  transfer fee: 0.001% (万0.1) each side, no minimum assumed (assumption, 未核实)
Excluded: slippage / spread / market impact / lot rounding (discussed separately).
"""
from math import prod

STAMP = 0.0005          # sell only, assumption
COMM = 0.00025          # each side, assumption
COMM_MIN = 5.0          # CNY per order, assumption
TRANSFER = 0.00001      # each side, assumption
BACKTEST_RT = 0.005     # 0.5% round-trip cost used in prior backtests (context)


def leg(amount, side, comm=COMM, comm_min=COMM_MIN, stamp=STAMP, transfer=TRANSFER):
    c = max(amount * comm, comm_min)
    s = amount * stamp if side == "sell" else 0.0
    t = amount * transfer
    return c, s, t, c + s + t


def roundtrip(amount, gain=0.0, **kw):
    """Buy `amount` CNY of stock (fees on top), sell after `gain` price move.
    Returns dict. Cost% quoted on buy amount."""
    bc, bs, bt, btot = leg(amount, "buy", **kw)
    sell_amt = amount * (1 + gain)
    sc, ss, st, stot = leg(sell_amt, "sell", **kw)
    total = btot + stot
    return dict(buy_fee=btot, sell_fee=stot, total=total,
                pct=total / amount * 100,
                buy_comm=bc, sell_comm=sc, stamp=ss,
                min_binds_buy=bc > amount * kw.get("comm", COMM) + 1e-9)


def main():
    print("=== HELPER 285 cost realism (ALL rates = assumptions, 未核实) ===")
    print(f"stamp sell {STAMP*100:.3f}% | comm {COMM*100:.3f}%/side min {COMM_MIN:.0f} CNY "
          f"| transfer {TRANSFER*100:.3f}%/side | slippage excluded")
    print(f"min-commission binds below order size = {COMM_MIN/COMM:,.0f} CNY "
          f"(at assumed {COMM*100:.3f}%)")

    print("\n--- Table 1: single full-position round trip, flat price (gain=0) ---")
    print(f"{'capital':>9} {'buy_fee':>9} {'sell_fee':>9} {'stamp':>8} {'total_CNY':>10} {'total_%':>8} {'min_binds':>9}")
    for cap in (5_000, 10_000, 20_000, 50_000, 200_000):
        r = roundtrip(cap)
        print(f"{cap:>9,} {r['buy_fee']:>9.2f} {r['sell_fee']:>9.2f} {r['stamp']:>8.2f} "
              f"{r['total']:>10.2f} {r['pct']:>8.4f} {str(r['min_binds_buy']):>9}")

    print("\n--- Table 2: splitting 50k / 200k into equal orders (min-commission bite) ---")
    print(f"{'capital':>9} {'orders':>7} {'per_order':>10} {'total_CNY':>10} {'total_%':>8} {'extra_vs_1':>11}")
    for cap in (50_000, 200_000):
        base = roundtrip(cap)["total"]
        for n in (1, 2, 5, 10, 20):
            tot = n * roundtrip(cap / n)["total"]
            print(f"{cap:>9,} {n:>7} {cap/n:>10,.0f} {tot:>10.2f} {tot/cap*100:>8.4f} {tot-base:>+11.2f}")

    print("\n--- Table 3: break-even price gain needed (fees only) ---")
    # solve approx: gain s.t. sell proceeds net = buy amount + buy fee
    for cap in (50_000, 200_000):
        r = roundtrip(cap)
        # net sell = A(1+g) - comm_sell - stamp - transfer; comm_sell ~ max(...)
        lo, hi = 0.0, 0.05
        for _ in range(80):
            g = (lo + hi) / 2
            sell_amt = cap * (1 + g)
            net = sell_amt - leg(sell_amt, "sell")[3]
            if net < cap + r["buy_fee"]:
                lo = g
            else:
                hi = g
        print(f"capital {cap:,}: breakeven gain = {hi*100:.4f}%  "
              f"(flat round-trip fee {r['total']:.2f} CNY = {r['pct']:.4f}%)")

    print("\n--- Table 4: annual drag by round trips/year (compounded, flat prices) ---")
    print(f"{'rt/year':>8} {'50k_drag_%':>11} {'50k_CNY':>10} {'200k_drag_%':>12} {'200k_CNY':>10} {'0.5%_assumed_%':>15}")
    for n in (6, 12, 26, 52, 104, 250):
        row = []
        for cap in (50_000, 200_000):
            p = roundtrip(cap)["pct"] / 100
            drag = 1 - (1 - p) ** n
            row.append((drag * 100, drag * cap))
        drag_bt = (1 - (1 - BACKTEST_RT) ** n) * 100
        print(f"{n:>8} {row[0][0]:>11.3f} {row[0][1]:>10.0f} {row[1][0]:>12.3f} {row[1][1]:>10.0f} {drag_bt:>15.3f}")

    print("\n--- Table 5: sensitivity of flat round-trip % (50k / 200k) ---")
    scenarios = [
        ("baseline 万2.5 min5 stamp0.05%", {}),
        ("comm 万1 min5", dict(comm=0.0001)),
        ("comm 万5 min5", dict(comm=0.0005)),
        ("comm 万2.5 min0", dict(comm_min=0.0)),
        ("comm 万2.5 min10", dict(comm_min=10.0)),
        ("stamp 0% (assumed)", dict(stamp=0.0)),
        ("stamp 0.10% (assumed)", dict(stamp=0.001)),
        ("worst: 万5 min10 stamp0.10%", dict(comm=0.0005, comm_min=10.0, stamp=0.001)),
    ]
    for name, kw in scenarios:
        a, b = roundtrip(50_000, **kw), roundtrip(200_000, **kw)
        print(f"{name:<34} 50k {a['total']:>8.2f} CNY {a['pct']:.4f}% | "
              f"200k {b['total']:>8.2f} CNY {b['pct']:.4f}%")

    print("\n--- Table 6: vs 0.5% backtest round-trip assumption ---")
    for cap in (50_000, 200_000):
        r = roundtrip(cap)
        print(f"capital {cap:,}: assumed fees {r['pct']:.4f}% vs backtest 0.5000% "
              f"-> buffer {0.5 - r['pct']:.4f}pp for slippage/spread/impact "
              f"({BACKTEST_RT*100/r['pct']:.2f}x the assumed fees)")

    print("\n--- Table 7: 100-share lot rounding residual cash (illustrative prices) ---")
    for cap in (50_000, 200_000):
        for price in (3.0, 10.0, 30.0, 100.0):
            shares = int(cap // (price * 100)) * 100
            used = shares * price
            print(f"capital {cap:>7,} price {price:>6.0f}: {shares:>7,} sh, used {used:>10,.0f}, "
                  f"residual {cap-used:>8,.0f} ({(cap-used)/cap*100:.2f}% idle)")

    print("\nNOTE: all rates assumptions, 未核实; slippage excluded and likely "
          "dominates fees for illiquid cold stocks. Paper only.")


if __name__ == "__main__":
    main()
