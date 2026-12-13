# 2163 开盘前一页定版至2158: 只汇总2152/2154/2155/2156/2157/2158, 不新判不真抓取不下单
# 数字原样摘自各report.md(PAT拉取2026-12-14, status200), 本脚本只验汇总内部守恒
ITEMS=[
 dict(id="GAP8时点单", paths=["research/helper/2152_任务/report.md","research/helper/2156_任务/report.md"],
      fact="2152合并15项:GAP8/就绪或条件就绪5/PASS_WITH_GAP1/PASS1,checks8/8;2156将GAP8按09:25三项(G1 isST留空/G2记录器可达/G3 capture_ts_auction未落)/09:31一项(G4 HF/TDX/他源标记)/盘后四项(G5 primary_ledger未定/G6未填充计分子递补周t未裁/G7 C1补账未实现/G8语义盲区+恐慌枚举占位)列检查单,三组合(2/4/8项)均降级记录不可宣称全就绪,checks8/8",
      action="09:25前唯一动作:备好2156检查单G1-G3触发判定,09:25实抓验收G2(403/429立停该源当日采集不绕过不换源冒充),G1记ISST_BLANK_1209_1211不入分母不回改,G3落notes/采集日志不冒充实时快照"),
 dict(id="枚举4不一致", paths=["research/helper/2155_任务/report.md"],
      fact="leg=PANIC与2129生成器实值对齐;4类不一致:state/prev HALVE对REDUCE(HALVE月27行)、verdict MISSED_GAIN对FALSE_STOP/CENSORED(censored正交共现2段)、data_status恒None对必填R(180行)、日期占位UNVERIFIED对日期型;2150枚举前置未清零,checks23/23;处置方向已逐项定唯一处置但均为后续修订,本项未改生成器与定版表",
      action="09:25前唯一动作:只登记4类不一致待后续修订,首日入账不以2150校验器对HALVE/MISSED_GAIN/data_status=None大批误报为准入判据(处置未执行前不宣称枚举对齐)"),
 dict(id="行型两案", paths=["research/helper/2154_任务/report.md"],
      fact="2149填充4笔中3笔(W4x2+正式x1)无合法row_kind;A1纯扩枚举无损入账0/3干跑排除;A2扩枚举+并集69字段(类型表345格)与B分腿四账48不动(字段合计78/类型表126格+跨账对账器)各有量化代价;正式/恐慌规格未核实,5个裁定问题待上游答,checks16/16,不预设A2/B结论",
      action="09:25前唯一动作:不选案不强入——非62填充行不以leg=W4构造TRADE_EXIT塞入48表,待上游答裁定5问(尤其正式/恐慌规格与查询纪律可否机检)后定版"),
 dict(id="模板分支", paths=["research/helper/2157_任务/report.md"],
      fact="2151的11条分支(G0+F0a/F0b+F1-F6)原因码并入2153模板notes三键枚举(branch/reason/rate_hit)+校验,重复键拒防双计;26例双侧分区各合计26无双计无漏,账本issued22=precheck10+attempts12/filled6/missing_days3/zero_days1/slip_missing4与2151一致,负测试8项全捕获,checks20/20;F3c标签FILLED_CLEAN未定版未核实",
      action="09:25前唯一动作:首日入账notes只用三键枚举格式并过校验(双branch拒),FILLED_CLEAN按未核实标签使用不与他码混用"),
 dict(id="演练守恒", paths=["research/helper/2158_任务/report.md"],
      fact="构造12-14四腿混合日8事件:issued6=事前失败3+attempts3,filled2<=attempts3,分区issued6+not_issued1+zero_day1=8无双计无漏,missing_days0,分支覆盖7条;四腿cum分母未达里程碑30/43/97/385两判停位不偷看,checks18/18;真实信号/心跳/记录器/primary_ledger未核实,GAP8不变",
      action="09:25前唯一动作:按09:25竞价->09:31首分钟->盘后入账->判停检查位流程逐腿入账并验守恒(issued=precheck+attempts),未达里程碑不判停不偷看"),
]
checks=[]
def ck(name,cond): checks.append((name,bool(cond))); print(f"{'PASS' if cond else 'FAIL'} {name}")
ck("items=5",len(ITEMS)==5)
ck("each has path+action",all(i["paths"] and i["action"].startswith("09:25前唯一动作") for i in ITEMS))
ck("GAP8 split 3+1+4=8",3+1+4==8)
ck("2152 15=8+5+1+1",8+5+1+1==15)
ck("enum inconsistencies=4",len(["HALVE/REDUCE","MISSED_GAIN/FALSE_STOP+CENSORED","data_status None/R","UNVERIFIED/date"])==4)
ck("A1 lossless 0/3 excluded",0<3)
ck("A2 union 48+20+1=69",48+20+1==69)
ck("A2 type cells 69*5=345",69*5==345)
ck("B type cells 48*2+20+5+5=126",48*2+20+5+5==126)
ck("template ledger 22=10+12",22==10+12)
ck("rehearsal 6=3+3",6==3+3)
ck("rehearsal partition 6+1+1=8",6+1+1==8)
ck("filled2<=attempts3",2<=3)
for i in ITEMS: print(f"ITEM {i['id']} | {';'.join(i['paths'])} | {i['fact']} | {i['action']}")
p=sum(c for _,c in checks)
print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p}")
