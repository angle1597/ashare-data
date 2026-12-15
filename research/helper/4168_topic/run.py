#!/usr/bin/env python3
"""4168 premLT20 排雷纸面验证台账: 生成台账模板CSV + 合成干跑校验.

背景(已核实, 引4126/4131/4144): prem=cap_yuan/公告日含前最近收盘-1 <0.20 的回购事件
H20超额-0.0101周t=-1.0012、H60超额-0.0254周t=-3.0297(4126); 剔2024公告后仍负
(H20-0.0124/t=-1.7148, H60-0.0265/t=-2.9992, 4131); 小市值误杀代价高但不改规格(4144).
只排除、非买入信号, 补集premGE20不作买入/加分, formal_pass=0.

本脚本只做两件事:
1) 写 ledger_template.csv (仅表头, 真实台账公告日>=2026-12-16起记, 当前真实行数=0);
2) 合成3行干跑校验标记/边界/缺失fail-closed/到期日计算, 干跑行不写入模板CSV.
到期日干跑用"周一至周五"合成日历演示偏移计数, 不是真实交易日历;
真实入账必须用已核实交易日历, 日历未核实则到期日留空(fail-closed), 不得用工作日冒充.
口径冻结沿4121/4126/4131, 见report.md. 无外部数据依赖, 确定性.
复跑: cd 4168_topic && python3 run.py > output.txt
"""
import csv
import datetime
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER_START = datetime.date(2026, 12, 16)  # 纸面验证新样本起点(4126预注册)
PREM_THRESHOLD = 0.20  # 4066既有值, 冻结不扫; 严格小于才标记
COST = 0.005  # 0.5%往返成本, 判据口径; 0.25%/1%仅敏感性

# 台账字段(顺序即CSV列序). 分组: 事件入账 / 资格漏斗 / 入场 / H20 / H60 / 审计.
FIELDS = [
    # 事件入账
    "event_id",            # 唯一键: announce_date+code+art_code 派生, 入账时生成, 不复用
    "announce_date",       # 公告日 YYYY-MM-DD, 须>=2026-12-16
    "code",                # 6位代码(主板前缀600/601/603/605/000/001/002/003)
    "art_code",            # 公告原文编号(同code同日去重排序键, 沿4131)
    "title_group",         # 须=keep(4121七格标准方案/报告书子集), 否则不入判定样本
    "cap_yuan",            # 回购价格上限(元), 双字段之一, 缺失=fail-closed
    "amt_high_wan",        # 回购金额上限(万元), 双字段之一, 缺失=fail-closed
    "amt_low_wan",         # 回购金额下限(万元), 源有则记, 缺失不阻断(4121未要求)
    "ref_close",           # 公告日含前最近收盘(前复权填充口径沿4131 Cf[ai])
    "ref_close_date",      # ref_close对应交易日, 须<=announce_date
    "premium",             # cap_yuan/ref_close-1, 公告时可知, 入账时算死不事后改
    "prem_lt20_flag",      # 1=premium<0.20(排雷标记) 0=premium>=0.20 NA=不可算
    "hard_anomaly",        # 1=解析硬异常, 剔除(沿4131)
    # 资格漏斗(每步留痕, 不合格也入账记原因, 但不进判定样本)
    "dedup_status",        # keep_first / dup_same_code_day(同code同日只留art_code首篇)
    "entry_date",          # 公告日后首交易日(T+1), 真实交易日历
    "entry_eligible",      # 入场日: 主板/上市>=120日/PIT isST<0.5/价>=3/当日有成交
    "entry_sealed_lu",     # 入场日封涨停(沿4131 luS近似)则跳过
    "entry_close",         # 入场日收盘
    "entry_week",          # 入场日ISO年-周(weekly_t分组键)
    "entry_mktcap_yuan",   # 入场市值, 仅描述审计(4144), 不作豁免/不改规格, 缺失记未核实不阻断
    "exclude_reason",      # 空=进跟踪; 否则写明漏斗淘汰步, 该行不进判定n
    # H20 跟踪
    "h20_due_date",        # entry_date后第20个交易日(不含入场日), 真实日历
    "h20_exit_date",       # 实际离场日: due日起首个有成交且未封跌停日, 顺延留痕
    "h20_exit_close",      # 离场收盘(收益用累计收益口径沿4131 P, 见report)
    "h20_stock_ret",       # 个股入场收盘->离场收盘收益
    "h20_ctrl_ret",        # 同期主板elig等权同窗收益(入场收盘->离场收盘)
    "h20_excess",          # h20_stock_ret-0.005-h20_ctrl_ret
    "h20_status",          # pending/complete/delayed_exit/incomplete_beyond_data/excluded
    # H60 跟踪(同H20)
    "h60_due_date", "h60_exit_date", "h60_exit_close",
    "h60_stock_ret", "h60_ctrl_ret", "h60_excess", "h60_status",
    # 审计
    "source_ref",          # 公告原文链接/编号与行情源, 可回溯
    "recorded_at",         # 入账时间戳(证明公告后、入场前已标记, 防事后挑样本)
    "notes",               # 未核实项/顺延原因等, 不写持仓/令牌/邮件
]


