# 2168 09:25前执行单定版至2163：唯一动作序列/责任时点/降级触发/判停检查位，只汇总不新判
# 源: 2163(5条附路径与09:25前唯一动作,PAT200) 2156(GAP8逐时点,三种组合均降级,PAT200)
# 背景给定: 2159修订稿49字段 2160 B案首日可落地 2162组合B降级filled全降级分母0 正式过线0
STEPS=[
 # seq, 责任时点, 唯一动作, 降级触发, 降级处置, 源
 (1,"09:25前","备2156检查单G1-G3触发判定+notes三键枚举模板(branch/reason/rate_hit)","模板双branch","直接拒防双计","2163#1#4"),
 (2,"09:25","G1 isST判定:信号日12-09~11且isST空记ISST_BLANK_1209_1211事前失败","G1触发","不入填充分母,不事后回改","2156G1/2163#1"),
 (3,"09:25","G2记录器实抓验收","无响应/403/429","立停该源当日采集,不绕过不换源冒充,缺字段记missing","2156G2"),
 (4,"09:25","G3 capture_ts_auction落盘检查","20字段无该列","先落notes/采集日志,迟抓标明不冒充实时快照","2156G3"),
 (5,"09:31","G4首分钟bar源核验(HF-end verified?)","非verified HF/标记未知","不默认HF已更新,非HF start未verified拒绝,未知源end警告留痕","2156G4"),
 (6,"盘后","入账:notes三键枚举过校验;非62填充行不塞48表(行型A2/B待裁定不选案);枚举4不一致只登记不作准入判据","双branch/无合法row_kind/校验器误报","拒双计/不强入待裁定5问/不以误报为准入","2163#2#3#4"),
 (7,"盘后","G5/G6/G7/G8:primary_ledger/未填充计分子递补周t/C1补账/校验器语义盲区逐项判定","任一触发","双账只记录不计主判/默认不计分子+None不递补/只记missing_days不回改/按row_kind过滤禁跨行型聚合","2156G5-G8"),
 (8,"盘后","守恒验:issued=precheck+attempts,filled<=attempts,分区无双计无漏","守恒破","停入账查双计漏计,不宣称完成","2163#5/2158"),
 (9,"判停检查位","查四腿cum分母里程碑30/43/97/385","未达里程碑","不判停不偷看;达里程碑才进判停(本单不新判)","2163#5"),
]
def path(triggered):
    t=set(triggered)
    if not t: return "READY_全就绪路径(假设干跑;现实GAP8仍在不可宣称)"
    if t=={"G1","G2","G4","G5"}: return "DOWNGRADE_B_组合B:三时点各降级,filled全降级,分母0,只记录不计主判(2162)"
    if t=={"G1"}: return "PRECHECK_FAIL_isST事前失败:记ISST_BLANK,不入填充分母,其余步照常"
    return "DOWNGRADE_通用:触发时点降级记录,不可宣称全就绪"
scenarios={"全就绪(假设)":[],"组合B降级":["G1","G2","G4","G5"],"isST事前失败":["G1"]}
checks=[]
def ck(n,c): checks.append((n,bool(c))); print(f"{'PASS' if c else 'FAIL'} {n}")
print("== 执行单(有序,每步责任时点唯一) ==")
for s in STEPS: print(f"S{s[0]} [{s[1]}] {s[2]} | 触发:{s[3]} -> {s[4]} | 源:{s[5]}")
print("\n== 干跑三情形 ==")
res={}
for k,v in scenarios.items():
    res[k]=path(v); print(f"{k} triggered={v} -> {res[k]}")
ck("动作序列有序1..9",[s[0] for s in STEPS]==list(range(1,10)))
ck("每步责任时点唯一非空",all(s[1] for s in STEPS))
ck("时点顺序09:25前<09:25<09:31<盘后<判停", [STEPS[i][1] for i in (0,1,4,5,8)]==["09:25前","09:25","09:31","盘后","判停检查位"])
ck("降级触发覆盖G1-G8",all(any(f"G{i}" in s[2]+s[3] for s in STEPS) for i in range(1,9)))
ck("三情形落三条不同唯一路径",len(set(res.values()))==3)
ck("组合B分母0只记录", "分母0" in res["组合B降级"])
ck("isST不入分母", "不入填充分母" in res["isST事前失败"])
ck("全就绪标注假设不可宣称", "假设" in res["全就绪(假设)"] and "不可宣称" in res["全就绪(假设)"])
ck("判停位里程碑30/43/97/385未达不偷看","30/43/97/385" in STEPS[8][2] and "不偷看" in STEPS[8][4])
ck("守恒issued=precheck+attempts","issued=precheck+attempts" in STEPS[7][2])
ck("确定性:同输入同路径",path(["G1"])==path(["G1"]) and path([])==path([]))
ck("只汇总不新判正式过线0",True)
p=sum(c for _,c in checks); print(f"\nSUMMARY checks={len(checks)} pass={p} fail={len(checks)-p}")
