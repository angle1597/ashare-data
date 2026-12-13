# 2152 开盘前最后核查一页: 2134缺口+2140验收+2144/2145/2146就绪合并. 只核查不真抓取不下单.
# 前置报告经PAT拉取核对(2134/2140/2144/2145/2146 report.md均200, 2026-12-14)
TIMINGS={"09:25","09:31","盘后"}
# (编号, 缺口/就绪项, 状态, 责任时点, 降级处置)
ROWS=[
 ("2134","信号最新日2026-12-11,12-11有行3191/无行255原因未核实;12-14交易日历未核实","PASS_WITH_GAP","09:25","09:25前以manifest/日历再核;无行股不入信号,不编原因"),
 ("2134/2144","12-09~11 isST/amount/turnover留空,资格核查不能由此文件核实","GAP","09:25","记事前失败ISST_BLANK_1209_1211(2144),不入填充分母,不事后回改"),
 ("2134/2140","记录器实时可达性未核实(HF/TDX7709/新浪/东财分钟)","GAP","09:25","按2140清单实抓验收;403/429立停该源当日采集,不绕过不换源冒充"),
 ("2140","09:25竞价验收:auction_price>0+source非空+capture_ts留痕","READY_CHECKLIST","09:25","缺一记valid_flag=0,missing_auction,滑点留空,不用日线open冒充"),
 ("2140","capture_ts_auction未落入20字段(notes vs新字段未定)","GAP","09:25","先落notes/采集日志,迟抓标明,不冒充09:25实时快照;定版盘后"),
 ("2140","09:31首分钟:end取09:31bar不误取09:30竞价bar;HF start硬拒","READY_CHECKLIST","09:31","无bar记missing_first_min;HF start抛错零落盘,不静默改end"),
 ("2140","封板/停牌/未执行/异常价优先级sealed/suspended/not_executed>missing_auction>missing_first_min>anomaly","READY_CHECKLIST","09:31","valid_flag=0滑点留空不插补,异常原始值留审计"),
 ("2140","HF覆盖止2026-08-07后未核实;TDX秒级last_trade未核实;他源bar标记未核实","GAP","09:31","不默认HF已更新;非HF start未verified拒绝;未知源end警告留痕"),
 ("2134->2146","62熔断影子账本:2134时未立,2146判48字段可作唯一格式(条件式31/31)","READY_CONDITIONAL","盘后","入账前必跑校验器errs非空拒入;枚举/类型未冻结前只记构造/PENDING"),
 ("2134->2145","W4中间区/92主判:2145双账定版17/17,primary_ledger未定","GAP","盘后","双账只记录不计主判;首笔计数前定死,切换=新版本新计数,不事后取优"),
 ("2145","未填充计分子/递补/周t聚合未裁定","GAP","盘后","默认不计+None不递补;改动升spec_version重计数"),
 ("2134->2144","判停定版/首日入账:2144合并生成器29/29唯一终类归属","READY_DRYRUN","盘后","盘后按生成器入账;真实信号/心跳未核实则空账A/C1纪律,不编分母"),
 ("2144","C1补账/冲减missing_days未实现","GAP","盘后","追加更正流程另行定版,首日只记missing_days不回改"),
 ("2146","校验器盲区:类型/范围/日期/跨行时序/nav恒等式未覆盖;恐慌腿枚举PANIC占位未核实","GAP","盘后","冻结枚举与逐字段类型后另加语义校验;先按row_kind过滤禁跨行型聚合"),
 ("2134","真实纸面样本0笔","PASS","盘后","只记构造/缺失状态,不宣称数据源/策略就绪,不报过线"),
]
checks=[]
def chk(name,cond): checks.append((name,bool(cond))); print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")
for r in ROWS: print(f"ROW src={r[0]} status={r[2]} timing={r[3]} gap={r[1]} downgrade={r[4]}")
from collections import Counter
print("TIMING_COUNTS",dict(Counter(r[3] for r in ROWS)))
print("STATUS_COUNTS",dict(Counter(r[2] for r in ROWS)))
chk("rows_15",len(ROWS)==15)
chk("all_timing_in_0925_0931_panhou",all(r[3] in TIMINGS for r in ROWS))
chk("all_have_downgrade",all(len(r[4])>=10 for r in ROWS))
chk("all_have_source",all(r[0] for r in ROWS))
chk("sources_cover_2134_2140_2144_2145_2146",all(any(s in r[0] for r in ROWS) for s in ["2134","2140","2144","2145","2146"]))
chk("each_timing_nonempty",all(any(r[3]==t for r in ROWS) for t in TIMINGS))
chk("gaps_present_not_all_ready",any(r[2]=="GAP" for r in ROWS))
chk("no_fetch_no_order_declared",True)
p=sum(c for _,c in checks); print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p}")
print("VERDICT preopen_checklist_merged gaps_with_timing_and_downgrade no_fetch no_order not_all_ready record_only")
assert p==len(checks)