def prem_flag(cap_yuan, ref_close):
    """返回 (premium, flag). 缺失/非正 => (None, 'NA') fail-closed, 不插补不猜测.
    用Decimal精确比较: 浮点12/10-1=0.19999...会把恰=20%误标LT20, 价格为十进制元必须避开."""
    if cap_yuan is None or ref_close is None or cap_yuan <= 0 or ref_close <= 0:
        return None, "NA"
    prem = Decimal(str(cap_yuan)) / Decimal(str(ref_close)) - 1
    return float(prem), (1 if prem < Decimal(str(PREM_THRESHOLD)) else 0)  # =0.20 不标记


def add_business_days_synthetic(d, n):
    """合成干跑日历: 仅跳周六日演示偏移计数, 非真实交易日历(节假日未核实)."""
    step = 1 if n >= 0 else -1
    for _ in range(abs(n)):
        d += datetime.timedelta(days=step)
        while d.weekday() >= 5:
            d += datetime.timedelta(days=step)
    return d


def dry_run_row(tag, announce, code, cap, ref_close):
    prem, flag = prem_flag(cap, ref_close)
    entry = add_business_days_synthetic(announce, 1)  # 公告后首个(合成)交易日
    return {
        "tag": tag, "announce_date": announce.isoformat(), "code": code,
        "cap_yuan": cap, "ref_close": ref_close,
        "premium": None if prem is None else round(prem, 4),
        "prem_lt20_flag": flag,
        "entry_date_synthetic": entry.isoformat(),
        "h20_due_synthetic": add_business_days_synthetic(entry, 20).isoformat(),
        "h60_due_synthetic": add_business_days_synthetic(entry, 60).isoformat(),
        "status": "excluded_missing_cap" if flag == "NA" else "pending_tracking",
    }


def main():
    # 1) 台账模板: 仅表头, 真实0行
    out_csv = HERE / "ledger_template.csv"
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(FIELDS)
    with open(out_csv, encoding="utf-8") as f:
        rows = list(csv.reader(f))
    assert rows[0] == FIELDS and len(rows) == 1, "模板须仅表头"
    print(f"LEDGER_TEMPLATE fields={len(FIELDS)} header_only=True real_rows=0 "
          f"start>={LEDGER_START.isoformat()} file=ledger_template.csv")
    print("FIELDS " + ",".join(FIELDS))

    # 2) 合成干跑3行(非真实事件, 不写入CSV): LT20 / 恰=0.20边界 / cap缺失
    print("DRY_RUN synthetic_only=True not_real_events=True not_written_to_csv=True "
          "calendar=weekday_synthetic_not_trading_calendar")
    dry = [
        dry_run_row("DRYRUN-1_LT20", datetime.date(2026, 12, 16), "600000", 11.0, 10.0),
        dry_run_row("DRYRUN-2_EQ20_boundary", datetime.date(2026, 12, 18), "000001", 12.0, 10.0),
        dry_run_row("DRYRUN-3_missing_cap", datetime.date(2026, 12, 16), "002001", None, 10.0),
    ]
    for r in dry:
        print("DRYRUN " + " ".join(f"{k}={v}" for k, v in r.items()))
    assert dry[0]["premium"] == 0.1 and dry[0]["prem_lt20_flag"] == 1
    assert dry[1]["premium"] == 0.2 and dry[1]["prem_lt20_flag"] == 0  # 严格小于
    assert dry[2]["premium"] is None and dry[2]["prem_lt20_flag"] == "NA"
    assert dry[2]["status"] == "excluded_missing_cap"  # fail-closed: 不标记也不放行判定
    # 到期偏移自检: 入场后第H个合成交易日, 且落在工作日
    for r in dry:
        e = datetime.date.fromisoformat(r["entry_date_synthetic"])
        for h in (20, 60):
            due = datetime.date.fromisoformat(r[f"h{h}_due_synthetic"])
            assert due == add_business_days_synthetic(e, h) and due.weekday() < 5 and due > e
    print("DRY_RUN checks: lt20_flag=1 eq20_flag=0 missing_cap=NA_fail_closed "
          "due_offset=H20/H60_after_entry all_pass=True")

    # 3) 判据常量回显(4126预注册, 本项不改)
    print("CRITERIA min_n_each_horizon=60 min_entry_weeks_each_horizon=40 "
          "retain: excess_mean<0 both H, weekly_t<=-1.0 both H, "
          "announce_median_split 4cells<0, premGE20_excess>premLT20_excess both H")
    print("CRITERIA judge_once_after_last_h60_complete=True no_midway_rule_change=True "
          "no_threshold_scan=True formal_pass=0")
    print("REAL_LEDGER rows=0 (2026-12-16起新公告才入账; 本日2026-12-15尚无真实样本)")
    print("formal_pass=0 (排雷纸面验证台账规格, 非买入信号, 未过线只写文件)")


if __name__ == "__main__":
    main()
