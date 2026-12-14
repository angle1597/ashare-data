#!/usr/bin/env python3
"""2518 incremental index 2509-2513. Numbers checked vs TODO conclusions."""
import json,re,sys
from pathlib import Path
WS=Path.home()/"workspace"; HERE=WS/"helper2518"
TODO=Path(sys.argv[1]) if len(sys.argv)>1 else WS/"goals/goal-4/hidden_files/helper-20261214-1237/HELPER_TODO_new2.md"
NUMS=list(range(2509,2514))
CHECKS={2509:["det周VaR95奇0.0307/偶0.0293","未系统性改变尾部","正式过线0"],
2510:["最大单股负贡献占比中位奇0.3159/偶0.3919","正式过线0"],
2511:["深度-后续收益不单调","正式过线0"],
2512:["滑点平衡总成本奇1.0892%/偶1.1113%","真实滑点未核实","正式过线0"],
2513:["共5行","13项核对全过","正式过线0"]}
NOTE={2509:"否（只描述尾部；正式过线0）",2510:"否（只归因；正式过线0）",
2511:"否（只描述；正式过线0）",2512:"否（只标注距离、真实滑点未核实；正式过线0）",
2513:"否（索引项；正式过线0）"}
def esc(s): return str(s).replace("|","｜").strip()
text=TODO.read_text(encoding="utf-8",errors="replace"); rows={}
for line in text.splitlines():
 m=re.match(r"^(\d+)\.\s*(.*)$",line)
 if not m or int(m.group(1)) not in NUMS: continue
 num,rest=int(m.group(1)),m.group(2); assert "✅" in rest,num
 topic,concl=rest.split("✅",1)
 theme=re.split(r"。",re.sub(r"\s*交付\s*research/helper/\S+.*$","",topic).strip())[0].strip()
 concl=re.sub(r"^\s*\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}\s*","",concl).strip()
 rows[num]={"num":num,"theme":theme,"conclusion":concl}
assert sorted(rows)==NUMS,sorted(rows)
out=[]; n=0
for num in NUMS:
 d=json.loads((WS/f"helper{num}"/"results.json").read_text(encoding="utf-8"))
 fp=d.get("formal_pass",d.get("stats",{}).get("formal_passing"))
 assert fp==0 or (fp is None and ("不升级" in d.get("task","") or "只诊断" in d.get("task","") or "未核实" in d.get("task","") or "只情景" in d.get("task",""))),(num,fp)
 rows[num]["key_numbers"]=f"results.json formal_pass={fp} task={d.get('task','')[:60]}"
 rows[num]["pass"]=NOTE[num]
 for needle in CHECKS[num]:
  ok=needle in rows[num]["conclusion"]; n+=1
  out.append(f"check {num}: {needle} in TODO conclusion = {ok}"); assert ok,(num,needle)
stats={"todo_bytes":len(text.encode()),"index_rows":5,"range":"2509-2513","local_results_json_files":5,"number_checks_passed":n,"formal_passing":0}
idx=["| 编号 | 主题 | 一句结论（✅原文） | 关键数字核对（results.json） | 是否过线 |","|---|---|---|---|---|"]
for num in NUMS:
 r=rows[num]; idx.append(f"| {num} | {esc(r['theme'])} | {esc(r['conclusion'])} | {esc(r['key_numbers'])} | {r['pass']} |")
(HERE/"output.txt").write_text("\n".join(["2518 incremental index 2509-2513"]+[f"{k}={v}" for k,v in stats.items()]+out+["","INDEX_TABLE"]+idx)+"\n",encoding="utf-8")
(HERE/"results.json").write_text(json.dumps({"task":"2508 增量索引2509-2513","stats":stats,"rows":[rows[i] for i in NUMS]},ensure_ascii=False,indent=1)+"\n",encoding="utf-8")
rep=["# 2508 增量索引 2509–2513（续 2503 格式）","",
f"**结论：2509–2513 共5项增量索引已生成、{n}项关键短语与 TODO ✅结论核对一致，正式过线0——2509 选票方式未系统性改变尾部，2510 最差周多股同跌，2511 深度-后续收益不单调，2512 滑点平衡总成本奇1.0892%/偶1.1113%真实滑点未核实，2513 为索引本身，均不升级。** 纸面研究，不动真钱、不下单。","",
"可复跑命令：`cd ~/workspace/helper2518 && python3 run.py`（读 HELPER_TODO_new2.md 与 ~/workspace/helper2509..2513/results.json，生成 report.md+output.txt+results.json）","",
"## P2固定表 — 2508 索引项（非策略回测，成本列不适用）","",
"| 项目 | 0.25% | 0.5% | 1% | 说明 |","|---|---|---|---|---|",
"| 样本数（笔数/独立周数） | — | — | — | 非回测；索引5行（2509–2513），本地 results.json 5个 |",
f"| 区间 | — | — | — | TODO {TODO}（{stats['todo_bytes']}字节）；各行区间见原报告 |",
"| 宇宙与ST/退市口径 | — | — | — | 不适用（索引项） |","| 入场与离场时点 | — | — | — | 不适用 |",
"| 终值中位（p10/p90） | — | — | — | 不适用；关键数字见下表 |","| 最大回撤中位（最差） | — | — | — | 不适用 |",
"| 两段2021-23/2024-26 | — | — | — | 不适用 |","| 逐年 | — | — | — | 不适用 |",
"| 按周t（vs0） | — | — | — | 不适用 |","| 对照：等权及差值t | — | — | — | 不适用 |",
"| 对照：随机及差值t | — | — | — | 不适用 |","| 五线判定（0.5%主判） | — | — | — | 不适用；正式过线0 |",
"| 滚动样本外 | — | — | — | 未核实（本项未做） |",
f"| 结论一句 | — | 2509–2513增量索引5行、{n}项核对一致，正式过线0 | — | — |","",
"## 增量索引表",""]+idx+["","## 方法与缺口","",
"- 数据源：HELPER_TODO_new2.md 2509–2513 ✅行；本地 helper2509..2513/results.json，断言 formal_pass=0 且关键短语在 TODO 结论原文中，明细 output.txt。",
"- 正式过线0，不报过线候选；未动真钱。"]
(HERE/"report.md").write_text("\n".join(rep)+"\n",encoding="utf-8")
print(stats); print("DONE")
