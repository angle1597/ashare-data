"""HELPER 6759 本批汇总（只打印，不跑收益）。"""
items = {
    6755: "主文件完整性PASS sha256/大小/2329189行与manifest一致12-18行3190重复0",
    6756: "gap与主文件12-18逐字段对账3190/3190 mismatch0 amount/isST/turnover全缺",
    6757: "prev_close1218==close1217 3190/3190中位-0.357%复核6721",
    6758: "18:30后新workflow运行0 fetch-daily今日排期未出现daily_bs未变195219878B",
}
for k, v in items.items():
    print(k, v)
print("过线候选: 无新过线; 62/548/632纸面HOLD 0/30; isST缺口25526不解封")
print("未决: 6745待21:00后, 6746待其后DAILY 22:00前定稿, 6712/6714/6725/6726/6729/6741随之")
print("formal_pass=0")
