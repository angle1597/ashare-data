#!/usr/bin/env python3
"""1738 九项待裁定对12-14首日记录字段影响清单校验：9项A/B原文逐字可寻于本报告与1733报告 + 状态全待冻结。不编来源。"""
import pathlib, sys
from collections import Counter
ROWS=[
 ("signal_price","直接分歧","例外核心：prev_close_raw可用，substitute_used=true+kind标记（三界内）","禁用prev_close_raw，官方preclose未到源则留空+missing/not_captured（语义拉伸）","冻结前首日填值与否不可判定"),
 ("price_source","直接分歧","二选一保留，prev_close_raw⇔kind⇔true三方联动","不得填prev_close_raw；官方未到源时随signal_price留空（填法待冻结明示）","留空填法未明示前空值校验口径未核实"),
 ("substitute_used","直接分歧","仅白名单情形true，其余恒false","恒false，无例外","B分支首日恒false"),
 ("substitute_kind","直接分歧","prev_close_raw或null，与price_source联动","恒空或删字段（1713缺口4 true分支作废）","不得预删"),
 ("dev_auction_signal_pct","直接分歧","按冻结定义算；是否继承substitute标记待冻结明示","signal_price缺失则不可算，记upstream_missing+upstream_ref指signal_price行","冻结前首日可算/不可算不可判定"),
 ("prev_close（W4分列）","待明示传导","是否纳入例外白名单待冻结明示；未明示则不自动适用A","是否同禁待冻结明示；不明示则与signal_price口径不一致","不得默认放行替代源"),
 ("limit_price（W4分列）","待明示传导","A下是否纳入例外白名单待冻结明示","B下同prev_close同禁与否待冻结明示","公式未明示前首日该列数值不可校验"),
 ("recorder_signal_price","待明示传导","与signal_price同源，例外适用与否随signal_price口径待冻结明示","同左随B口径待冻结明示","不得默认同放行/同禁用"),
 ("status/missing_reason/upstream_ref","公共承接语义差异","四码不变不新增；替代已用非缺失，missing_reason留空","四码不变；not_captured被迫承接来源被禁（语义拉伸待明示）","冻结前首日缺失承接语义不可判定"),
]
QUOTES=[
 "1723的23项中9项在裁法A/B下记录不同（含3项待明示传导、1项公共承接语义差异），14项两裁法处理相同",
 "校验影响为条件式记录（若冻结为该裁法，校验须按此分支），不是已生效规则；1723标待明示处校验口径未核实，冻结前不得据此判过/判不过。",
 "无论哪种裁法：四码不变不新增、`route_unverified`不表已用替代源、冻结留痕、改定义=新编号（沿1718/1681）。",
 "只记录待12-14前冻结，不替裁定、不判定就绪",
 "14项两裁法处理相同",
]
def main():
    here=pathlib.Path(__file__).resolve().parent
    report=(here/"report.md").read_text(encoding="utf-8")
    src_path=pathlib.Path.home()/"workspace"/"1733_task"/"report.md"
    src=src_path.read_text(encoding="utf-8") if src_path.exists() else ""
    print(f"source_1733_loaded={'yes' if src else 'no (repo rerun: verbatim excerpts in report only)'}")
    checks=[]
    def ck(n,ok): checks.append((n,bool(ok)))
    cnt=Counter(r[1] for r in ROWS)
    print("rows=",len(ROWS))
    for k in sorted(cnt): print(f"type {k}={cnt[k]}")
    for f,t,a,b,impact in ROWS:
        ck(f"field:{f}", f in report); ck(f"A_in_report:{f}", a in report); ck(f"B_in_report:{f}", b in report)
        ck(f"AB_differ:{f}", a!=b); ck(f"impact_in_report:{f}", impact in report)
        if src: ck(f"A_in_1733:{f}", a in src); ck(f"B_in_1733:{f}", b in src)
    for q in QUOTES:
        ck(f"quote_in_report:{q[:20]}", q in report)
        if src: ck(f"quote_in_1733:{q[:20]}", q in src)
    ck("types_5_3_1", cnt["直接分歧"]==5 and cnt["待明示传导"]==3 and cnt["公共承接语义差异"]==1 and len(ROWS)==9)
    ck("nine_pending_status", report.count("☐ 待冻结（12-14前）")>=9)
    ck("no_ruling", "不替裁定" in report and "已裁定" not in report and "推荐A" not in report and "推荐B" not in report)
    ck("no_readiness", "不判定就绪" in report and "已就绪" not in report)
    ck("p2_unverified", "未核实" in report.split("可复跑命令")[0])
    ck("first_day_1214", report.count("12-14")>=8)
    ck("conditional_only", "条件式" in report and "不是已生效规则" in report)
    failed=[n for n,ok in checks if not ok]
    for n,ok in checks: print(("PASS " if ok else "FAIL ")+n)
    print(f"checks {len(checks)-len(failed)}/{len(checks)} {'PASS' if not failed else 'FAIL'}")
    return 1 if failed else 0
if __name__=="__main__": sys.exit(main())
