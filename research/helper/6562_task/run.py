#!/usr/bin/env python3
"""6562 isST回填源2824验收合成验证 (只打印, 不接真源, 不写账).

机制: 62/632/W4 纸面门依赖 PIT isST; 缺口 2026-12-09~12-17 共7交易日
22336行 isST/amount/turnover 整段空 (6498已核实), 维持 fail-closed
HOLD 0/30. 新源须过2824验收才重开 (6558触发), 且自次一信号日起记、
不回填 gap hold 行. 本脚本只用合成源证明验收清单可判定:
合格合成源 PASS, 其余缺陷源逐一 REJECT/STOP. 真源仍不存在, HOLD不变.
"""
import copy

# ---- 冻结期望 (6498/6531) ----
EXPECTED = {  # 交易日 -> 缺口行数
    "2026-12-09": 3192, "2026-12-10": 3192, "2026-12-11": 3191,
    "2026-12-14": 3191, "2026-12-15": 3191, "2026-12-16": 3189,
    "2026-12-17": 3190,
}
ANCHOR_DATE = "2026-12-08"   # 最后齐全日, 缺口0; isST齐全724/731日
FIELDS = ("isST", "amount", "turnover")

def qualified_source():
    """合格合成源: 全覆盖/生效日口径/源标注齐/对账一致/provenance齐."""
    days = {}
    for d, n in EXPECTED.items():
        days[d] = {"rows": n, "nonnull": {f: n for f in FIELDS},
                   "isST_source_nonempty": n}
    return {
        "name": "SYNTHETIC_qualified",
        "days": days,
        "date_semantics": "effective_date",      # ST生效日, 非公告日
        "anchor_date": ANCHOR_DATE,
        "anchor_recon_mismatches": 0,            # 与12-08齐全期对账冲突数
        "anchor_codes_missing": 0,
        "unknown_policy": "fail_closed",         # 未知=None/剔除, 绝不填False
        "unknown_filled_false": 0,
        "provenance": {"source": "synthetic", "fetched_at": "SYNTHETIC",
                       "query": "synthetic", "manifest_hash": "synthetic",
                       "row_count_declared": sum(EXPECTED.values())},
        "http_statuses": [200],
        "partial_ingested_rows": 0,
    }

# ---- 2824验收清单 (冻结版, 任一不过即REJECT; 403/429为STOP) ----
def check(src):
    """返回 (verdict, [(gate, ok, reason), ...]). 只判定, 不入账."""
    gates = []
    # G1 覆盖漏斗: 7天逐日行数==期望, 三字段逐日全非空
    cov_ok, cov_msg = True, []
    for d, n in EXPECTED.items():
        day = src["days"].get(d)
        if day is None:
            cov_ok = False; cov_msg.append(f"{d}缺失"); continue
        if day["rows"] != n:
            cov_ok = False; cov_msg.append(f"{d}行数{day['rows']}!={n}")
        for f in FIELDS:
            if day["nonnull"].get(f, 0) != n:
                cov_ok = False
                cov_msg.append(f"{d}.{f}非空{day['nonnull'].get(f,0)}!={n}")
    total = sum(v["rows"] for v in src["days"].values())
    gates.append(("G1覆盖漏斗", cov_ok,
                  f"天数{len(src['days'])}/7 总行{total}/{sum(EXPECTED.values())} "
                  + ("逐日行数与isST/amount/turnover非空全齐" if cov_ok
                     else ";".join(cov_msg))))
    # G2 生效日口径: announcementTime公告日 != ST生效日 (cninfo不采先例)
    ok = src["date_semantics"] == "effective_date"
    gates.append(("G2生效日口径", ok,
                  f"date_semantics={src['date_semantics']}"
                  + ("" if ok else " 公告日冒充生效日, PIT错位, 不采")))
    # G3 源标注: isST_source逐行非空
    bad = [d for d, n in EXPECTED.items()
           if src["days"].get(d, {}).get("isST_source_nonempty", 0) != n]
    gates.append(("G3源标注isST_source", not bad,
                  "逐行非空" if not bad else f"缺标注日:{','.join(bad)}"))
    # G4 与齐全期对账: 锚=12-08, 冲突/缺码须为0
    ok = (src["anchor_date"] == ANCHOR_DATE
          and src["anchor_recon_mismatches"] == 0
          and src["anchor_codes_missing"] == 0)
    gates.append(("G4齐全期对账", ok,
                  f"anchor={src['anchor_date']} 冲突{src['anchor_recon_mismatches']} "
                  f"缺码{src['anchor_codes_missing']}"
                  + ("" if ok else " 与齐全期不一致, 源不可信")))
    # G5 fail-closed: 未知不得填False (填False=把未知ST当非ST放行)
    ok = (src["unknown_policy"] == "fail_closed"
          and src["unknown_filled_false"] == 0)
    gates.append(("G5 fail-closed", ok,
                  f"policy={src['unknown_policy']} 未知填False={src['unknown_filled_false']}行"
                  + ("" if ok else " fail-open, 须fail-closed")))
    # G6 provenance入账: 来源/抓取时点/查询/清单哈希/声明行数齐且对得上
    p = src["provenance"]
    ok = all(p.get(k) for k in ("source", "fetched_at", "query", "manifest_hash")) \
        and p.get("row_count_declared") == sum(EXPECTED.values())
    gates.append(("G6 provenance", ok,
                  f"字段{sorted(p)} 声明行数{p.get('row_count_declared')}"
                  + ("" if ok else " provenance不齐/行数对不上")))
    # G7 403/429停手: 出现即STOP, 不重试、不部分入账、记录
    limited = [s for s in src["http_statuses"] if s in (403, 429)]
    ok = not limited and src["partial_ingested_rows"] == 0
    gates.append(("G7 403/429停手", ok,
                  f"statuses={src['http_statuses']} 部分入账{src['partial_ingested_rows']}行"
                  + ("" if ok else " 限流:停手不重试不部分入账, 记录待下轮")))
    if limited:
        verdict = "STOP"          # 停手, 本轮不判定通过, 更不入账
    elif all(g[1] for g in gates):
        verdict = "PASS"
    else:
        verdict = "REJECT"
    return verdict, gates

