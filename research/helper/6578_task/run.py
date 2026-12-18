#!/usr/bin/env python3
"""6578 W4竞价判别账本行格式冻结: 合成校验, 只打印不接真源.

机制: W4判别0/50依赖09:25竞价积累, 行格式须先于数据定死.
冻结口径(题面给定, 不另扫阈值):
  触发 = 前日涨停封板 且 前2日无涨停 且 rp60<=0.5
  入场带 = 次日开盘/前收 in [0.96, 0.97] (低开3-4%, 含两端)
  持1日, 扣0.5% -- 仅为封存口径注记, 行内禁收益字段, 满50笔前不算收益
  isST缺口下可判0天: isST缺失行 judgeable=0, 不计数 (fail-closed)
计数起点: 冻结日之后首个 judgeable=1 且触发且带内的行记 count_seq=1,
  此后仅同类行递增至50; 带外/未触发/isST缺失行不递增.
重放/回填拒绝: 日期<=冻结日、日期<账本末日、(date,code)重复、backfill标记.
"""
import re

FORMAT_VERSION = "w4-judge-v1"
FREEZE_DATE = "2026-12-18"          # 计数起点: 仅此日之后的行可入账
BAND_LO, BAND_HI = 0.96, 0.97       # 固定中心格开盘带, 含两端
RP60_MAX = 0.5
TARGET = 50                         # 判别0/50, 收益封存至50笔
HOLD_DAYS, COST = 1, 0.005          # 封存注记, 不在行内计算

# 冻结行字段(顺序即落盘顺序); 多一字段少一字段都拒绝
FIELDS = [
    "format_version",   # =w4-judge-v1
    "date",             # 判别日 YYYY-MM-DD (竞价所在交易日)
    "code",             # 6位主板代码
    "prev_limit_up",    # 触发字段: 前日涨停封板 bool
    "no_limit_up_prior2",  # 触发字段: 前2日无涨停 bool
    "rp60",             # 触发字段: 60日相对位置 float, <=0.5
    "auction_time",     # ="09:25"
    "open_ratio",       # 开盘/前收 float, 带[0.96,0.97]
    "isST",             # point-in-time bool 或 None(缺失->不可判)
    "isST_source",      # isST来源标识, isST非None时必填
    "recorded_at",      # 记录时刻 YYYY-MM-DDTHH:MM, 日期须=date(防回填)
]
FORBIDDEN_SUBSTR = ("ret", "return", "pnl", "profit", "exit", "sell",
                    "terminal", "gain", "yield", "收益", "盈亏")
MAIN_BOARD = re.compile(r"^(60\d{4}|00\d{4})$")


class Ledger:
    def __init__(self):
        self.rows, self.seen, self.last_date, self.count = [], set(), None, 0

    def submit(self, row):
        """返回 (verdict, reason, count_seq). verdict in COUNT/RECORD/REJECT.
        COUNT=计入判别分母; RECORD=入账但不计数(带外/未触发/isST缺失);
        REJECT=格式/重放/回填违规, 不入账."""
        keys = set(row)
        for k in keys:
            if any(s in k.lower() for s in FORBIDDEN_SUBSTR):
                return "REJECT", f"forbidden_return_field:{k}", None
        if keys != set(FIELDS):
            return "REJECT", f"field_mismatch:missing={sorted(set(FIELDS)-keys)} extra={sorted(keys-set(FIELDS))}", None
        if row["format_version"] != FORMAT_VERSION:
            return "REJECT", "bad_format_version", None
        if not MAIN_BOARD.match(str(row["code"])):
            return "REJECT", "not_main_board_code", None
        if row["date"] <= FREEZE_DATE:
            return "REJECT", "backfill_date_le_freeze", None
        if (row["date"], row["code"]) in self.seen:
            return "REJECT", "replay_duplicate_date_code", None
        if self.last_date and row["date"] < self.last_date:
            return "REJECT", "backfill_date_before_last", None
        if not str(row["recorded_at"]).startswith(row["date"] + "T"):
            return "REJECT", "backfill_recorded_at_ne_date", None
        if row["auction_time"] != "09:25":
            return "REJECT", "auction_time_ne_0925", None
        if row["isST"] is not None and not row["isST_source"]:
            return "REJECT", "isST_without_source", None
        # 入账(先登记防重放), 再判计数
        self.seen.add((row["date"], row["code"]))
        self.last_date = max(self.last_date or row["date"], row["date"])
        if row["isST"] is None:
            return "RECORD", "isST_missing_judgeable0_count0", None
        if row["isST"]:
            return "RECORD", "isST_true_excluded_count0", None
        if not (row["prev_limit_up"] and row["no_limit_up_prior2"]
                and isinstance(row["rp60"], (int, float)) and row["rp60"] <= RP60_MAX):
            return "RECORD", "trigger_not_met_count0", None
        if not (BAND_LO <= row["open_ratio"] <= BAND_HI):
            return "RECORD", "out_of_band_count0", None
        self.count += 1
        return "COUNT", "in_band_trigger_judgeable", self.count


