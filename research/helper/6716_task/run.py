# 6716 DAILY定稿前未决项清单(静态登记,判定点未到不预判)
items=[
 ("6712 fetch-daily 18:30运行实查","2026-12-18 18:30后","今日fetch-daily运行结论+daily_bs资产变厚,403/429停记"),
 ("6714 本批汇总6710-6713","6712完成后","打勾情况+过线状态+DAILY定稿"),
 ("62单写者授权","用户授权未到","P1/P2/P5阻断,append_allowed=0,账本12-17/12-18缺行只留痕"),
 ("isST缺口25526行","point-in-time新源出现时","62/548/632纸面HOLD 0/30不解封,六项验收后才用"),
 ("aucseries收盘段12-18缺失","12-21第3日","开盘口径2/20,收盘段用途下12-18残缺"),
]
for a,b,c in items: print(a,"| 判定点:",b,"|",c)
print("undecided",len(items)); print("formal_pass=0")
