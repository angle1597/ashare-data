#!/usr/bin/env python3
"""1718 缺口4替代源冲突裁定清单校验（只记录两种裁法及影响，待12-14前冻结，不替裁定、不判定就绪）"""
import pathlib

# 逐字原文（PAT拉取核实：1713/1703/1708/1681 report.md，2026-12-13）
QUOTES = {
 "1713缺口4": "| 4 | `price_source=prev_close_raw`替代源已用无码 | `substitute_used`+`substitute_kind`+`price_source` | bool / enum\\|null / enum | `true`/`false`；`prev_close_raw`\\|null；`prev_close_raw`/`official_preclose` | 非缺失：`status`不记`missing`、`missing_reason`留空；已用替代源`substitute_used=true`+`substitute_kind=prev_close_raw`；官方preclose到源后`false`+`official_preclose`。联动校验：`price_source=prev_close_raw`⇔`substitute_kind=prev_close_raw` | 不新增码；`route_unverified`不套用（只表路线未验证，不表已用替代源）；与1703「`substitute_used`恒false」通则冲突——冻结时二选一对齐（改通则为例外条款，或改`signal_price`口径），本项不预断、不改口径 | 1681 `signal_price`行`price_source`二选一保留，增`substitute_kind`联动；除权日差异未核实原样保留 |",
 "1713公共承接": "| `substitute_used` | bool | `true`/`false` | 缺失且未替代=`false`；已用替代源见缺口4（与1703恒false冲突待冻结） |",
 "1703恒false通则": "`substitute_used`恒记false：禁止插补、禁止以测试快照/迟到数据替代、禁止事后补造；迟到采集如实记`captured_at`，不改标为窗口内。",
 "1703四码": "`missing_reason`码：`not_captured`（当日未采到）、`route_unverified`（路线未验证可达）、`script_not_ready`（脚本未盘前就绪）、`upstream_missing`（上游E5/E6缺失传导，E8/E10用）；一因一码，多因并列不合并。",
 "1681signal_price定义": "leg_date前一交易日收盘价（原始价不复权）；62买腿=t-1收盘、卖腿=离场日前一交易日收盘、W4腿=执行日前收；price_source必填标注`prev_close_raw`/`official_preclose`二选一。时点：盘前（信号日收盘后可填）。",
}
CODES = ["not_captured", "route_unverified", "script_not_ready", "upstream_missing"]

# 两种裁法：每种逐项列对四码映射/1681字段/记录器校验的影响（只记录，不裁定）
RULINGS = {
 "A": {
  "name": "替代源允许但substitute_used=true且单独标记（改1703通则为例外条款）",
  "substitute_used": "true（仅白名单情形）",
  "四码": {
   "not_captured": "不套用：非缺失，status不记missing、missing_reason留空",
   "route_unverified": "不套用：只表路线未验证，不表已用替代源（沿1713缺口4）",
   "script_not_ready": "不受影响：仍只表E6脚本未盘前就绪",
   "upstream_missing": "不因替代源触发；派生量须继承substitute标记与否待冻结明示",
  },
  "1681字段": "signal_price保留prev_close_raw值；price_source二选一保留；增substitute_kind联动；dev_auction_signal_pct按signal_price冻结定义算且须可分层标记；除权差异未核实",
  "记录器校验": "price_source=prev_close_raw⇔substitute_kind=prev_close_raw⇔substitute_used=true；official_preclose⇒false+kind留空；白名单外true一律拒；汇总须能按substitute_used分层/剔除",
  "通则改法": "1703恒false改为例外条款：例外须限定字段(signal_price)/kind(prev_close_raw)/时点(官方preclose到源前)，否则E5/E6测试快照替代等禁令被通则例外掏空",
 },
 "B": {
  "name": "恒false通则优先、替代源禁用/只记missing（改signal_price口径）",
  "substitute_used": "false（恒）",
  "四码": {
   "not_captured": "被迫承接：官方preclose未到记status=missing+not_captured，但语义被拉伸（prev_close本身并非未采到）",
   "route_unverified": "仅当官方preclose路线未验证时并列，不表禁用本身",
   "script_not_ready": "不受影响：仍只表E6脚本未盘前就绪",
   "upstream_missing": "传导新增：dev_auction_signal_pct因signal_price缺失记upstream_missing+upstream_ref",
  },
  "1681字段": "signal_price在官方preclose到源前留空(空≠0)、price_source不得填prev_close_raw；等于把1681冻结定义由前收原始价改成官方preclose专属，口径变更须留痕/新编号；W4 prev_close/limit_price分列字段是否同禁待冻结明示",
  "记录器校验": "substitute_used=true一律拒；price_source=prev_close_raw一律拒；signal_price空⇒status=missing且missing_reason非空；substitute_kind恒空或删字段",
  "通则改法": "1703恒false不改；1681/1713侧改口径，1713缺口4的true分支与substitute_kind设计作废",
 },
}

report = pathlib.Path(__file__).with_name("report.md")
text = report.read_text() if report.exists() else ""
checks = []
def ck(name, cond):
    checks.append((name, bool(cond))); print(f"{'PASS' if cond else 'FAIL'} {name}")

ck("逐字原文5段齐全且均入report", len(QUOTES) == 5 and all(q in text for q in QUOTES.values()))
ck("冲突本体成立:true分支与恒false通则并存", "substitute_used=true" in QUOTES["1713缺口4"] and "恒记false" in QUOTES["1703恒false通则"])
ck("四码定义齐全", all(c in QUOTES["1703四码"] for c in CODES))
ck("两种裁法齐全且substitute_used取值互斥", set(RULINGS) == {"A", "B"} and RULINGS["A"]["substitute_used"].startswith("true") and RULINGS["B"]["substitute_used"].startswith("false"))
ck("裁法A逐码列影响(4/4)", list(RULINGS["A"]["四码"]) == CODES and all(RULINGS["A"]["四码"].values()))
ck("裁法B逐码列影响(4/4)", list(RULINGS["B"]["四码"]) == CODES and all(RULINGS["B"]["四码"].values()))
ck("两裁法均列1681字段影响", all("signal_price" in r["1681字段"] and "price_source" in r["1681字段"] for r in RULINGS.values()))
ck("两裁法均列记录器校验", all("substitute_used" in r["记录器校验"] for r in RULINGS.values()))
ck("两裁法均列通则/口径改法", all(r["通则改法"].strip() for r in RULINGS.values()))
ck("report含A/B两表与待冻结", "裁法A" in text and "裁法B" in text and "待12-14前冻结" in text)
ck("report不替裁定不判定就绪", "不替裁定" in text and "不判定就绪" in text and "采用裁法" not in text and "推荐裁法" not in text)
ck("report含P2固定表", "P2固定表" in text)
ck("report保留未核实", text.count("未核实") >= 3)
ck("作用域问题已记录(1703对象E5/E6/E8/E10 vs signal_price盘前已知)", "作用域" in text and "E5/E6/E8/E10" in text)

for k, r in RULINGS.items():
    print(f"裁法{k} {r['name']}")
    for c in CODES:
        print(f"  {c}: {r['四码'][c]}")
    print(f"  1681字段: {r['1681字段']}")
    print(f"  记录器校验: {r['记录器校验']}")
print(f"checks {sum(v for _, v in checks)}/{len(checks)} {'PASS' if all(v for _, v in checks) else 'FAIL'}")
print("note: 只记录两种裁法及影响待12-14前冻结，不替裁定、不判定就绪、不报过线；官方preclose到源时点/除权差异/1672的20字段未核实")
