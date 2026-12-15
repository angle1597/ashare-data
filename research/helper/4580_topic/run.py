import pathlib, datetime
base=pathlib.Path.home()/"workspace"
items=[(4576,"isST缺口未关闭(缺12-09至12-15共5日15957行、今日0/3191、npz止12-08)五门1/5 unchanged HOLD纸面0/30"),
(4577,"评分板12-16首采窗未到TARGET_WINDOW_NOT_YET_OPEN fail-closed 0行不采过期版"),
(4578,"62纸面无新腿0/30(买0/10卖0/10)滑点样本0中位未核实 kill不可判"),
(4579,"top20最新日12-15与4564/4569/4574一致20/20(top1 000721 +80.62%门槛+32.42%)H1-H4同日一致4/4样本外可判定0/4")]
lines=[]
for n,s in items:
    p=base/f"{n}_task/output.txt"
    ok=p.exists() and "formal_pass=0" in p.read_text(errors="ignore")
    lines.append(f"{n} {s} formal_pass=0 output_exists={p.exists()} formal_pass0_in_output={ok}")
    print(lines[-1])
print("over_line_candidate=none 62/548纸面0/30")
print("next_priority=isST缺口关闭后重跑62五门; 2026-12-16 09:00-09:25评分板<60首采")
print("formal_pass=0")
now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")
daily="# DAILY 2026-12-16\n\n- formal_pass=0\n- 汇总时间："+now+" CST（4576-4579 于2026-12-15晚完成，DAILY_2026-12-16.md 为次日汇总预置）\n\n## 4576-4579 打勾\n"+"\n".join("- "+l.rsplit(" output_exists",1)[0] for l in lines)+"\n\n## 过线候选状态\n无新单票过线候选；62爆发日变体与548季报epsTTM负转正×低位冷票均为paper-only、纸面0/30，未过分半五线报告门槛者不报过线。未过线只写文件不打扰。\n\n## 次日第一优先\n1. isST缺口（2026-12-09至12-15共5日15957行）关闭且npz延伸至信号日后，重跑62五门正式复核，满足才入账。\n2. 2026-12-16 09:00-09:25 评分板<60台账首采（只读、过期版整日拒绝、评分只作排除）。\n"
(base/"4580_task/DAILY_2026-12-16.md").write_text(daily)
report="# 4580 DAILY汇总更新\n\n| 样本数 | 区间 | 宇宙与ST退市口径 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组差值t | 滚动样本外 | 结论一句 | 可复跑命令 |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n| 4576-4579四项 | 2026-12-15晚 | 主板、点时isST缺失fail-closed | 无成交 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 4576-4579全formal_pass=0无新过线、62/548纸面0/30，DAILY_2026-12-16.md已推，formal_pass=0 | `cd ~/workspace/4580_task && python3 run.py > output.txt` |\n\n4576 isST缺口未关闭五门1/5 HOLD纸面0/30；4577评分板窗未到fail-closed 0行；4578无新腿滑点样本0 kill不可判；4579 top20同日一致20/20样本外可判定0/4。次日第一优先：isST缺口关闭后重跑62五门+12-16评分板09:00首采。\n\nformal_pass=0\n"
(base/"4580_task/report.md").write_text(report)
