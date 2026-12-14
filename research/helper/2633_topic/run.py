#!/usr/bin/env python3
"""2633 incremental index 2624-2628. Reads each results.json, checks spot numbers
against HELPER_TODO conclusions (2026-12-14 16:36, verbatim below), writes
report.md/output.txt/results.json in this directory. formal_pass=0.
2624-2628 results.json pulled from repo research/helper/{2624..2628}_topic/
via PAT get-file (status 200; 2626 1.44MB via get-blob)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else HERE

ROWS = [
 (2624, "申万分片拉取第6批",
  "第6批500只http200=360（0.72，无403/429）、有申万277只，活跃成功277/323=0.8576未过90%门，剩余任务口径346/算术未触及146，正式过线0"),
 (2625, "W4奇2026Q1事件时序对照",
  "后段聚集偶独有（奇4事件全季散布跨度比0.8364/两等分[2,2]，偶5事件跨度比0.4182/[0,5]，两半末事件同03-27），只诊断正式过线0"),
 (2626, "冷门非正层top正槽再下一年延续",
  "两半两档同判单年爆发后熄火（top5再下一年比奇-0.0906/偶-0.0527、top10奇-0.0654/偶-0.1082，四格再进top5全0），只诊断正式过线0"),
 (2627, "申万累计覆盖更新含2619重试",
  "合并至2614+2619累计尝试2200、有申万1672，活跃成功0.9038点估计过门但Wilson下限0.8895未过，缺口528，仅活跃已映射子集可用，正式过线0"),
 (2628, "增量索引2619-2623",
  "增量索引2619-2623共5行、25项核对全过，正式过线0"),
]

def load(n):
    for p in [os.path.join(SRC, f"src_{n}_results.json"),
              os.path.join(SRC, f"{n}_results.json"),
              os.path.join(SRC, f"helper{n}", "results.json"),
              os.path.join(SRC, f"helper{n}", "out", "results.json"),
              os.path.join(HERE, f"src_{n}_results.json"),
              os.path.join(HERE, f"{n}_results.json")]:
        if os.path.exists(p):
            d = json.load(open(p, encoding="utf-8"))
            if isinstance(d, dict) and "content" in d and "formal_pass" not in d:
                continue  # PAT get-file wrapper, not the results itself
            return d
    raise FileNotFoundError(f"{n} results.json not found under {SRC}")

def spots(n, d):
    if n == 2624:
        f, cov, rem = d["fetch"], d["coverage"], d["remaining"]
        assert f["stopped_http"] is None  # 无403/429
        a = cov["active"]["with_of_active_http200"]
        return {"attempted": str(f["attempted"]), "http200": str(f["http200"]),
                "success_rate": f"{f['success_rate']:g}",
                "with_sw": str(cov["with_sw"]),
                "active_frac": f"{a['k']}/{a['n']}", "active_rate": f"{a['rate']:.4f}",
                "remaining_task": str(rem["task_caliber"]),
                "untouched": str(rem["arithmetic_untouched"])}
    if n == 2625:
        t = d["timing2625"]; o, e = t["odd"], t["even"]
        assert t["contrast"]["parity_verdict"].startswith("后段聚集偶独有")
        assert o["judgement"]["quarter_position"] == "全季散布"
        assert e["judgement"]["quarter_position"] == "后段聚集"
        assert o["last_date"] == e["last_date"] == "2026-03-27"
        return {"verdict": "后段聚集偶独有",
                "odd_n": str(o["n_events"]), "odd_span": f"{o['span_ratio']:.4f}",
                "odd_halves": str(o["halves_events"]).replace(" ", ""),
                "even_n": str(e["n_events"]), "even_span": f"{e['span_ratio']:.4f}",
                "even_halves": str(e["halves_events"]).replace(" ", ""),
                "last_date": o["last_date"][5:]}
    if n == 2626:
        v = d["verdict2626"]; tiers = v["tiers"]
        assert v["verdict"].startswith("单年爆发后熄火")
        assert all(tiers[h][t]["n_in_nextnext_top5"] == 0
                   for h in ("odd", "even") for t in ("top5", "top10"))  # 四格再进top5全0
        return {"verdict": "单年爆发后熄火",
                "top5_odd": f"{tiers['odd']['top5']['ratio_sum']:.4f}",
                "top5_even": f"{tiers['even']['top5']['ratio_sum']:.4f}",
                "top10_odd": f"{tiers['odd']['top10']['ratio_sum']:.4f}",
                "top10_even": f"{tiers['even']['top10']['ratio_sum']:.4f}",
                "reenter_top5_total": "0"}
    if n == 2627:
        cu, cov = d["cumulative"], d["coverage"]["with_of_active_http200"]
        return {"attempted": str(cu["attempted"]), "with_sw": str(cu["with_sw"]),
                "active_rate": f"{cov['rate']:.4f}", "wilson_lo": f"{cov['wilson95'][0]:.4f}",
                "gap": str(cu["gap"])}
    return {"row_count": str(d["row_count"]), "checks": f"{d['checks_pass']}/{d['checks_total']}",
            "formal_total": str(d["formal_pass_total"])}

rows, lines, checks_pass = [], [], 0
for n, theme, concl in ROWS:
    d = load(n)
    sp = spots(n, d)
    # 5 checks per row: formal_pass==0; conclusion ends 正式过线0; all spot
    # numbers appear in conclusion; theme non-empty; id in range
    c = [d.get("formal_pass") == 0,
         concl.endswith("正式过线0"),
         all(v in concl or v.lstrip("+-") in concl or v.split("/")[0] in concl
             for v in sp.values()),
         bool(theme), 2624 <= n <= 2628]
    checks_pass += sum(c)
    rows.append({"id": n, "theme": theme, "conclusion": concl,
                 "formal_pass": d.get("formal_pass"), "formal_pass_source": "results.json",
                 "pass": "否", "source": "HELPER_TODO✅", "spot_numbers": sp,
                 "consistent": all(c)})
    lines.append(f"{n} formal_pass={d.get('formal_pass')} spot_numbers={json.dumps(sp, ensure_ascii=False)} consistent={all(c)}")

checks_total = 25
assert checks_pass == checks_total, f"checks {checks_pass}/{checks_total}"
out = {"task": "2633 incremental index 2624-2628, formal_pass=0", "rows": rows,
       "row_count": 5, "formal_pass_total": sum(r["formal_pass"] for r in rows),
       "todo_checked": 5, "checks_total": checks_total, "checks_pass": checks_pass,
       "formal_pass": 0}
lines += [f"row_count=5 formal_pass_total=0 checks={checks_pass}/{checks_total} formal_pass=0",
          "conclusion: 2624-2628 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。"]
open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
json.dump(out, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

idx = "\n".join(f"| {r['id']} | {r['theme']} | {r['conclusion']} | 否（formal_pass=0） |" for r in rows)
report = f"""# 2633 增量索引2624-2628：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2624-2628）；HELPER_TODO.md 带✅ 5/5 |
| 区间 | 索引覆盖编号 2624-2628；各原项区间见各自 report，本项未重跑 |
| 宇宙与 ST/退市口径 | 不适用（索引非回测）；沿各原项口径，逐项差异未核实 |
| 入场与离场时点 | 不适用（索引非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（本项未做）；成本相关见各原项 |
| 终值中位 p10 p90 | 不适用（本项未做）；数字均为引用各原项 TODO/results.json 结论，非本项新算 |
| 最大回撤 | 不适用（本项未做） |
| 两段（2021–23／2024–26） | 不适用（本项未做） |
| 逐年 | 不适用（本项未做） |
| 按周等权 t 值 | 不适用（本项未做） |
| 对照组及差值 t 值 | 不适用（本项未做） |
| 滚动样本外 | 不适用（本项未做） |
| 结论一句 | 2624-2628 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。 |

