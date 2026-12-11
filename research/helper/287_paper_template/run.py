#!/usr/bin/env python3
"""第287项: 62纸面跟踪每日候选清单与次日实际可买性回填模板。

生成两张模板 CSV 并提供校验器:
  paper_candidates_template.csv  一行 = 一只候选(信号日快照 -> 次日可买性回填 -> 卖出结算)
  paper_daily_log_template.csv   一行 = 一个信号日(漏斗计数/门状态/零候选日留痕)
  paper_example_filled.csv       示例: 62定稿首批2只(数字引 research/helper/62_cold_final/report.md, 未到期字段留空)

用法:
  python3 run.py                      # 生成模板+示例, 跑自测, 打印汇总
  python3 run.py --check filled.csv   # 校验一张已回填的候选表, 打印逐行判定
规则冻结口径(62 D+门 lag1): T收盘信号, T+1收盘买(门开/非封涨停/非ST/有成交), 持10个交易日收盘卖,
封跌停/停牌顺延, 8槽等权, 扣0.5%净收益。模板只记录, 不选股、不下单、不改规则。
"""
import argparse, csv, io, sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent

CAND_FIELDS = [
    # 信号日快照(T收盘后填, 只用T日及以前信息)
    "signal_date", "entry_date_planned", "code", "name",
    "signal_close", "ret20", "ret20_pct", "amt20_yuan", "amt20_pct",
    "dd60", "dd60_pct", "eps_ttm", "fin_disclose_date",
    "is_st_signal", "listed_days", "eligible_yn", "exclude_reason",
    "selected_yn", "slot_no", "seed",
    # 次日可买性回填(T+1收盘后填)
    "gate_entry", "gate_index_level", "gate_ma20",
    "entry_open", "entry_high", "entry_low", "entry_close",
    "entry_volume", "entry_amount_yuan", "entry_is_st",
    "entry_halted", "entry_sealed_limit_up",
    "buyable_yn", "unbuyable_reason",
    "actual_entry_date", "actual_entry_price", "shares_paper", "amount_paper_yuan",
    # 卖出结算(入场+10个交易日收盘后填, 封跌停/停牌顺延)
    "exit_date_planned", "exit_close", "exit_halted", "exit_sealed_limit_down",
    "actual_exit_date", "actual_exit_price",
    "gross_ret", "net_ret_cost005", "benchmark_ret_same_window", "excess_ret",
    # 溯源
    "data_source", "backfill_date", "verified_yn", "notes",
]

DAILY_FIELDS = [
    "signal_date", "entry_date_planned", "data_asof", "data_source",
    "universe_n", "eligible_n", "cand_ret20_n", "cand_amt20_n", "cand_dd60_n",
    "candidates_n", "after_fin_filter_n", "selected_n", "slots_filled", "slots_cash",
    "gate_entry", "gate_index_level", "gate_ma20",
    "zero_candidate_yn", "buyable_n", "unbuyable_n", "notes",
]

YN = {"是", "否", ""}
GATE = {"开", "关", "未核实", ""}
UNBUYABLE_REASONS = {"封涨停", "停牌", "ST", "门关", "无成交", "价<3", "财报亏损", "未选中", "其他", ""}

# 示例行: 62定稿首批(信号2026-12-08, 入场2026-12-09收盘已核实非封涨停, 门开, 卖出2026-12-23未到期留空)
# 数字原样引 62_cold_final/report.md §3; 未在该报告出现的字段(开高低/量/门水平值等)留空=未核实, 不编。
EXAMPLE = [
    dict(signal_date="2026-12-08", entry_date_planned="2026-12-09", code="001234", name="泰慕士",
         signal_close="19.96", ret20="-0.0399", ret20_pct="0.657", amt20_yuan="42372932",
         amt20_pct="0.167", dd60="-0.4362", dd60_pct="0.052", eps_ttm="0.4494",
         fin_disclose_date="2026-10-28", is_st_signal="否", eligible_yn="是",
         selected_yn="是", gate_entry="开", entry_close="19.72", entry_is_st="否",
         entry_halted="否", entry_sealed_limit_up="否", buyable_yn="是",
         actual_entry_date="2026-12-09", actual_entry_price="19.72",
         exit_date_planned="2026-12-23",
         data_source="research/helper/62_cold_final/report.md", verified_yn="是",
         notes="示例行;卖出未到期,结算字段留空"),
    dict(signal_date="2026-12-08", entry_date_planned="2026-12-09", code="002999", name="天禾股份",
         signal_close="5.24", ret20="-0.0473", ret20_pct="0.628", amt20_yuan="37148776",
         amt20_pct="0.129", dd60="-0.3531", dd60_pct="0.150", eps_ttm="0.1744",
         fin_disclose_date="2026-10-29", is_st_signal="否", eligible_yn="是",
         selected_yn="是", gate_entry="开", entry_close="5.11", entry_is_st="否",
         entry_halted="否", entry_sealed_limit_up="否", buyable_yn="是",
         actual_entry_date="2026-12-09", actual_entry_price="5.11",
         exit_date_planned="2026-12-23",
         data_source="research/helper/62_cold_final/report.md", verified_yn="是",
         notes="示例行;卖出未到期,结算字段留空"),
    # 被财报过滤排除者也留一行(纪律成本可见, 不补位)
    dict(signal_date="2026-12-08", entry_date_planned="2026-12-09", code="603900", name="莱绅通灵",
         signal_close="5.05", eps_ttm="-0.0393", fin_disclose_date="2026-10-31",
         eligible_yn="否", exclude_reason="财报亏损", selected_yn="否",
         buyable_yn="否", unbuyable_reason="财报亏损",
         data_source="research/helper/62_cold_final/report.md", verified_yn="是",
         notes="示例行;过滤前候选,被epsTTM<0排除,不补位"),
]

