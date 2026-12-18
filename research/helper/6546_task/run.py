#!/usr/bin/env python3
"""6546 W4首个可判日漏斗脚本合成dry-run。

按6541冻结触发清单,用纯合成数据跑漏斗三段与n推进/守卫全流程。
只打印:不读/不写真账本,不含任何收益字段,不看收益。
W4冻结口径:先一日涨停、前2日无涨停、60日相对位置<=0.5、
次日低开带 open_ratio in [0.96,0.97] 买、次日收盘卖(本脚本不算收益)。
漏斗:cand_priceonly(价格条件,带外亦计)->band_priceonly(落入低开带)
     ->band_counted(带内且信号日isST 100%齐全且非ST)。
"""
from datetime import date, time

TARGET_N = 50
DECISION_TIME = time(16, 40)
FORBIDDEN = {"return", "pnl", "win_rate", "t_stat", "mean", "sell_price",
             "exit_close", "profit", "收益", "胜率"}

# 合成行:code, d1/d2/d3涨停(先一日/前2日), rel_pos60, open_ratio次日, isST(None=缺失)
# 场景A 2027-01-04 isST齐全;B 2027-01-05 isST缺失fail-closed;C 2027-01-06 齐全无带内
SYNTH = {
    "2027-01-04": [
        dict(code="S01", d1=1, d2=0, d3=0, rel=0.50, open_r=0.9600, isST=False),  # 带下界含,rel界含->计入
        dict(code="S02", d1=1, d2=0, d3=0, rel=0.30, open_r=0.9700, isST=True),   # 带上界含,ST->不计入
        dict(code="S03", d1=1, d2=0, d3=0, rel=0.20, open_r=0.9900, isST=False),  # 带外高
        dict(code="S04", d1=1, d2=0, d3=0, rel=0.20, open_r=0.9500, isST=False),  # 带外低
        dict(code="S05", d1=1, d2=1, d3=0, rel=0.20, open_r=0.9650, isST=False),  # 前2日有板->非候选
        dict(code="S06", d1=1, d2=0, d3=0, rel=0.60, open_r=0.9650, isST=False),  # rel>0.5->非候选
    ],
    "2027-01-05": [
        dict(code="S07", d1=1, d2=0, d3=0, rel=0.20, open_r=0.9650, isST=None),   # isST缺失
        dict(code="S08", d1=1, d2=0, d3=0, rel=0.20, open_r=0.9650, isST=False),  # 本行非ST但整日不齐全
    ],
    "2027-01-06": [
        dict(code="S09", d1=1, d2=0, d3=0, rel=0.20, open_r=1.0100, isST=False),  # 候选带外
        dict(code="S10", d1=0, d2=0, d3=0, rel=0.20, open_r=0.9650, isST=False),  # 先一日无板->非候选
    ],
}


def is_cand(r):
    return r["d1"] == 1 and r["d2"] == 0 and r["d3"] == 0 and r["rel"] <= 0.5


def in_band(r):
    return 0.96 <= r["open_r"] <= 0.97


def day_complete(rows):
    return len(rows) > 0 and all(r["isST"] is not None for r in rows)


def funnel(rows):
    cand = [r for r in rows if is_cand(r)]
    band = [r for r in cand if in_band(r)]
    counted = [r for r in band if day_complete(rows) and r["isST"] is False] \
        if day_complete(rows) else []
    return len(cand), len(band), counted


# ---- 守卫(6522五拒绝,作用于内存合成账本副本,不碰真账本) ----
HEADER = ("checkpoint_date,n_counted,target_n,date_range_start,date_range_end,"
          "isST_complete_days,funnel_cand_priceonly,funnel_band_priceonly,"
          "funnel_band_counted,note")


def guard_append(ledger: str, ckpt: date, now_date: date, now_time: time,
                 counted_ids: set, new_ids: list):
    """返回 (ok, reason, new_ledger)。ledger为内存字符串副本。"""
    lines = [ln for ln in ledger.strip().splitlines() if ln]
    last = date.fromisoformat(lines[-1].split(",")[0]) if len(lines) > 1 else None
    if last is not None and ckpt == last:
        return False, "duplicate_date(replay/same-day-edit)", ledger
    if last is not None and ckpt < last:
        return False, "backfill_before_last_date(blank-HOLD-gap)", ledger
    if ckpt > now_date:
        return False, "future_date", ledger
    if now_time < DECISION_TIME:
        return False, "before_decision_time", ledger
    if counted_ids & set(new_ids):
        return False, "duplicate_counted_id(no-double-count)", ledger
    row = f"{ckpt.isoformat()},1,50,2027-01-04,2027-01-06,2,7,4,1,synthetic_dryrun;count_only"
    return True, "append", ledger + row + "\n"


