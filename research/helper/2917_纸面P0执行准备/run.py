#!/usr/bin/env python3
"""2917 纸面P0裁定执行准备: 2912裁定转逐行动作与验收重跑清单.
自包含校验, 只清单不改历史行, 不联网, 不写文件.
数字只来自2912源报告/output (及TODO中2908/2902结论行), 其余标未核实.
"""
# 源事实 (2912 report.md/output.txt; 2908/2902结论行)
COUNTS = {"P0": 3, "P1": 13, "P2": 32, "total": 48}   # 2902: 48错=实质16+字段缺口32
UNIQUE_COMBOS = 15          # P2唯一(信号日,代码)组合; P2行16含重复键
FROZEN_COMBOS = 5
CLOSED_TRADES = 0           # 已平仓0笔 -> 已实现影响0
ENTRY_CLOSE, REF_OPEN = 19.72, 20.00   # P0-03, 数值真伪未核实待price_source

# 逐行动作: 每行必须齐 precond/action/branch/fields/acceptance/forbidden
ROWS = [
    # ---- P0-01 POOL_CONFLICT 2026-12-09, 63池=[] elig2814 vs 2685池3只 ----
    dict(p0="P0-01", signal_date="2026-12-09", code="sh603900",
         precond="信号引擎+冻结面板/data_asof重演2026-12-09当日池, 证据落盘(引擎版本+elig明细); eps纳入与否连带未核实",
         action="interim冻结整日不入任何统计(含分母); 重演唯一结论后才裁, 做不到/不唯一走默认分支",
         branch="裁2685对->保留进P1/P2修正队列; 裁63对或证据缺失->status=disputed整日排除(默认)",
         fields="append-only追加裁定/修正行: supersedes_id/reason/corrected_at/caliber_version=v2-2896; 旧行仅status改superseded或disputed",
         acceptance="重演证据文件在盘且结论唯一, 或disputed行已排除统计并留证据; 走向须在看后续涨跌前定版留痕(是否已看未核实, 已看须明示)",
         forbidden="禁止因2685非空或63为空二选一猜测; 禁止改历史行数值"),
    dict(p0="P0-01", signal_date="2026-12-09", code="sz001234",
         precond="同上重演证据; 连带P1入场2026-12-10开盘19.75待定稿(沿2912)",
         action="interim冻结; 与12-09整日同裁同走向, 不单独挑行保留",
         branch="裁2685对->保留进P1/P2队列; 否则status=disputed整日排除(默认)",
         fields="append-only追加行(supersedes_id/reason/corrected_at/caliber_version=v2-2896); 旧行仅status变更",
         acceptance="整日三行走向一致; disputed时三行均不在统计分母内",
         forbidden="禁止单独保留/剔除本行; 禁止二选一猜测"),
    dict(p0="P0-01", signal_date="2026-12-09", code="sz002999",
         precond="同上重演证据; 连带P1入场2026-12-10开盘5.13待定稿(沿2912; sh603900为4.86)",
         action="interim冻结; 与12-09整日同裁同走向",
         branch="裁2685对->保留进P1/P2队列; 否则status=disputed整日排除(默认)",
         fields="append-only追加行(supersedes_id/reason/corrected_at/caliber_version=v2-2896); 旧行仅status变更",
         acceptance="整日三行走向一致; 连带P1=3行/P2=6项随走向解锁或随排除关闭",
         forbidden="禁止单独保留/剔除本行; 禁止二选一猜测"),
    # ---- P0-02 SIGNAL_DATE_MISMATCH sz002942 ----
    dict(p0="P0-02", signal_date="2026-12-03", code="sz002942",
         precond="查生成日志时间戳/落盘记录(唯一可接受证据); 真信号日未核实, 12-03池=[sz001223/sz001234/sz002999], 恰在12-02池",
         action="interim冻结该行; 连带P1=1行(entry 2026-12-04 open 14.15)信号日未定前不定稿, P2=2项挂起",
         branch="日志证真信号日12-02->追加修正行改signal_date并连带entry/planned_exit(移位日期/收盘价执行时注来源取数, 未核实); 日志证12-03生成不在池或无日志->status=void排除(默认)",
         fields="append-only追加修正/void行(supersedes_id/reason/corrected_at/caliber_version=v2-2896); 旧行仅status改superseded或void",
         acceptance="日志证据落盘或void行已排除统计; 改日走向下旧口径浮动不混入新行, 分母不变; void走向分母-1组合",
         forbidden="禁止无证据回拨至2026-12-02(事后选日=选择偏差); 禁止改历史行"),
    # ---- P0-03 ENTRY_PRICE_CONFLICT sz001234 ----
    dict(p0="P0-03", signal_date="2026-12-08", code="sz001234",
         precond="注price_source/data_asof核19.72数值真伪(未核实); 入场2026-12-09, 63/340收盘19.72 vs 2685开盘20.00差-1.40%",
         action="口径定版: entry_price=19.72(type=close, v2信号次一交易日收盘), 20.00降ref_open; 与该行P1合并append-only只追加一行; 核对前不入浮动统计",
         branch="19.72核对无误->定版生效; 核对发现19.72本身错->追加新修正行改值, 口径裁定不变",
         fields="追加行含entry_price=19.72/entry_type=close/ref_open=20.00/price_source/supersedes_id/reason/corrected_at/caliber_version=v2-2896; 旧浮动标v2685-open不回改",
         acceptance="price_source在盘且与19.72一致(或已追加改值行); 最新视图该组合只剩close口径一行入统计, 分母不变",
         forbidden="禁止用开盘价作entry_price; 禁止回改旧行浮动; 禁止核对前引用该行浮动"),
]

