#!/usr/bin/env python3
"""1593: DAILY_2026-12-13 增量预写（1580-1589十结论逐字 + 1485-1569补并入执行方案）。
只读拉 HELPER_TODO，不推 DAILY 全文，不改 HELPER_TODO。"""
import json, re, subprocess, pathlib
HERE = pathlib.Path(__file__).resolve().parent
GH = pathlib.Path.home()/"workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"

def fetch(path):
    r = subprocess.run(["python3", str(GH), "get-file", "angle1597", "ashare-data", path],
                       capture_output=True, text=True, timeout=120)
    d = json.loads(r.stdout)
    assert d["status"] == 200, (path, d.get("status"))
    return d

todo = fetch("research/HELPER_TODO.md")
txt = todo["content"]

def parse(n):
    m = re.search(rf"^{n}\.\s*(.*?)\s*✅\s*(\d{{4}}-\d{{2}}-\d{{2}} \d{{2}}:\d{{2}})\s*(.*)$", txt, re.M)
    assert m, f"{n} 无✅行"
    return {"n": n, "title": m.group(1).strip(), "time": m.group(2), "concl": m.group(3).strip()}

ten = [parse(n) for n in range(1580, 1590)]
backlog = [parse(n) for n in range(1485, 1570)]          # 85号
adjacent = [parse(n) for n in range(1480, 1485)]         # DAILY中为待填, 顺带核
groups = [(1485+5*i, 1489+5*i) for i in range(17)]
assert len(ten) == 10 and len(backlog) == 85 and len(groups) == 17
# 逐字校验: 结论原文必须出现在 HELPER_TODO 原文中
verbatim = sum(1 for x in ten+backlog if x["concl"] in txt)
assert verbatim == 95, verbatim
formal_pass = sum(1 for x in ten if "无过线" not in x["concl"])
assert formal_pass == 0

lines = []
lines.append("## 1580–1589 增量（1593 并入，仍预写版）")
lines.append("")
for x in ten:
    lines.append(f"- **{x['n']}**：{x['concl']}")
lines.append("")
lines.append("### 1485–1569 补并入清单执行方案（22:00 终版执行，本节只给方案不补推全文）")
lines.append("")
lines.append("- 缺口结论（1588）：仓库版 DAILY_2026-12-13 中 1485–1569 共85号结论条目在0、缺85（17组全0/5），末节仅1475–1479，22:00终版须整段补并入。")
lines.append(f"- 源数据就绪：1485–1569 共85号在 HELPER_TODO 全部有✅行（{len(backlog)}/85），结论可逐字提取，无需回查各 task 报告；相邻1480–1484在DAILY中为待填、HELPER_TODO已有✅（{len(adjacent)}/5），终版一并由待填转结论。")
lines.append("- 并入顺序：按编号升序分17个五号增量节（1485–1489 … 1565–1569）插在1475–1479节之后、1580–1589节之前；每节标题 `## A–B 增量`，每号一行 `- **编号**：✅行结论逐字`，不改写、不合并、不删「无过线/未核实」字样。")
lines.append("- 执行步骤：①22:00前重拉 HELPER_TODO 与仓库版DAILY（记sha）；②脚本提取1480–1589共110号✅结论生成增量节全文；③拼入DAILY后校验：结论条目110/110、待填0、每号结论与✅行逐字一致、正式过线计数与✅行一致；④校验全过才推DAILY全文，任一不过只写缺口清单不推。")
lines.append("- 风险与未核实：22:00前若有新编号（1590起）完成，须同法续并入并重跑校验；仓库版DAILY在22:00前的实时sha/行数未核实（以执行时重拉为准）；本方案未实推、未改HELPER_TODO。")
lines.append("")
lines.append("### 22:00 终版待填更新")
lines.append("")
lines.append("- **1480–1484 待填转结论**：5号✅结论已就绪，终版替换待填行。")
lines.append("- **1485–1569 整段补并入**：85号/17节，按上方案执行并校验110/110。")
lines.append("- **1580–1589 本节**：预写版转终版（十结论已逐字就绪）。")
lines.append("- **1590起新完成项**：22:00执行时重拉核数，未核实前不预写结论。")
lines.append("- **正式过线**：1580–1589十结论正式过线0，终版如实写0，不报候选。")
increment = "\n".join(lines) + "\n"
(HERE/"daily_increment.md").write_text(increment)

out = [f"HELPER_TODO status=200 sha={todo['sha']} chars={len(txt)}",
       f"ten=10/10 backlog85={len(backlog)}/85 adjacent1480-1484={len(adjacent)}/5 groups17={len(groups)}",
       f"verbatim95={verbatim}/95 formal_pass1580-1589={formal_pass}",
       "gap1588: DAILY中1485-1569在0缺85, 末节1475-1479 (引1588结论, 本项未重拉DAILY全文核)"]
for x in ten:
    out.append(f"{x['n']} ✅{x['time']} {x['concl']}")
out.append(f"increment_chars={len(increment)} increment_lines={increment.count(chr(10))}")
(HERE/"output.txt").write_text("\n".join(out)+"\n")

report = f"""# 第1593项：DAILY_2026-12-13增量（1580–1589十结论并入预写版+1485–1569补并入清单执行方案）

## P2 固定表（数字全部来自 output.txt）

| 项目 | DAILY增量预写+补并入方案 |
|---|---|
| 样本数 | 1580–1589十结论10/10逐字；1485–1569源✅行85/85；相邻1480–1484源✅行5/5 |
| 区间 | DAILY日期2026-12-13；HELPER_TODO sha={todo['sha']}，{len(txt)}字 |
| 宇宙与ST/退市口径 | 不适用（文档增量类：不跑选股，无宇宙/ST口径） |
| 入场/离场/T+1 | 不适用（文档增量类：不实抓、不下单） |
| 成本三档 | 不适用（文档增量类：非回测，无成本） |
| 终值中位/p10/p90 | 不适用（文档增量类：非回测） |
| 最大回撤 | 不适用（文档增量类：非回测） |
| 两段 | 不适用（文档增量类：非回测） |
| 逐年 | 不适用（文档增量类：非回测） |
| 按周t | 不适用（文档增量类：非回测） |
| 对照组及差t | 不适用差t（文档增量类）；逐字校验95/95（十结论+85号结论均在HELPER_TODO原文中） |
| 滚动样本外 | 不适用（文档增量类：非回测） |
| 结论一句 | **1580–1589十结论已逐字并入DAILY预写版增量节（daily_increment.md，正式过线0）；1485–1569缺85号（1588）补并入方案定稿：17个五号节按序整段插入、源✅行85/85就绪、22:00校验110/110后才推全文，本项未推DAILY全文、未改HELPER_TODO，无过线候选。** |

可复跑命令：`python3 ~/workspace/goals/goal-4/hidden_files/helper-1247-1213/1593_task/run.py`（经 gh_pat.py get-file 拉 HELPER_TODO，输出 output.txt 并重写 daily_increment.md 与本 report.md）

**口径：** 十结论逐字取自 HELPER_TODO ✅行（✅时间之后全文）；1588缺口结论引1588✅行与报告（仓库版DAILY中1485–1569在0缺85、末节1475–1479），本项未重拉DAILY全文，22:00执行时须重拉记sha再拼。trials=0，无新参数。

## 增量节全文

见同目录 `daily_increment.md`（{len(increment)}字），含1580–1589十结论、1485–1569补并入执行方案、22:00终版待填更新5条。
"""
(HERE/"report.md").write_text(report)
print("\n".join(out[:4])); print("OK", HERE)
