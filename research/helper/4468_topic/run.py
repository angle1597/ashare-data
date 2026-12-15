#!/usr/bin/env python3
"""4468 评分板<60台账12-16首采执行(续4463, formal_pass=0, fail-closed)。

按4254规格: 每交易日09:00-09:25(Asia/Shanghai)只读采集Workbuddy评分板全榜,
过期版整日拒绝、无可核实数据fail-closed标0行, 不补采、不用过期版顶替。
目标首采日=2026-12-16; 本脚本不打开浏览器、不联网、不采集页面, 只做可核实的事:
1) 核对当前Asia/Shanghai时刻相对2026-12-16 09:00-09:25采集窗的位置
   (窗未到/窗外 collection_attempted=0, 不提前采、不补采);
2) 复用4254/4263/4268/4273/4278/4283/4330/4336/4341/4346/4351/4356/4361/4366/4376/4428/4433/4443/4458/4463有界搜索口径复核本地结构化台账/采集文件是否仍为0
   (有则数行, 无则0行不造数、不回填)。
窗内重跑本脚本也不会采集(采集须由窗内只读打开页面的执行者按4254字段入账),
只会报告 in_collect_window=1、collection_attempted=0, 不冒充已采集。
"""
import os, re, sys
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

HOME = Path.home()
TZ = ZoneInfo("Asia/Shanghai")
TARGET_DATE = date(2026, 12, 16)
WINDOW_START = time(9, 0)
WINDOW_END = time(9, 25)  # 4254: 09:00后、09:25前; collect_ts须在09:00-09:25
SPEC_SHA256_4254 = "daec4715d638a7573fd1d8749f137bb747ab00f1ccadc58c2ce8ced940295823"

