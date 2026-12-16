#!/usr/bin/env python3
"""5686: 632 dispatch前最终闸门清单机检。只读本地前置件,不dispatch/不回填/不联网/不改源。
能本地核的实核(SHA/字符串/算术/文件身份),须执行时核的标PENDING,不冒充GO。
"""
import hashlib
from pathlib import Path

H = Path.home()
SRC = {
    "5681_report": H/"workspace/goals/goal-4/hidden_files/helper-0727-1217/5681_task/report.md",
    "5681_output": H/"workspace/goals/goal-4/hidden_files/helper-0727-1217/5681_task/output.txt",
    "5676_report": H/"workspace/goals/goal-4/hidden_files/helper-0717-1217/5676_task/report.md",
    "5676_output": H/"workspace/goals/goal-4/hidden_files/helper-0717-1217/5676_task/output.txt",
    "5661_report": H/"workspace/5661_task/report.md",
    "5666_report": H/"workspace/5666_task/report.md",
    "5671_report": H/"workspace/5671_task/report.md",
    "5671_online_parquet": H/"workspace/5671_task/online_ann_202612.parquet",
    "local_parquet": H/"workspace/.crawl-tmp/run/ann/data/ann_202612.parquet",
}
ONLINE_FILE_SHA = "350fe047a8dde96f839a2c423ee34d73205cd516cad5bd5e24b3bd127906e143"
ONLINE_KEYSET = "1571a50af478734a3d40ed21eefbc3256b94df881163bfa37676b145ab4b8bb5"
LOCAL_FILE_SHA = "96661292dd4141d62c5e00611e55503846c337d690b170933bb3212569aa873f"
BASE_ROWS = 16389

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

before = {k: sha(p) for k, p in SRC.items()}
for k, p in SRC.items():
    print(f"SRC {k} exists={p.exists()} bytes={p.stat().st_size} sha256={before[k]}")
txt = {k: SRC[k].read_text(encoding="utf-8", errors="replace")
       for k in SRC if k.endswith(("_report", "_output"))}

checks = []
def chk(cid, ok, detail):
    checks.append((cid, bool(ok)))
    print(f"{cid} {'OK' if ok else 'FAIL'} {detail}")

# --- 本地可核: 判据版本与机检结论 ---
chk("A01", "old_residual_hits=0" in txt["5681_output"] and "passed=18/18" in txt["5681_output"],
    "5681机检: 改版后E01-E12旧基准判据残留=0, 自洽18/18")
chk("A02", "passed=21/21" in txt["5676_output"] and "executed=False dispatch=False backfill=False" in txt["5676_output"],
    "5676改版干跑21/21且未执行/未dispatch/未回填")
chk("A03", all(f"E{i:02d}" in txt["5681_output"] for i in range(1, 13)),
    "E01-E12十二项在5681全表中齐全")
chk("A04", ONLINE_KEYSET in txt["5676_report"] and ONLINE_KEYSET in txt["5671_report"],
    "线上键集hash在5676/5671逐字一致")
chk("A05", before["5671_online_parquet"] == ONLINE_FILE_SHA and SRC["5671_online_parquet"].stat().st_size == 524200,
    "5671线上快照件本地仍在, 文件sha=线上digest(时点件身份未漂移; 内容未重读, 本机无parquet引擎)")
chk("A06", before["local_parquet"] == LOCAL_FILE_SHA and SRC["local_parquet"].stat().st_size == 532819,
    "本地16643副本身份未漂移(仅差异参照, 禁作快照/回滚源)")
chk("A07", 16643 - 254 == BASE_ROWS and 8210 + 8179 == BASE_ROWS,
    "算术闭合: 16643-254=16389, em8210+cninfo8179=16389")
chk("A08", "start=2026-12-01" in txt["5661_report"] and "end=2026-12-07" in txt["5661_report"]
    and "crawl-ann" in txt["5661_report"],
    "dispatch载体/inputs已定版: crawl-ann start=2026-12-01 end=2026-12-07 date空 force=0(5661)")
chk("A09", "ann_202611" in txt["5671_report"] and "资产共 1 个" in txt["5671_report"],
    "5671时点线上无ann_202611(资产共1个); 执行时须重核资产表")
chk("A10", all("formal_pass=0" in txt[k] for k in ("5681_report", "5676_report", "5661_report", "5666_report", "5671_report")),
    "五件前置formal_pass=0齐全, 无过线宣称")

