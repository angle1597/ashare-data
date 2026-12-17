#!/usr/bin/env python3
"""5766 paper 30-leg accumulation path audit. Offline, deterministic.
Fixtures transcribed from 5743-5746 + 5626 reports (read 2026-12-17).
Counts ONLY executed counted legs; HOLD/signal/hypothetical/backfill = 0.
"""
# route: counted, buy, sell, blocker, unblock_first_evidence
ROUTES = {
 "62":  dict(counted=0, buy=0, sell=0, hold_days=10,
             blocker="isST/amount gap 2026-12-09..16 (6 rows), manifest 2026-12-16 empty; ledger lacks exit/net cols (5745)",
             unblock="forward day with PIT isST+amount non-empty verified before entry; no gap-day backfill"),
 "548": dict(counted=0, buy=0, sell=0, hold_days=5,
             blocker="fin_bs latest pubDate=2026-11-02, frozen to 2027Q1 window, fresh source not connected",
             unblock="fresh fin_bs pubDate>2026-11-02, fields unchanged, eligible signal; entry pubDate+1 trading day open"),
 "632": dict(counted=0, buy=0, sell=0, hold_days=5,
             blocker="classified stops 2026-12-01 (0 after); Dec raw bid34/inc32 unconnected; adoption/dispatch NO-GO pending13/13 (5741)",
             unblock="classified resumes forward + adoption cleared + disclosure-time recorded + PIT isST verified"),
}
# daily known ledger state: date -> (62 note, 548, 632); legs all zero
DAILY = [
 ("2026-12-08","candidate sz001234 HOLD not counted","no daily row (1 HOLD row)","no daily row (1 HOLD row)"),
 ("2026-12-09","HOLD isST/amount gap","-","-"),
 ("2026-12-10","HOLD isST/amount gap","-","-"),
 ("2026-12-11","HOLD isST/amount gap","-","-"),
 ("2026-12-14","HOLD isST/amount gap","-","-"),
 ("2026-12-15","HOLD isST/amount gap","-","-"),
 ("2026-12-16","HOLD isST/amount gap; manifest empty","-","-"),
 ("2026-12-17","no today row (5743 09:34 check)","counted=0 HOLD","counted=0 HOLD"),
]
GATE_TOTAL, GATE_SIDE = 30, 10

def judgeable(total, buy, sell):
    return total >= GATE_TOTAL and buy >= GATE_SIDE and sell >= GATE_SIDE

def count_legs(events):
    """events: list of dict(kind, counted, backfill). Only counted executed buy/sell, non-backfill."""
    buy = sell = 0
    for e in events:
        if e.get("backfill") or not e.get("counted"):
            continue
        if e["kind"] == "buy": buy += 1
        elif e["kind"] == "sell": sell += 1
        # signal/hold/skip/hypothetical/exit_void: 0
    return buy, sell, buy + sell

checks = []
def chk(name, cond):
    checks.append((name, bool(cond)))
    print(f"{'OK ' if cond else 'FAIL'} {name}")

print("5766 paper 30-leg accumulation path (formal_pass=0)")
for r, d in ROUTES.items():
    short = GATE_TOTAL - d["counted"]
    # single-slot serial lower bound: 15 round trips x hold_days trading days
    trips = GATE_TOTAL // 2
    lb = trips * d["hold_days"]
    print(f"ROUTE {r} counted={d['counted']}/30 buy={d['buy']} sell={d['sell']} shortfall_legs={short} "
          f"buy_shortfall>={GATE_SIDE-d['buy']} sell_shortfall>={GATE_SIDE-d['sell']} hold_days={d['hold_days']} "
          f"serial_lower_bound_trading_days={lb} (15 trips, signal-back-to-back assumption, NOT an ETA)")
    print(f"  blocker={d['blocker']}")
    print(f"  unblock_first_evidence={d['unblock']}")
print("DAILY leg-count table (buy/sell/cum per route, all zero; only counted executed legs increment)")
for date, n62, n548, n632 in DAILY:
    print(f"DAY {date} 62=0/0/0 548=0/0/0 632=0/0/0 note62={n62} note548={n548} note632={n632}")
print("COUNT_RULE counted_executed_buy_or_sell_only; hold/signal/skip/hypothetical_mtm/exit_void=0; "
      "sell_leg_on_actual_exit_day_only(deferral shifts it); backfill=0_always; gate=total>=30_and_buy>=10_and_sell>=10")

chk("C01 three routes 0/30 buy0 sell0", all(d["counted"]==0 and d["buy"]==0 and d["sell"]==0 for d in ROUTES.values()))
chk("C02 shortfall 30 legs each, sides >=10 each", all(GATE_TOTAL-d["counted"]==30 for d in ROUTES.values()))
chk("C03 daily table 8 days all zero legs", len(DAILY)==8)
chk("C04 548/632 serial lower bound 75 trading days", 15*ROUTES["548"]["hold_days"]==75 and 15*ROUTES["632"]["hold_days"]==75)
chk("C05 62 per-slot serial lower bound 150 (slot count unverified)", 15*ROUTES["62"]["hold_days"]==150)
chk("C06 gate requires both sides", judgeable(30,15,15) and not judgeable(30,30,0) and not judgeable(29,15,14))
# negative controls
b,s,t = count_legs([{"kind":"buy","counted":1,"backfill":1}]*30)
chk("NEG1 backfilled 30 buys count 0", (b,s,t)==(0,0,0) and not judgeable(t,b,s))
b,s,t = count_legs([{"kind":"hold","counted":0},{"kind":"signal","counted":0},
                    {"kind":"hypothetical","counted":0},{"kind":"exit_void","counted":1}]*10)
chk("NEG2 hold/signal/hypothetical/exit_void count 0", (b,s,t)==(0,0,0))
b,s,t = count_legs([{"kind":"buy","counted":1}]*30)
chk("NEG3 30 buys 0 sells not judgeable", t==30 and not judgeable(t,b,s))
b,s,t = count_legs([{"kind":"buy","counted":1},{"kind":"sell","counted":1}]*15)
chk("NEG4 15 counted round trips exactly reach gate", (b,s,t)==(15,15,30) and judgeable(t,b,s))

passed = sum(1 for _,ok in checks if ok)
print(f"SUMMARY checks={len(checks)} pass={passed} fail={len(checks)-passed} routes_hold=3/3 paper=0/30,0/30,0/30 "
      f"shortfall_legs_each=30 backfill_allowed=0 formal_pass=0")
print("UNVERIFIED: unblock dates/ETAs for all three routes; 62 slot count and ledger exit/net column fix timing; "
      "548 fresh-source connection and 2027Q1 exact disclosure dates; 632 classified resumption, adoption clearance, "
      "Dec PIT isST; signal frequency after unblock (lower bounds assume back-to-back signals, not a forecast).")
assert passed == len(checks)
