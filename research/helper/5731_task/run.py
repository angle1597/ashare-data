# 5731: 632 A6-1 local-clearance attempt. 5691 original pulled from repo
# angle1597/ashare-data research/helper/5691_task/{report.md,run.py,output.txt}
# via PAT get-file 2026-12-17 (all status 200); diff base 5701 ROWS P01-P11 and
# 5711 FIXED_ROWS pulled the same way. Fixtures below are verbatim extracts
# (5691 PENDING lines from output.txt, also verbatim in 5691 run.py; 5701 ROWS;
# 5711 FIXED_ROWS). Check-only: no dispatch, no backfill, no repo push.

# (group, verbatim pending text) -- 5691 output.txt PENDING lines, in order
PEND = [['E01-快照', 'dispatch前重下线上ann_202612并记新asset_id/updated_at'], ['E01-快照', '重算行数/逐日/双源/schema/键集hash(本机无parquet引擎, 须在有引擎环境或沿5671法)'], ['E01-快照', '基准若已变先更新E06/E08/E10基准再dispatch'], ['E01-快照', '资产表重核(ann_202611是否已出现)'], ['E11-并发/时机', '执行窗查backfill-ann/日常crawl-ann在跑与排队状态'], ['E11-并发/时机', '实际执行时刻避开北京19:00日常窗'], ['IN-inputs录入', 'UI实际录入四元组逐字复核'], ['IN-inputs录入', '录入时记录新鲜基准行数+键集hash(非5671时点值)'], ['RB-回滚就绪', '回滚批准路径/批准人预先明确(本地无批准记录)'], ['RB-回滚就绪', '以dispatch前新鲜线上快照件为实际回滚源(5671件仅时点记录)'], ['RB-回滚就绪', 'ann_202611若新建的处置批准']]
# 5701 ROWS: (id, phase, deps, item, evidence_required, pass_criterion, trigger)
ROWS5701 = [['P01', 'pre', [], 'dispatch前重下线上快照并重算16389口径基准(E01改版)', '快照文件+hash+重算行数/键集记录', '快照成功且基准口径=线上16389、hash漂移已解释', '快照失败/hash漂移未解释->NO-GO,不dispatch'], ['P02', 'pre', ['P01'], '执行窗无并发:日常crawl-ann/backfill-ann均不在跑(E11)', '执行窗workflow运行列表截图/日志时间戳', '两workflow均不在跑', '有并发->推迟,不dispatch'], ['P03', 'pre', ['P01', 'P02'], 'dispatch inputs复核 start=2026-12-01/end=2026-12-07/date空/force=0', 'dispatch inputs逐字段记录', '四字段与冻结值逐字一致', 'inputs不符->NO-GO,不dispatch'], ['P04', 'post', ['P03'], 'dispatch后日志7天fetch齐全且无fail:/retry:(E02,403/429立停)', 'run日志全文+7天fetch行清单', '7天齐全且fail:/retry:计数=0', '出现fail/retry->停验收,记录,不判过'], ['P05', 'post', ['P04'], 'upsert日志行数闸 N>=dispatch前线上基准(E10)', 'upsert日志N值+P01基准值', 'N>=P01线上基准(16389口径)', 'N<基准->疑clobber,立即停后续,触发RB回滚'], ['P06', 'post', ['P05'], 'notice_date逐日量级12-01~05各>=1000,12-06/07按E04判', '逐日notice_date计数表', '12-01~05各>=1000且12-06/07符合E04', '量级不达->不过,停搬运/classify'], ['P07', 'post', ['P05'], '双源齐全12-01~05 em/cninfo均>0量级接近(E05)', '逐日双源计数表', '12-01~05 em/cninfo均>0且量级接近', '单源缺失->不过,停后续'], ['P08', 'post', ['P05'], '旧键集(线上16389键)为新键集子集且重复=0(E06)', '旧/新键集差集与重复计数', '旧键集⊆新键集且重复=0', '非子集->立即停,触发RB回滚评估'], ['P09', 'post', ['P05'], 'schema10列全等/notice无空/无12月外(E07)+仅ann_202612发布(E09,11月出现即停)', 'schema比对+空值/月份溢出计数+发布资产清单', '10列全等、空=0、12月外=0、仅ann_202612', '溢出/11月新建->停下核对,必要时RB恢复11月'], ['P10', 'post', ['P05'], '12-08~17逐日不减少,增加逐条对账(E08线上逐日表)', '12-08~17逐日计数新旧对照表', '逐日不减少且增加逐条可对账', '逐日减少->不过,触发RB回滚评估'], ['P11', 'rollback', ['P05', 'P08', 'P10'], '回滚决策与复验:RB触发时以P01快照clobber恢复并重下全等复验,原因未明禁重试', '回滚留痕表(见TRACE_FIELDS)+重下复验比对', '未触发=记未触发;触发=恢复后重下全等', '复验不全等->保持停机,不重试dispatch']]
# 5711 FIXED_ROWS: (id, phase, deps, source_ref, item, evidence, criterion, trigger, subfields)
FIXED5711 = [['P01', 'pre', [], 'E01(5671改版)', 'dispatch前重下线上快照并重算基准(E01改版;16389为5671时点值)', '快照文件+文件hash/键集hash/全行hash(三类hash分列)+重算行数+逐日表+双源计数+schema(10列列名/顺序)+键集记录+ann_202611资产清单核查(预期不存在,11月出现即溢出)+基准16389时点参照', '快照成功且P01重算基准已记录(优先级:P01重算值>字面16389)、hash漂移已解释、ann_202611不存在', '快照失败/hash漂移未解释/ann_202611出现->NO-GO,不dispatch', ['snapshot_ref', 'file_hash', 'keyset_hash', 'fullrow_hash', 'row_count', 'daily_table_ref', 'dual_source_counts', 'schema_cols', 'ann_202611_present']], ['P02', 'pre', ['P01'], 'E11', '执行窗无并发且避开北京19:00日常窗:crawl-ann/backfill-ann均不在跑(E11)', 'crawl-ann运行状态+backfill-ann运行状态+workflow运行列表截图/日志时间戳+计划dispatch北京时间+距北京19:00日常窗分钟数(窗口时长未核实,须显式记录不得临窗)', '两workflow均不在跑且计划时刻不临北京19:00日常窗(checked_at含北京时间)', '有并发或临19:00日常窗->推迟,不dispatch', ['crawl_ann_running', 'backfill_ann_running', 'planned_at_beijing', 'minutes_to_1900_window']], ['P03', 'pre', ['P01', 'P02'], '非E:5661确切inputs(孤儿行处置:保留并标注,不得计作E覆盖)', 'dispatch inputs复核 start=2026-12-01/end=2026-12-07/date空/force=0', 'dispatch inputs逐字段记录:start=2026-12-01、end=2026-12-07、date空、force=0', '四字段与冻结值逐字一致', 'inputs不符->NO-GO,不dispatch', ['start', 'end', 'date', 'force']], ['P04', 'post', ['P03'], 'E02', 'dispatch后日志7天fetch齐全且无fail:/retry:(E02,403/429立停)', 'run日志全文+7天fetch行清单+fail:计数+retry:计数+403/429计数', '7天齐全且fail:=0、retry:=0、403/429=0', '出现fail/retry/403/429->停验收,记录,不判过', ['fetch_days', 'fail_count', 'retry_count', 'http_403_429_count']], ['P05', 'post', ['P04'], 'E10(5671改版)', 'upsert日志行数闸 N>=dispatch前线上基准(E10)', 'upsert日志N值+P01重算基准值+字面16389时点参照+N>=基准判定(优先级:P01重算基准为准,字面16389仅5671时点参照,二者不符以P01为准并解释)', 'N>=P01重算基准(16389为5671时点参照;优先级已按P01重算值判定)', 'N<P01重算基准->疑clobber,立即停后续,触发RB回滚', ['upsert_n', 'p01_baseline', 'literal_16389_ref', 'n_ge_baseline']], ['P06', 'post', ['P05'], 'E03+E04', 'notice_date逐日量级12-01~05各>=1000(E03),12-06/07按E04判', '逐日notice_date计数表(12-01~07逐日值)+12-01~05各>=1000判定+12-06周日0~数行(上限原文未核实,记录实值)+12-07>=106且量级106~189判定', '12-01~05各>=1000(E03)且12-06周日0~数行、12-07>=106且在106~189量级(E04)', '量级不达->不过,停搬运/classify', ['d1201', 'd1202', 'd1203', 'd1204', 'd1205', 'd1206', 'd1207']], ['P07', 'post', ['P05'], 'E05', '双源齐全12-01~05 em/cninfo均>0量级接近(E05)', '逐日双源计数表+em逐日值+cninfo逐日值+双源差<2%逐日量化值', '12-01~05 em>0、cninfo>0且双源差<2%', '单源缺失或双源差>=2%->不过,停后续', ['em_daily', 'cninfo_daily', 'dual_diff_pct_daily']], ['P08', 'post', ['P05'], 'E06(5671改版)', '旧键集(线上16389键,5671时点)为新键集子集且重复=0(E06)', '旧键集16389(5671时点)键集+去重键[art_code,code]定义+旧/新键集差集+重复计数+总行数+总行数>=P01重算基准(16389时点参照)判定', '键[art_code,code]下旧键集⊆新键集、重复=0、总行数>=P01重算基准', '非子集/重复>0/总行数<基准->立即停,触发RB回滚评估', ['dedup_key', 'subset_diff_count', 'dup_count', 'total_rows']], ['P09', 'post', ['P05'], 'E07+E09', 'schema10列全等/notice_date无空/无12月外(E07)+仅ann_202612发布(E09,11月出现即停);12月外=0为严于E07逐条说明的收紧,须知情确认(strictness_ack)', 'schema比对(10列列名/顺序逐列)+notice_date空计数(空=0仅限notice_date列)+ei_time/type_name空计数(正常不对称,5666实测空8303=cninfo行数,不单独判fail)+12月外计数+发布资产清单(仅ann_202612,ann_202611(11月)出现即停)+strictness_ack知情确认', '10列列名/顺序全等、notice_date空=0(仅限该列)、ei_time/type_name空不对称已记录、12月外=0(收紧知情)、仅ann_202612', '溢出/11月新建->停下核对,不恢复11月(线上无11月件,5671改判),不dispatch后续', ['schema_cols', 'notice_date_empty', 'ei_time_empty', 'type_name_empty', 'outside_dec_count', 'asset_list', 'strictness_ack']], ['P10', 'post', ['P05'], 'E08(5671改版)', '12-08~17逐日不减少,增加逐条对账(E08线上逐日表)', '12-08~17逐日计数新旧对照表+P01线上逐日基准值(5671例12-15=3318,执行时以P01重算逐日表为准)+逐日不减少判定+增加逐条对账清单', '逐日不减少且增加逐条可对账(基准=P01重算逐日表)', '逐日减少->不过,触发RB回滚评估', ['daily_old', 'daily_new', 'decrease_days', 'increase_reconciled']], ['P11', 'rollback', ['P05', 'P08', 'P10'], '非E:5666 RB清单(孤儿行处置:保留并标注,不得计作E覆盖)', '回滚决策与复验:RB触发时以P01快照clobber恢复并重下全等复验,回滚须另行批准,原因未明禁重试;11月无恢复分支(线上无11月件)', '回滚留痕表(含approver/approval_ref)+重下复验比对四字段:行数/逐日表/键集hash/全行hash+回滚须另行批准记录+原因未明禁重试确认+11月资产不存在确认(无恢复分支)', '未触发=记未触发;触发=批准齐全且恢复后复验四字段全等', '复验不全等或无批准->保持停机,不回滚、不重试dispatch', ['approver', 'approval_ref', 'reverify_rows', 'reverify_daily', 'reverify_keyset_hash', 'reverify_fullrow_hash']], ['P12', 'post', ['P09', 'P10'], 'E12(孤儿判据处置:新增逐项留痕行)', 'raw只验收、632 HOLD不解除(E12):验收通过不解除HOLD、不转classify/纸面入账', 'HOLD台账记录(632纸面0/30不变)+raw验收范围声明+未触发classify/入账确认', 'HOLD 0/30不变且无classify/纸面入账动作', '出现解除HOLD/classify/入账动作->停,记fail,不后续', ['hold_ledger_ref', 'hold_count', 'classify_action']]]
# pulled file identity: path -> (status, git_blob_sha, bytes, sha256)
PULLED = {'5691/report.md': [200, 'f4c6fa5fa8c24883c1dbb4e32b9cb2827a492511', 7515, 'dc90abf2b40bab96fcf813ea3678afa92d0a884c7566d2f179215cc9c9e22a71'], '5691/run.py': [200, '59415ce6c2ba9301cb5c006d1546e9707d39bbe3', 11174, '3b9dbc60574c3515265197f14ffb1b68fe71772e54f424a3ad5bc1f448a1a9ea'], '5691/output.txt': [200, 'd81cef357f4bbd8231a8e2f64eb6a2f33bd3491f', 5603, '4c480609d375a065b1b65edf8ca5effbbe41a3aa360399f3ccbc7c58d9161b65'], '5701/report.md': [200, '1b1f5c1a1f53bc78b5b7663897daf3b5f38c608b', 3777, 'f7072ecb96b9ecd823a4a4c19f16bf6ec0704348c9760c70cc22bac0684713ca'], '5701/run.py': [200, '6e5b8f0462d4643f43d8ed87eb94f54de8a1217e', 11839, '96d9d9fcea869f6652c5bb1c8b7bec4ef56476c1bbd5e48129e1d75fef8418c5'], '5701/output.txt': [200, '0ee636e52c45fb4d064978e8fc99ba1d4fdd2e8e', 5816, '4e4ef16f5be331c2a434ab7bf8b703f541a7d4112261a1a82eea46aadcd40316'], '5711/report.md': [200, 'ce533694c6d3396cc032062cc7a56616bb66aa30', 5555, '93337ed4ee3886c62b416d20268ee362125ae96f34445ce41c73fa08e1ad4899'], '5711/run.py': [200, 'b4d79e49563f74d47263bc5da87b689bacc71881', 25559, 'a540c03659352ecedc91d0f07e7081540483655fc563b1b727cb623655bb9297'], '5711/output.txt': [200, '4b17d9a3c47de68377211149353da03660e34f55', 9667, '5db62d72c621e4d40bd41c9c34cea7ef0d46c3b53866a4c87b981dcc1de2e4a9']}