# --- 闸门表: GO=本地已核可放行 / PENDING=须执行时核(现在不算过) / NO-GO=当前阻断立即dispatch ---
GATES = [
    # id, phase, status_now, criterion, fail_action
    ("G0-判据版本", "pre", "GO", "以5676改版E01-E12为准(基准16389);5661/5666原表旧判据禁用", "用原表=误判, 停"),
    ("E01-快照", "pre", "NO-GO(pending刷新)", "dispatch前重下线上ann_202612, 重算行数/逐日/双源/schema/键集hash, 只读留档记asset_id/updated_at; 基准若变先更新E06/E08/E10再dispatch", "无新鲜快照不dispatch"),
    ("E11-并发/时机", "pre+during", "PENDING", "执行窗无backfill-ann/日常crawl-ann在跑; 避开北京19:00日常窗", "有并发则等, 不抢跑"),
    ("IN-inputs录入", "pre", "PENDING", "crawl-ann(非backfill-ann) start=2026-12-01 end=2026-12-07 date='' force='0', 录入后逐字复核并记录基准行数+键集hash", "录入不符不dispatch"),
    ("RB-回滚就绪", "pre", "PENDING", "回滚源=dispatch前线上快照件(唯一); upload --clobber须批准, 批准路径预先明确; 本地16643副本禁用; ann_202611新建处置未核实/另行批准", "批准路径不明不dispatch"),
    ("E02-日志", "post", "PENDING", "7天逐日fetch计数齐全且无fail:/retry:行; 403/429立停记录", "有fail/retry=不判过, 查是否已publish"),
    ("E03-逐日量", "post", "PENDING", "12-01~05逐日各>=1000行", "不足=回填不完整, 不进下游"),
    ("E04-周末/周一", "post", "PENDING", "12-06允许0~数行; 12-07最终>=106(恰106且fetch计数亦小记未证漏抓)", "12-07<106=不过"),
    ("E05-双源", "post", "PENDING", "12-01~05每日em与cninfo均>0且量级接近(量级接近无数值阈, 执行时人工判读并记录, 不得机检冒充)", "单源缺失=不过"),
    ("E06-子集", "post", "PENDING", "总行数>=基准(时点16389)且旧键集(线上16389键)为新键集子集, [art_code,code]重复=0; 254键缺席PASS", "任一线上键丢失=回滚触发"),
    ("E07-schema", "post", "PENDING", "10列列名/顺序全等; notice_date无空/无2026-12外日期(溢出逐条说明); ei_time/type_name空为源口径非丢失", "schema不符=不过"),
    ("E08-逐日对照", "post", "PENDING", "12-08~17逐日与线上表一致(12-15=3318/12-16=1952/12-17=0, 基准刷新则换新表); 减少不过, 增加逐条对账", "减少=回滚触发"),
    ("E09-11月", "post", "PENDING", "发布日志只出现ann_202612; 出现ann_202611=em溢出新建, 立停核对", "停; 不自动删/不自动处置"),
    ("E10-行数闸", "post", "PENDING", "upsert日志N>=基准继续; N<基准疑clobber立停(16389<=N<16643不判clobber)", "N<基准=回滚触发"),
    ("E12-范围/HOLD", "post", "GO(边界)", "只验收raw; 搬运/classify/纸面append不在本步; 632 HOLD 0/30不因本步解除(PIT isST/amount另判)", "越界操作禁止"),
]
print("== gate table (status_now) ==")
for gid, phase, status, crit, fail in GATES:
    print(f"GATE {gid} phase={phase} status={status} | {crit} | FAIL->{fail}")
n_go = sum(1 for g in GATES if g[2].startswith("GO"))
n_pend = sum(1 for g in GATES if g[2].startswith("PENDING"))
n_nogo = sum(1 for g in GATES if g[2].startswith("NO-GO"))
print(f"FUNNEL gates={len(GATES)} GO={n_go} PENDING={n_pend} NO_GO_now={n_nogo} local_checks={sum(ok for _, ok in checks)}/{len(checks)}")
print("VERDICT immediate_dispatch=NO-GO (E01快照须刷新+E11/inputs/RB批准路径须执行时核); criteria_readiness=GO; conditional_GO=phase_pre全核过后")
print("EXEC_ORDER 1重下快照重算留档->2基准变则先改E06/E08/E10->3查并发/避19:00->4录inputs逐字复核->5确认回滚批准路径->6 dispatch crawl-ann->7先看E10行数闸->8 E02日志->9下载新资产重算E03-E08->10 E09资产表->11全过才算raw补数成功(E12 HOLD不变)")
print("ROLLBACK_TRIGGERS T1 E10 N<基准 T2 E06旧键集非子集 T3 E08逐日减少 (三者任一: 立停下游+评估回滚) T4 E09 ann_202611出现(只停不自动处置) T5 E02 fail/retry或403/429(停记; 若已部分publish且T1-T3任一成立则回滚) T6 E03/E05不完整(不进下游; 无旧键丢失不回滚, 查因后另行决定是否重跑)")
print("ROLLBACK_PROC 须批准->以dispatch前线上快照件同名upload --clobber->重下复验行数/逐日/键集/全行hash与快照全等才算恢复->记录事件; 回滚后禁直接重试, 先查fetch_asset失败因")
print("UNVERIFIED 线上资产当前状态(5671后是否被日常更新)/当前workflow在跑情况/254键逐行成因/回填实际产出/ann_202611处置/快照内容重读(本机无parquet引擎, 仅文件sha身份核)")
after = {k: sha(p) for k, p in SRC.items()}
print(f"source_sha_unchanged={before == after}")
print("executed=False dispatch=False backfill=False")
print("paper=0/30 HOLD=maintained formal_pass=0")
assert all(ok for _, ok in checks), "local checks failed"
assert before == after