EXAMPLE_DAILY = [
    dict(signal_date="2026-12-08", entry_date_planned="2026-12-09",
         eligible_n="2822", candidates_n="3", after_fin_filter_n="2",
         selected_n="2", slots_filled="2", slots_cash="6",
         gate_entry="开", zero_candidate_yn="否", buyable_n="2", unbuyable_n="0",
         data_source="research/helper/62_cold_final/report.md",
         notes="示例行;分级漏斗计数62报告未给,留空=未核实"),
    dict(signal_date="2026-12-09", candidates_n="0", after_fin_filter_n="0",
         selected_n="0", slots_filled="0", slots_cash="8",
         zero_candidate_yn="是",
         data_source="research/helper/62_cold_final/report.md",
         notes="示例行;零候选日也留痕(108只过两关,最近回撤分位0.222)"),
]


def write_csv(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})


def _d(s):
    return date.fromisoformat(s) if s else None


def _f(s):
    return float(s) if s not in ("", None) else None


def check_row(r):
    """返回 (errors, warnings, derived)。errors=口径矛盾必须改; warnings=未回填/未核实。"""
    e, w, der = [], [], {}
    g = lambda k: (r.get(k) or "").strip()
    for k in ("signal_date", "code", "name"):
        if not g(k):
            e.append(f"必填缺失:{k}")
    for k in ("is_st_signal", "eligible_yn", "selected_yn", "entry_is_st",
              "entry_halted", "entry_sealed_limit_up", "buyable_yn",
              "exit_halted", "exit_sealed_limit_down", "verified_yn"):
        if g(k) not in YN:
            e.append(f"{k}只能填是/否/空,实填{g(k)!r}")
    if g("gate_entry") not in GATE:
        e.append(f"gate_entry只能填开/关/未核实/空,实填{g('gate_entry')!r}")
    if g("unbuyable_reason") not in UNBUYABLE_REASONS:
        e.append(f"unbuyable_reason不在枚举内:{g('unbuyable_reason')!r}")
    try:
        sd, ep, ae, xp, ax = (_d(g(k)) for k in
                              ("signal_date", "entry_date_planned", "actual_entry_date",
                               "exit_date_planned", "actual_exit_date"))
    except ValueError:
        e.append("日期须YYYY-MM-DD"); sd = ep = ae = xp = ax = None
    if sd and ep and ep <= sd:
        e.append("entry_date_planned须晚于signal_date(T+1)")
    if ae and sd and ae <= sd:
        e.append("actual_entry_date须晚于signal_date")
    if ax and ae and ax <= ae:
        e.append("actual_exit_date须晚于actual_entry_date(T+1/持10日)")
    if xp and ae and xp <= ae:
        e.append("exit_date_planned须晚于actual_entry_date")
    # 可买性一致性: 任一硬阻断 => buyable必须为否且写原因
    blockers = []
    if g("entry_sealed_limit_up") == "是": blockers.append("封涨停")
    if g("entry_halted") == "是": blockers.append("停牌")
    if g("entry_is_st") == "是" or g("is_st_signal") == "是": blockers.append("ST")
    if g("gate_entry") == "关": blockers.append("门关")
    if g("eligible_yn") == "否": blockers.append(g("exclude_reason") or "其他")
    if g("selected_yn") == "否" and g("eligible_yn") == "是": blockers.append("未选中")
    sc = _f(g("signal_close"))
    if sc is not None and sc < 3 and g("eligible_yn") == "是":
        e.append("signal_close<3但eligible_yn=是,矛盾")
    eps = _f(g("eps_ttm"))
    if eps is not None and eps < 0 and g("eligible_yn") == "是":
        e.append("eps_ttm<0但eligible_yn=是,矛盾(财报过滤)")
    if blockers and g("buyable_yn") == "是":
        e.append(f"存在阻断{blockers}但buyable_yn=是,矛盾")
    if blockers and g("buyable_yn") == "否" and not g("unbuyable_reason"):
        e.append(f"buyable_yn=否须填unbuyable_reason(阻断:{blockers})")
    if g("buyable_yn") == "是":
        if not g("actual_entry_date") or not g("actual_entry_price"):
            e.append("buyable_yn=是须填actual_entry_date/price")
        if g("gate_entry") in ("", "未核实"):
            w.append("门状态未核实,buyable判定待复核")
        if g("entry_sealed_limit_up") == "" or g("entry_halted") == "":
            w.append("封涨停/停牌未回填,buyable判定待复核")
    if g("selected_yn") == "是" and g("buyable_yn") == "":
        w.append("已选中但次日可买性未回填")
    # 结算复算: 有实际买卖价则 gross/net 必须与复算一致(容差1e-4)
    ap, xp_price = _f(g("actual_entry_price")), _f(g("actual_exit_price"))
    if ap and xp_price:
        gross = xp_price / ap - 1
        net = (1 + gross) * (1 - 0.005) - 1
        der["gross_ret_recalc"] = round(gross, 6)
        der["net_ret_cost005_recalc"] = round(net, 6)
        for k, v in (("gross_ret", gross), ("net_ret_cost005", net)):
            if g(k) and abs(_f(g(k)) - v) > 1e-4:
                e.append(f"{k}={g(k)}与复算{v:.6f}不一致")
            elif not g(k):
                w.append(f"{k}未填,复算值{v:.6f}")
        bm = _f(g("benchmark_ret_same_window"))
        if bm is not None:
            der["excess_ret_recalc"] = round(net - bm, 6)
    elif g("buyable_yn") == "是" and not g("actual_exit_price"):
        w.append("已买入未结算(未到期或卖出顺延中),结算字段留空")
    return e, w, der