# 有界搜索面: 与4254/4263/4268/4273/4278/4283/4330/4336/4341/4346/4351/4356/4361/4366/4376/4428/4433/4443/4458/4463 run.py完全一致(适配复用, 不扩大口径)
SEARCH_ROOTS = [
    (HOME / "workspace", 1),
    (HOME / "workspace" / "helper-work", 2),
    (HOME / "workspace" / "goals" / "goal-4" / "hidden_files", 1),
    (HOME / "workspace" / "18w-work", 1),
]
NAME_HINT = re.compile(r"score[-_]?board|评分|workbuddy", re.I)
DATA_EXT = {".csv", ".tsv", ".json", ".ndjson", ".parquet"}
LEDGER_FIELDS = ["collect_date", "t_date", "code", "score", "is_first_board"]
NON_LEDGER_HINT = re.compile(r"replication|prereg|backtest|top1|score-board-\d{8}", re.I)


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
    """结构化台账才数行: 数据扩展名 + 表头含最低字段; 否则返回None(同4254/4263/4268/4273/4278/4283/4330/4336/4341/4346/4351/4356/4361/4366/4376/4428/4433/4443/4458/4463)。"""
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
    now = datetime.now(TZ)
    today = now.date()
    in_window = (today == TARGET_DATE and WINDOW_START <= now.time() < WINDOW_END)
    target_window_open = datetime.combine(TARGET_DATE, WINDOW_START, tzinfo=TZ)
    print("4468 评分板<60台账12-16首采执行核查 (续4463, formal_pass=0, fail-closed)")
    print("== 采集窗核对(4254规格: 每交易日09:00-09:25 Asia/Shanghai只读采集全榜; 目标首采日2026-12-16) ==")
    print(f"now_cst={now.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    print(f"today_cst={today.isoformat()} weekday={now.strftime('%A')}")
    print(f"target_collect_date={TARGET_DATE.isoformat()} weekday={TARGET_DATE.strftime('%A')}")
    print("collect_window=09:00-09:25 Asia/Shanghai")
    print(f"target_window_open_cst={target_window_open.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    print(f"in_collect_window={1 if in_window else 0}")
    # 本脚本永不打开浏览器采集; 窗未到不提前采, 窗外不得补采/不得用过期版顶替
    print("browser_opened=0")
    print("collection_attempted=0")
    print("backfill_attempted=0")
    print("stale_substitution_attempted=0")
    print("stale_check_performed=0")  # 未打开页面, 不对榜单新旧下判定
    if in_window:
        status = "IN_WINDOW_BUT_SCRIPT_DOES_NOT_COLLECT"
    elif now < target_window_open:
        status = "TARGET_WINDOW_NOT_YET_OPEN_NO_EARLY_COLLECT"
    elif today == TARGET_DATE and now.time() >= WINDOW_END:
        status = "WINDOW_MISSED_NO_BACKFILL"
    else:
        status = "TARGET_WINDOW_PASSED_NO_BACKFILL"
    print(f"collection_status={status}")
    # 4254规格指纹 + 4463前任交付核对(防规格被改后仍按旧口径执行)
    out4254 = HOME / "workspace" / "helper-work" / "4254_topic" / "output.txt"
    txt4254 = out4254.read_text("utf-8", "ignore") if out4254.exists() else ""
    print(f"spec_4254_output_exists={1 if out4254.exists() else 0}")
    print(f"spec_sha256_4254={SPEC_SHA256_4254}")
    print(f"spec_sha256_in_4254_output={1 if SPEC_SHA256_4254 in txt4254 else 0}")
    dir4376 = HOME / "workspace" / "helper-work" / "4376_topic"
    print(f"prev_4376_report_exists={1 if (dir4376 / 'report.md').exists() else 0}")
    print(f"prev_4376_output_exists={1 if (dir4376 / 'output.txt').exists() else 0}")
    dir4428 = HOME / "workspace" / "goals" / "goal-4" / "hidden_files" / "helper-1747" / "4428_topic"
    print(f"prev_4428_report_exists={1 if (dir4428 / 'report.md').exists() else 0}")
    print(f"prev_4428_output_exists={1 if (dir4428 / 'output.txt').exists() else 0}")
    dir4433 = HOME / "workspace" / "goals" / "goal-4" / "hidden_files" / "helper-1757" / "4433_topic"
    print(f"prev_4433_report_exists={1 if (dir4433 / 'report.md').exists() else 0}")
    print(f"prev_4433_output_exists={1 if (dir4433 / 'output.txt').exists() else 0}")
    dir4438 = HOME / "workspace" / "goals" / "goal-4" / "hidden_files" / "helper-20261215-1807" / "4438_topic"
    print(f"prev_4438_report_exists={1 if (dir4438 / 'report.md').exists() else 0}")
    print(f"prev_4438_output_exists={1 if (dir4438 / 'output.txt').exists() else 0}")
    dir4443 = HOME / "workspace" / "goals" / "goal-4" / "hidden_files" / "helper-1817-1215" / "4443_topic"
    print(f"prev_4443_report_exists={1 if (dir4443 / 'report.md').exists() else 0}")
    print(f"prev_4443_output_exists={1 if (dir4443 / 'output.txt').exists() else 0}")
    dir4458 = HOME / "workspace" / "goals" / "goal-4" / "hidden_files" / "helper-1847" / "4458_topic"
    print(f"prev_4458_report_exists={1 if (dir4458 / 'report.md').exists() else 0}")
    print(f"prev_4458_output_exists={1 if (dir4458 / 'output.txt').exists() else 0}")
    dir4463 = HOME / "workspace" / "goals" / "goal-4" / "hidden_files" / "helper-1857" / "4463_topic"
    print(f"prev_4463_report_exists={1 if (dir4463 / 'report.md').exists() else 0}")
    print(f"prev_4463_output_exists={1 if (dir4463 / 'output.txt').exists() else 0}")

    print("== 本地结构化台账/采集文件复核(4254/4263/4268/4273/4278/4283/4330/4336/4341/4346/4351/4356/4361/4366/4376/4428/4433/4443/4458/4463有界搜索口径) ==")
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

    print("== 漏斗(fail-closed, 0行不造数不回填) ==")
    print(f"named_files={len(cands)}")
    print(f"single_day_snapshots={len(snapshots)}")
    print(f"other_docs={len(others)}")
    print(f"structured_ledger_files={len(ledgers)}")
    print(f"ledger_rows={total_rows}")
    print("rows_collected_today=0")
    print("rows_collected_target_day=0")
    print("collect_days=0" if not ledgers else "collect_days=UNVERIFIED_LEDGER_PRESENT")
    print("collect_days_accumulated=0" if not ledgers else "collect_days_accumulated=UNVERIFIED_LEDGER_PRESENT")
    print("judgement_sample_excluded_lt60=0")
    print("judgement_sample_control_ge60=0")
    if not ledgers and status == "TARGET_WINDOW_NOT_YET_OPEN_NO_EARLY_COLLECT":
        print("verdict=FAIL_CLOSED_TARGET_WINDOW_NOT_YET_OPEN_ZERO_ROWS")
    elif not ledgers and not in_window:
        print("verdict=FAIL_CLOSED_WINDOW_MISSED_ZERO_ROWS")
    elif not ledgers:
        print("verdict=FAIL_CLOSED_NO_LEDGER_ZERO_ROWS")
    else:
        print("verdict=LEDGER_PRESENT_CHECK_ROWS")

    print("== 2026-12-16首采窗执行条件(4254规格, 全部满足才入账) ==")
    print(f"next_calendar_day={TARGET_DATE.isoformat()} weekday={TARGET_DATE.strftime('%A')}")
    print("next_collect_window=09:00-09:25 Asia/Shanghai, 仅当次日为交易日才采集(交易日历未核实, 须窗前核对)")
    print("cond_source=Workbuddy个股评分排行榜(无名游资涨停复盘板, sharecode=MIJLZYVWFW)只读打开, 不登录提交、不购买, 全榜先入账不预筛")
    print("cond_version_fields=page_title_date/t_date/t_plus_1_date/edition/preopen_increment_asof/ruler_version必填齐全")
    print("cond_stale_reject_any=页眉T日!=最近一个已收盘交易日 或 T+1日!=采集日 或 edition/盘前增量asof缺失或asof日期!=采集日 或 与上一采集日排名逐行完全相同且T日未推进 -> 整日拒绝记stale_rejected=1, 0行入账")
    print("cond_missing=页面打不开/字段缺失当日记missing=1跳过, 不用昨日版顶替、不事后回填")
    print("cond_fields=按4254 daily_fields逐行入账(collect_ts须在窗内, code保前导零, score缺失记空不填0, is_first_board未给记空, seal/break字段页面给才记禁止日线推测回填)")
    print("cond_first_ledger=首采成功日才按4254表头建逐日追加csv台账; 窗未到不预建空台账冒充积累")
    print("cond_judgement_gate=采集交易日>=60且排除组可买>=200且对照组可买>=100才许判定; 未满只报积累进度, <60只排除永不买入")
    print("formal_pass=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