def scenarios():
    base = qualified_source()
    out = [("①合格合成源", base, "PASS")]
    s = copy.deepcopy(base); s["name"] = "SYNTHETIC_announcement_date"
    s["date_semantics"] = "announcementTime"
    out.append(("②公告日冒充生效日(cninfo型)", s, "REJECT"))
    s = copy.deepcopy(base); del s["days"]["2026-12-16"]
    s["days"]["2026-12-17"]["rows"] = 3000
    s["days"]["2026-12-17"]["nonnull"] = {f: 3000 for f in FIELDS}
    s["days"]["2026-12-17"]["isST_source_nonempty"] = 3000
    out.append(("③覆盖缺1天且行数不足", s, "REJECT"))
    s = copy.deepcopy(base)
    for d in s["days"]:
        s["days"][d]["isST_source_nonempty"] = 0
    out.append(("④isST_source缺失", s, "REJECT"))
    s = copy.deepcopy(base); s["anchor_recon_mismatches"] = 17
    out.append(("⑤与齐全期12-08对账冲突17处", s, "REJECT"))
    s = copy.deepcopy(base); s["unknown_policy"] = "fill_false"
    s["unknown_filled_false"] = 22336
    out.append(("⑥未知填False(fail-open)", s, "REJECT"))
    s = copy.deepcopy(base); s["http_statuses"] = [200, 429]
    out.append(("⑦抓取中出现429", s, "STOP"))
    return out

def main():
    print("6562 isST回填源2824验收合成验证 (只打印, 不接真源, 不入账)")
    print(f"缺口期望: {len(EXPECTED)}交易日 {sum(EXPECTED.values())}行 "
          f"逐日{list(EXPECTED.values())}; 锚齐全日{ANCHOR_DATE}(缺口0)")
    print("触发(6558): 可核实PIT源过验收才重开62/632/W4, 自次一信号日起记, "
          "不回填gap hold行; cninfo公告日/Tencent未核实探针不采(6498)")
    print()
    results = []
    for label, src, expect in scenarios():
        verdict, gates = check(src)
        results.append((label, verdict, expect))
        print(f"[{label}] 判定={verdict} (期望{expect})")
        for name, ok, reason in gates:
            print(f"  {'✓' if ok else '✗'} {name}: {reason}")
        if verdict == "PASS":
            print("  → 可重开判定(仅合成): 真源若同此全过, 才解除HOLD; "
                  "本合成源本身不解除任何HOLD")
        elif verdict == "STOP":
            print("  → 停手: 不重试、不部分入账、记录; HOLD不变")
        else:
            print("  → REJECT: 不入账; HOLD不变")
        print()
    print("汇总:")
    for label, verdict, expect in results:
        print(f"  {label}: {verdict} (期望{expect}) "
              f"{'一致' if verdict == expect else '不一致!'}")
    assert all(v == e for _, v, e in results), "场景判定与期望不一致"
    print()
    print("验收清单冻结版 (2824, 全过才解除HOLD):")
    print("  G1覆盖漏斗 7天逐日行数==期望且isST/amount/turnover逐行非空, 打印漏斗")
    print("  G2生效日口径 date_semantics=effective_date, 公告日(announcementTime)不采")
    print("  G3源标注 isST_source逐行非空")
    print("  G4齐全期对账 锚2026-12-08冲突0缺码0")
    print("  G5 fail-closed 未知=None/剔除, 未知填False=0行")
    print("  G6 provenance 来源/抓取时点/查询/清单哈希齐, 声明行数=22336")
    print("  G7 403/429停手 出现即STOP不重试不部分入账并记录")
    print("  重开规则: 全过→自次一信号日起记62/632/W4纸面, gap hold行永不回填")
    print()
    print("结论: 合成验证只证清单可判定(1 PASS/5 REJECT/1 STOP与期望全一致); "
          "真源仍不存在(cninfo公告日不采/Tencent全量限流未核实/supplement不存在), "
          "62/632/W4维持fail-closed HOLD 0/30不变. formal_pass=0")

if __name__ == "__main__":
    main()
