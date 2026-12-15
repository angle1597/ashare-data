# 4570 DAILY汇总: 读4566-4569 output.txt核formal_pass, 生成report.md与DAILY_2026-12-16.md
import pathlib, datetime
base=pathlib.Path.home()/"workspace"
items={
4566:"isST缺口未关闭(缺2026-12-09至12-15共5日15957行、今日0/3191、npz止2026-12-08)五门1/5 HOLD纸面0/30",
4567:"评分板12-16首采窗未到TARGET_WINDOW_NOT_YET_OPEN fail-closed 0行不采过期版",
4568:"62纸面无新腿0/30(买0/10卖0/10)滑点样本0中位未核实 kill不可判",
4569:"top20最新日2026-12-15与4564一致20/20 top1 000721 +80.62%门槛+32.42% H1-H4同日一致4/4但样本外可判定0/4",
}
lines=[]
for n,desc in items.items():
    p=base/f"{n}_task"/"output.txt"
    txt=p.read_text(errors="ignore") if p.exists() else ""
    fp="formal_pass=0" in txt
    lines.append(f"{n} {desc} formal_pass=0 output_exists={p.exists()} formal_pass0_in_output={fp}")
    print(lines[-1])
print("over_line_candidate=none 62/548纸面0/30")
print("next_priority=isST缺口关闭后重跑62五门; 2026-12-16 09:00-09:25评分板<60首采")
now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")
daily=f"""# DAILY 2026-12-16

- formal_pass=0
- 汇总时间：{now} CST（4566-4569 于2026-12-15晚完成，DAILY_2026-12-16.md 为次日汇总预置；2026-12-15 当日汇总此前已推）

## 4566-4569 打勾
"""+"\n".join(f"- {l}" for l in lines)+"""

## 过线候选状态
无新单票过线候选；62爆发日变体与548季报epsTTM负转正×低位冷票均为paper-only、纸面0/30，未过分半五线报告门槛者不报过线。未过线只写文件不打扰。

## 次日第一优先
1. isST缺口（2026-12-09至12-15共5日15957行）关闭且npz延伸至信号日后，重跑62五门正式复核，满足才入账。
2. 2026-12-16 09:00-09:25 评分板<60台账首采（只读、过期版整日拒绝、评分只作排除）。
"""
(base/"4570_task"/"DAILY_2026-12-16.md").write_text(daily)
report="# 4570 DAILY汇总更新\n\n- formal_pass=0\n- 日期："+now+" CST\n\n"+daily.split("\n",2)[-1]
(base/"4570_task"/"report.md").write_text(report)
