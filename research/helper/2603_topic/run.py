#!/usr/bin/env python3
"""2603 增量索引2594-2598：核对各results.json formal_pass与关键数字，生成report/output/results。
用法: python3 run.py [源目录]  # 源目录含 helper2594..helper2598/results.json
默认源目录: ~/workspace
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/workspace")

ROWS = [
 (2594, "W4低开带偶近段衰减复核",
  "偶衰减非信号枯竭（季均信号4.1667→6.0833）、负项集中2026Q2单季-0.1568占负和0.9965，但典型季带log中位+0.0058远薄于奇+0.0453，只诊断正式过线0"),
 (2595, "申万分片拉取第3批",
  "第3批500只http200=356（0.712，无403/429，断连144）、有申万行276只，活跃成功口径覆盖0.8846仍未过90%门，剩余1846只，正式过线0"),
 (2596, "冷门池收益剔top股复核",
  "池收益非单股翻号，剔top5后几何终值奇1.3182/偶1.4696仍>1，单股主导的是选票增量不是池收益，只诊断正式过线0"),
 (2597, "W4带项成本平衡逐年",
  "W4带项增量成本垫近段两半均变薄，偶δ+2.6856%→+0.4386%且2026平衡往返0.2617%已低于基准无垫，只压力正式过线0"),
 (2598, "增量索引2589-2593",
  "增量索引2589-2593共5行、25项核对全过，正式过线0"),
]

def load(i):
    with open(os.path.join(SRC, f"helper{i}", "results.json")) as f:
        return json.load(f)

def spots(i, r):
    if i == 2594:
        sb = r["universes"]["even"]["signal_by_quarter"]
        s2123 = [v["w4_signals_raw"] for k, v in sorted(sb.items()) if k[:4] in ("2021","2022","2023")]
        s2426 = [v["w4_signals_raw"] for k, v in sorted(sb.items()) if k[:4] in ("2024","2025","2026")]
        de = r["universes"]["even"]["decay"]["0.005"]
        do = r["universes"]["odd"]["decay"]["0.005"]
        return {"sig_mean_2123": f"{sum(s2123)/len(s2123):.4f}",
                "sig_mean_2426": f"{sum(s2426)/len(s2426):.4f}",
                "worst_q": de["worst_q"], "worst_log": f"{de['worst_log']:.4f}",
                "worst_share_neg": f"{de['worst_share_neg']:.4f}",
                "median_q_even": f"{de['median_q_log']:+.4f}",
                "median_q_odd": f"{do['median_q_log']:+.4f}"}
    if i == 2595:
        return {"attempted": str(r["fetch"]["attempted"]),
                "http200": str(r["fetch"]["http200"]),
                "success_rate": f"{r['fetch']['success_rate']:.3f}",
                "stopped_http": str(r["fetch"]["stopped_http"]),
                "failed": str(r["fetch"]["failed"]),
                "with_sw": str(r["coverage"]["with_sw"]),
                "active_cov": f"{r['coverage']['active']['with_of_active_http200']['rate']:.4f}",
                "remaining": str(r["remaining"]["task_caliber"])}
    if i == 2596:
        return {"ex_top5_geo_odd": f"{r['universes']['odd']['attribution']['pool2596']['removals']['ex_top5']['remaining_geomean_term']:.4f}",
                "ex_top5_geo_even": f"{r['universes']['even']['attribution']['pool2596']['removals']['ex_top5']['remaining_geomean_term']:.4f}"}
    if i == 2597:
        e = r["universes"]["even"]
        return {"delta_2123_pct": f"{e['segments']['2021-2023']['delta_cushion_roundtrip']*100:+.4f}%",
                "delta_2426_pct": f"{e['segments']['2024-2026']['delta_cushion_roundtrip']*100:+.4f}%",
                "breakeven_2026_pct": f"{e['yearly']['2026']['breakeven_total_roundtrip']*100:.4f}%",
                "delta_odd_2123_pct": f"{r['universes']['odd']['segments']['2021-2023']['delta_cushion_roundtrip']*100:+.4f}%",
                "delta_odd_2426_pct": f"{r['universes']['odd']['segments']['2024-2026']['delta_cushion_roundtrip']*100:+.4f}%"}
    return {"row_count": str(r["row_count"]), "checks": f"{r['checks_pass']}/{r['checks_total']}",
            "formal_total": str(r["formal_pass_total"])}

EXPECT = {
 2594: ["4.1667", "6.0833", "2026Q2", "-0.1568", "0.9965", "+0.0058", "+0.0453"],
 2595: ["500", "356", "0.712", "144", "276", "0.8846", "90%", "1846"],
 2596: ["1.3182", "1.4696"],
 2597: ["+2.6856%", "+0.4386%", "0.2617%"],
 2598: ["5行", "25项"],
}

checks, lines, rows_out = [], [], []
for i, theme, concl in ROWS:
    r = load(i); sp = spots(i, r)
    lines.append(f"spot_numbers {i}: " + " ".join(f"{k}={v}" for k, v in sp.items()))
    c1 = r.get("formal_pass") == 0
    c2 = "正式过线0" in concl
    if i == 2594:
        c3 = (sp == {"sig_mean_2123": "4.1667", "sig_mean_2426": "6.0833",
                     "worst_q": "2026Q2", "worst_log": "-0.1568",
                     "worst_share_neg": "0.9965", "median_q_even": "+0.0058",
                     "median_q_odd": "+0.0453"}
              and float(sp["sig_mean_2426"]) > float(sp["sig_mean_2123"])
              and all(e in concl for e in EXPECT[i]))
    elif i == 2595:
        c3 = (sp == {"attempted": "500", "http200": "356", "success_rate": "0.712",
                     "stopped_http": "None", "failed": "144", "with_sw": "276",
                     "active_cov": "0.8846", "remaining": "1846"}
              and float(sp["active_cov"]) < 0.90
              and all(e in concl for e in EXPECT[i]))
    elif i == 2596:
        c3 = (sp == {"ex_top5_geo_odd": "1.3182", "ex_top5_geo_even": "1.4696"}
              and float(sp["ex_top5_geo_odd"]) > 1 and float(sp["ex_top5_geo_even"]) > 1
              and all(e in concl for e in EXPECT[i]))
    elif i == 2597:
        c3 = (sp["delta_2123_pct"] == "+2.6856%" and sp["delta_2426_pct"] == "+0.4386%"
              and sp["breakeven_2026_pct"] == "0.2617%"
              and float(sp["breakeven_2026_pct"].rstrip("%")) < 0.5
              and float(sp["delta_odd_2426_pct"].rstrip("%")) < float(sp["delta_odd_2123_pct"].rstrip("%"))
              and all(e in concl for e in EXPECT[i]))
    else:
        c3 = sp["row_count"] == "5" and sp["checks"] == "25/25" and sp["formal_total"] == "0" \
             and all(e in concl for e in EXPECT[i])
    c4 = len(theme) > 0 and i in range(2594, 2599)
    c5 = c1 and c2
    for name, ok in [("formal_pass=0", c1), ("结论含正式过线0", c2),
                     ("关键数字results与TODO一致", c3), ("编号主题齐全", c4),
                     ("是否过线=否", c5)]:
        checks.append((i, name, bool(ok)))
    rows_out.append({"id": i, "theme": theme, "conclusion": concl,
                     "formal_pass": r.get("formal_pass"),
                     "formal_pass_source": "results.json", "pass": "否",
                     "source": "HELPER_TODO✅", "spot_numbers": sp,
                     "consistent": bool(c1 and c2 and c3)})

n_pass = sum(1 for _, _, ok in checks if ok)
lines += [f"check {i} {name}: {'PASS' if ok else 'FAIL'}" for i, name, ok in checks]
lines.append(f"rows=5 ids=2594-2598 formal_pass_total={sum(x['formal_pass'] for x in rows_out)} consistent={sum(x['consistent'] for x in rows_out)}/5")
lines.append(f"checks {n_pass}/{len(checks)}")
out = "\n".join(lines) + "\n"
open(os.path.join(HERE, "output.txt"), "w").write(out)
print(out, end="")
assert n_pass == len(checks) == 25, "checks not all pass"

res = {"task": "2603 incremental index 2594-2598, formal_pass=0", "rows": rows_out,
       "row_count": 5, "formal_pass_total": 0, "todo_checked": 5,
       "checks_total": len(checks), "checks_pass": n_pass, "formal_pass": 0}
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=2)

tbl = "\n".join(f"| {x['id']} | {x['theme']} | {x['conclusion']} | 否（formal_pass=0） |"
                for x in rows_out)
report = f"""# 2603 增量索引2594-2598：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2594-2598）；HELPER_TODO.md 带✅ 5/5 |
| 区间 | 索引覆盖编号 2594-2598；各原项区间见各自 report，本项未重跑 |
| 宇宙与 ST/退市口径 | 不适用（索引非回测）；沿各原项口径，逐项差异未核实 |
| 入场与离场时点 | 不适用（索引非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（本项未做）；成本相关见各原项 |
| 终值中位 p10 p90 | 不适用（本项未做）；数字均为引用各原项 TODO/results.json 结论，非本项新算 |
| 最大回撤 | 不适用（本项未做） |
| 两段（2021–23／2024–26） | 不适用（本项未做）；2594/2597 两段见索引行 |
| 逐年 | 不适用（本项未做）；2597 2026 平衡往返见索引行 |
| 按周等权 t 值 | 不适用（本项未做） |
| 对照组及差值 t 值 | 不适用（本项未做）；2596 池收益剔top5 见索引行 |
| 滚动样本外 | 不适用（本项未做） |
| 结论一句 | 2594-2598 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。 |

