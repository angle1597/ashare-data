#!/usr/bin/env python3
"""2568 incremental index 2559-2563: rows from HELPER_TODO_new8.md CX/CY conclusions + each results.json.
Numeric spot-checks: 1-2 key numbers per item recomputed/rounded from results.json and matched
against the TODO conclusion text. No new backtest, no threshold scan, no upgrade."""
import json, re, sys
from pathlib import Path

here = Path(__file__).resolve().parent
# default: sibling helper-1307 dir (../../helper-1307); override via argv[1]
base = Path(sys.argv[1]) if len(sys.argv) > 1 else here.parent.parent / "helper-1307"
todo = (base / "HELPER_TODO_new8.md").read_text(encoding="utf-8", errors="replace").splitlines()

rows, checks = [], []
def chk(name, ok):
    checks.append((name, bool(ok)))

for n in range(2559, 2564):
    line = next((l for l in todo if re.match(rf"^{n}\.\s", l)), None)
    assert line, f"TODO line {n} missing"
    assert "✅" in line, f"TODO line {n} has no check mark"
    title = re.sub(rf"^{n}\.\s*", "", line).split("。交付")[0]
    theme = title.split("：")[0].strip()
    concl = line.split("✅", 1)[1].strip()
    concl = re.sub(r"^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}\s*", "", concl)
    concl = re.sub(rf"\s*（{n}_topic[^）]*）。?$", "", concl).strip()
    res = json.loads((base / f"{n}_topic" / "results.json").read_text(encoding="utf-8"))
    # formal_pass: direct key, else nested gap (2562), else task string (2559)
    if "formal_pass" in res:
        fp, fp_src = res["formal_pass"], "results.json"
    elif isinstance(res.get("gap"), dict) and "formal_pass" in res["gap"]:
        fp, fp_src = res["gap"]["formal_pass"], "results.json gap.formal_pass（顶层无键）"
    elif "formal_pass=0" in str(res.get("task", "")):
        fp, fp_src = 0, "results.json task串 formal_pass=0（无formal_pass键）"
    else:
        fp, fp_src = None, "未核实"
    rows.append({"id": n, "theme": theme, "title": title, "conclusion": concl,
                 "formal_pass": fp, "formal_pass_source": fp_src,
                 "pass": "否" if fp == 0 else "是", "source": "TODO_new8✅"})
    chk(f"{n} formal_pass==0", fp == 0)
    chk(f"{n} conclusion contains 正式过线0", "正式过线0" in concl)

r = {n: json.loads((base / f"{n}_topic" / "results.json").read_text(encoding="utf-8")) for n in range(2559, 2564)}
c = {row["id"]: row["conclusion"] for row in rows}
# 2559: 1201 jumps, min +11.75%, gate disagree 0.6170%
chk("2559 jumps_finite_diff.n==1201 and in conclusion",
    r[2559]["jumps_finite_diff"]["n"] == 1201 and "1201次" in c[2559])
chk("2559 mag_min*100 rounds 11.75 and in conclusion",
    round(r[2559]["jumps_finite_diff"]["mag_min"] * 100, 2) == 11.75 and "11.75%" in c[2559])
chk("2559 gate disagree_frac*100 rounds 0.6170 and in conclusion",
    round(r[2559]["gate"]["disagree_frac"] * 100, 4) == 0.6170 and "0.6170%" in c[2559])
# 2560: beta median odd/even, alpha t median @0.5% smallcap proxy
b_odd = r[2560]["universes"]["odd"]["regression_by_cost"]["0.005"]["smallcap_proxy"]["random"]["beta"]["median"]
b_even = r[2560]["universes"]["even"]["regression_by_cost"]["0.005"]["smallcap_proxy"]["random"]["beta"]["median"]
t_odd = r[2560]["universes"]["odd"]["regression_by_cost"]["0.005"]["smallcap_proxy"]["random"]["t_alpha"]["median"]
t_even = r[2560]["universes"]["even"]["regression_by_cost"]["0.005"]["smallcap_proxy"]["random"]["t_alpha"]["median"]
chk("2560 beta median 0.3715/0.2886 and in conclusion",
    round(b_odd, 4) == 0.3715 and round(b_even, 4) == 0.2886 and "0.3715" in c[2560] and "0.2886" in c[2560])
chk("2560 alpha t median +1.111/+1.692 and in conclusion",
    round(t_odd, 3) == 1.111 and round(t_even, 3) == 1.692 and "+1.111" in c[2560] and "+1.692" in c[2560])
# 2561: akshare 9 funcs, three local pieces not found, no index return numbers
chk("2561 akshare funcs==9 and in conclusion",
    len(r[2561]["akshare_local_index_funcs"]) == 9 and "9个" in c[2561])
chk("2561 local PIT/weights/daily all not_found, index_return_numbers null",
    all(str(r[2561][k]).startswith("not_found") for k in
        ("local_constituents_pit", "local_weights", "local_index_daily"))
    and r[2561]["index_return_numbers"] is None and "本地全缺" in c[2561])
# 2562: cold-hold coverage ~38%, cninfo SW partial 600 codes
cov = r[2562]["sina"]["cold_hold_coverage_2547"]
chk("2562 cold coverage 0.3848/0.3879 (~38%) and in conclusion",
    cov["odd"] == 0.3848 and cov["even"] == 0.3879 and "~38%" in c[2562])
