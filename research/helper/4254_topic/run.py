#!/usr/bin/env python3
"""4254 评分板<60排除纸面台账规格(formal_pass=0, 规格类, fail-closed)。

只做两件事:
1) 核查本地是否已有评分板逐日积累的结构化数据文件(有则数行, 无则0行不造数);
2) 打印写死的纸面台账规格 + 规格规范化JSON的SHA256指纹(防事后改格)。
不联网、不读行情、不跑回测、不产生买入信号。评分只作排除, 永不作买入。

背景(已核实, 见report.md来源):
- Workbuddy个股评分排行榜(无名游资涨停复盘板, sharecode=MIJLZYVWFW)
  约09:00更新、只读、不用过期版; 早场盘前版沿用前一交易日晚场冻结排名
  +盘前增量(2026-12-14核查: T=2026-12-11, 盘前增量截至08:40)。
- 421本地五维代理复刻: >=65池hold5篮子中位0.2499x、0/5, 评分不可作买入;
  分档事件净均值A>=75 +1.34% > B +0.57% > C -0.22% > D -1.29% > E -2.38%
  严格单调, <60(D+E)为负区, 排除有数据支持(代理口径, 非原榜真分)。
- 424每日Top1>=75: 事件净均-0.88%, 极值区反转, 榜首更不可买。
- 真封板/首封/炸板/封单/龙虎榜历史本地缺失, 只能逐日积累, 不得回填编造。
"""
import hashlib, json, os, re, sys
from pathlib import Path

HOME = Path.home()
# 有界搜索面(不全盘扫): 既有评分板文件实际所在位置 + helper工作区
SEARCH_ROOTS = [
    (HOME / "workspace", 1),
    (HOME / "workspace" / "helper-work", 2),
    (HOME / "workspace" / "goals" / "goal-4" / "hidden_files", 1),
    (HOME / "workspace" / "18w-work", 1),
]
NAME_HINT = re.compile(r"score[-_]?board|评分|workbuddy", re.I)
DATA_EXT = {".csv", ".tsv", ".json", ".ndjson", ".parquet"}
# 结构化逐日台账的最低字段(缺一不算台账, 只算快照/文档)
LEDGER_FIELDS = ["collect_date", "t_date", "code", "score", "is_first_board"]
# 已知非台账类别(复刻回测/预注册/单日快照), 命中只计数不计行
NON_LEDGER_HINT = re.compile(r"replication|prereg|backtest|top1|score-board-\d{8}", re.I)