def main():
    for rows in SYNTH.values():
        for r in rows:
            assert not (set(r) & FORBIDDEN), r
    assert not (set(HEADER.split(",")) & FORBIDDEN)
    print("synthetic_only=True real_ledger_touched=False return_fields=none")

    # 边界单测(不计入漏斗)
    assert in_band(dict(open_r=0.96)) and in_band(dict(open_r=0.97))
    assert not in_band(dict(open_r=0.9599)) and not in_band(dict(open_r=0.9701))
    print("check band_bounds_inclusive[0.96,0.97] PASS rel_pos<=0.5_inclusive PASS")

    n_old, counted_ids = 0, set()
    tot = [0, 0, 0]
    complete_days = 0
    for dstr in sorted(SYNTH):
        rows = SYNTH[dstr]
        comp = day_complete(rows)
        complete_days += int(comp)
        c, b, counted = funnel(rows)
        assert c >= b >= len(counted)
        new_ids = [f"{dstr}:{r['code']}" for r in counted]
        assert not (counted_ids & set(new_ids))
        counted_ids |= set(new_ids)
        n_new = n_old + len(counted)
        assert n_new >= n_old
        print(f"day {dstr} rows={len(rows)} isST_complete={comp} "
              f"funnel cand/band/counted={c}/{b}/{len(counted)} "
              f"counted_ids={new_ids or '[]'} n {n_old}->{n_new}/{TARGET_N}"
              + ("" if comp else " fail_closed=whole_day_unjudgeable"))
        tot[0] += c; tot[1] += b; tot[2] += len(counted)
        n_old = n_new
    print(f"cumulative funnel={tot[0]}/{tot[1]}/{tot[2]} "
          f"isST_complete_days={complete_days}/{len(SYNTH)} n={n_old}/{TARGET_N}")
    assert tot == [7, 4, 1] and n_old == 1 and complete_days == 2
    print("check funnel_monotonic+missing_day_counted0+ST_excluded PASS")

    # 检查点触发判定(每满10笔或月末):本轮n=1未满10、非月末 -> 不落检查点
    print("checkpoint_trigger=False (n=1<10 and not month_end; count_only)")

    # 守卫全流程:内存合成账本(首行仿6526格式,日期为合成)
    ledger = HEADER + "\n2027-01-03,0,50,2027-01-01,2027-01-03,0,0,0,0,synthetic_initial\n"
    cases = [
        ("replay_existing", date(2027, 1, 3), date(2027, 1, 6), time(16, 41), []),
        ("backfill_blank_gap", date(2027, 1, 2), date(2027, 1, 6), time(16, 41), []),
        ("future_date", date(2027, 1, 7), date(2027, 1, 6), time(16, 41), []),
        ("before_decision_time", date(2027, 1, 6), date(2027, 1, 6), time(16, 39), []),
        ("duplicate_counted_id", date(2027, 1, 6), date(2027, 1, 6), time(16, 41),
         ["2027-01-04:S01"]),
        ("valid_next", date(2027, 1, 6), date(2027, 1, 6), time(16, 41), []),
    ]
    for name, ckpt, nd, nt, new_ids in cases:
        ok, reason, new_ledger = guard_append(ledger, ckpt, nd, nt, counted_ids, new_ids)
        print(f"{name} {'ACCEPT' if ok else 'REJECT'} {reason}")
        if name == "valid_next":
            assert ok and new_ledger.startswith(ledger) and new_ledger != ledger
            print(f"prefix_property=True old_bytes={len(ledger.encode())} "
                  f"new_bytes={len(new_ledger.encode())}")
        else:
            assert not ok and new_ledger == ledger
    print("real_ledger_untouched=True (in-memory synthetic copy only)")
    print("return_fields=none (sealed until 50 per 6521); script reads no return data")
    print("formal_pass=0")


if __name__ == "__main__":
    main()
