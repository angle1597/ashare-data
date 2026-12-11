#!/usr/bin/env python3
"""455 62 single-slot paper ledger rules: field spec + dual-book recalc + self-tests.

Paper accounting only, no orders. Prices/rules verbatim from 450/443:
  candidates 2026-12-03 signal, entry open 2026-12-04: 泰慕士 sz001234 20.23,
  天禾股份 sz002999 5.34 (450/443, ex-424); 12-08 rows pending_entry, signal
  close 19.96/5.24 as lot-feasibility proxy ONLY (450/443).
  fees (443 ex-440, account terms 未核实): commission 0.025%/side min 5 yuan/
  order/side (default 不免五, 免五 sensitivity only), stamp 0.05% sell,
  transfer 0.001%/side; impact reserve k=1% ADV=50,000,000 f=20%/side,
  per-side k*sqrt(notional/(f*ADV)); sell notional = buy notional here
  (cost-rate isolation, 443); live paper rows must use actual exit price.
Books compared: A=1万x1槽 (slot 10000), B=10万x8槽 (slot 12500, 443定版).
Scope: ledger fields + whole-lot/idle/cost/cash-drag arithmetic ONLY.
Returns 未核实; no structure recommendation (改槽数即改策略, 450).
Side effect: (re)writes ledger_template.csv next to this script.
"""
import csv
import math
import os

COMM, MINC, STAMP, TRANS = 0.00025, 5.0, 0.0005, 0.00001
K, ADV, F = 0.01, 50_000_000, 0.20
CANDS = [
    ("2026-12-03", "sz001234", "泰慕士", 20.23, "entry_open_2026-12-04"),
    ("2026-12-03", "sz002999", "天禾股份", 5.34, "entry_open_2026-12-04"),
    ("2026-12-08", "sz001234", "泰慕士", 19.96, "signal_close_proxy_pending_entry"),
    ("2026-12-08", "sz002999", "天禾股份", 5.24, "signal_close_proxy_pending_entry"),
]
BOOKS = [("A_1wan_1slot", 10000, 1), ("B_10wan_8slot", 100000, 8)]

# Ledger field spec: (field, definition). One row = one signal x one book.
FIELDS = [
    ("ledger_id", "book+signal_date+code, unique; A/B双账同信号各一行不合并"),
    ("book", "A_1wan_1slot|B_10wan_8slot; 双账对照,禁止跨账挪现金"),
    ("signal_date", "信号日(沿424经443)"),
    ("code", "代码"), ("name", "名称"),
    ("status", "filled|unfilled_lot|pending_entry|occupied_skip|dedup_skip"),
    ("entry_date", "t+1(沿424干净T+1经443);pending时留空"),
    ("entry_price", "入场开盘价;代理价必须配price_kind标注,不得当成交价"),
    ("price_kind", "entry_open|signal_close_proxy_pending_entry"),
    ("exit_date_plan", "入场+10交易日收盘(沿424经443),封跌停/停牌顺延记note"),
    ("exit_price", "实际离场价,未到期留空;回算假设=入场价须标sell_assumed"),
    ("book_capital", "账本本金(10000|100000)"),
    ("slots_total", "总槽数(1|8)"), ("slots_filled", "当日已占用槽数(含本行)"),
    ("slot_capital", "单槽=book_capital/slots_total;槽间不借不并(443)"),
    ("hands", "最大整手:成交额+买佣金+买过户<=slot_capital"),
    ("shares", "hands*100"),
    ("buy_notional", "shares*entry_price"),
    ("buy_commission", "max(5,buy_notional*0.025%)不免五默认(443)"),
    ("buy_transfer", "buy_notional*0.001%"),
    ("idle_cash", "slot_capital-buy_notional-buy_commission-buy_transfer,留槽收益0"),
    ("use_slot_pct", "buy_notional/slot_capital*100"),
    ("idle_pct", "idle_cash/slot_capital*100,现金拖累主字段"),
    ("capital_exposure_pct", "buy_notional/book_capital*100,账本层敞口(单槽=use_slot,B账单槽占用仅约1/8)"),
    ("sell_notional", "shares*exit_price;回算假设=buy_notional"),
    ("sell_commission", "max(5,sell_notional*0.025%)"),
    ("stamp_tax", "sell_notional*0.05%"),
    ("sell_transfer", "sell_notional*0.001%"),
    ("explicit_cost", "买佣+买过户+卖佣+印花+卖过户,现金账只扣此项(443双账)"),
    ("impact_reserve", "2*k*sqrt(notional/(f*ADV))*notional,经济账另计不混扣(443)"),
    ("total_cost", "explicit_cost+impact_reserve"),
    ("total_per_slot_pct", "total_cost/slot_capital*100"),
    ("total_per_notional_pct", "total_cost/buy_notional*100,双分母必报(443)"),
    ("explicit_exempt_sens", "免五敏感性显性成本,只列不入默认账(443)"),
    ("stock_return_pct", "(exit/entry-1)*100,未到期留空"),
    ("nav_return_cash_pct", "(idle+sell_notional-卖费)/slot_capital-1,现金账槽净值收益"),
    ("nav_return_econ_pct", "现金账再扣impact_reserve/slot_capital,经济账"),
    ("cash_drag_pp", "stock_return_pct-nav_return_econ_pct,闲置稀释+成本合计拖累(pp)"),
    ("fee_terms_verified", "no(440假设,账户条款未核实);核实后改yes并注日期"),
    ("note", "顺延/去重/占用原因等;不写令牌邮件持仓"),
]
FIELD_NAMES = [f for f, _ in FIELDS]