SPEC = {
    "spec_id": "4254_scoreboard_lt60_exclusion_paper_ledger_v1",
    "purpose": "只排除不买入: 候选若为当日评分板首板且评分<60, 纸面剔除并记账; 评分>=60不构成任何买入理由, 榜首/高分同样不买(421/424已证伪买入用法)",
    "source": {
        "board": "Workbuddy个股评分排行榜(无名游资涨停复盘板)",
        "sharecode": "MIJLZYVWFW",
        "access": "只读打开页面, 不登录提交、不购买; 每交易日09:00后、09:25前采集一次",
        "version_fields_required": ["page_title_date", "t_date", "t_plus_1_date", "edition", "preopen_increment_asof", "ruler_version"],
    },
    "stale_rejection": [
        "页眉T日 != 最近一个已收盘交易日 -> 整日拒绝, 记stale_rejected=1, 不入台账不判定",
        "T+1日 != 当日(采集日为交易日时) -> 整日拒绝; 非交易日不采集",
        "edition/盘前增量asof缺失或asof日期 != 当日 -> 拒绝(无法证明非过期版)",
        "与上一采集日排名逐行完全相同且T日未推进 -> 判过期版拒绝, 不得当新数据重复计样本",
        "页面打不开/字段缺失 -> 当日记missing=1跳过, 不用昨日版顶替, 不事后回填",
    ],
    "daily_fields": {
        "collect_ts": "采集时间戳(Asia/Shanghai, 须在当日09:00-09:25)",
        "collect_date": "采集日= T+1日",
        "t_date": "评分对应交易日T(页眉)",
        "edition": "早场盘前版/晚场版(原文)",
        "preopen_increment_asof": "盘前增量截至时间(原文)",
        "ruler_version": "尺子版本(原文, 如v3.11-live1; 版本变更须分段, 不混判)",
        "rank": "名次(整数)",
        "code": "6位代码(字符串, 保前导零)",
        "name": "股票名称(原文, 含ST标记)",
        "score": "评分(数值, 原文精度; 缺失记空不填0)",
        "tier_label": "档位/标签原文(重点关注/观察/回避等, 不自行改档)",
        "board_count": "连板数(1板/2板..., 页面未给记空)",
        "is_first_board": "是否首板: board_count==1记1, >1记0, 未给记空(空者不入判定样本)",
        "seal_time_first": "首封时间(页面给才记, 未给记空, 禁止用日线推测回填)",
        "seal_amount": "封单额/封单比(页面给才记, 未给记空)",
        "break_board_count": "炸板次数(页面给才记, 未给记空)",
        "sector": "题材/板块标签(原文)",
        "catalyst_note": "催化/回避理由原文摘要(不改写成买入理由)",
        "is_main_board": "主板判定(600/601/603/605/000/001/002/003前缀; 科创688/创业300/301记0)",
        "is_st_name": "名称含ST记1",
        "excluded_lt60": "纸面判定: is_first_board==1且score<60记1(排除组), is_first_board==1且score>=60记0(对照组), 其余记空不入样本",
    },
    "sample_definition": {
        "universe": "当日榜单全部行先入台账(不预筛), 判定样本再过滤: 主板、非ST名称、is_first_board==1、score非空",
        "excluded_group": "score<60(D档50-59+E档<50合并, 阈值60写死, 不扫55/65救活)",
        "control_group": "同日同口径score>=60首板(只作对照, 不是买入池)",
        "outcome": "T+1开盘可买性(封死涨停/停牌记不可买并计数, 不顺延)与T+1开盘->T+5收盘净收益(扣0.5%往返, T+1可执行; 跌停/缺失顺延<=60日并计数)",
        "dedup": "(t_date, code)唯一键, 重复采集只留首次并记dup; 同股多日上榜各计一行但判定须报独立股票数",
    },
    "judgement": {
        "min_observation": "判定门槛三者全满才许判定: 采集交易日>=60日 且 排除组可买事件>=200 且 对照组可买事件>=100; 未满只报积累进度, 不下结论",
        "primary_metric": "排除组与对照组hold5净均值之差(control - excluded), 按采集日聚类; 辅报两组净均值/净中位/不可买率",
        "adopt_line": "采纳为正式排除纪律须同时: 差值>=+1.00个百分点 且 按日聚类t>=2.0 且 前后两半(按采集日中点分)差值均为正 且 排除组净均值<0",
        "reject_line": "满门槛后差值<+0.30个百分点或聚类t<1.0或任一半差值<=0 -> 否决<60排除(保留台账, 不改阈值重试; 复活须新预注册)",
        "grey_zone": "介于采纳/否决之间 -> 延长观察至120个采集日再判一次, 仍灰区按否决处理, 不无限延长",
        "no_buy_guard": "任何判定结果都不产生买入信号; 即使排除成立, >=60组也不得转为买入池(421中位0.2499x/424榜首-0.88%已证伪)",
        "version_break": "尺子版本或评分口径变更 -> 变更日前后分段计数, 判定样本只用同一大版本段, 不跨版拼接凑样本",
    },
    "fail_closed": [
        "无结构化逐日台账文件 -> 台账行数记0, 判定样本0, 不用421代理分冒充原榜真分",
        "单日页面快照(如2026-12-14核查md)只证明采集入口存在, 不计入判定样本",
        "字段缺失记空不填0/不推测; score为空行不入样本; is_first_board为空行不入样本",
        "过期版/缺采日只计数不补数; 样本量未满门槛不判定、不报方向性结论",
    ],
}