# 验收重跑命令清单 (执行轮在仓库根跑; 未建成/路径未核实者明示)
RERUN_COMMANDS = [
    "python research/helper/2917_纸面P0执行准备/run.py  # 本清单自校验, 期望formal_pass=0且CHECKS全True",
    "python research/helper/2912_纸面P0裁定/run.py  # 复核裁定源计数P0=3/P1=13/P2=32/total=48(路径沿TODO目录名, 执行时核对)",
    "python research/helper/2902_纸面校验全量/run.py  # 复核48错基线(实质16+字段缺口32), 与执行后最新视图对照",
    "python <2896校验器:路径未核实> --view latest  # 最新视图重跑: P0三类错误=0, 或未决项disputed/void且已排除统计并留证据",
    "python <修正视图校验脚本:待建未核实>  # 未建成前不得宣称修复完成(沿2912)",
]

DECLARATIONS = [
    "只清单不改历史行: 本项未追加修正行、未改status、未改HELPER_TODO、未push",
    "disputed/void排除: P0-01默认disputed整日排除(-3组合), P0-02默认void排除(-1组合), 排除行不入样本分母/浮动/命中率",
    "append-only: 执行时只追加新行(supersedes_id/reason/corrected_at/caliber_version=v2-2896), 旧行仅status变更",
    "纸面only, 不动真钱不下单; 无策略过线结论, 292门槛(五线+分半)与本项无关",
]

def main():
    required = ("precond", "action", "branch", "fields", "acceptance", "forbidden")
    diff_pct = (ENTRY_CLOSE / REF_OPEN - 1) * 100
    coef = 1 / ENTRY_CLOSE - 1 / REF_OPEN
    denom_default = UNIQUE_COMBOS - 3 - 1  # P0-01 disputed -3, P0-02 void -1, P0-03分母不变
    checks = {
        "p0_three_items": sorted({r["p0"] for r in ROWS}) == ["P0-01", "P0-02", "P0-03"],
        "rows_eq_frozen5": len(ROWS) == FROZEN_COMBOS == 5,
        "row_actions_complete": all(all(r[k].strip() for k in required) for r in ROWS),
        "disputed_exclusion": any("disputed" in r["branch"] and "排除" in r["branch"] for r in ROWS if r["p0"] == "P0-01"),
        "void_exclusion": any("void" in r["branch"] and "排除" in r["branch"] for r in ROWS if r["p0"] == "P0-02"),
        "no_backdate_forbidden": any("回拨" in r["forbidden"] for r in ROWS if r["p0"] == "P0-02"),
        "entry_close_fixed": any("19.72" in r["action"] and "ref_open" in r["action"] for r in ROWS if r["p0"] == "P0-03"),
        "rerun_commands_listed": len(RERUN_COMMANDS) >= 4 and any("formal_pass=0" in c for c in RERUN_COMMANDS),
        "validator_unverified_marked": any("未核实" in c for c in RERUN_COMMANDS),
        "no_history_change_declared": any("不改历史行" in d for d in DECLARATIONS),
        "counts_3_13_32_48": COUNTS == {"P0": 3, "P1": 13, "P2": 32, "total": 48},
        "diff_recalc_-1.40": round(diff_pct, 2) == -1.40,
        "denom_15_to_11": denom_default == 11,
    }
    print("2917 纸面P0裁定执行准备(只清单不改历史行, 基于2912裁定)")
    print("source=2912_纸面P0裁定/report.md+output.txt; 2908/2902结论行")
    print(f"counts P0={COUNTS['P0']} P1={COUNTS['P1']} P2={COUNTS['P2']} total={COUNTS['total']}")
    for r in ROWS:
        print(f"ROW {r['p0']} signal_date={r['signal_date']} code={r['code']}")
        for k in required:
            print(f"  {k}: {r[k]}")
    print("== 验收重跑命令清单 ==")
    for i, c in enumerate(RERUN_COMMANDS, 1):
        print(f"RERUN-{i} {c}")
    print("验收判据: 最新视图P0三类=0, 或未决项disputed/void已排除统计并留证据; 修正视图校验脚本待建(未核实)未建成不得宣称修复完成")
    for d in DECLARATIONS:
        print(f"DECLARE {d}")
    print(f"frozen_combos={FROZEN_COMBOS} unique_combos={UNIQUE_COMBOS} frozen_pct={FROZEN_COMBOS/UNIQUE_COMBOS*100:.1f}%")
    print(f"denominator_default={UNIQUE_COMBOS}->{denom_default} (P0-01 disputed-3, P0-02 void-1, P0-03不变)")
    print("blocked P1_rows=5 P2_items=8 (P0-01:3/6, P0-02:1/2, P0-03:1合并/未单列)")
    print(f"closed_trades={CLOSED_TRADES} realized_impact=0")
    print(f"entry_diff_pct={diff_pct:.2f} denom_coef={coef:.6f}")
    print(f"CHECKS {checks}")
    assert all(checks.values()), "CHECKS failed"
    print("formal_pass=0")

if __name__ == "__main__":
    main()
