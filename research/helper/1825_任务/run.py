"""1825 w取证字段存在性核查: 1820的20字段在1805/1810交付目录与仓库逐笔文件(上游1800)中定位。
只核查不实测: 不复跑引擎、不算P(w=0)/w分位、不扫阈值、不报过线。
证据(2026-12-13 PAT get-file, status均200):
- 目录清单: 1805_任务/1810_任务/1820_任务各仅 output.txt+report.md+run.py 三文件, 无逐笔文件;
  1800_任务同为三文件(run.py 39256B为引擎, output.txt 20330B全为聚合行, 无逐笔行)。
- 1805/1810 run.py 输入为1800 SHIFT逐delta聚合行转录, 无逐笔结构。
- 1800 run.py 逐笔结构只在内存(att_days/closed_detail等), 无任何print落盘(已grep核实)。
分类: 落盘逐笔存在 / 1800代码内存可定位未落盘(复跑加dump可得) / 仅可派生或部分(reason缺) / 缺失须新增记录。
行号指 research/helper/1800_任务/run.py。
"""
# (组, 1820字段, 分类, 定位证据)
FIELDS = [
 ("A","seed","内存可定位","1800循环k=0..29, sts列表序即seed; 1805/1810仅聚合30种子, 未落盘逐笔"),
 ("A","tooth_idx","仅可派生","无显式字段; 只能由att_days/closed_detail列表顺序派生, 两表对齐方式未核实"),
 ("A","attempt_idx/date","内存可定位","att_days.append(t) L131, schedules=att_days L526; t为全日历绝对序号非0..1430, date=days[t] L27; 未落盘"),
 ("A","entry_idx/date","内存可定位","closed_detail=(ent,t,hold,r) L120; 仅已平仓笔, 期末未平仓ent未入表(open_factor/open_at_end L151); 未落盘"),
 ("A","entry_defer_days+reason","部分缺失","天数可由ent-att派生(对齐未核实); reason无逐笔记录, 仅blk/sub/nosub计数, pend替补等待天数未记"),
 ("A","sched_exit_idx","内存可定位","定义已核实: exd=ent+Hd=entry+10 (L103/L114), 非attempt+10; forced_one同为ent+10后顺延改写; 未落盘"),
 ("A","actual_exit_idx/date","内存可定位","closed_detail第二元t L120; 期末未平仓无actual_exit(删失); 未落盘"),
 ("A","exit_defer_days+reason","部分缺失","天数可由t-(ent+10)派生; reason(跌停dnS/停牌非traded/e0强制)无逐笔记录"),
 ("A","next_attempt_idx","仅可派生","att_days下一元素派生; 未落盘"),
 ("A","is_last_tooth/censored","仅可派生","由att_days长度+open_at_end L151派生; 末齿attempt可能nosub无entry, 须与entries对账(未核实)"),
 ("A","code","内存可定位","closed_detail第三元hold为列号, code=syms[hold] L27; 期末未平仓hold未入表; 未落盘"),
 ("B","trade_idx/date全1431日","内存可定位","days来自本地npz L25-27(~/workspace/18w-work), 窗口s0..e0=1431日; 映射表不在交付文件, npz在仓库内是否存在未核实"),
 ("B","is_candidate_day","内存可定位","cands_fresh[t] is not None, cands_delay(0) L73/L234: above[t-1]且mask[t-1]池在t可交易elig非空; 736总数未在1800 output打印, 仅report漏斗行"),
 ("B","pool_size+gate_pass","内存可定位","pool_size=len(cands_fresh[t])口径待定(或mask日计数, 中位4); gate=above[t-1] L67, 聚合gate_days=817/1430已打印; 逐日未落盘"),
 ("B","is_occupied(seed,idx)","仅可派生","无显式矩阵; 仅hold/pend状态与hold_days计数; 可由attempt/entry/exit区间重构, pend占用段须另记(未核实)"),
 ("C","seed+delta+src_tooth_idx","仅可派生","平移循环k/delta/schedules[k]顺序隐含 L611-616; roll_dist[delta]跨seed pooled追加, seed身份靠顺序重构(未核实); 未落盘"),
 ("C","shifted_idx","内存可定位","t+delta内联计算 L614, 可由attempt+delta派生; 未单独存储/落盘"),
 ("C","snapped_idx","内存可定位","rt=roll_fwd(t+delta) L614, 入att/seen L616; 仅roll_fwd_mean聚合落盘(SHIFT行); 逐齿未落盘"),
 ("C","dedup/skipped_flag+reason","缺失须新增","seen去重静默无标志 L616; forced_one busy跳过nskip在平移段被丢弃(_,_)且空池continue未计数; 逐项reason不存在, 须改代码新增记录"),
 ("C","matched_base_tooth_idx","仅可派生","未计算; 仅集合交集算Jaccard; 可由snapped在schedules[k]中的索引派生; 未落盘"),
]
checks=[]
def chk(name,cond): checks.append((name,bool(cond))); print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")

print("1825 w取证字段存在性核查(只核查不实测)")
print("范围: 1805_任务/1810_任务交付目录(各3文件无逐笔) + 上游1800_任务(run.py引擎/output聚合); 全仓库其他路径未逐一核查=未核实")
from collections import Counter
cnt=Counter(c for _,_,c,_ in FIELDS)
for g,f,c,ev in FIELDS:
    print(f"[{g}] {f} | {c} | {ev}")
print(f"SUMMARY n={len(FIELDS)} 落盘逐笔存在=0 内存可定位未落盘={cnt['内存可定位']} 仅可派生={cnt['仅可派生']} 部分缺失={cnt['部分缺失']} 缺失须新增={cnt['缺失须新增']}")
print("KEY1 sched_exit=entry+10已核实(1800 L103), 与1820主口径w_sched=next-(attempt+10)在entry_defer>0时分叉, G2对账须计入")
print("KEY2 roll_fwd_mean=4.00分母为全部attempt跨seed pooled, 含去重重复齿与rt=e0越界齿(roll_dist在rt<e0过滤前追加 L614-616), 非逐seed中位")
print("KEY3 att_days含nosub无entry的attempt, 与closed_detail按序对齐假设未核实; att_med=entries_med=98仅中位相等")
print("KEY4 候选日736未在1800 output打印复现, 仅report漏斗转录; is_candidate含gate above[t-1]条件")
print("MISSING_LIST 落盘逐笔文件缺失(20/20字段无落盘逐笔); 须新增记录: dedup/skipped_flag+reason全项, entry/exit defer reason逐笔; 其余靠复跑1800引擎加dump")
chk("n_fields_20",len(FIELDS)==20)
chk("groups_A11_B4_C5",Counter(g for g,_,_,_ in FIELDS)=={"A":11,"B":4,"C":5})
chk("counts_sum_20",sum(cnt.values())==20)
chk("no_field_on_disk",all(c!="落盘逐笔存在" for _,_,c,_ in FIELDS))
print(f"CHECKS n={len(checks)} fails={sum(not c for _,c in checks)}")
assert all(c for _,c in checks)
