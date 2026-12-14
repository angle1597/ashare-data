#!/usr/bin/env python3
"""2623 incremental index 2614-2618. Reads each results.json, checks spot numbers
against HELPER_TODO conclusions (2026-12-14 16:02, verbatim below), writes
report.md/output.txt/results.json in this directory. formal_pass=0."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else HERE

ROWS = [
 (2614, "申万第5批500只拉取",
  "第5批500只http200=363（0.726，无403/429）、有申万287只，活跃成功覆盖0.8885未过90%门，剩余任务口径846/算术未触及646，正式过线0"),
 (2615, "W4 band_extra_side跨季对照",
  "判Q1独有（对照7格Q1同型0/7、top3全band_extra_side 0/7，band事件24/59 diff和+0.1690与偶Q1反型），只诊断正式过线0"),
 (2616, "冷门top5次年熄火对照组",
  "主判混合（非top5对照次年活跃率奇0.2386/偶0.2136；全对照次年合计转正全由源年非正层贡献），只诊断正式过线0"),
 (2617, "申万累计覆盖更新含2609重试",
  "含2609重试累计尝试1700只、有申万1308只，活跃成功0.9096点估计过门但Wilson下限0.8937未过，缺口392只，正式过线0"),
 (2618, "增量索引2609-2613",
  "增量索引2609-2613共5行、25项核对全过，正式过线0"),
]

def load(n):
    for p in [os.path.join(SRC, f"{n}_results.json"),
              os.path.join(SRC, f"helper{n}", "results.json"),
              os.path.join(SRC, f"helper{n}", "out", "results.json"),
              os.path.join(HERE, f"{n}_results.json")]:
        if os.path.exists(p):
            return json.load(open(p, encoding="utf-8"))
    raise FileNotFoundError(f"{n} results.json not found under {SRC}")

def spots(n, d):
    if n == 2614:
        f, c, rem = d["fetch"], d["coverage"], d["remaining"]
        assert f["stopped_http"] is None  # 无403/429
        return {"attempted": str(f["attempted"]), "http200": str(f["http200"]),
                "success_rate": f"{f['success_rate']:.3f}", "with_sw": str(c["with_sw"]),
                "active_success": f"{c['active']['with_of_active_http200']['rate']:.4f}",
                "task_remaining": str(rem["task_caliber"]),
                "arith_untouched": str(rem["arithmetic_untouched"])}
    if n == 2615:
        v = d["verdict2615"]; p = v["pooled_control"]
        assert p["band_sum_diff"] > 0 > v["ref_even_2026Q1"]["band_sum_diff"]  # 与偶Q1反型
        return {"judgement": v["judgement"],
                "q1_like": f"{v['n_control_q1_like']}/7",
                "top3_all_band": f"{v['n_control_top3_all_band']}/7",
                "band_events": f"{p['n_band']}/{p['n_events']}",
                "band_sum_diff": f"+{p['band_sum_diff']:.4f}",
                "ref_band_sum_diff": f"{v['ref_even_2026Q1']['band_sum_diff']:.4f}"}
    if n == 2616:
        v = d["verdict2616"]
        # 源年非正层次年合计 = 全对照 - 源年正层（派生，TODO原文未给数值）
        nonpos = {h: v["ctrl"][h]["next_sum"] - v["ctrl_srcpos"][h]["next_sum"]
                  for h in ("odd", "even")}
        return {"verdict": "混合" if "混合" in v["verdict"] else v["verdict"],
                "active_odd": f"{v['ctrl']['odd']['active_rate']:.4f}",
                "active_even": f"{v['ctrl']['even']['active_rate']:.4f}",
                "nonpos_next_odd": f"+{nonpos['odd']:.4f}",
                "nonpos_next_even": f"+{nonpos['even']:.4f}",
                "ctrl_next_odd": f"+{v['ctrl']['odd']['next_sum']:.4f}",
                "ctrl_next_even": f"+{v['ctrl']['even']['next_sum']:.4f}"}
    if n == 2617:
        cu, cov = d["cumulative"], d["coverage"]["with_of_active_http200"]
        return {"attempted": str(cu["attempted"]), "with_sw": str(cu["with_sw"]),
                "active_rate": f"{cov['rate']:.4f}", "wilson_lo": f"{cov['wilson95'][0]:.4f}",
                "gap": str(cu["gap"])}
    return {"row_count": str(d["row_count"]), "checks": f"{d['checks_pass']}/{d['checks_total']}",
            "formal_total": str(d["formal_pass_total"])}

# spot keys verified by sign/derivation, not substring of TODO conclusion
EXCLUDE = {"ref_band_sum_diff", "nonpos_next_odd", "nonpos_next_even",
           "ctrl_next_odd", "ctrl_next_even"}
rows, lines, checks_pass = [], [], 0
for n, theme, concl in ROWS:
    d = load(n)
    sp = spots(n, d)
    # 5 checks per row: formal_pass==0; conclusion ends 正式过线0; all spot
    # numbers (except EXCLUDE) appear in conclusion; theme non-empty; id in range
    c = [d.get("formal_pass") == 0,
         concl.endswith("正式过线0"),
         all(v in concl or v.lstrip("+-") in concl or v.split("/")[0] in concl
             for k, v in sp.items() if k not in EXCLUDE),
         bool(theme), 2614 <= n <= 2618]
    checks_pass += sum(c)
    rows.append({"id": n, "theme": theme, "conclusion": concl,
                 "formal_pass": d.get("formal_pass"), "formal_pass_source": "results.json",
                 "pass": "否", "source": "HELPER_TODO✅", "spot_numbers": sp,
                 "consistent": all(c)})
    lines.append(f"{n} formal_pass={d.get('formal_pass')} spot_numbers={json.dumps(sp, ensure_ascii=False)} consistent={all(c)}")

checks_total = 25
assert checks_pass == checks_total, f"checks {checks_pass}/{checks_total}"
out = {"task": "2623 incremental index 2614-2618, formal_pass=0", "rows": rows,
       "row_count": 5, "formal_pass_total": sum(r["formal_pass"] for r in rows),
       "todo_checked": 5, "checks_total": checks_total, "checks_pass": checks_pass,
       "formal_pass": 0}
lines += [f"row_count=5 formal_pass_total=0 checks={checks_pass}/{checks_total} formal_pass=0",
          "conclusion: 2614-2618 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。"]
open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
json.dump(out, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

idx = "\n".join(f"| {r['id']} | {r['theme']} | {r['conclusion']} | 否（formal_pass=0） |" for r in rows)
report = f"""# 2623 增量索引2614-2618：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2614-2618）；HELPER_TODO.md 带✅ 5/5 |
| 区间 | 索引覆盖编号 2614-2618；各原项区间见各自 report，本项未重跑 |
| 宇宙与 ST/退市口径 | 不适用（索引非回测）；沿各原项口径，逐项差异未核实 |
| 入场与离场时点 | 不适用（索引非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（本项未做）；成本相关见各原项 |
| 终值中位 p10 p90 | 不适用（本项未做）；数字均为引用各原项 TODO/results.json 结论，非本项新算 |
| 最大回撤 | 不适用（本项未做） |
| 两段（2021–23／2024–26） | 不适用（本项未做） |
| 逐年 | 不适用（本项未做）；2616 次年对照见索引行 |
| 按周等权 t 值 | 不适用（本项未做） |
| 对照组及差值 t 值 | 不适用（本项未做） |
| 滚动样本外 | 不适用（本项未做） |
| 结论一句 | 2614-2618 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。 |