def check_file(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    n_err = 0
    for i, r in enumerate(rows, 2):
        e, w, der = check_row(r)
        n_err += len(e)
        print(f"row{i} {r.get('signal_date','')} {r.get('code','')} {r.get('name','')}: "
              f"errors={e} warnings={w} derived={der}")
    print(f"checked_rows={len(rows)} total_errors={n_err}")
    return n_err


def selftest():
    base = dict(EXAMPLE[0])
    cases = []
    def case(name, mut, expect_err):
        r = dict(base); r.update(mut)
        e, w, der = check_row(r)
        ok = bool(e) == expect_err
        cases.append(ok)
        print(f"selftest {name}: errors={e} expect_err={expect_err} {'PASS' if ok else 'FAIL'}")
    case("example_row_clean", {}, False)
    case("sealed_limit_up_but_buyable", {"entry_sealed_limit_up": "是"}, True)
    case("halted_but_buyable", {"entry_halted": "是"}, True)
    case("gate_closed_but_buyable", {"gate_entry": "关"}, True)
    case("st_but_eligible", {"is_st_signal": "是"}, True)
    case("loss_but_eligible", {"eps_ttm": "-0.1"}, True)
    case("price_lt3_but_eligible", {"signal_close": "2.5"}, True)
    case("unbuyable_no_reason", {"entry_halted": "是", "buyable_yn": "否",
                                  "unbuyable_reason": "", "actual_entry_date": "",
                                  "actual_entry_price": ""}, True)
    case("unbuyable_with_reason_ok", {"entry_halted": "是", "buyable_yn": "否",
                                       "unbuyable_reason": "停牌", "actual_entry_date": "",
                                       "actual_entry_price": ""}, False)
    case("exit_before_entry", {"actual_exit_date": "2026-12-09",
                                "actual_exit_price": "20.0"}, True)
    case("net_ret_mismatch", {"actual_exit_date": "2026-12-23",
                               "actual_exit_price": "21.692",
                               "gross_ret": "0.10", "net_ret_cost005": "0.10"}, True)
    case("net_ret_match_ok", {"actual_exit_date": "2026-12-23",
                               "actual_exit_price": "21.692",
                               "gross_ret": "0.10", "net_ret_cost005": "0.0945"}, False)
    case("bad_enum", {"buyable_yn": "yes"}, True)
    print(f"selftest_pass={sum(cases)}/{len(cases)}")
    return all(cases)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", help="校验已回填候选表CSV")
    args = ap.parse_args()
    if args.check:
        sys.exit(1 if check_file(args.check) else 0)
    write_csv(HERE / "paper_candidates_template.csv", CAND_FIELDS, [])
    write_csv(HERE / "paper_daily_log_template.csv", DAILY_FIELDS, [])
    write_csv(HERE / "paper_example_filled.csv", CAND_FIELDS, EXAMPLE)
    # 每日表示例单独文件, 避免与候选示例混表
    write_csv(HERE / "paper_daily_example_filled.csv", DAILY_FIELDS, EXAMPLE_DAILY)
    print("item=287 62纸面跟踪每日候选清单与次日可买性回填模板")
    print(f"candidates_template_fields={len(CAND_FIELDS)} daily_log_template_fields={len(DAILY_FIELDS)}")
    print(f"example_candidate_rows={len(EXAMPLE)} (首批2只+财报过滤排除1只) example_daily_rows={len(EXAMPLE_DAILY)} (含零候选日1行)")
    print("backtest=无(模板项,不跑回测;P2回测格为不适用/未核实)")
    print("check example:")
    n_err = check_file(HERE / "paper_example_filled.csv")
    ok = selftest()
    print(f"example_errors={n_err} selftest_ok={ok}")
    print("files=paper_candidates_template.csv,paper_daily_log_template.csv,paper_example_filled.csv,paper_daily_example_filled.csv")
    if n_err or not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
