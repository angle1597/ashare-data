# 4899 batch summary: verify 4895-4898 deliverables exist locally, print conclusions (from subagent reports, numbers in each output.txt)
import os
base=os.path.dirname(os.path.abspath(__file__))+"/.."
items={
 "4895_top20_exante_check":"top20事前中位pos60=0.337/prior10=-0.75%弱于历史赢家,4824冻结门全过仅2/20,只记录不作买信号",
 "4896_62_burst_recent":"2025-26爆发日4/462天0.87% vs全段2.94%,爆发门近段近乎闲置无法验证拥挤保护",
 "4897_ann_dec_concentration":"12月372条落128只代码,双源双计为主,去重189条唯一代码仍128只,后续计宽以189口径",
 "4898_w4_auction_avail":"竞价量有(auc 72月/aucseries 18月)封单缺,W4维持观察纸面HOLD,15:36快照不得冒充09:25",
}
for d,concl in items.items():
    for f in ("report.md","run.py","output.txt"):
        p=os.path.join(base,d,f); assert os.path.getsize(p)>0,p
        print(d,f,os.path.getsize(p))
    print(d,concl,"formal_pass=0")
print("4880/4858/4689/4703 scoreboard first collection pending 09:00-09:25 window, not checked")
print("no new passing candidate; 62/548/632 paper 0/30; formal_pass=0")