可复跑命令：`python3 run.py [源目录]`（同目录，输出 output.txt/results.json/report.md；默认源目录为 ~/workspace，须含 helper2594..helper2598/results.json，仓库内单独 checkout 时须传含该结构的本地源目录）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO✅结论原文） | 是否过线 |
|---|---|---|---|
{tbl}

## 核对（如实）

- 行数 5，编号 2594-2598 连续；formal_pass 合计 0，正式过线 0。来源：2594-2598 本地落盘 results.json 顶层 formal_pass 均为 0，逐项取原值，不猜。
- 每项关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论原文子串核对（2594 偶季均信号4.1667→6.0833、最差季2026Q2 -0.1568占负和0.9965、季带log中位偶+0.0058/奇+0.0453，2595 500只http200=356成功率0.712无403/429断连144、有申万行276、活跃成功口径0.8846<90%、剩余1846，2596 剔top5几何终值奇1.3182/偶1.4696均>1，2597 偶δ+2.6856%→+0.4386%、2026平衡往返0.2617%<0.5%基准，2598 5行与25/25），见 output.txt spot_numbers 行；逐项一致 5/5，无不一致。
- 脚本 checks {n_pass}/{len(checks)} 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/核实/归因项为策略，未核实项沿原结论标注。
"""
open(os.path.join(HERE, "report.md"), "w").write(report)
print("wrote report.md results.json output.txt")