# Per-pending disposition (manual mapping, keyword-checked below):
# (5701 verdict, mapped rows, 5711 disposition, residual?)
MAP = [
 ("PARTIAL","P01","snapshot_ref added, asset_id/updated_at still absent",True),
 ("PARTIAL","P01","F03 adds daily/dual-source/schema to P01",False),
 ("MISSING","-","F10 P01-priority substitutes判定基准, no update-then-dispatch step",True),
 ("PARTIAL","P09(post only)","P01 ann_202611 asset check added (pre)",False),
 ("PARTIAL","P02","running-state fields added, 排队 still not verbatim",True),
 ("MISSING","-","F08 P02 adds 19:00 avoidance (window length still A6-3)",False),
 ("COVERED","P03","unchanged, frozen quadruple verbatim in item",False),
 ("MISSING","-","P03 subfields still only start/end/date/force, no baseline anchor",True),
 ("MISSING","-","F07 approver/approval_ref fields, 预先 timing not stated",True),
 ("PARTIAL","P11","P01 snapshot = pre-dispatch fresh snapshot, clobber restore",False),
 ("PARTIAL","P09","changed to no-restore-branch/stop, approval path absent",True),
]
checks=[]
def chk(name,cond,detail=""):
    checks.append(cond); print(f"{'OK ' if cond else 'FAIL'} {name} {detail}")

