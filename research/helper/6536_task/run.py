#!/usr/bin/env python3
"""6536 W4计数账本补记行: 按6531销账append补记行, 旧行不改, 守卫同6522.
补记行checkpoint_date=2026-12-18(销账日, 6531于当日10:03完成, 补记在销账后);
判别期仍2026-12-14..17, isST齐全724/731, 判别期可判0天, n=0/50, 无收益字段.
账本源=6526_task/checkpoint_ledger.csv首行原文内嵌; 本目录checkpoint_ledger.csv
为首行+补记行, 已存在且不同则拒绝覆盖(append-only)."""
import csv, hashlib, io, os, shutil, tempfile
from datetime import datetime, date, time

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "checkpoint_ledger.csv")
HEADER = ["checkpoint_date","n_counted","target_n","date_range_start","date_range_end",
          "isST_complete_days","funnel_cand_priceonly","funnel_band_priceonly",
          "funnel_band_counted","note"]
FIRST = ["2026-12-17","0","50","2026-12-14","2026-12-17","未核实","55","1","0",
         "initial_row;count_only;returns_sealed_until_50"]
# 6531销账: isST齐全724/731, 缺口2026-12-09..17共7天22336行, 判别期12-14..17可判0天
SUPPLEMENT = ["2026-12-18","0","50","2026-12-14","2026-12-17","724/731","55","1","0",
              "supplement_6531;judgeable_days_in_period=0;count_only;returns_sealed_until_50"]
DECISION_TIME = time(16, 40)
FORBIDDEN = ("return","pnl","profit","win_rate","weekly_t","mean","收益","胜率")

def render(rows):
    buf = io.StringIO(); w = csv.writer(buf, lineterminator="\n")
    w.writerow(HEADER); w.writerows(rows); return buf.getvalue()

def guard_append(path, row, now):
    """append-only守卫(6522五拒绝). 返回(ok,reason); ACCEPT时真append并验前缀."""
    d = date.fromisoformat(row[0])
    with open(path, newline="", encoding="utf-8") as f:
        existing = list(csv.reader(f))[1:]
    dates = [r[0] for r in existing]
    if row[0] in dates:
        return False, "duplicate_date(replay/same-day-edit)"
    if dates and row[0] < max(dates):
        return False, "backfill_before_last_date(blank-HOLD-gap)"
    if d > now.date():
        return False, "future_date"
    if d == now.date() and now.time() < DECISION_TIME:
        return False, "before_decision_time"
    old = open(path, "rb").read()
    with open(path, "a", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerow(row)
    new = open(path, "rb").read()
    assert new[:len(old)] == old, "prefix property violated"
    return True, "append"

def main():
    lines = []
    assert not any(k in h.lower() for h in HEADER for k in FORBIDDEN)
    # 先在临时副本上以守卫append补记行(销账后时点模拟2026-12-18 17:00过决策时点;
    # 补记内容为已销账计数, 不含当日未定数据), 验旧字节前缀, 再落本目录账本.
    with tempfile.TemporaryDirectory() as td:
        copy = os.path.join(td, "copy.csv")
        open(copy, "w", encoding="utf-8", newline="").write(render([FIRST]))
        old = open(copy, "rb").read()
        ok, reason = guard_append(copy, SUPPLEMENT, datetime(2026, 12, 18, 17, 0))
        new = open(copy, "rb").read()
        lines.append(f"supplement_append {'ACCEPT' if ok else 'REJECT'} {reason}")
        lines.append(f"prefix_property={new[:len(old)]==old} old_bytes={len(old)} new_bytes={len(new)}")
        assert ok and new == render([FIRST, SUPPLEMENT]).encode()
    content = render([FIRST, SUPPLEMENT])
    if os.path.exists(LEDGER) and open(LEDGER, encoding="utf-8").read() != content:
        lines.append("ledger_exists_differs=REFUSE_OVERWRITE_append_only")
        raise SystemExit("\n".join(lines))
    open(LEDGER, "w", encoding="utf-8", newline="").write(content)
    lines.append("ledger_written=checkpoint_ledger.csv rows=2 (first+supplement)")
    lines.append(f"first_row={','.join(FIRST)}")
    lines.append(f"supplement_row={','.join(SUPPLEMENT)}")
    lines.append("n_counted=0/50 isST_complete_days=724/731 judgeable_days_in_period=0 funnel=55/1/0")
    lines.append("return_fields=none (sealed until 50 per 6521)")
    # 守卫自测只在副本
    sha_before = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
    with tempfile.TemporaryDirectory() as td:
        copy = os.path.join(td, "copy.csv"); shutil.copyfile(LEDGER, copy)
        nxt = ["2026-12-21","0","50","2026-12-14","2026-12-21","724/731","55","1","0","test"]
        cases = [
            ("replay_existing", SUPPLEMENT, datetime(2026,12,21,17,0)),
            ("same_day_edit", SUPPLEMENT[:6]+["99","9","9","edit"], datetime(2026,12,21,17,0)),
            ("backfill_blank_gap", ["2026-12-16"]+nxt[1:], datetime(2026,12,21,17,0)),
            ("future_date", ["2026-12-22"]+nxt[1:], datetime(2026,12,21,17,0)),
            ("before_decision_time", nxt, datetime(2026,12,21,9,48)),
            ("valid_next", nxt, datetime(2026,12,21,17,0)),
        ]
        for name, row, now in cases:
            old = open(copy, "rb").read()
            ok, reason = guard_append(copy, row, now)
            lines.append(f"{name} {'ACCEPT' if ok else 'REJECT'} {reason}")
            if ok:
                new = open(copy, "rb").read()
                lines.append(f"prefix_property={new[:len(old)]==old} old_bytes={len(old)} new_bytes={len(new)}")
    assert hashlib.sha256(open(LEDGER, "rb").read()).hexdigest() == sha_before
    lines.append("real_ledger_untouched_by_guard_tests=True")
    lines.append("formal_pass=0")
    out = "\n".join(lines) + "\n"
    open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8").write(out)
    print(out, end="")

if __name__ == "__main__":
    main()