chk("2562 cninfo SW unique codes==600 and in conclusion",
    r[2562]["cninfo_sw_partial"]["unique_codes_in_sw_rows"] == 600 and "600只" in c[2562])
# 2563: 20 rows, 26/26 checks, formal_pass_total 0
chk("2563 row_count==20 and in conclusion", r[2563]["row_count"] == 20 and "20行" in c[2563])
chk("2563 checks 26/26 formal_pass_total==0 and in conclusion",
    r[2563]["checks_pass"] == 26 and r[2563]["checks_total"] == 26
    and r[2563]["formal_pass_total"] == 0 and "26项核对全过" in c[2563])

chk("rows==5", len(rows) == 5)
chk("ids 2559-2563 contiguous", [x["id"] for x in rows] == list(range(2559, 2564)))
chk("formal_pass sum==0", sum(x["formal_pass"] for x in rows) == 0)

failed = [k for k, v in checks if not v]
out = [f"2568 incremental index 2559-2563 rows={len(rows)} formal_pass_total={sum(x['formal_pass'] for x in rows)}",
       "TODO_new8 checked=5/5"]
for x in rows:
    out.append(f"{x['id']} | {x['theme']} | pass={x['pass']} formal_pass={x['formal_pass']} "
               f"fp_src={x['formal_pass_source']} src={x['source']} | {x['conclusion']}")
out.append(f"spot_numbers 2559 jumps={r[2559]['jumps_finite_diff']['n']} mag_min_pct={r[2559]['jumps_finite_diff']['mag_min']*100:.2f} "
           f"gate_disagree_pct={r[2559]['gate']['disagree_frac']*100:.4f}")
out.append(f"spot_numbers 2560 beta_med={b_odd:.4f}/{b_even:.4f} alpha_t_med={t_odd:+.3f}/{t_even:+.3f}")
out.append(f"spot_numbers 2561 akshare_funcs={len(r[2561]['akshare_local_index_funcs'])} local_all_not_found=3 index_return_numbers=null")
out.append(f"spot_numbers 2562 cold_cov={cov['odd']:.4f}/{cov['even']:.4f} cninfo_sw_codes={r[2562]['cninfo_sw_partial']['unique_codes_in_sw_rows']}")
out.append(f"spot_numbers 2563 row_count={r[2563]['row_count']} checks={r[2563]['checks_pass']}/{r[2563]['checks_total']}")
out.append(f"checks {sum(v for _, v in checks)}/{len(checks)} failed={failed}")
(here / "output.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
(here / "results.json").write_text(json.dumps(
    {"task": "2568 incremental index 2559-2563, formal_pass=0", "rows": rows,
     "row_count": len(rows), "formal_pass_total": sum(x["formal_pass"] for x in rows),
     "todo_new8_checked": 5, "checks_total": len(checks),
     "checks_pass": sum(v for _, v in checks), "formal_pass": 0},
    ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

tbl = "\n".join(f"| {x['id']} | {x['theme']} | {x['conclusion']} | {x['pass']}（formal_pass={x['formal_pass']}） |" for x in rows)
report = f"""# 2568 增量索引2559-2563：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2559-2563）；HELPER_TODO_new8.md CX/CY 节带✅ 5/5 |
| 区间 | 索引覆盖编号 2559-2563；各原项区间见各自 report，本项未重跑 |
| 宇宙与 ST/退市口径 | 不适用（索引非回测）；沿各原项口径，逐项差异未核实 |
| 入场与离场时点 | 不适用（索引非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（本项未做）；成本相关见 2560 行 |
| 终值中位 p10 p90 | 不适用（本项未做）；数字均为引用各原项 TODO/results.json 结论，非本项新算 |
| 最大回撤 | 不适用（本项未做） |
| 两段（2021–23／2024–26） | 不适用（本项未做） |
| 逐年 | 不适用（本项未做） |
| 按周等权 t 值 | 不适用（本项未做）；alpha t 见 2560 行 |
| 对照组及差值 t 值 | 不适用（本项未做） |
| 滚动样本外 | 不适用（本项未做） |
| 结论一句 | 2559-2563 共5项逐项 formal_pass=0、正式过线0，无一过线候选；本索引只汇总不升级。 |

可复跑命令：`python3 run.py [helper-1307目录]`（同目录，输出 output.txt/results.json/report.md；仓库内单独 checkout 时须传本地 helper-1307 目录）

## 索引（5行）

| 编号 | 主题 | 一句结论（TODO_new8✅结论原文） | 是否过线 |
|---|---|---|---|
{tbl}

## 核对（如实）

- 行数 5，编号 2559-2563 连续；formal_pass 合计 0，正式过线 0。来源：2560/2561/2563 results.json 顶层 formal_pass=0；2562 顶层无键、gap.formal_pass=0；2559 无键、task 串 formal_pass=0，均标注不猜。
- 每项 1-2 个关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论原文子串核对（2559 跳变1201/11.75%/0.6170%、2560 beta 0.3715/0.2886 与 alpha t +1.111/+1.692、2561 akshare 9接口与本地三件套全缺、2562 覆盖0.3848/0.3879 与600只、2563 20行与26/26），见 output.txt spot_numbers 行。
- 脚本 checks {sum(v for _, v in checks)}/{len(checks)} 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/盘点项为策略，未核实项沿原结论标注。
"""
(here / "report.md").write_text(report, encoding="utf-8")
print("\n".join(out))
sys.exit(1 if failed else 0)