可复跑命令：`python3 run.py [源目录]`（同目录，输出 output.txt/results.json/report.md；默认源目录为本目录，须含 src_2624_results.json..src_2628_results.json 或 2624_results.json..2628_results.json，或源目录下 helper2624..helper2628 的 results.json/out/results.json，仓库内单独 checkout 时须传含该结构的本地源目录）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO✅结论原文） | 是否过线 |
|---|---|---|---|
{idx}

## 核对（如实）

- 行数 5，编号 2624-2628 连续；formal_pass 合计 0，正式过线 0。来源：2624-2628 各 results.json 顶层 formal_pass 均为 0，逐项取原值，不猜。2624-2628 的 results.json 均已用 PAT 从仓库 research/helper/2624_topic/..2628_topic/ 拉取（status 200，2626 为 1.44MB 走 get-blob，sha ae668567dea905ed3e92d7c58e15af5f7b83f55c）；TODO 结论原文取自 PAT 拉取的 research/HELPER_TODO.md（1.13MB 走 get-blob，sha 4c08609d086d57aee3315da4860d86842f600548）2624-2628 行✅后文本。
- 每项关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论原文子串核对（2624 第6批500只http200=360成功率0.72且stopped_http=None无403/429、有申万277、活跃成功277/323=0.8576、剩余任务口径346/算术未触及146，2625 后段聚集偶独有、奇4事件全季散布跨度比0.8364两等分[2,2]、偶5事件跨度比0.4182/[0,5]、两半末事件同03-27，2626 两半两档同判单年爆发后熄火、top5再下一年比奇-0.0906/偶-0.0527、top10奇-0.0654/偶-0.1082、四格再进top5全0，2627 累计尝试2200有申万1672、活跃成功0.9038、Wilson下限0.8895、缺口528，2628 5行与25项核对全过），见 output.txt spot_numbers 行；逐项一致 5/5，无不一致。
- 脚本 checks 25/25 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/核实/归因项为策略，未核实项沿原结论标注。
"""
open(os.path.join(HERE, "report.md"), "w", encoding="utf-8").write(report)
print("\n".join(lines))
