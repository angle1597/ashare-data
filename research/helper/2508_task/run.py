#!/usr/bin/env python3
"""2508 incremental index 2499-2503. Numbers checked vs TODO conclusions."""
import json,re,sys
from pathlib import Path
WS=Path.home()/"workspace"; HERE=WS/"helper2508"
TODO=Path(sys.argv[1]) if len(sys.argv)>1 else WS/"goals/goal-4/hidden_files/helper-20261214-1237/HELPER_TODO_latest.md"
NUMS=list(range(2499,2504))
CHECKS={2499:["奇1.4982/偶1.5288","周t不显著","正式过线0"],
2500:["5万损耗奇-3.30%/偶-5.78%","买不进近0","正式过线0"],
2501:["0.1270%","奇2.8542/偶2.6411","真实滑点未核实","正式过线0"],
2502:["滞后确认非误报型","NAV比约0.97-0.99","正式过线0"],
2503:["共5行","19项数字核对全过","正式过线0"]}
NOTE={2499:"否（年代依赖、周t不显著；正式过线0）",2500:"否（只标注可执行性；正式过线0）",
2501:"否（假设敏感性、真实滑点未核实；正式过线0）",2502:"否（只诊断不立规则；正式过线0）",
2503:"否（索引项；正式过线0）"}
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
 assert fp==0 or (fp is None and ("不升级" in d.get("task","") or "只诊断" in d.get("task",""))),(num,fp)
 rows[num]["key_numbers"]=f"results.json formal_pass={fp} task={d.get('task','')[:60]}"
 rows[num]["pass"]=NOTE[num]
 for needle in CHECKS[num]:
  ok=needle in rows[num]["conclusion"]; n+=1
  out.append(f"check {num}: {needle} in TODO conclusion = {ok}"); assert ok,(num,needle)
stats={"todo_bytes":len(text.encode()),"index_rows":5,"range":"2499-2503","local_results_json_files":5,"number_checks_passed":n,"formal_passing":0}
idx=["| 编号 | 主题 | 一句结论（✅原文） | 关键数字核对（results.json） | 是否过线 |","|---|---|---|---|---|"]
for num in NUMS:
 r=rows[num]; idx.append(f"| {num} | {esc(r['theme'])} | {esc(r['conclusion'])} | {esc(r['key_numbers'])} | {r['pass']} |")
(HERE/"output.txt").write_text("\n".join(["2508 incremental index 2499-2503"]+[f"{k}={v}" for k,v in stats.items()]+out+["","INDEX_TABLE"]+idx)+"\n",encoding="utf-8")
(HERE/"results.json").write_text(json.dumps({"task":"2508 增量索引2499-2503","stats":stats,"rows":[rows[i] for i in NUMS]},ensure_ascii=False,indent=1)+"\n",encoding="utf-8")
rep=["# 2508 增量索引 2499–2503（续 2503 格式）","",
f"**结论：2499–2503 共5项增量索引已生成、{n}项关键短语与 TODO ✅结论核对一致、各 results.json formal_pass=0，正式过线0——2499 滚动拼接奇1.4982/偶1.5288但周t不显著年代依赖，2500 整手5万损耗奇-3.30%/偶-5.78%只标注，2501 显性成本0.1270%假设下奇2.8542/偶2.6411真实滑点未核实，2502 roll50滞后确认非误报型，2503 为索引本身，均不升级。** 纸面研究，不动真钱、不下单。","",
"可复跑命令：`cd ~/workspace/helper2508 && python3 run.py`（读 HELPER_TODO_latest.md 与 ~/workspace/helper2499..2503/results.json，生成 report.md+output.txt+results.json）","",
"## P2固定表 — 2508 索引项（非策略回测，成本列不适用）","",
"| 项目 | 0.25% | 0.5% | 1% | 说明 |","|---|---|---|---|---|",
"| 样本数（笔数/独立周数） | — | — | — | 非回测；索引5行（2499–2503），本地 results.json 5个 |",
f"| 区间 | — | — | — | TODO {TODO}（{stats['todo_bytes']}字节）；各行区间见原报告 |",
"| 宇宙与ST/退市口径 | — | — | — | 不适用（索引项） |","| 入场与离场时点 | — | — | — | 不适用 |",
"| 终值中位（p10/p90） | — | — | — | 不适用；关键数字见下表 |","| 最大回撤中位（最差） | — | — | — | 不适用 |",
"| 两段2021-23/2024-26 | — | — | — | 不适用 |","| 逐年 | — | — | — | 不适用 |",
"| 按周t（vs0） | — | — | — | 不适用 |","| 对照：等权及差值t | — | — | — | 不适用 |",
"| 对照：随机及差值t | — | — | — | 不适用 |","| 五线判定（0.5%主判） | — | — | — | 不适用；正式过线0 |",
"| 滚动样本外 | — | — | — | 未核实（本项未做） |",
f"| 结论一句 | — | 2499–2503增量索引5行、{n}项核对一致，正式过线0 | — | — |","",
"## 增量索引表",""]+idx+["","## 方法与缺口","",
"- 数据源：HELPER_TODO_latest.md 2499–2503 ✅行；本地 helper2499..2503/results.json，断言 formal_pass=0 且关键短语在 TODO 结论原文中，明细 output.txt。",
"- 正式过线0，不报过线候选；未动真钱。"]
(HERE/"report.md").write_text("\n".join(rep)+"\n",encoding="utf-8")
print(stats); print("DONE")
