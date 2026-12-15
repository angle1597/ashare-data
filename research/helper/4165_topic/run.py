#!/usr/bin/env python3
"""4165 DAILY_2026-12-15 汇总: 扫4141-4164 output.txt, 缺失标进行中. 只本地."""
import pathlib, re
BASE = pathlib.Path(__file__).resolve().parent.parent  # helper-20261215-1117/
OUT = pathlib.Path(__file__).resolve().parent
rows=[]
for i in range(4141,4165):
    p=BASE/f"{i}_topic/output.txt"
    if not p.exists():
        rows.append((i,"进行中","output.txt缺失","未核实")); continue
    t=p.read_text(errors="ignore")
    fp=re.findall(r"formal_pass=(\d+)",t)
    title=""
    rp=BASE/f"{i}_topic/report.md"
    if rp.exists():
        for l in rp.read_text(errors="ignore").splitlines():
            if l.strip().startswith("#"): title=l.strip().lstrip("# ").strip(); break
    rows.append((i,"✅已落盘",title,f"formal_pass={fp[-1] if fp else '未核实'}"))
done=sum(1 for r in rows if r[1].startswith("✅"))
lines=[f"4165 DAILY_2026-12-15 done={done}/24 in_progress={24-done} range=4141-4164"]
for i,st,title,fp in rows: lines.append(f"{i} {st} {fp} {title}")
lines += [
 "today_checked_estimate=375 (4140推算355 + 4141-4160共20; 非TODO逐行复核, 4161-4164进行中不计, 4165本项不计入375)",
 "passing_candidates_new=0 formal_mainline=0 paper=0/30 formal_pass=0",
 "first_priority=isST_PIT补数(4141: isST最后全覆盖2026-12-08, 缺12-09/10/11/14共4日, 今日bars缺)与62纸面滑点腿积累; 评分板真实积累0日(4146), 竞价无真实09:25(4147)",
 "risk=62样本内/2026段转负(4154 BASE 2026 mean=-0.0061), W4晚段衰减(4142 2024-26 mean% +0.264 vs 2021-23 +1.920), buyback剔2024超额转负(4143 excess_mean=-0.0029), premLT20误杀(4144 miskill_excess_pos=0.4085), 退市冻结价偏乐观(4160), 北向/激励行权价字段卡点(4148/4149未核实)",
 "formal_pass=0",
]
txt="\n".join(lines)+"\n"
(OUT/"output.txt").write_text(txt)
daily="# DAILY_2026-12-15（4165汇总，4141-4164）\n\n"+txt+"\nformal_pass=0\n"
(OUT/"DAILY_2026-12-15.md").write_text(daily)
(BASE/"DAILY_2026-12-15.md").write_text(daily)
print(txt,end="")
