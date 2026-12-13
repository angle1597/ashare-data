#!/usr/bin/env python3
"""1728 signal_price分歧传导清单校验：9项分歧A/B原文逐字可寻 + 14项同A完整性。不编新来源。"""
import json, pathlib, re, sys
# (field, type, A原文摘录, B原文摘录) 摘录须同时出现在本报告与1723原文
ROWS = [
 ("signal_price","直接分歧","例外核心：prev_close_raw可用，substitute_used=true+kind标记（三界内）","禁用prev_close_raw，官方preclose未到源则留空+missing/not_captured（语义拉伸）"),
 ("price_source","直接分歧","二选一保留，prev_close_raw⇔kind⇔true三方联动","不得填prev_close_raw；官方未到源时随signal_price留空（填法待冻结明示）"),
 ("substitute_used","直接分歧","仅白名单情形true，其余恒false","恒false，无例外"),
 ("substitute_kind","直接分歧","与price_source联动","恒空或删字段（1713缺口4 true分支作废）"),
 ("prev_close（W4分列）","待明示传导","是否纳入例外白名单待冻结明示；未明示则不自动适用A","是否同禁待冻结明示；不明示则与signal_price口径不一致"),
 ("limit_price（W4分列）","待明示传导","A下是否纳入例外白名单待冻结明示","B下同prev_close同禁与否待冻结明示"),
 ("recorder_signal_price","待明示传导","与signal_price同源，例外适用与否随signal_price口径待冻结明示","同左随B口径待冻结明示"),
 ("dev_auction_signal_pct","直接分歧","按冻结定义算；是否继承substitute标记待冻结明示","signal_price缺失则不可算，记upstream_missing+upstream_ref指signal_price行"),
 ("status/missing_reason/upstream_ref","公共承接语义差异","四码不变不新增；替代已用非缺失，missing_reason留空","四码不变；not_captured被迫承接来源被禁（语义拉伸待明示）"),
]
SAME = ["auction竞价价（slippage_pct公式中的auction）","E5-0925 snapshot（snapshot_status/route_id/row_count/universe_covered）","first_min_price","first_min_source","script_ready_at","E6-0932（first_min_status/extracted_at/row_count）","slippage_pct","print_slippage_pct","close_price","dev_close_first_pct","E8-close-daily count_value","E10-close-W4 fill_summary_status","captured_at/source_route/raw_ref","notes标签（entry_close/exit_close/morning_proxy）"]
QUOTES = [
 "真正受两裁法分歧影响的只有盘前已知组中的`signal_price`一系",
 "其余当日不可补造/派生/收盘后字段在两裁法下处理相同（恒false、缺失留空、空≠0、四码承接）",
 "例外必须限定字段（`signal_price`）、kind（`prev_close_raw`）、时点（官方preclose到源前）三界",
 "leg_date前一交易日收盘价（原始价不复权）",
 "无论哪种裁法：四码不变不新增、`route_unverified`不表已用替代源、冻结留痕、改定义=新编号（沿1718/1681）。",
 "分歧实际只落在`signal_price`一系与`dev_auction_signal_pct`传导，其余字段两裁法处理相同",
 "同A（1718明示不受signal_price传导）",
 "只记录待12-14前冻结，不替裁定、不判定就绪",
]
def main():
    here = pathlib.Path(__file__).resolve().parent
    report = (here/"report.md").read_text(encoding="utf-8")
    checks=[]
    def ck(name, ok): checks.append((name, bool(ok)))
    src=""
    p=here/"src"/"1723.json"
    if p.exists():
        try: src=json.loads(p.read_text(encoding="utf-8"))["content"]
        except Exception: src=p.read_text(encoding="utf-8")
    print(f"source_1723_loaded={'yes' if src else 'no (repo rerun: verbatim excerpts in report only)'}")
    from collections import Counter
    cnt=Counter(r[1] for r in ROWS)
    print("divergent_rows=",len(ROWS),"same_rows=",len(SAME),"total=",len(ROWS)+len(SAME))
    for k in sorted(cnt): print(f"type {k}={cnt[k]}")
    for field,typ,a,b in ROWS:
        ck(f"field_in_report:{field}", field in report)
        ck(f"A_excerpt_in_report:{field}", a in report)
        ck(f"B_excerpt_in_report:{field}", b in report)
        if src:
            ck(f"A_excerpt_in_1723:{field}", a in src)
            ck(f"B_excerpt_in_1723:{field}", b in src)
        ck(f"AB_differ:{field}", a!=b)
    for field in SAME:
        ck(f"same_in_report:{field}", field in report)
        if src:
            m=re.search(r"[A-Za-z][A-Za-z0-9_\-]*",field); key=m.group(0) if m else field
            ck(f"same_in_1723:{field}", key in src or field in src)
    for q in QUOTES:
        ck(f"quote_in_report:{q[:24]}", q in report)
        if src: ck(f"quote_in_1723:{q[:24]}", q in src)
    ck("funnel_23_eq_9_plus_14", len(ROWS)==9 and len(SAME)==14 and len(ROWS)+len(SAME)==23)
    ck("types_5_3_1", cnt["直接分歧"]==5 and cnt["待明示传导"]==3 and cnt["公共承接语义差异"]==1)
    ck("validation_impact_column", "校验影响（条件式，只记录）" in report and report.count("待冻结明示")>=5)
    ck("no_ruling_claim", "不替裁定" in report and "已裁定" not in report and "判定就绪" in report)
    ck("p2_unverified", "未核实" in report.split("可复跑命令")[0])
    failed=[n for n,ok in checks if not ok]
    for n,ok in checks: print(("PASS " if ok else "FAIL ")+n)
    print(f"checks {len(checks)-len(failed)}/{len(checks)} {'PASS' if not failed else 'FAIL'}")
    return 1 if failed else 0
if __name__=="__main__": sys.exit(main())
