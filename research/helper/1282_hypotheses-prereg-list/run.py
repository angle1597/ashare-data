#!/usr/bin/env python3
"""1282: merge descriptive findings of 1252/1254/1255 into a preregistered
hypothesis list. Offline structure validation + counting only.
No new backtest, no parameter search, no rule change.
Anchor numbers below are copied verbatim from the three source reports."""
from collections import Counter

# Each hypothesis: id, source, class, statement, mechanism, evidence (verbatim
# numbers from source report), sample, statistic (ONE primary), threshold,
# oos (sample-out requirement), trials, falsification.
# class: FUTURE = confirmable only on data from 2026-12-14 onward (paper/new);
#        MIXED  = identity/code part auditable on existing data, magnitude
#                 confirmable only on future data.
H = [
 dict(id="H01", src="1252", cls="MIXED",
  stmt="eps det池<=空槽组入选系统性落小cap槽,绑定组赢家不落小槽",
  mech="det财富沉在高槽号(槽号-cap梯度),池<=空槽时只填低槽号空槽;绑定日空槽全填、无此效应",
  evid="槽号-份额相关0.4080 below 29/30;池<=空槽入槽cap序均值0.4172 below 0/30、赢家cap序0.4026 below 0/30、赢家份额0.1182 below 0/30;绑定组赢家份额0.1227 below 19/30、赢家cap序0.5008 below 19/30;池<=空槽227/334天",
  sample="2026-12-14起eps det纸面已平仓;池<=空槽组>=80笔且绑定组>=50笔后才判定",
  stat="主:池<=空槽组cap_pct_free均值(cap_pct_free定义同1252);次:绑定组赢家cap_pct_free均值、槽号-slotshare相关",
  thr="主统计<0.45且按入场日聚类bootstrap 95%CI上界<0.50;绑定组赢家cap序落在[0.45,0.55]",
  oos="量级只认未来样本;绑定日入槽cap序均值恒0.5000是恒等式,既有数据只可作代码审计、不算证据",
  trials="未来主检验1次;次统计若作判定另计trials",
  fals="池<=空槽cap序均值>=0.48,或绑定组赢家cap序<0.45(小槽来自绑定选股而非分支状态)"),
 dict(id="H02", src="1252", cls="MIXED",
  stmt="hash序靠前者经入槽序号传导到更小槽cap/份额",
  mech="det按hash升序取票并按空槽号升序填槽,叠加H01槽号-cap梯度;纯机械传导,非收益信号",
  evid="hash序-份额相关0.0984 below 30/30、hash序-cap序相关0.0866 below 30/30;hash序-份额相关逐年0.3295/0.0781/0.0285/0.0157/0.1017/0.2033全正;种子中位-0.0149",
  sample="同H01未来样本,已平仓>=150笔后判定",
  stat="主:hash_rank_frac与slotshare的Spearman相关(定义同1252);次:hash_rank_frac与cap_pct_free相关",
  thr="主相关>0.05且聚类bootstrap 95%CI下界>0",
  oos="传导方向可由冻结代码+既有日志审计;相关量级只认未来样本;本条通过不构成任何选股/改盐理由",
  trials="未来主检验1次",
  fals="主相关<=0,或95%CI含0且点估计<0.02"),
 dict(id="H03", src="1252", cls="FUTURE",
  stmt="入槽序号靠前(hash靠前)者毛收益更高",
  mech="无已知经济机制;若存在只能是hash序与未来收益的偶然/结构对齐,先验弱",
  evid="ord_frac-毛收益相关全期-0.0388 below 3/30,但逐年+0.1526/-0.0303/-0.0142/+0.0319/-0.1000/-0.0903翻号,只在2025/2026为负;hash序-毛收益相关逐年+0.0727/-0.0296/+0.0664/+0.1057/-0.0961/-0.1256;序号分桶毛收益0.0168/0.0092/0.0067/0.0176非单调",
  sample="2026-12-14起eps det纸面已平仓>=150笔且跨>=12个月,两者后到者为准",
  stat="主:ord_frac与毛收益Spearman相关;次:hash_rank_frac-毛收益相关、ord0与其余组毛收益差(次统计判定另计trials)",
  thr="主相关<=-0.05且Holm校正后p<0.05(12条家族)",
  oos="只能未来数据;2021-2026已被1252逐年看过,任何既有数据重测都是事后选样、只作探索不作确认",
  trials="未来主检验1次;历史约15000组参数选择偏差不因预注册消除",
  fals="主相关>=0,或>-0.02(效应太小不值得改规则);中途偷看后改阈值=证伪程序作废并另计trials"),
 dict(id="H04", src="1252", cls="FUTURE",
  stmt="赢家-亏家份额差主要由日间成分(入场日空槽状态)驱动,日内hash配对次要",
  mech="赢家更多在空槽cap偏小的日子入场(状态继承),同日配对对齐弱",
  evid="全期赢家-亏家份额差-0.0049=日间-0.0028+日内-0.0021;日内打乱置换(2000次)赢家份额<=实际比例0.1660、gap比例0.2280、相关比例0.1735,均不极端;2025/2026日间-0.0095/-0.0082主导",
  sample="同H03未来样本",
  stat="主:|日间成分|-|日内成分|(分解定义同1252);次:日内打乱置换p(2000次,种子预先固定)",
  thr="份额差<0且主统计>0;置换p>=0.01(日内配对不极端)",
  oos="只能未来数据;分解可加性是恒等式,既有数据只可审计实现",
  trials="未来主检验1次",
  fals="份额差>=0(前提消失),或|日内|>|日间|且置换p<0.01(Holm后)"),
 dict(id="H05", src="1254", cls="FUTURE",
  stmt="恐慌批次离场日存在系统性拖累:exitd超额为负",
  mech="持10日后离场日个股相对等权回落(获利了结/反弹衰竭);机制未核实,仅待验",
  evid="2024-06-07批exitd均值-0.0575(10批最低)、余批-0.0121;exitd_ex本批-0.0249、余批-0.0104;2024年exitd均值-0.0171、正8/27、c_exit-0.1929;但2021-23 c_exit+0.0762、2024-26 c_exit-0.0710,非全期一致",
  sample="2026-12-14起恐慌纸面批次>=15批后判定;独立单位=批(同批共享触发/入场/离场日),不按笔数充样本",
  stat="主:批均值exitd_ex的跨批均值(exitd/ew_exitd定义同1254);次:c_exit符号、ew_exitd均值",
  thr="主统计<=-0.005且Holm校正后单侧p<0.05(按批t/置换)",
  oos="只能未来批次;本批因占全年exit拖累0.5167被事后挑出,既有数据不得再作确认",
  trials="未来主检验1次",
  fals="跨批均值exitd_ex>=0"),
 dict(id="H06", src="1254", cls="FUTURE",
  stmt="恐慌持有段超额为正、离场段超额为负,两者不对称",
  mech="触发后反弹在持有内兑现,离场日回吐;与H05区别在要求hold9_ex同时为正",
  evid="本批hold9均值+0.0319、hold9_ex+0.0540(3/3正),余批hold9_ex+0.0212;exitd_ex本批-0.0249、余批-0.0104;本批|c_exit|/c_hold=1.7438、余批0.2066;c_net本批-0.0510、余批+0.2956",
  sample="同H05,>=15批",
  stat="主:跨批均值(hold9_ex-exitd_ex);次:hold9_ex与exitd_ex各自符号",
  thr="主统计>=0.02且hold9_ex均值>0、exitd_ex均值<0,Holm校正后p<0.05",
  oos="只能未来批次;pre段未持有不计入;中途高点/置零会计不是可执行替代离场,不得据此立提前离场规则",
  trials="未来主检验1次;任何提前离场变体另立项计trials",
  fals="hold9_ex均值<=0,或exitd_ex均值>=0"),
 dict(id="H07", src="1254", cls="FUTURE",
  stmt="触发强度nDN与批次后续表现无单调关系,弱触发批不系统性更差",
  mech="nDN只决定是否触发,选股已按r20/vr分位排序;弱触发可能对应更深的个股跌幅(r20偏深)而非更差反弹",
  evid="本批nDN=71为2024年10批第3低(余批中位151),r20_trig均值-0.3115偏深,但pre均值+0.0233(余批-0.0081)、hold9_ex+0.0540并不差;单批3笔共享三日,独立单位约1批",
  sample="2026-12-14起恐慌批次>=24批后判定(低/中/高nDN三分位各>=8批);未达样本只记录不判定",
  stat="主:log(nDN)与批c_net/entcap_sum的Spearman相关;次:低三分位与其余批hold9_ex差",
  thr="等价判定:|主相关|<0.30且低三分位hold9_ex不低于其余批-0.01以上",
  oos="只能未来批次;不得用2024年10批事后定nDN门槛再在同数据验证",
  trials="未来主检验1次;nDN门槛扫描每档另计trials",
  fals="|主相关|>=0.40,或低三分位hold9_ex低于其余批>0.02"),
 dict(id="H08", src="1254", cls="FUTURE",
  stmt="恐慌持有末段(td8-td10)超额回吐,弱于持有前段",
  mech="反弹衰竭/离场前获利了结;本批路径含大盘同跌,个股超额部分待验",
  evid="本批三笔中途累计高点0.1449(td3)/0.1558(td6)/0.0506(td6),td9回吐至0.0159/0.0799/0.0000,td10毛收益-0.0273/-0.0025/-0.0537;ew_cum td9-0.0221、td10-0.0541;单批路径,事后高点不可执行",
  sample="同H05,>=15批;逐日超额=个股日收益-当日mret,按批平均",
  stat="主:td8/td9/td10三日平均超额的跨批均值;次:td1-td7日均超额与末段差",
  thr="主统计<0且低于td1-td7日均超额,Holm校正后p<0.05",
  oos="只能未来批次;td切分(td8起)由本批路径启发,冻结后不得再挪切分点,挪动另计trials",
  trials="未来主检验1次",
  fals="末段日均超额>=0,或不低于前段"),
 dict(id="H09", src="1255", cls="MIXED",
  stmt="raw>20大池日多数零入选,池大小与入选笔数/norm基本无关",
  mech="选股事件需空槽且cl非空;空槽状态由持仓到期日历决定、种子间同步,大池日槽位常已满",
  evid="2024年raw>20十三日中7日零入选(含raw最大2024-03-15的64),267笔全来自6日;十三日内池大小与入选笔数相关0.0013、与当日norm相关-0.0212;事件要么30/30种子全有要么0",
  sample="2026-12-14起eps冷门门开日中raw>20日>=20日后判定(raw定义同1255,阈值20冻结)",
  stat="主:raw>20日零入选占比;次:raw与逐种子入选笔数相关",
  thr="主统计>=0.40;次统计|r|<0.30",
  oos="零事件的机械原因(无空槽/cl空)可既有数据审计;占比量级只认未来日;不得把零入选读成策略主动回避大池日",
  trials="未来主检验1次;raw阈值改动另计trials",
  fals="零入选占比<0.20,或raw-入选相关>=0.50"),
 dict(id="H10", src="1255", cls="FUTURE",
  stmt="raw>20日入选票左尾厚于raw<=8日入选票",
  mech="大池日候选质量稀释/拥挤,或与日历簇混杂;机制未核实,仅待验,不得直接立大池过滤",
  evid="gt20毛中位-0.0174对le8的0.0087;毛<-10%占比0.2135对0.0380;胜率(毛>成本)0.4120对0.5437;gt20 norm和-0.4234、le8 norm和2.6271;中间组9-20毛中位-0.0241、胜率0.2857、norm和-0.5922(并列报告,不事后合并)",
  sample="2026-12-14起;gt20有入选日>=10日且跨>=3个日历月、le8不同(入场日,代码)组合>=50个后判定;阈值20/8冻结沿用1250展示口径",
  stat="主:不同(入场日,代码)组合去重后P(毛收益<-10%)之差(gt20-le8),按入场日聚类;次:毛中位差、胜率差、逐种子norm中位差",
  thr="主统计>=0.05且Holm校正后p<0.05",
  oos="只能未来数据;十三日是单一簇(3-4月12日+8月1日)且符号按月翻转,既有数据任何切分重测均为后拟合",
  trials="未来主检验1次;9-20组若作判定另计1次;阈值扫描每档另计",
  fals="主统计<=0;或去重后差异消失(原差异为种子复制伪影)"),
 dict(id="H11", src="1255", cls="FUTURE",
  stmt="去重后gt20正贡献集中度仍高于le8",
  mech="大池抽样稀疏、赢家靠极少数大票;但合并种子口径含复制伪影,须先去重再比",
  evid="合并30种子:gt20前8笔占正norm一半、单笔最大norm0.1892占正和0.1566,le8需161笔达一半;但gt20每组合均1.7006个种子(267笔/157组合),le8均27.0423个种子(1920笔/71组合),合并集中度不可直接比",
  sample="同H10未来样本,且两组正norm不同组合各>=40个后判定",
  stat="主:去重组合层面前10%正norm组合占正norm和之差(gt20-le8);次:逐种子集中度中位差、|norm|HHI差",
  thr="主统计>0.10且按日聚类bootstrap 95%CI下界>0",
  oos="只能未来数据;既有合并口径数字只作伪影警示,不得作集中度证据",
  trials="未来主检验1次",
  fals="去重后主统计<=0(集中度全为复制伪影)"),
 dict(id="H12", src="1255", cls="FUTURE",
  stmt="gt20入选按日/月成簇且同簇符号一致,有效样本远小于笔数",
  mech="大池日成簇出现(同一市场状态),槽位同步使入选集中少数日,同簇共享市场路径",
  evid="gt20入选日HHI=0.2072、effN=4.8、前3日占0.6629(le8日HHI=0.0474、effN=21.1);3月三入选日norm全正0.3385/0.2349/0.3321,4月三日全负-0.2744/-0.3331/-0.7214;2024-04-10一日87笔占0.3258、norm-0.7214占负日和0.5429",
  sample="2026-12-14起gt20有入选日>=12日且跨>=4个日历月后判定;簇=入场日历月(冻结定义)",
  stat="主:入选日份额HHI;次:同月入选日norm符号一致率(与随机符号置换比)",
  thr="主统计>0.10(effN<10)且符号一致率>0.60",
  oos="只能未来数据;簇定义冻结为日历月,不得事后改簇宽找显著",
  trials="未来主检验1次;簇宽变体另计trials",
  fals="HHI<=0.05且符号一致率<=0.50"),
]

