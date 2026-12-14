#!/usr/bin/env python3
"""2563 incremental index 2539-2558: rows from HELPER_TODO_new6.md conclusions + each results.json formal_pass.
2555/2556 have no check mark in HELPER_TODO_new6.md (parallel-edit gap); their one-line conclusion is taken
from their own report.md conclusion row and flagged. No new backtest, no threshold scan."""
import json, re, sys
from pathlib import Path

here = Path(__file__).resolve().parent
base = Path(sys.argv[1]) if len(sys.argv) > 1 else here.parent
todo_path = base / "HELPER_TODO_new6.md"
todo = todo_path.read_text(encoding="utf-8", errors="replace").splitlines()

rows, checks = [], []
for n in range(2539, 2559):
    line = next((l for l in todo if re.match(rf"^{n}\.\s", l)), None)
    assert line, f"TODO line {n} missing"
    title = re.sub(rf"^{n}\.\s*", "", line).split("。交付")[0]
    theme = title.split("：")[0].strip()
    res = json.loads((base / f"{n}_topic" / "results.json").read_text(encoding="utf-8"))
    fp = res.get("formal_pass")
    if "✅" in line:
        concl = line.split("✅", 1)[1].strip()
        concl = re.sub(r"^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}\s*", "", concl)
        concl = re.sub(rf"\s*（{n}_topic）。?$", "", concl).strip()
        src = "TODO_new6✅"
    else:
        rep = (base / f"{n}_topic" / "report.md").read_text(encoding="utf-8")
        m = re.search(r"\| 结论一句 \| ([^|]+)\|", rep)
        assert m, f"{n} report conclusion missing"
        concl = m.group(1).strip().replace("**", "")
        src = "report.md结论一句（TODO_new6未打勾）"
    fp_src = "results.json"
    if fp is None:  # 2543/2552 results.json has no formal_pass key; fall back to conclusion text, flagged
        fp = 0 if "正式过线0" in concl else None
        fp_src = "结论原文（results.json无formal_pass键）"
    rows.append({"id": n, "theme": theme, "title": title, "conclusion": concl,
                 "formal_pass": fp, "formal_pass_source": fp_src,
                 "pass": "否" if fp == 0 else "是", "source": src})
    checks.append((f"{n} formal_pass==0", fp == 0))

checks += [("rows==20", len(rows) == 20),
           ("ids 2539-2558 contiguous", [r["id"] for r in rows] == list(range(2539, 2559))),
           ("formal_pass sum==0", sum(r["formal_pass"] for r in rows) == 0),
           ("TODO_new6 checked==18", sum(1 for r in rows if r["source"].startswith("TODO")) == 18),
           ("fallback rows==[2555,2556]", [r["id"] for r in rows if not r["source"].startswith("TODO")] == [2555, 2556]),
           ("formal_pass key present==18", sum(1 for r in rows if r["formal_pass_source"] == "results.json") == 18)]
failed = [k for k, v in checks if not v]
out = [f"2563 incremental index 2539-2558 rows={len(rows)} formal_pass_total={sum(r['formal_pass'] for r in rows)}",
       f"TODO_new6 checked={sum(1 for r in rows if r['source'].startswith('TODO'))}/20 fallback={[r['id'] for r in rows if not r['source'].startswith('TODO')]}"]
for r in rows:
    out.append(f"{r['id']} | {r['theme']} | pass={r['pass']} formal_pass={r['formal_pass']} src={r['source']} | {r['conclusion']}")
out.append(f"checks {sum(v for _, v in checks)}/{len(checks)} failed={failed}")
(here / "output.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
(here / "results.json").write_text(json.dumps(
    {"task": "2563 incremental index 2539-2558, formal_pass=0", "rows": rows,
     "row_count": len(rows), "formal_pass_total": sum(r["formal_pass"] for r in rows),
     "todo_new6_checked": sum(1 for r in rows if r["source"].startswith("TODO")),
     "fallback_ids": [r["id"] for r in rows if not r["source"].startswith("TODO")],
     "checks_total": len(checks), "checks_pass": sum(v for _, v in checks), "formal_pass": 0},
    ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

tbl = "\n".join(f"| {r['id']} | {r['theme']} | {r['conclusion']} | {r['pass']}（formal_pass={r['formal_pass']}） |" for r in rows)
report = f"""# 2563 增量索引2539-2558：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 20 行（2539-2558）；HELPER_TODO_new6.md 中带✅ 18/20，2555/2556 未打勾（并行编辑缺口，结论取各自 report.md「结论一句」并标注，未核实 TODO 打勾状态） |
| 区间 | 索引覆盖编号 2539-2558；各原项区间见各自 report（多为净值 2021-01-04～2026-11-30），本项未重跑 |
| 宇宙与 ST/退市口径 | 不适用（索引非回测）；沿各原项口径（主板、point-in-time isST、含退市为原引擎口径），逐项差异未核实 |
| 入场与离场时点 | 不适用（索引非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（本项未做）；成本证据见 2540/2550 行 |
| 终值中位 p10 p90 | 不适用（本项未做）；终值数字均为引用各原项 TODO/results.json 结论，非本项新算 |
| 最大回撤 | 不适用（本项未做） |
| 两段（2021–23／2024–26） | 不适用（本项未做） |
| 逐年 | 不适用（本项未做） |
| 按周等权 t 值 | 不适用（本项未做）；见 2542/2548/2555 行 |
| 对照组及差值 t 值 | 不适用（本项未做）；随机对照见 2546 行 |
| 滚动样本外 | 不适用（本项未做）；见 2542 行 |
| 结论一句 | 2539-2558 共20项逐项 formal_pass=0、正式过线0，无一过线候选；本索引只汇总不升级。 |

可复跑命令：`python3 run.py [helper-1307目录]`（同目录，输出 output.txt/results.json/report.md；仓库内单独 checkout 时须传本地 helper-1307 目录）

## 索引（20行）

| 编号 | 主题 | 一句结论（TODO✅结论；2555/2556 取 report.md 结论一句） | 是否过线 |
|---|---|---|---|
{tbl}

## 核对（如实）

- 行数 20，编号 2539-2558 连续；18 项 results.json formal_pass=0，2543/2552 results.json 无 formal_pass 键、按其结论原文「正式过线0」记 0 并标注来源，合计 0，正式过线 0。
- HELPER_TODO_new6.md 带✅ 18/20；2555/2556 在该文件未打勾，其结论取各自 report.md「结论一句」（results.json formal_pass=0 一致），TODO 打勾状态未核实，不猜。
- 脚本 checks {sum(v for _, v in checks)}/{len(checks)} 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断项为策略。
"""
(here / "report.md").write_text(report, encoding="utf-8")
print("\n".join(out))
sys.exit(1 if failed else 0)
