#!/usr/bin/env python3
"""6565 aucseries 修复实施前检查表冻结: 只打印清单 + 合成自检, 不改源码/工作流, 不联网."""
# 检查表: (编号, 检查项, 通过标准, 失败处置)
CHECKLIST = [
    ("C01", "授权门: 改源码须另行授权", "已获明确授权且范围=本表C02-C04", "未授权只列清单, 不动源码/工作流"),
    ("C02", "改动文件范围①: crawl/common.py fetch_asset (现57-62行)", "仅此处: 先查存在性/查返回码, 存在但失败抛错禁publish, 仅确认不存在从零, 403/429停手不重试", "范围外改动剔除或重新授权"),
    ("C03", "改动文件范围②: crawl/common.py upsert 发布前守卫 (现83-89行concat+drop_duplicates keep=last不变)", "仅加: 合并日期集⊇旧日期集、行数不减断言, 漏斗打印; 断言失败中止不publish --clobber(现75行)", "守卫缺失/可绕过则不发布"),
    ("C04", "改动文件范围③(可选): 发布后回读 / dated备份", "若启用须单独列明; 不启用不阻断C02-C03", "可选失败打印告警, 不替代发布前守卫"),
    ("C05", "范围外禁改: crawl/auction.py:95 upsert调用与keys=[date,code,time]、工作流、数据格式", "diff核对无范围外文件/格式变化", "出现范围外改动即停, 回滚后重审"),
    ("C06", "合成验收6场景复跑(实施后在测试资产注入)", "6/6 PASS: 见SCENARIOS", "任一FAIL禁上线, 修后全量复跑"),
    ("C07", "发布后dates只增不减核对", "回读资产日期集⊇发布前旧日期集且行数不减, 漏斗日志留存", "不符立即告警, 用dated备份/上一版回滚覆盖"),
    ("C08", "回滚预案", "纯增守卫无格式变化, revert该提交即恢复; 已启用备份则可回滚资产", "回滚后核对资产日期集与行数恢复"),
    ("C09", "积累进度基线核对", "实施前记录资产aucseries_202612.parquet 1,190,430B仅2026-12-17单日1/20(6560已核实), 实施时以当时回读为准", "基线对不上停手核查, 不从零覆盖"),
]
SCENARIOS = ["资产不存在首日", "存在下载成功追加", "存在下载失败中止历史不变",
             "合并行数倒退中止", "403停手", "429停手"]

def dates_guard(old_dates, old_rows, merged_dates, merged_rows):
    """dates只增不减判定: 返回 (ok, reason)."""
    if not set(old_dates) <= set(merged_dates):
        return False, f"丢历史日期{sorted(set(old_dates)-set(merged_dates))}拒绝publish"
    if merged_rows < old_rows:
        return False, f"行数倒退old={old_rows} merged={merged_rows}拒绝publish"
    return True, "日期集⊇旧且行数不减, 允许publish"

def main():
    print("6565 aucseries修复实施前检查表冻结 (只列清单, 不改源码工作流)")
    print("机制: 96项积累依赖逐日追加upsert; 修复落地须防二次抹历史")
    print("依据(6560): auction.py:95 upsert aucseries_{ym}.parquet keys=[date,code,time];")
    print("  common.py:57-62 fetch_asset不查返回码/不存在与失败不区分/失败返回None;")
    print("  publish --clobber common.py:75可抹史; common.py:83-89 concat+drop_duplicates keep=last;")
    print("  资产aucseries_202612.parquet 1,190,430B仅2026-12-17单日积累1/20")
    print("\n实施前检查表:")
    for cid, item, std, fail in CHECKLIST:
        print(f"  [{cid}] {item} | 通过: {std} | 失败处置: {fail}")
    print("\n合成验收6场景(实施后复跑清单):")
    for i, s in enumerate(SCENARIOS, 1):
        print(f"  S{i} {s}")
    # 合成自检
    print("\n合成自检:")
    ids = [c[0] for c in CHECKLIST]
    assert len(ids) == len(set(ids)), "检查项编号不唯一"
    print(f"  [PASS] 检查项编号唯一: n={len(ids)} ids={ids}")
    assert len(SCENARIOS) == 6 and len(set(SCENARIOS)) == 6
    print(f"  [PASS] 场景齐全: required=6 present={len(SCENARIOS)}")
    cases = [
        ("正常追加", {"2026-12-17"}, 100, {"2026-12-17", "2026-12-18"}, 200, True),
        ("丢日期拒绝", {"2026-12-16", "2026-12-17"}, 200, {"2026-12-17", "2026-12-18"}, 200, False),
        ("行数倒退拒绝", {"2026-12-17"}, 100, {"2026-12-17", "2026-12-18"}, 90, False),
        ("首日从零", set(), 0, {"2026-12-17"}, 100, True),
    ]
    for name, od, orr, md, mr, want in cases:
        ok, why = dates_guard(od, orr, md, mr)
        assert ok == want, (name, ok, why)
        print(f"  [PASS] dates守卫-{name}: ok={ok} {why}")
    print("SELF-CHECK PASS: 检查表冻结自检通过 (未联网, 未改源码/工作流)")
    print("formal_pass=0 (非交易项, 只列清单)")

if __name__ == "__main__":
    main()