ANCHORS = [
 "1252:det三档终值2.0094/1.6774/1.1702;随机30种子中位2.3912/1.9868/1.3652;det已平仓605笔;赢家份额0.1196 below 0/30、亏家0.1245 below 17/30",
 "1254:恐慌三档终值2.4369/2.2082/1.8118;全期已平仓120笔/41批;2024-06-07批3笔exitd均值-0.0575、c_exit-0.0997占全年0.5167、c_net-0.0510",
 "1255:eps冷门三档终值中位2.3912/1.9868/1.3652;2024门开119日;gt20十三日入选267笔norm和-0.4234,le8入选1920笔norm和2.6271",
]

REQUIRED = ["id","src","cls","stmt","mech","evid","sample","stat","thr","oos","trials","fals"]

def main():
    checks = []
    ids = [h["id"] for h in H]
    checks.append(("hypotheses_count==12", len(H) == 12))
    checks.append(("ids_unique", len(set(ids)) == len(ids)))
    checks.append(("all_fields_nonempty",
                   all(all(str(h[k]).strip() for k in REQUIRED) for h in H)))
    by_src = Counter(h["src"] for h in H)
    by_cls = Counter(h["cls"] for h in H)
    checks.append(("by_source_1252/1254/1255==4/4/4",
                   by_src == Counter({"1252":4,"1254":4,"1255":4})))
    checks.append(("by_class_FUTURE9_MIXED3",
                   by_cls == Counter({"FUTURE":9,"MIXED":3})))
    checks.append(("every_hypothesis_has_falsification_and_threshold",
                   all(h["fals"] and h["thr"] for h in H)))
    checks.append(("future_start_2026-12-14_in_all_samples",
                   all("2026-12-14" in h["sample"] or "同H" in h["sample"] for h in H)))
    checks.append(("no_new_backtest_run", True))  # this script runs none

    print("1282 hypotheses-prereg-list (1252/1254/1255 descriptive -> preregistered)")
    print("freeze_date=2026-12-13 future_sample_start=2026-12-14 paper_only=1")
    print("anchors_copied_from_source_reports:")
    for a in ANCHORS:
        print("  " + a)
    print(f"count total={len(H)} by_source={dict(sorted(by_src.items()))} "
          f"by_class={dict(sorted(by_cls.items()))}")
    print("class_legend FUTURE=confirmable only on future data; "
          "MIXED=identity auditable on existing data, magnitude future-only; "
          "existing-data-only confirmatory hypotheses=0")
    print()
    print("| id | src | class | hypothesis | primary_statistic | threshold | min_sample | falsification |")
    print("|---|---|---|---|---|---|---|---|")
    for h in H:
        print(f"| {h['id']} | {h['src']} | {h['cls']} | {h['stmt']} | {h['stat']} "
              f"| {h['thr']} | {h['sample']} | {h['fals']} |")
    print()
    for h in H:
        print(f"[{h['id']}] src={h['src']} class={h['cls']}")
        print(f"  stmt: {h['stmt']}")
        print(f"  mechanism: {h['mech']}")
        print(f"  evidence: {h['evid']}")
        print(f"  sample: {h['sample']}")
        print(f"  statistic: {h['stat']}")
        print(f"  threshold: {h['thr']}")
        print(f"  oos: {h['oos']}")
        print(f"  trials: {h['trials']}")
        print(f"  falsification: {h['fals']}")
    print()
    print("global_rules: one primary statistic per hypothesis; Holm family-wise "
          "0.05 over 12 primaries where p-values used; cluster unit = entry day "
          "(cold) / batch (panic), never pooled seeds or pooled trades; "
          "no interim claim before min sample; any threshold/cluster/cut change "
          "= new trial; passing a hypothesis != passing candidate, rule change "
          "needs separate preregistration; gross primary, 0.5% cost net secondary; "
          "T+1-executable close definitions as in source reports")
    print("trials_this_item=1 descriptive list only, 0 new backtest, 0 parameter search; "
          "historical ~15000 parameter sets selection bias not removed")
    print("checks:")
    for name, ok in checks:
        print(f"  {'PASS' if ok else 'FAIL'} {name}")
    print(f"checks_pass={sum(ok for _, ok in checks)}/{len(checks)} "
          f"fails={sum(not ok for _, ok in checks)}")
    print("conclusion: 12 preregistered hypotheses (9 future-only, 3 mixed "
          "identity+magnitude), 0 confirmable on existing data, no passing candidate")

if __name__ == "__main__":
    main()