for k,(st,sha,n,h) in PULLED.items():
    print(f"PULLED {k} status={st} blob={sha} bytes={n} sha256={h}")
items5701=[r[3] for r in ROWS5701]
all5701=" ".join(str(x) for r in ROWS5701 for x in r)
allfx=" ".join(str(x) for r in FIXED5711 for x in r)
for i,((g,p),m) in enumerate(zip(PEND,MAP),1):
    print(f"PEND{i:02d} [{g}] {p}")
    print(f"  -> 5701 {m[0]} rows={m[1]} | 5711: {m[2]} | residual={m[3]}")

chk("C01 5691 three files pulled status200 with blob/bytes/sha256",
    all(PULLED[f"5691/{f}"][0]==200 and len(PULLED[f"5691/{f}"][1])==40
        for f in ("report.md","run.py","output.txt")))
chk("C02 5691 pending ==11, split E01=4/E11=2/IN=2/RB=3",
    len(PEND)==11 and [sum(1 for g,_ in PEND if g.startswith(x))
                        for x in ("E01","E11","IN","RB")]==[4,2,2,3])
eq=sum(1 for _,p in PEND for it in items5701 if p==it)
cont=sum(1 for _,p in PEND if p in all5701)
chk("C03 verbatim equality pending vs P01-P11 item ==0/11, containment 0/11",
    eq==0 and cont==0, f"equal={eq} contained={cont}")
