#!/usr/bin/env python3
"""1723 缺口4作用域分类表校验：字段逐字可寻 + 分类表完整性。不编新字段来源。"""
import json, pathlib, sys
ROWS = [('signal_price', '1681冻结定义/1713缺口4', '盘前（信号日收盘后可填）', '盘前已知', '例外核心：prev_close_raw可用，substitute_used=true+kind标记（三界内）', '禁用prev_close_raw，官方preclose未到源则留空+missing/not_captured（语义拉伸）'), ('price_source', '1681/1713缺口4', '盘前随signal_price', '盘前已知', '二选一保留，prev_close_raw⇔kind⇔true三方联动', '不得填prev_close_raw；官方未到源时随signal_price留空（填法待冻结明示）'), ('substitute_used', '1713公共表/1703通则', '随所辖字段', '公共承接（作用域待裁）', '仅白名单情形true，其余恒false', '恒false，无例外'), ('substitute_kind', '1713缺口4', '盘前随signal_price', '盘前已知（标记字段）', 'prev_close_raw|null，与price_source联动', '恒空或删字段（1713缺口4 true分支作废）'), ('prev_close（W4分列）', '1681同步改法/1718裁法B', '盘前（执行日前收）', '盘前已知', '是否纳入例外白名单待冻结明示；未明示则不自动适用A', '是否同禁待冻结明示；不明示则与signal_price口径不一致'), ('limit_price（W4分列）', '1681同步改法/1718裁法B', '盘前（由前收派生，公式未在本项核实）', '盘前已知（派生）', 'A下是否纳入例外白名单待冻结明示', 'B下同prev_close同禁与否待冻结明示'), ('recorder_signal_price', '1681同步改法', '盘前新增分列', '盘前已知', '与signal_price同源，例外适用与否随signal_price口径待冻结明示', '同左随B口径待冻结明示'), ('dev_auction_signal_pct', '1681残余/1718两裁法', '09:25竞价后可算', '派生混合（盘前signal+当日竞价）', '按冻结定义算；是否继承substitute标记待冻结明示', 'signal_price缺失则不可算，记upstream_missing+upstream_ref指signal_price行'), ('auction竞价价（slippage_pct公式中的auction）', '1681 slippage_pct公式', '09:25当日', '当日不可补造', '不在例外白名单，恒false通则不变，缺失记missing不替代', '同A（本已恒false，B不改变）'), ('E5-0925 snapshot（snapshot_status/route_id/row_count/universe_covered）', '1703 E5行', '2026-12-14 09:25当日采集', '当日不可补造', '不在白名单，测试快照不替代，恒false', '同A'), ('first_min_price', '1681/1713缺口1', '09:31首分钟（09:32汇总截止）', '当日不可补造', '不在白名单，不用日线价冒充，恒false', '同A'), ('first_min_source', '1681/1713缺口1', '09:31随首分钟', '当日不可补造（来源标记）', '为空时missing_reason必填；不适用替代例外', '同A'), ('script_ready_at', '1703 E6/1713缺口1', '脚本须盘前就绪', '盘前已知（就绪时刻）/迟到如实记', '不适用替代例外；未就绪记script_not_ready，不塌缩', '同A'), ('E6-0932（first_min_status/extracted_at/row_count）', '1703 E6行', '09:31后、09:32汇总截止前', '当日不可补造', '不在白名单，不以09:32后数据冒充首分钟，恒false', '同A'), ('slippage_pct', '1681/1713缺口2', '09:31后（竞价+首分钟齐）', '派生混合（两上游均当日不可补造）', '不依赖signal_price，不受缺口4例外影响；上游缺失记upstream_missing', '同A（1718明示不受signal_price传导）'), ('print_slippage_pct', '1681 slippage_pct残余', 'W4轨B print相对竞价（时点细节未核实）', '当日不可补造（派生）', '限定W4轨B专用、禁填62腿；不适用替代例外', '同A'), ('close_price', '1681/1713缺口5', '收盘后逐腿（leg_date当日）', '当日收盘后（事后可否补录未核实）', '不在白名单；缺失close_status=missing+not_captured/upstream_missing，空≠0', '同A'), ('dev_close_first_pct', '1681/1713缺口7', '收盘后（close+first_min齐）', '派生混合（收盘后+当日不可补造）', '任一上游缺失留空+upstream_missing+upstream_ref；不适用替代例外', '同A'), ('E8-close-daily count_value', '1703 E8行', '快照09:25当日，计数汇总收盘后', '派生混合（源头当日不可补造）', '无09:25快照则留空+missing，不编计数，恒false', '同A'), ('E10-close-W4 fill_summary_status', '1703 E10行', '快照/首分钟当日上午，成交汇总收盘后', '派生混合（源头当日不可补造）', '竞价/首分钟任一缺失只记缺失因+missing，不编成交价，恒false', '同A'), ('status/missing_reason/upstream_ref', '1713公共表/1703四码', '随所辖字段', '公共承接', '四码不变不新增；替代已用非缺失，missing_reason留空', '四码不变；not_captured被迫承接来源被禁（语义拉伸待明示）'), ('captured_at/source_route/raw_ref', '1703公共字段', '采集时如实记', '公共承接（当日记录）', '迟到如实记captured_at，不改标窗口内；例外不覆盖', '同A'), ('notes标签（entry_close/exit_close/morning_proxy）', '1681/1713缺口6', '随逐腿行', '公共承接（口径标注）', '正常无码不记missing；标签缺失才记not_captured（字段级）', '同A')]
QUOTES = [
 "substitute_used`恒记false：禁止插补、禁止以测试快照/迟到数据替代、禁止事后补造",
 "leg_date前一交易日收盘价（原始价不复权）",
 "时点：盘前（信号日收盘后可填）",
 "均为2026-12-14当日窗口、错过不可事后补造",
 "例外必须限定字段（`signal_price`）、kind（`prev_close_raw`）、时点（官方preclose到源前）三界",
 "只记录待12-14前冻结",
]
CLASSES = {"盘前已知","当日不可补造","派生混合","当日收盘后","公共承接"}
def main():
    here = pathlib.Path(__file__).resolve().parent
    report = (here/"report.md").read_text(encoding="utf-8")
    checks=[]
    def ck(name, ok): checks.append((name, bool(ok)))
    # 字段在源报告中可找到（本地src为PAT拉取的JSON；仓库复跑无src时跳过并明示）
    src_text=""
    for n in (1718,1713,1703,1681):
        p=here/"src"/f"{n}.md"
        if p.exists():
            try: src_text += json.loads(p.read_text(encoding="utf-8"))["content"]+"\n"
            except Exception: src_text += p.read_text(encoding="utf-8")
    print(f"source_reports_loaded={'yes' if src_text else 'no (repo rerun: verbatim quotes in report only)'}")
    for field,source,timing,cls,a,b in ROWS:
        import re; m=re.search(r"[A-Za-z][A-Za-z0-9_\-]*",field); key=m.group(0) if m else field
        ck(f"field_in_report:{field}", field in report)
        if src_text:
            ck(f"field_in_source:{field}", key in src_text or field in src_text)
        ck(f"class_valid:{field}", any(c in cls for c in CLASSES))
        ck(f"AB_nonempty:{field}", len(a)>5 and len(b)>=2 and (a!=b or "同A" in b))
    for q in QUOTES:
        ck(f"quote_in_report:{q[:24]}", q in report)
    from collections import Counter
    cnt=Counter()
    for r in ROWS:
        for c in CLASSES:
            if c in r[3]: cnt[c]+=1; break
    print("rows=",len(ROWS))
    for c in sorted(cnt): print(f"class {c}={cnt[c]}")
    ck("rows>=20", len(ROWS)>=20)
    ck("has_preknown_signal", any(r[0]=="signal_price" and "盘前已知" in r[3] for r in ROWS))
    ck("has_irreproducible_E5E6", sum(1 for r in ROWS if "当日不可补造" in r[3])>=5)
    ck("no_ruling_claim", "不替裁定" in report and "已裁定" not in report)
    ck("p2_unverified", "未核实" in report.split("可复跑命令")[0])
    failed=[n for n,ok in checks if not ok]
    for n,ok in checks: print(("PASS " if ok else "FAIL ")+n)
    print(f"checks {len(checks)-len(failed)}/{len(checks)} {'PASS' if not failed else 'FAIL'}")
    return 1 if failed else 0
if __name__=="__main__": sys.exit(main())
