# 5779 本批汇总: 数字引自5775-5778 output/report (已推送), 本脚本只汇总校验本地文件存在
import os
base=os.path.expanduser("~/workspace")
items={
 5775:"548联合74笔随机99.80分位(2/1000)但23笔成交/2022集中/Bonferroni封顶1",
 5776:"632联合26笔随机81.20分位(188/1000)小样本不稳定",
 5777:"548联合增幅单年单簇:2022占log中位0.7711删2022终值2.1157->1.1631",
 5778:"62联合322笔全在2024-26终值1.0177仅震荡档为正且去top5转负",
}
for n,s in items.items():
    for f in ("report.md","run.py","output.txt"):
        p=f"{base}/{n}_task/{f}"; assert os.path.getsize(p)>0,p
    print(n,"OK",s)
print("5775-5778 all checked, formal_pass=0, no new passing candidate")
print("62/548/632 paper HOLD 0/30")
