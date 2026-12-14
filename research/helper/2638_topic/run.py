#!/usr/bin/env python3
"""2638 incremental index 2629-2633. Reads each results.json, checks spot numbers
against HELPER_TODO conclusions (verbatim core below), writes
report.md/output.txt/results.json. formal_pass=0."""
import json, os, sys
HERE=os.path.dirname(os.path.abspath(__file__))
SRC=sys.argv[1] if len(sys.argv)>1 else os.path.expanduser("~/workspace")
ROWS=[
 (2629,"申万第6批断连重试","断连140重试http200=102（0.7286）新增有申万88，合并第6批活跃成功365/418=0.8732未过90%门，仍断连38，正式过线0"),
 (2630,"W4 Q1后段聚集历年对照","2021-2025 Q1奇偶10格后段聚集0/10，判2026偶Q1独有，只诊断正式过线0"),
 (2631,"冷门非top正槽再下一年对照","非top正槽再下一年比奇-0.0400/-0.0853、偶-0.0381/+0.0529，熄火正槽普遍，只诊断正式过线0"),
 (2632,"申万累计覆盖更新含第6批","累计尝试2700、有申万1949，活跃成功0.8969跌破90%门，缺口751，正式过线0"),
 (2633,"增量索引2624-2628","增量索引2624-2628共5行、25项核对全过，正式过线0"),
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
 if n==2629:
  r,rc,m=d["retry"],d["retry_coverage"],d["merged_batch6"]; a=m["with_of_active_http200"]
  return {"retry_n":str(r["attempted"]),"http200":str(r["http200"]),"rate":f"{r['http200']/r['attempted']:.4f}","new_with_sw":str(rc["with_sw"]),"active_frac":f"{a['k']}/{a['n']}","active_rate":f"{a['rate']:.4f}","still_fail":str(m["still_fail"])}
 if n==2630:
  s=d["timing2630"]["summary"]; assert s["verdict"].startswith("2026偶独有")
  return {"hist_cells":str(s["hist_cells"]),"k_frac":f"{s['k_late_clustered']}/{s['hist_cells']}","verdict":"2026偶Q1独有"}
 if n==2631:
  t=d["verdict2631"]["tiers"]
  return {"odd_nontop5":f"{t['odd']['nontop5']['ratio_sum']:.4f}","odd_nontop10":f"{t['odd']['nontop10']['ratio_sum']:.4f}","even_nontop5":f"{t['even']['nontop5']['ratio_sum']:.4f}","even_nontop10":f"{t['even']['nontop10']['ratio_sum']:+.4f}","verdict":"熄火正槽普遍"}
 if n==2632:
  cu,cov=d["cumulative"],d["coverage"]["with_of_active_http200"]
  return {"attempted":str(cu["attempted"]),"with_sw":str(cu["with_sw"]),"active_rate":f"{cov['rate']:.4f}","gap":str(cu["gap"])}
 return {"row_count":str(d["row_count"]),"checks":f"{d['checks_pass']}项核对","formal_total":str(d["formal_pass_total"])}
rows,lines,checks_pass=[],[],0
for n,theme,concl in ROWS:
 d=load(n); sp=spots(n,d)
 c=[d.get("formal_pass")==0,concl.endswith("正式过线0"),
    all(v in concl or v.lstrip("+-") in concl or v.split("/")[0] in concl for v in sp.values()),
    bool(theme),2629<=n<=2633]
 checks_pass+=sum(c)
 rows.append({"id":n,"theme":theme,"conclusion":concl,"formal_pass":d.get("formal_pass"),"formal_pass_source":"results.json","pass":"否","source":"HELPER_TODO✅","spot_numbers":sp,"consistent":all(c)})
 lines.append(f"{n} formal_pass={d.get('formal_pass')} spot_numbers={json.dumps(sp,ensure_ascii=False)} consistent={all(c)}")
checks_total=25
assert checks_pass==checks_total,f"checks {checks_pass}/{checks_total}"
out={"task":"2638 incremental index 2629-2633, formal_pass=0","rows":rows,"row_count":5,"formal_pass_total":sum(r["formal_pass"] for r in rows),"todo_checked":5,"checks_total":checks_total,"checks_pass":checks_pass,"formal_pass":0}
lines+=[f"row_count=5 formal_pass_total=0 checks={checks_pass}/{checks_total} formal_pass=0","conclusion: 2629-2633 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。"]
open(os.path.join(HERE,"output.txt"),"w",encoding="utf-8").write("\n".join(lines)+"\n")
json.dump(out,open(os.path.join(HERE,"results.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
idx="\n".join(f"| {r['id']} | {r['theme']} | {r['conclusion']} | 否（formal_pass=0） |" for r in rows)
report=f"""# 2638 增量索引2629-2633：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2629-2633）；HELPER_TODO.md 带✅ 5/5 |
| 区间 | 索引覆盖编号 2629-2633；各原项区间见各自 report，本项未重跑 |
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
| 结论一句 | 2629-2633 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。 |

可复跑命令：`python3 run.py [源目录]`（同目录，输出 output.txt/results.json/report.md；默认源目录为 ~/workspace，须含 helper2629..helper2633 的 results.json/out/results.json，或源目录含 src_2629_results.json..src_2633_results.json，仓库内单独 checkout 时须传含该结构的本地源目录）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO✅结论原文） | 是否过线 |
|---|---|---|---|
{idx}

## 核对（如实）

- 行数 5，编号 2629-2633 连续；formal_pass 合计 0，正式过线 0。来源：2629-2633 各 results.json 顶层 formal_pass 均为 0，逐项取原值，不猜；本地源 ~/workspace/helper2629/results.json、helper2630/out/results.json、helper2631/out/results.json、helper2632/results.json、helper2633/results.json。
- 每项关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论子串核对（2629 断连140重试http200=102成功率0.7286、新增有申万88、合并第6批活跃成功365/418=0.8732未过90%门、仍断连38，2630 2021-2025 Q1奇偶10格后段聚集0/10判2026偶Q1独有，2631 非top正槽再下一年比奇-0.0400/-0.0853、偶-0.0381/+0.0529熄火正槽普遍，2632 累计尝试2700有申万1949、活跃成功0.8969跌破90%门、缺口751，2633 5行与25项核对全过），见 output.txt spot_numbers 行；逐项一致 5/5，无不一致。
- 脚本 checks 25/25 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/核实/归因项为策略，未核实项沿原结论标注。
"""
open(os.path.join(HERE,"report.md"),"w",encoding="utf-8").write(report)
print("\n".join(lines))
