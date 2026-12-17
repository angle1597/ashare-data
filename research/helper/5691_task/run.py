#!/usr/bin/env python3
"""5691: 632 pre五项可本地预核实证。5686 pre闸(G0/E01/E11/IN/RB)逐项拆:
能本地预核的实核(文件身份/魔数/字符串一致/算术/日期),须执行时核的标PENDING。
只读本地,不联网/不dispatch/不回填/不改源。"""
import datetime
import hashlib
import importlib.util
from pathlib import Path

H = Path.home()
SRC = {
    "5686_report": H/"workspace/goals/goal-4/hidden_files/helper-0727-1217/5686_task/report.md",
    "5686_output": H/"workspace/goals/goal-4/hidden_files/helper-0727-1217/5686_task/output.txt",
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
ONLINE_SHA = "350fe047a8dde96f839a2c423ee34d73205cd516cad5bd5e24b3bd127906e143"
ONLINE_KEYSET = "1571a50af478734a3d40ed21eefbc3256b94df881163bfa37676b145ab4b8bb5"
ONLINE_ROW = "7997efe399b674616b5bf7b6001f2712cbdd0b81fc53f3190234e4fdd594d5ff"
LOCAL_SHA = "96661292dd4141d62c5e00611e55503846c337d690b170933bb3212569aa873f"
BASE = 16389

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

before = {k: sha(p) for k, p in SRC.items()}
for k, p in SRC.items():
    print(f"SRC {k} exists={p.exists()} bytes={p.stat().st_size} sha256={before[k]}")
txt = {k: SRC[k].read_text(encoding="utf-8", errors="replace")
       for k in SRC if k.endswith(("_report", "_output"))}
online = SRC["5671_online_parquet"].read_bytes()
local = SRC["local_parquet"].read_bytes()

checks = []
def chk(cid, ok, detail):
    checks.append((cid, bool(ok)))
    print(f"{cid} {'OK' if ok else 'FAIL'} {detail}")

# ---------- G0 判据版本: 本地可全核 ----------
pre_gates = [l for l in txt["5686_output"].splitlines()
             if l.startswith("GATE ") and ("phase=pre " in l or "phase=pre+during" in l)]
chk("G0-1", len(pre_gates) == 5 and all(g in "\n".join(pre_gates)
    for g in ("G0-判据版本", "E01-快照", "E11-并发/时机", "IN-inputs录入", "RB-回滚就绪")),
    f"5686 pre闸恰5项(G0/E01/E11/IN/RB), 实得{len(pre_gates)}")
chk("G0-2", "old_residual_hits=0" in txt["5681_output"] and "passed=18/18" in txt["5681_output"],
    "5681机检: 改版后E01-E12旧基准判据残留=0, 自洽18/18")
chk("G0-3", "passed=21/21" in txt["5676_output"]
    and "executed=False dispatch=False backfill=False" in txt["5676_output"],
    "5676改版干跑21/21且未执行/未dispatch/未回填")
chk("G0-4", "E10 upsert日志最终行数≥16,643" in txt["5661_report"]
    and "旧判据禁用" in txt["5686_report"],
    "5661原表确含旧闸≥16,643, 5686明示原表旧判据禁用(禁用理由本地成立)")
chk("G0-5", ONLINE_KEYSET in txt["5671_report"] and ONLINE_KEYSET in txt["5676_report"]
    and "N>=16389" in txt["5676_output"] and "总行数>=16389" in txt["5676_output"],
    "现行基准三处同值: E06/E10下限=16389, 键集hash在5671/5676逐字一致")

# ---------- E01 快照: 身份/结构可本地核, 新鲜度须执行时核 ----------
chk("E01-1", before["5671_online_parquet"] == ONLINE_SHA and len(online) == 524200
    and ONLINE_SHA in txt["5671_report"],
    "5671线上快照件身份未漂移: 524200B, 文件sha=5671记录的线上digest")
footer_len = int.from_bytes(online[-8:-4], "little")
chk("E01-2", online[:4] == b"PAR1" and online[-4:] == b"PAR1" and 0 < footer_len < len(online) - 8,
    f"快照件parquet结构魔数PAR1头尾齐, footer_len={footer_len}(仅结构核, 非内容重读)")
chk("E01-3", "id 888739684" in txt["5671_report"] and "2026-12-16T04:58:07Z" in txt["5671_report"]
    and "Release id 477163625" in txt["5671_report"],
    "时点元数据留档齐: release_id/asset_id/updated_at均在5671文(时点值, 执行时须换新)")
chk("E01-4", 16643 - 254 == BASE and 8210 + 8179 == BASE and 8340 + 8303 == 16643,
    "算术闭合: 16643-254=16389, 线上双源8210+8179=16389, 本地8340+8303=16643")
chk("E01-5", "art_code/code/name/title/type_name/type_code/notice_date/display_time/ei_time/source"
    in txt["5661_report"] and "10 列列名/顺序与本地全等" in txt["5671_report"],
    "schema期望10列列名/顺序在5661定版, 5671实核线上与本地全等(时点)")
engines = {m: bool(importlib.util.find_spec(m)) for m in ("pyarrow", "fastparquet", "duckdb", "polars")}
chk("E01-6", not any(engines.values()),
    f"本机parquet引擎全缺{engines}: 快照内容(行数/逐日/键集)本地不可重读, 只能SHA+魔数身份核, 内容口径沿5671实核=未核实(本地)")

# ---------- E11 并发/时机: 规则可本地核, 在跑状态须执行时核 ----------
chk("E11-1", "UTC11:00周一至五=北京19:00" in txt["5661_report"],
    "日常窗定版: crawl-ann schedule UTC11:00周一至五=北京19:00(5661)")
chk("E11-2", "concurrency组crawl-ann、cancel-in-progress=false" in txt["5661_report"]
    and "**无concurrency组**" in txt["5661_report"],
    "并发结构定版: crawl-ann有concurrency组不取消, backfill-ann无组可竞态同一资产")
chk("E11-3", "E11 执行窗无backfill-ann/日常crawl-ann并发" in txt["5661_report"]
    and "避开北京 19:00 日常窗" in txt["5686_report"],
    "E11判据文本5661/5686一致: 无并发+避19:00日常窗")
chk("E11-4", "timeout120" in txt["5661_report"] and "contents:write" in txt["5661_report"],
    "载体约束在文: timeout120/contents:write(执行窗占用上限与权限面本地可核)")

# ---------- IN inputs: 定版值可本地核, 实际录入须执行时核 ----------
chk("IN-1", "**不用**backfill-ann.yml" in txt["5661_report"]
    and "仅`years`" in txt["5661_report"] and "`crawl-ann.yml` workflow_dispatch" in txt["5661_report"],
    "载体定版: crawl-ann workflow_dispatch, 禁backfill-ann(仅years整年, 无窄窗)")
tuple_ok = all(s in txt["5661_report"] for s in
               ("`start=2026-12-01`", "`end=2026-12-07`", "`date=''`", "`force='0'`"))
chk("IN-2", tuple_ok and "start=2026-12-01/end=2026-12-07/date=''/force='0'" in txt["5676_report"]
    and "start=2026-12-01/end=2026-12-07/date=''/force='0'" in txt["5666_report"],
    "inputs四元组start/end/date/force在5661/5666/5676三文逐字一致")
chk("IN-3", "env `START=2026-12-01 END=2026-12-07`" in txt["5661_report"]
    and "回填时date/force被忽略" in txt["5661_report"],
    "env映射START/END对齐; date/force回填分支被忽略但仍须按定版录入留痕")
days = [datetime.date(2026, 12, 1) + datetime.timedelta(days=i) for i in range(7)]
chk("IN-4", days[0].isoformat() == "2026-12-01" and days[-1].isoformat() == "2026-12-07"
    and [d.strftime("%a") for d in days] == ["Tue", "Wed", "Thu", "Fri", "Sat", "Sun", "Mon"],
    "窗长闭区间7自然日: 12-01周二~12-07周一(含周末两日, 与E04周末/周一判据对齐)")
chk("IN-5", "记录中增记基准行数16389+keyset" in txt["5676_output"],
    "录入记录锚定版: inputs外增记基准行数+键集hash供回滚定位(5676 R06)")

# ---------- RB 回滚就绪: 程序/禁令可本地核, 批准与新鲜源须执行时核 ----------
chk("RB-1", "回滚唯一源是 E01 快照件" in txt["5666_report"]
    and "回滚源=dispatch 前线上快照件（唯一）" in txt["5686_report"],
    "回滚源唯一性5666/5686一致: dispatch前线上快照件")
chk("RB-2", before["local_parquet"] == LOCAL_SHA and len(local) == 532819
    and local[:4] == b"PAR1" and "本地16643副本禁止作回滚源" in txt["5676_output"],
    "本地16643副本身份未漂移(532819B/PAR1)且明文禁止作回滚源, 与线上件sha/字节均异不可混用")
chk("RB-3", "须另行批准" in txt["5666_report"] and "`upload --clobber` 须批准" in txt["5686_report"],
    "回滚动作须批准: 5666/5686均明示, 本地无批准记录=批准路径未核实")
chk("RB-4", ONLINE_ROW in txt["5671_report"] and "rowcontent7997efe3..d5ff" in txt["5676_output"]
    and "keyset1571a50a..b8bb5" in txt["5676_output"],
    "回滚复验期望三hash(文件/键集/全行)定版在文, 不得拿本地hash当期望")
chk("RB-5", "新建资产处置未核实" in txt["5676_report"] and "不得以本地15914行冒充" in txt["5676_output"],
    "ann_202611: 线上时点无此资产/无快照可恢复, 新建处置未核实另行批准, 本地15914行禁冒充")
chk("RB-6", "回滚后禁直接重试" in txt["5686_output"] and "fetch_asset" in txt["5686_output"],
    "回滚后程序定版: 禁直接重试, 先查fetch_asset下载失败因")

# ---------- 逐项状态与 pending 清单(不得预判过) ----------
ITEMS = [
    ("G0-判据版本", "GO(本地全核)", 5, []),
    ("E01-快照", "NO-GO(pending刷新)", 6, [
        "dispatch前重下线上ann_202612并记新asset_id/updated_at",
        "重算行数/逐日/双源/schema/键集hash(本机无parquet引擎, 须在有引擎环境或沿5671法)",
        "基准若已变先更新E06/E08/E10基准再dispatch",
        "资产表重核(ann_202611是否已出现)"]),
    ("E11-并发/时机", "PENDING", 4, [
        "执行窗查backfill-ann/日常crawl-ann在跑与排队状态",
        "实际执行时刻避开北京19:00日常窗"]),
    ("IN-inputs录入", "PENDING", 5, [
        "UI实际录入四元组逐字复核",
        "录入时记录新鲜基准行数+键集hash(非5671时点值)"]),
    ("RB-回滚就绪", "PENDING", 6, [
        "回滚批准路径/批准人预先明确(本地无批准记录)",
        "以dispatch前新鲜线上快照件为实际回滚源(5671件仅时点记录)",
        "ann_202611若新建的处置批准"]),
]
print("== pre五项状态 ==")
n_pend = 0
for name, status, n_local, pend in ITEMS:
    n_pend += len(pend)
    print(f"ITEM {name} status={status} local_checks={n_local} pending={len(pend)}")
    for p in pend:
        print(f"PENDING {name} | {p}")
n_ok = sum(ok for _, ok in checks)
print(f"FUNNEL pre_items=5 local_checks={n_ok}/{len(checks)} pending_subitems={n_pend} "
      f"GO=1 NO_GO_now=1 PENDING_items=3")
print("VERDICT immediate_dispatch=NO-GO; 本地预核只证判据/定版值/时点件身份就绪, "
      "不证线上当前状态/无并发/已录入/已批准; pre五项执行时全核过后才conditional GO")
print("UNVERIFIED 线上资产当前状态/当前workflow在跑情况/实际inputs录入/回滚批准路径/"
      "快照内容本地重读(无parquet引擎)/254键逐行成因/ann_202611处置")
after = {k: sha(p) for k, p in SRC.items()}
print(f"source_sha_unchanged={before == after}")
print("executed=False dispatch=False backfill=False")
print("paper=0/30 HOLD=maintained formal_pass=0")
assert all(ok for _, ok in checks), "local checks failed"
assert before == after
