#!/usr/bin/env python3
"""持仓复盘（只读）：按最新日K收盘价盯市 portfolio.json，输出净值、浮盈、持有天数、是否触发止损/止盈/时间止损。
用法: python review.py   （不改 portfolio.json；净值写入仍由简报任务/人工追加 equity_history）"""
import json, os, sys
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
from screener import kline
P = json.load(open(os.path.join(D, "portfolio.json")))
pos = P.get("position")
eq0 = P["initial_capital"]
if not pos:
    print(json.dumps({"position": None, "cash": P["cash"], "trades": len(P.get("trades", []))}, ensure_ascii=False)); sys.exit()
sym = ("sh" if pos["code"].startswith(("6", "9")) else "sz") + pos["code"]
k = kline(sym, 30, 600)
days = [x for x in k if x["d"] >= pos["buy_date"]]
if not days:
    print(json.dumps({'code':pos['code'],'name':pos['name'],'note':'买入日K尚未生成(盘中)','cost':cost if False else pos['cost'],'last_close':k[-1]['c'] if k else None},ensure_ascii=False)); sys.exit()
held = len(days) - 1  # 买入日=0，已过几个交易日
last = k[-1]; cost = pos["cost"]
hi = max(x["h"] for x in days); lo = min(x["l"] for x in days[1:]) if len(days) > 1 else None
ret = last["c"] / cost - 1
stop = pos["stop_loss"]
flags = []
if last["c"] <= stop or (lo is not None and lo <= stop): flags.append("触及止损")
if hi / cost - 1 >= 0.20: flags.append("曾达+20%目标")
elif hi / cost - 1 >= 0.15: flags.append("曾达+15%→止损上移至成本+8%=%.2f" % (cost * 1.08))
if held >= 5 and ret < 0.05: flags.append("满5日未涨5%→换股")
eq = P["cash"] + pos["shares"] * last["c"]
print(json.dumps({"code": pos["code"], "name": pos["name"], "date": last["d"], "close": last["c"], "cost": cost, "ret_pct": round(ret * 100, 2),
  "held_days": held, "period_high": hi, "period_low_after_buy": lo, "stop": stop, "equity": round(eq, 2), "equity_pct": round((eq / eq0 - 1) * 100, 2), "flags": flags}, ensure_ascii=False))