def find_candidates():
    found = []
    for root, max_depth in SEARCH_ROOTS:
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            depth = len(Path(dirpath).relative_to(root).parts) if Path(dirpath) != root else 0
            if depth >= max_depth:
                dirnames[:] = []
            for fn in filenames:
                if NAME_HINT.search(fn):
                    found.append(Path(dirpath) / fn)
    return sorted(set(found))

def ledger_rows(path):
    """结构化台账才数行: 数据扩展名 + 表头含最低字段; 否则返回None。"""
    if path.suffix.lower() not in DATA_EXT:
        return None
    if NON_LEDGER_HINT.search(path.name):
        return None
    try:
        head = path.read_bytes()[:65536].decode("utf-8", "ignore")
    except OSError:
        return None
    if not all(f in head for f in LEDGER_FIELDS):
        return None
    if path.suffix.lower() == ".parquet":
        return -1  # 字段在二进制头未核实, 不猜行数
    lines = [ln for ln in path.read_text("utf-8", "ignore").splitlines() if ln.strip()]
    return max(0, len(lines) - 1) if path.suffix.lower() in {".csv", ".tsv"} else len(lines)

def main():
    print("4254 评分板<60排除纸面台账规格核查 (formal_pass=0, 规格类)")
    print("== 本地评分板文件核查(有界搜索) ==")
    for root, d in SEARCH_ROOTS:
        print(f"search_root={root} max_depth={d} exists={root.exists()}")
    cands = find_candidates()
    print(f"scoreboard_named_files={len(cands)}")
    ledgers, snapshots, others = [], [], []
    for p in cands:
        rows = ledger_rows(p)
        rel = p.relative_to(HOME)
        if rows is not None:
            ledgers.append((p, rows)); print(f"LEDGER {rel} rows={rows}")
        elif re.search(r"score-board-\d{8}", p.name):
            snapshots.append(p); print(f"SNAPSHOT(single-day, not ledger) {rel}")
        else:
            others.append(p); print(f"OTHER(replication/prereg/doc, not ledger) {rel}")
    total_rows = sum(r for _, r in ledgers if r > 0)
    print("== 漏斗(fail-closed) ==")
    print(f"named_files={len(cands)}")
    print(f"single_day_snapshots={len(snapshots)}")
    print(f"other_docs={len(others)}")
    print(f"structured_ledger_files={len(ledgers)}")
    print(f"ledger_rows={total_rows}")
    print(f"judgement_sample_excluded_lt60=0")
    print(f"judgement_sample_control_ge60=0")
    print(f"collect_days_accumulated=0")
    print("verdict=FAIL_CLOSED_NO_LEDGER" if not ledgers else "verdict=LEDGER_PRESENT_CHECK_ROWS")
    # 421证据子串核对(只核原文存在, 不重跑回测)
    print("== 既有证据子串核对 ==")
    ev = HOME / "workspace" / "topic-scoreboard-replication.md"
    needles = ["0.2499", "+1.34%", "2.38%", "58,902", "19,927", "21,728", "0/5"]
    txt = ev.read_text("utf-8", "ignore") if ev.exists() else ""
    for n in needles:
        print(f"needle[{n}] in topic-scoreboard-replication.md: {n in txt}")
    if all(n in txt for n in needles):
        lt60 = 19927 + 21728
        print(f"proxy_first_board_total=58902 proxy_lt60_D_plus_E={lt60} proxy_lt60_share={lt60/58902:.4f}")
    print("== 写死规格 ==")
    print(json.dumps(SPEC, ensure_ascii=False, indent=1, sort_keys=True))
    canon = json.dumps(SPEC, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    print(f"spec_sha256={hashlib.sha256(canon.encode()).hexdigest()}")
    print("formal_pass=0")
    return 0

if __name__ == "__main__":
    sys.exit(main())