def buy_fee(notional, exempt=False):
    comm = notional * COMM if exempt else max(MINC, notional * COMM)
    return comm, notional * TRANS


def max_hands(slot, price, exempt=False):
    h = int(slot // (100 * price))
    while h > 0:
        n = h * 100 * price
        c, t = buy_fee(n, exempt)
        if n + c + t <= slot + 1e-9:
            return h
        h -= 1
    return 0


def ledger_row(book, capital, slots, sig, code, name, price, kind):
    slot = capital / slots
    h = max_hands(slot, price)
    row = {f: "" for f in FIELD_NAMES}
    row.update(ledger_id=f"{book}_{sig}_{code}", book=book, signal_date=sig,
               code=code, name=name, entry_price=f"{price:.2f}", price_kind=kind,
               book_capital=f"{capital:.2f}", slots_total=slots,
               slot_capital=f"{slot:.2f}", fee_terms_verified="no")
    if h == 0:
        row.update(status="unfilled_lot", hands=0, shares=0, buy_notional="0.00",
                   idle_cash=f"{slot:.2f}", use_slot_pct="0.00", idle_pct="100.00",
                   capital_exposure_pct="0.00", explicit_cost="0.00",
                   impact_reserve="0.00", total_cost="0.00",
                   note="买不起1手,现金全额闲置,不换股不追价(443)")
        return row, None
    n = h * 100 * price
    bc, bt = buy_fee(n)
    sc, st = max(MINC, n * COMM), n * TRANS
    stamp = n * STAMP
    explicit = bc + bt + sc + stamp + st
    impact = 2 * K * math.sqrt(n / (F * ADV)) * n
    bcx, _ = buy_fee(n, exempt=True)
    explicit_exempt = bcx + bt + n * COMM + stamp + st
    idle = slot - n - bc - bt
    row.update(
        status="filled" if "proxy" not in kind else "pending_entry",
        slots_filled=1, hands=h, shares=h * 100, buy_notional=f"{n:.2f}",
        buy_commission=f"{bc:.2f}", buy_transfer=f"{bt:.2f}",
        idle_cash=f"{idle:.2f}", use_slot_pct=f"{n/slot*100:.2f}",
        idle_pct=f"{idle/slot*100:.2f}",
        capital_exposure_pct=f"{n/capital*100:.2f}",
        sell_notional=f"{n:.2f}", sell_commission=f"{sc:.2f}",
        stamp_tax=f"{stamp:.2f}", sell_transfer=f"{st:.2f}",
        explicit_cost=f"{explicit:.2f}", impact_reserve=f"{impact:.2f}",
        total_cost=f"{explicit+impact:.2f}",
        total_per_slot_pct=f"{(explicit+impact)/slot*100:.4f}",
        total_per_notional_pct=f"{(explicit+impact)/n*100:.4f}",
        explicit_exempt_sens=f"{explicit_exempt:.2f}",
        note="sell_assumed=buy_notional(成本隔离,443)" if "proxy" not in kind
             else "代理价仅判整手,入场价未核实")
    calc = dict(hands=h, notional=n, idle=idle, explicit=explicit,
                impact=impact, total=explicit + impact, slot=slot)
    return row, calc


print("== 455 assumptions (450/443 rules; 440 fee/ADV assumptions, account terms 未核实) ==")
print(f"commission={COMM*100:.4f}%/side min={MINC:.2f}yuan/order/side stamp_sell={STAMP*100:.4f}% transfer={TRANS*100:.4f}%/side")
print(f"impact k={K*100:.2f}% ADV={ADV} f={F:.0%}/side; default 不免五, 免五 sensitivity only")
print("books: A=10000x1slot(slot=10000.00) B=100000x8slot(slot=12500.00); sell_notional_assumed=buy_notional")
print("paper only, no orders; returns 未核实; no structure recommendation")
print()
print(f"== ledger fields ({len(FIELDS)} fields, one row = one signal x one book) ==")
for f, d in FIELDS:
    print(f"{f}: {d}")
print()

rows, calcs = [], {}
print("== dual-book recalc: 2026-12-03 real entry prices, 不免五 ==")
for book, cap, slots in BOOKS:
    for sig, code, name, price, kind in CANDS[:2]:
        row, c = ledger_row(book, cap, slots, sig, code, name, price, kind)
        rows.append(row); calcs[(book, code)] = c
        print(f"{book} {sig} {code} {name} price={price:.2f}: hands={c['hands']} notional={c['notional']:.2f} "
              f"use_slot={c['notional']/c['slot']*100:.2f}% idle={c['idle']:.2f}({c['idle']/c['slot']*100:.2f}%) "
              f"capital_exposure={c['notional']/cap*100:.2f}% explicit={c['explicit']:.2f}({c['explicit']/c['slot']*100:.4f}%/slot) "
              f"impact={c['impact']:.2f} total={c['total']:.2f} total/slot={c['total']/c['slot']*100:.4f}% "
              f"total/notional={c['total']/c['notional']*100:.4f}%")
print()
print("== 2026-12-08 proxy rows (pending_entry, lot feasibility only, 入场价未核实) ==")
for book, cap, slots in BOOKS:
    for sig, code, name, price, kind in CANDS[2:]:
        row, c = ledger_row(book, cap, slots, sig, code, name, price, kind)
        rows.append(row)
        print(f"{book} {sig} {code} {name} price={price:.2f}(proxy): status={row['status']} hands={c['hands']} "
              f"use_slot={c['notional']/c['slot']*100:.2f}% idle={c['idle']:.2f}({c['idle']/c['slot']*100:.2f}%) "
              f"total/slot={c['total']/c['slot']*100:.4f}%")
print()

# Cash-drag scenarios: hypothetical stock returns, arithmetic only (not forecasts).
print("== cash-drag scenarios (hypothetical stock return, econ ledger, slot-level; NOT a forecast) ==")
print("nav_return_econ = use_slot*stock_return - total/slot (approx, sell fees at assumed notional); drag = stock - nav")
for book, cap, slots in BOOKS:
    for sig, code, name, price, kind in CANDS[:2]:
        c = calcs[(book, code)]
        use = c["notional"] / c["slot"]
        cells = []
        for r in (0.10, 0.50, -0.10):
            nav = use * r - c["total"] / c["slot"]
            cells.append(f"stock{r*100:+.0f}%->nav{nav*100:+.2f}%(drag{(r-nav)*100:.2f}pp)")
        print(f"{book} {name}: use_slot={use*100:.2f}% idle={c['idle']/c['slot']*100:.2f}% " + " ".join(cells))
print("note: B book capital-level nav with only 1/8 slots filled = slot nav/8 approx; "
      "62 steady state needs 8 filled slots, occupancy rate 未核实")
for sig, code, name, price, kind in CANDS[:2]:
    ca, cb = calcs[("A_1wan_1slot", code)], calcs[("B_10wan_8slot", code)]
    print(f"contrast {name}: A idle={ca['idle']/ca['slot']*100:.2f}% vs B idle={cb['idle']/cb['slot']*100:.2f}% "
          f"(diff {ca['idle']/ca['slot']*100-cb['idle']/cb['slot']*100:+.2f}pp); "
          f"A total/slot={ca['total']/ca['slot']*100:.4f}% vs B={cb['total']/cb['slot']*100:.4f}% "
          f"(diff {ca['total']/ca['slot']*100-cb['total']/cb['slot']*100:+.4f}pp); "
          f"A capital_exposure={ca['notional']/10000*100:.2f}% vs B one-slot={cb['notional']/100000*100:.2f}%")
print()

# --- self-tests -------------------------------------------------------------
print("== self-tests ==")
# 1) reproduce 450/443 published numbers exactly (12-03, 不免五)
expect = {  # (book, code): (hands, idle_pct, total_per_slot_pct) from 450 output.txt
    ("A_1wan_1slot", "sz001234"): (4, 19.03, 0.1881),
    ("A_1wan_1slot", "sz002999"): (18, 3.83, 0.2096),
    ("B_10wan_8slot", "sz001234"): (6, 2.86, 0.1982),
    ("B_10wan_8slot", "sz002999"): (23, 1.70, 0.2000),
}
for key, (h, idle_pct, tot_pct) in expect.items():
    c = calcs[key]
    assert c["hands"] == h, (key, c["hands"])
    assert abs(round(c["idle"] / c["slot"] * 100, 2) - idle_pct) < 1e-9, key
    assert abs(round(c["total"] / c["slot"] * 100, 4) - tot_pct) < 1e-9, key
print("test1 reproduce_450_443_numbers: PASS (4 cells hands/idle%/total-per-slot%)")
# 2) ledger invariants on every filled row
for row in rows:
    if row["status"] in ("filled", "pending_entry"):
        slot = float(row["slot_capital"])
        lhs = float(row["buy_notional"]) + float(row["buy_commission"]) \
            + float(row["buy_transfer"]) + float(row["idle_cash"])
        assert abs(lhs - slot) < 0.02, row["ledger_id"]  # 2dp rounding
        assert abs(float(row["explicit_cost"]) + float(row["impact_reserve"])
                   - float(row["total_cost"])) < 0.02, row["ledger_id"]
        assert abs(float(row["use_slot_pct"]) + float(row["idle_pct"]) - 100) < 0.1
print(f"test2 ledger_invariants: PASS ({len(rows)} rows: notional+buy_fees+idle=slot, explicit+impact=total)")
# 3) status logic: unfilled_lot control (443: 1万八槽泰慕士) + occupied/dedup rules
ctl, ctl_c = ledger_row("CTRL_1wan_8slot", 10000, 8, *CANDS[0])
assert ctl["status"] == "unfilled_lot" and ctl_c is None and ctl["idle_pct"] == "100.00"
def admit(statuses_today, code, held_codes, slots_free):
    if code in held_codes:
        return "dedup_skip"
    if slots_free <= 0:
        return "occupied_skip"
    return "filled"
assert admit([], "sz001234", {"sz001234"}, 1) == "dedup_skip"
assert admit([], "sz002999", {"sz001234"}, 0) == "occupied_skip"  # single-slot holding blocks new signal
assert admit([], "sz002999", set(), 1) == "filled"
print("test3 status_logic: PASS (unfilled_lot control=443 1万八槽泰慕士; dedup>occupied>filled)")
# 4) csv template round-trip
tpl = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ledger_template.csv")
with open(tpl, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=FIELD_NAMES)
    w.writeheader()
    for row in rows:
        w.writerow(row)
with open(tpl, newline="", encoding="utf-8") as fh:
    rd = list(csv.DictReader(fh))
assert list(rd[0].keys()) == FIELD_NAMES and len(rd) == len(rows) == 8
assert len({r["ledger_id"] for r in rd}) == 8
print(f"test4 csv_template: PASS (ledger_template.csv header={len(FIELD_NAMES)} fields, {len(rd)} example rows, ids unique)")
print("closed_trades=0 returns=未核实; single-slot vs eight-slot return evidence=未核实 (改槽数即改策略,450)")
