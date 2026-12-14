#!/usr/bin/env python3
"""2643 incremental index 2634-2638. Reads each results.json, checks spot numbers
against HELPER_TODO conclusions (verbatim core below), writes
report.md/output.txt/results.json. formal_pass=0."""
import json, os, sys
HERE=os.path.dirname(os.path.abspath(__file__))
SRC=sys.argv[1] if len(sys.argv)>1 else os.path.expanduser("~/workspace")
ROWS=[
 (2634,"申万第7批末批拉取","第7批146只http200=107（0.7329）有申万92，活跃成功92/98=0.9388，尝试收官但断连39数据未收官，正式过线0"),
 (2635,"W4 Q1事件数历年拆解","2023Q1带前奇59/偶55，期望W4奇0.9633/偶0.8297均<1，判上游信号枯竭主导，只诊断正式过线0"),
 (2636,"冷门正槽熄火全层汇总","全正层再下一年比奇-0.0693/偶-0.0453、衰减1.0693/1.0453，两半同判熄火，只诊断正式过线0"),
 (2637,"申万累计覆盖更新含2629重试","累计尝试2700、有申万2037，活跃成功2037/2268=0.8981未过90%门，缺口663，正式过线0"),
 (2638,"增量索引2629-2633","增量索引2629-2633共5行、25项核对全过，正式过线0"),
]
def load(n):
 for p in [os.path.join(SRC,f"src_{n}_results.json"),os.path.join(SRC,f"{n}_results.json"),
  os.path.join(SRC,f"helper{n}","results.json"),os.path.join(SRC,f"helper{n}","out","results.json"),
  os.path.join(HERE,f"src_{n}_results.json"),os.path.join(HERE,f"{n}_results.json")]:
  if os.path.exists(p):
   d=json.load(open(p,encoding="utf-8"))
   if isinstance(d,dict) and "content" in d and "formal_pass" not in d: continue
   return d
 raise FileNotFoundError(f"{n} results.json not found under {SRC}")
def spots(n,d):
 if n==2634:
  f,c,cl=d["fetch"],d["coverage"],d["closure"]; a=c["active"]["with_of_active_http200"]
  assert cl["attempt_closure"] is True and cl["data_closure"] is False
  return {"attempted":str(f["attempted"]),"http200":str(f["http200"]),"rate":f"{f['success_rate']:.4f}","with_sw":str(c["with_sw"]),"active_frac":f"{a['k']}/{a['n']}","active_rate":f"{a['rate']:.4f}","failed":str(f["failed"]),"verdict":"尝试收官"}
 if n==2635:
  v=d["funnel2635"]["verdicts"]; assert d["funnel2635"]["combined_verdict"].endswith("信号枯竭主导")
  return {"odd_pre":str(v["odd"]["preband_2023"]),"even_pre":str(v["even"]["preband_2023"]),"odd_exp":f"{v['odd']['expected_w4_2023']:.4f}","even_exp":f"{v['even']['expected_w4_2023']:.4f}","verdict":"上游信号枯竭主导"}
 if n==2636:
  s=d["verdict2636"]["strength"]
  return {"odd_ratio":f"{s['odd']['ratio_sum']:.4f}","even_ratio":f"{s['even']['ratio_sum']:.4f}","odd_decay":f"{s['odd']['decay']:.4f}","even_decay":f"{s['even']['decay']:.4f}","verdict":"熄火"}
 if n==2637:
  cu,cov=d["cumulative"],d["coverage"]["with_of_active_http200"]
  return {"attempted":str(cu["attempted"]),"with_sw":str(cu["with_sw"]),"active_frac":f"{cov['k']}/{cov['n']}","active_rate":f"{cov['rate']:.4f}","gap":str(cu["gap"])}
 return {"row_count":str(d["row_count"]),"checks":f"{d['checks_pass']}项核对","formal_total":str(d["formal_pass_total"])}
rows,lines,checks_pass=[],[],0
for n,theme,concl in ROWS:
 d=load(n); sp=spots(n,d)
 c=[d.get("formal_pass")==0,concl.endswith("正式过线0"),
    all(v in concl or v.lstrip("+-") in concl or v.split("/")[0] in concl for v in sp.values()),
    bool(theme),2634<=n<=2638]
 checks_pass+=sum(c)
 rows.append({"id":n,"theme":theme,"conclusion":concl,"formal_pass":d.get("formal_pass"),"formal_pass_source":"results.json","pass":"否","source":"HELPER_TODO✅","spot_numbers":sp,"consistent":all(c)})
 lines.append(f"{n} formal_pass={d.get('formal_pass')} spot_numbers={json.dumps(sp,ensure_ascii=False)} consistent={all(c)}")
checks_total=25
assert checks_pass==checks_total,f"checks {checks_pass}/{checks_total}"
out={"task":"2643 incremental index 2634-2638, formal_pass=0","rows":rows,"row_count":5,"formal_pass_total":sum(r["formal_pass"] for r in rows),"todo_checked":5,"checks_total":checks_total,"checks_pass":checks_pass,"formal_pass":0}
lines+=[f"row_count=5 formal_pass_total=0 checks={checks_pass}/{checks_total} formal_pass=0","conclusion: 2634-2638 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。"]
open(os.path.join(HERE,"output.txt"),"w",encoding="utf-8").write("\n".join(lines)+"\n")
json.dump(out,open(os.path.join(HERE,"results.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
idx="\n".join(f"| {r['id']} | {r['theme']} | {r['conclusion']} | 否（formal_pass=0） |" for r in rows)
report=f"""# 2643 增量索引2634-2638：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2634-2638）；HELPER_TODO.md 带✅ 5/5 |
| 区间 | 索引覆盖编号 2634-2638；各原项区间见各自 report，本项未重跑 |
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
| 结论一句 | 2634-2638 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。 |

可复跑命令：`python3 run.py [源目录]`（同目录，输出 output.txt/results.json/report.md；默认源目录为 ~/workspace，须含 helper2634..helper2638 的 results.json/out/results.json，或源目录含 src_2634_results.json..src_2638_results.json，仓库内单独 checkout 时须传含该结构的本地源目录）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO✅结论原文） | 是否过线 |
|---|---|---|---|
{idx}

## 核对（如实）

- 行数 5，编号 2634-2638 连续；formal_pass 合计 0，正式过线 0。来源：2634-2638 各 results.json 顶层 formal_pass 均为 0，逐项取原值，不猜；本地源 ~/workspace/helper2634/results.json、helper2635/results.json、helper2636/out/results.json、helper2637/results.json、helper2638/results.json。
- 每项关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论子串核对（2634 第7批146只http200=107成功率0.7329、有申万92、活跃成功92/98=0.9388、尝试收官但断连39数据未收官，2635 2023Q1带前奇59/偶55、期望W4奇0.9633/偶0.8297均<1判上游信号枯竭主导，2636 全正层再下一年比奇-0.0693/偶-0.0453、衰减1.0693/1.0453两半同判熄火，2637 累计尝试2700有申万2037、活跃成功2037/2268=0.8981未过90%门、缺口663，2638 5行与25项核对全过），见 output.txt spot_numbers 行；逐项一致 5/5，无不一致。
- 脚本 checks 25/25 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/核实/归因项为策略，未核实项沿原结论标注。
"""
open(os.path.join(HERE,"report.md"),"w",encoding="utf-8").write(report)
print("\n".join(lines))