chk("C04 containment in 5711 FIXED_ROWS also 0/11 (not verbatim either)",
    sum(1 for _,p in PEND if p in allfx)==0)
from collections import Counter
c5701=Counter(m[0] for m in MAP)
chk("C05 5701 semantic coverage COVERED1/PARTIAL6/MISSING4",
    c5701=={"COVERED":1,"PARTIAL":6,"MISSING":4}, f"{dict(c5701)}")
chk("C06 P04-P10 post验收行无5691 pending对应(pending组仅E01/E11/IN/RB全pre)",
    [r[0] for r in ROWS5701 if r[1]=="post"]==[f"P{i:02d}" for i in range(4,11)]
    and {g.split("-")[0] for g,_ in PEND}=={"E01","E11","IN","RB"})
# keyword evidence for disposition claims
chk("C07 5711 fixes present: 19:00/ann_202611/approver/优先级:P01/无恢复分支",
    all(k in allfx for k in ("19:00","ann_202611","approver","优先级:P01","无恢复分支"))
    and "19:00" not in all5701 and "approver" not in all5701)
chk("C08 residual keywords absent in 5711 fixed: asset_id/updated_at/排队/新鲜/批准人/预先",
    all(k not in allfx for k in ("asset_id","updated_at","排队","新鲜","批准人","预先")))
