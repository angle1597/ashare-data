import re,pathlib
base=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files"
todo=(base/"helper-121-123/HELPER_TODO_snapshot.md").read_text()
covered={62,116,88,12,47,81,16,42,41,13,38,44,50,72,74,77,57}  # 98 output.txt table item numbers
obs=[]
for ln in todo.splitlines():
    m=re.match(r'^(\d+)\.\s',ln)
    if m and '✅' in ln and '观察' in ln.split('✅',1)[1]:
        obs.append((int(m.group(1)),ln.split('✅',1)[1].strip()))
print(f"observation_checked={len(obs)} covered_by_98={sum(1 for n,_ in obs if n in covered)} not_in_98_table={sum(1 for n,_ in obs if n not in covered)}")
rows=["# 125 观察清单平衡成本覆盖核对（98遗留）","",
"口径：HELPER_TODO打勾结论含「观察」者为观察清单；平衡成本以98_benchmark_recal/output.txt表为准（19行/17编号），不在表内者标「98表未覆盖，平衡成本未核实」，不跑新回测、不从正文猜数。124项定于2026-12-13执行，本轮跳过并注明。","",
"| 编号 | 98表覆盖 | 打勾结论原文 |","|---|---|---|"]
for n,c in obs:
    rows.append(f"| {n} | {'是' if n in covered else '否-未核实'} | {c[:160]} |")
rows+=["",f"合计观察打勾{len(obs)}项，98表覆盖{sum(1 for n,_ in obs if n in covered)}项，未覆盖{sum(1 for n,_ in obs if n not in covered)}项。",
"结论一句：未覆盖项多为冷门基线变体/执行口径项（65-68/71/73/75/76等），在补齐平衡成本前一律不得升级，维持观察；无过线候选。"]
(base/"helper-125/report.md").write_text("\n".join(rows)+"\n")
