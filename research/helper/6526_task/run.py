#!/usr/bin/env python3
"""6526 W4判别计数检查点账本首行 + 6522守卫自测(副本). 无收益字段."""
import csv, hashlib, io, os, shutil, tempfile
from datetime import datetime, date, time

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "checkpoint_ledger.csv")
HEADER = ["checkpoint_date","n_counted","target_n","date_range_start","date_range_end",
          "isST_complete_days","funnel_cand_priceonly","funnel_band_priceonly",
          "funnel_band_counted","note"]
# 首行: 6500实查(入场窗2026-12-14..17,候选55/带内价格口径1/可计入0,isST全缺fail-closed)
# isST齐全天数源文件未给 -> 未核实,不编. 6521: 每10笔或月末只报计数,收益封存至50.
FIRST = ["2026-12-17","0","50","2026-12-14","2026-12-17","未核实","55","1","0",
         "initial_row;count_only;returns_sealed_until_50"]
DECISION_TIME = time(16, 40)  # 同6522落行时点守卫
FORBIDDEN = ("return","pnl","profit","win_rate","weekly_t","mean","收益","胜率")

def render(rows):
    buf = io.StringIO(); w = csv.writer(buf, lineterminator="\n")
    w.writerow(HEADER); w.writerows(rows); return buf.getvalue()

def guard_append(path, row, now):
    """append-only守卫(6522五拒绝). 返回 (ok, reason)."""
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
    if not os.path.exists(LEDGER):
        with open(LEDGER, "w", encoding="utf-8", newline="") as f:
            f.write(render([FIRST]))
        lines.append("ledger_created=checkpoint_ledger.csv")
    else:
        lines.append("ledger_exists=checkpoint_ledger.csv (not overwritten)")
    raw = open(LEDGER, "rb").read(); text = raw.decode("utf-8")
    rows = list(csv.reader(io.StringIO(text)))
    assert rows[0] == HEADER and rows[1] == FIRST, rows
    assert not any(k in h.lower() for h in HEADER for k in FORBIDDEN)
    lines.append(f"header={','.join(HEADER)}")
    lines.append(f"first_row={','.join(FIRST)}")
    lines.append("n_counted=0/50 isST_complete_days=未核实 funnel_cand_priceonly=55 funnel_band_priceonly=1 funnel_band_counted=0")
    lines.append("return_fields=none (sealed until 50 per 6521)")
    # 守卫自测: 只在副本上
    sha_before = hashlib.sha256(raw).hexdigest()
    with tempfile.TemporaryDirectory() as td:
        copy = os.path.join(td, "copy.csv"); shutil.copyfile(LEDGER, copy)
        nxt = ["2026-12-18","0","50","2026-12-14","2026-12-18","未核实","55","1","0","test"]
        cases = [
            ("replay_existing", FIRST, datetime(2026,12,18,17,0)),
            ("same_day_reprice", FIRST[:6]+["99","9","9","edit"], datetime(2026,12,18,17,0)),
            ("backfill_blank_gap", ["2026-12-16"]+nxt[1:], datetime(2026,12,18,17,0)),
            ("future_date", ["2026-12-19"]+nxt[1:], datetime(2026,12,18,17,0)),
            ("before_decision_time", nxt, datetime(2026,12,18,9,48)),
            ("valid_next", nxt, datetime(2026,12,18,17,0)),
        ]
        for name, row, now in cases:
            old = open(copy,"rb").read()
            ok, reason = guard_append(copy, row, now)
            lines.append(f"{name} {'ACCEPT' if ok else 'REJECT'} {reason}")
            if ok:
                new = open(copy,"rb").read()
                lines.append(f"prefix_property={new[:len(old)]==old} old_bytes={len(old)} new_bytes={len(new)}")
    assert hashlib.sha256(open(LEDGER,'rb').read()).hexdigest() == sha_before
    lines.append("real_ledger_untouched_by_guard_tests=True")
    lines.append("checkpoint_rule=every_10_counted_or_month_end_count_only (6521)")
    lines.append("formal_pass=0")
    out = "\n".join(lines) + "\n"
    with open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8") as f:
        f.write(out)
    print(out, end="")

if __name__ == "__main__":
    main()