p03=[r for r in FIXED5711 if r[0]=="P03"][0]
chk("C09 5711 P03 subfields still only quadruple (IN baseline anchor residual)",
    p03[-1]==["start","end","date","force"], f"{p03[-1]}")
resid=[i+1 for i,m in enumerate(MAP) if m[3]]
chk("C10 residual pending after 5711 disposition ==6 (PEND01/03/05/08/09/11)",
    resid==[1,3,5,8,9,11], f"residual={resid} disposed={11-len(resid)}")
# A6-1 clearance rule per 5726: verbatim-equal OR all mismatches disposed.
# Neither holds => A6-1 NOT cleared (existence sub-question cleared only).
a61_cleared = (eq==11) or (len(resid)==0)
chk("C11 A6-1 NOT cleared: verbatim 0/11 and residual 6>0", not a61_cleared)
chk("C12 adoption/dispatch remain NO-GO (A6 0/4 cleared by this item)",
    not a61_cleared)
# negative controls: false clearance claims must be rejected by the rule
neg=[]
neg.append(("N01 claim verbatim-equal clears", not (eq==11)))
neg.append(("N02 claim 5711 disposition complete clears", not (len(resid)==0)))
neg.append(("N03 claim existence alone clears A6-1",
            PULLED["5691/report.md"][0]==200 and not a61_cleared))
neg.append(("N04 claim P04-P10 came from 5691 pending",
            all(not any(k in p for _,p in PEND) for k in ("E02","E04","E05"))))
neg.append(("N05 claim asset_id recorded in template", "asset_id" not in allfx))
neg.append(("N06 claim IN baseline anchor in P03", "baseline" not in str(p03[-1])
            and len(p03[-1])==4))
for name,ok in neg: print(f"{'OK ' if ok else 'FAIL'} neg {name}")
chk("C13 negative controls 6/6 rejected", all(ok for _,ok in neg))
print("UNVERIFIED: A6-2 12-06上限/A6-3 19:00窗长/A6-4 线上行数仍未核实; "
      "A6-1原文存在已核实但逐字清零失败,残差6项处置未核实/未采纳")
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)} "
      f"pulled5691=3/3 pending=11 verbatim_equal=0/11 covered1_partial6_missing4 "
      f"residual_after5711=6 a61_cleared=False adoption=NO-GO dispatch=NO-GO formal_pass=0")
raise SystemExit(0 if all(checks) else 1)