def row(date, code, ratio, isST=False, rp60=0.30, prev=True, prior2=True,
        recorded=None, **extra):
    r = dict(format_version=FORMAT_VERSION, date=date, code=code,
             prev_limit_up=prev, no_limit_up_prior2=prior2, rp60=rp60,
             auction_time="09:25", open_ratio=ratio, isST=isST,
             isST_source="synthetic-pit" if isST is not None else None,
             recorded_at=recorded or f"{date}T09:26")
    r.update(extra)
    return r


def main():
    print(f"format={FORMAT_VERSION} freeze_date={FREEZE_DATE} band=[{BAND_LO},{BAND_HI}] "
          f"rp60<={RP60_MAX} hold={HOLD_DAYS}d cost={COST} target={TARGET} synthetic_only=1 real_source=none")
    print("fields=" + ",".join(FIELDS))
    # (名称, 行, 期望verdict, 期望reason子串)
    cases = [
        ("band_in_mid_counts",      row("2026-12-21", "600001", 0.965), "COUNT", "in_band"),
        ("band_lo_edge_counts",     row("2026-12-21", "000002", 0.960), "COUNT", "in_band"),
        ("band_hi_edge_counts",     row("2026-12-22", "600003", 0.970), "COUNT", "in_band"),
        ("band_below_reject_count", row("2026-12-22", "600004", 0.9599), "RECORD", "out_of_band"),
        ("band_above_reject_count", row("2026-12-23", "000005", 0.9701), "RECORD", "out_of_band"),
        ("isST_missing_count0",     row("2026-12-23", "600006", 0.965, isST=None), "RECORD", "isST_missing"),
        ("isST_true_count0",        row("2026-12-24", "600007", 0.965, isST=True), "RECORD", "isST_true"),
        ("rp60_over_count0",        row("2026-12-24", "000008", 0.965, rp60=0.51), "RECORD", "trigger_not_met"),
        ("prev_not_limit_count0",   row("2026-12-25", "600009", 0.965, prev=False), "RECORD", "trigger_not_met"),
        ("prior2_has_limit_count0", row("2026-12-25", "600010", 0.965, prior2=False), "RECORD", "trigger_not_met"),
        ("return_field_forbidden",  row("2026-12-28", "600011", 0.965, ret_1d=0.03), "REJECT", "forbidden_return_field"),
        ("exit_price_forbidden",    row("2026-12-28", "600012", 0.965, exit_price=10.0), "REJECT", "forbidden_return_field"),
        ("replay_duplicate",        row("2026-12-21", "600001", 0.965), "REJECT", "replay_duplicate"),
        ("backfill_le_freeze",      row("2026-12-18", "600013", 0.965), "REJECT", "backfill_date_le_freeze"),
        ("backfill_before_last",    row("2026-12-22", "600014", 0.965), "REJECT", "backfill_date_before_last"),
        ("backfill_recorded_late",  row("2026-12-29", "600015", 0.965, recorded="2026-12-30T09:26"), "REJECT", "backfill_recorded_at"),
        ("missing_trigger_field",   {k: v for k, v in row("2026-12-29", "600016", 0.965).items() if k != "rp60"}, "REJECT", "field_mismatch"),
        ("isST_no_source_reject",   row("2026-12-29", "600017", 0.965, isST_source=None), "REJECT", "isST_without_source"),
    ]
    led, ok, funnel = Ledger(), 0, {}
    for name, r, want_v, want_r in cases:
        v, reason, seq = led.submit(r)
        funnel[v] = funnel.get(v, 0) + 1
        passed = (v == want_v and want_r in reason)
        ok += passed
        print(f"case={name} verdict={v} reason={reason} count_seq={seq} "
              f"ledger_count={led.count}/{TARGET} expect={want_v} {'PASS' if passed else 'FAIL'}")
    print(f"funnel submitted={len(cases)} COUNT={funnel.get('COUNT',0)} "
          f"RECORD_no_count={funnel.get('RECORD',0)} REJECT={funnel.get('REJECT',0)}")
    # 封存门: 未满50笔禁止任何收益汇总
    sealed = led.count < TARGET
    print(f"discrimination_count={led.count}/{TARGET} returns_sealed={int(sealed)} "
          f"return_summary={'FORBIDDEN_until_50' if sealed else 'allowed'}")
    print(f"checks {ok}/{len(cases)} {'PASS' if ok == len(cases) else 'FAIL'}")
    print("real_judgeable_days=0 (isST缺口, 未接真源, 合成行不入真账)")
    print("formal_pass=0")


if __name__ == "__main__":
    main()