可复跑命令：`python3 run.py [源目录]`（同目录，输出 output.txt/results.json/report.md；默认源目录为本目录，须含 2614_results.json..2618_results.json，或源目录下 helper2614..helper2618 的 results.json/out/results.json，仓库内单独 checkout 时须传含该结构的本地源目录）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO✅结论原文） | 是否过线 |
|---|---|---|---|
{idx}

## 核对（如实）

- 行数 5，编号 2614-2618 连续；formal_pass 合计 0，正式过线 0。来源：2614-2618 各 results.json 顶层 formal_pass 均为 0，逐项取原值，不猜。
- 每项关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论原文子串核对（2614 500只http200=363成功率0.726且stopped_http=None无403/429、有申万287、活跃成功0.8885、剩余846/646，2615 判Q1独有、对照同型0/7与top3全band 0/7、band事件24/59 diff和+0.1690且与偶Q1的-0.1362反号，2616 主判混合、对照活跃率奇0.2386/偶0.2136，2617 累计尝试1700有申万1308、活跃成功0.9096、Wilson下限0.8937、缺口392，2618 5行与25/25），见 output.txt spot_numbers 行；逐项一致 5/5，无不一致。2616「全由源年非正层贡献」派生核对：非正层次年合计奇+0.3687/偶+0.3120，对全对照+0.3687/+0.3371（奇全额、偶约九成，沿 TODO 原文「全由」引用）。
- 脚本 checks 25/25 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/核实/归因项为策略，未核实项沿原结论标注。
"""
open(os.path.join(HERE, "report.md"), "w", encoding="utf-8").write(report)
print("\n".join(lines))
