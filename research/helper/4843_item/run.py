#!/usr/bin/env python3
"""4843: D口径141组 signal -> 次已核实交易日入场映射审计 (续4838).
只审计映射/隔离/入场日行存在与isST覆盖, 不测收益不扫参.
已核实交易日历来源: 本地日线 ~/workspace/data-3y/ 实际有行日期;
2026-12-16 无行 = provisional未核实, 不得作已核实入场日.
纯标准库. 输出 mapping.csv 到脚本同目录.
"""
import csv, gzip, hashlib, os
from collections import Counter, defaultdict
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ENTRY_CANDIDATES = [
    os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-0627-1216/4834_item/entry_list.csv"),
]
DAILY = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
PROVISIONAL_DATE = "2026-12-16"  # 沿4834/4838: 未核实, 隔离

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    entry_path = next((p for p in ENTRY_CANDIDATES if os.path.exists(p)), None)
    assert entry_path, "entry_list.csv not found"
    print(f"entry_list={entry_path}")
    print(f"entry_list_sha256={sha256(entry_path)}")
    print(f"daily={DAILY}")
    print(f"daily_exists={os.path.exists(DAILY)} daily_size={os.path.getsize(DAILY) if os.path.exists(DAILY) else 'NA'}")

    with open(entry_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    print(f"\n[funnel] input_rows={len(rows)}")
    status = Counter(r["status"] for r in rows)
    print(f"[funnel] by_status={dict(sorted(status.items()))}")
    verified = [r for r in rows if r["status"] == "verified"]
    provisional = [r for r in rows if r["status"] != "verified"]
    print(f"[funnel] verified_rows={len(verified)} provisional_rows={len(provisional)}")
    for r in provisional:
        print(f"  provisional_isolated code={r['code']} class={r['class']} signal_date={r['signal_date']} status={r['status']} primary_included=0")

    # D口径: code+class+signal_date
    groups = {}
    for r in verified:
        k = (r["code"], r["class"], r["signal_date"])
        groups.setdefault(k, 0)
        groups[k] += 1
    print(f"[funnel] D_groups={len(groups)} W_rows={len(verified)} excess={len(verified)-len(groups)}")
    print(f"[funnel] unique_codes={len({k[0] for k in groups})}")
    signal_dates = sorted({k[2] for k in groups})
    print(f"[funnel] signal_dates={signal_dates}")

    # 已核实交易日历: 日线实际有行日期 (只取 >=2026-11-01 窗口计数, 全文件扫描)
    cal_counts = Counter()
    # 入场日行审计所需: (code,date) -> isST 原值; 只保留 signal_dates 及其后窗口
    want_codes = {k[0] for k in groups} | {r["code"] for r in provisional}
    row_isst = {}
    total_daily_rows = 0
    with gzip.open(DAILY, "rt", encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        print(f"daily_fields={rd.fieldnames}")
        for row in rd:
            total_daily_rows += 1
            d = row["date"]
            if d >= "2026-11-01":
                cal_counts[d] += 1
                if row["code"] in want_codes and d >= "2026-12-01":
                    row_isst[(row["code"], d)] = row.get("isST", "")
    print(f"daily_total_rows_scanned={total_daily_rows}")
    cal = sorted(cal_counts)
    print(f"\n[calendar] verified_trading_days_2026-11-01..={cal}")
    for d in cal:
        if d >= "2026-12-01":
            print(f"  calendar {d} rows={cal_counts[d]} weekday={date.fromisoformat(d).strftime('%a')}")
    print(f"[calendar] max_verified_date={cal[-1] if cal else 'NA'}")
    print(f"[calendar] provisional_date={PROVISIONAL_DATE} rows_in_daily={cal_counts.get(PROVISIONAL_DATE, 0)} verified={PROVISIONAL_DATE in cal_counts}")
    # signal日是否本身为已核实交易日
    for d in signal_dates:
        print(f"  signal_date {d} in_verified_calendar={d in cal_counts} rows={cal_counts.get(d,0)}")

    def next_verified(d):
        for c in cal:
            if c > d:
                return c
        return None  # 无已核实下一交易日 -> HOLD/provisional

    # 映射
    mapping = []
    for (code, cls, sd), n in sorted(groups.items(), key=lambda kv: (kv[0][2], kv[0][1], kv[0][0])):
        nd = next_verified(sd)
        mapping.append(dict(code=code, **{"class": cls}, signal_date=sd, rows_in_group=n,
                            entry_date=nd or "", entry_status="verified_next" if nd else "HOLD_no_verified_next"))
    mapped = [m for m in mapping if m["entry_date"]]
    hold = [m for m in mapping if not m["entry_date"]]
    print(f"\n[funnel] D_groups={len(mapping)} mapped_to_verified_next={len(mapped)} HOLD_no_verified_next={len(hold)}")
    if mapping:
        print(f"[funnel] mapped_share={len(mapped)/len(mapping)*100:.4f}% hold_share={len(hold)/len(mapping)*100:.4f}%")

    print("\n[by_signal_date] signal -> next_verified_entry : groups (mapped/HOLD) calendar_gap_days")
    for sd in signal_dates:
        sub = [m for m in mapping if m["signal_date"] == sd]
        nd = next_verified(sd)
        gap = (date.fromisoformat(nd) - date.fromisoformat(sd)).days if nd else "NA"
        print(f"  {sd} -> {nd or 'HOLD(provisional '+PROVISIONAL_DATE+'未核实)'} groups={len(sub)} mapped={sum(1 for m in sub if m['entry_date'])} hold={sum(1 for m in sub if not m['entry_date'])} gap_days={gap}")

    print("\n[by_class] class: D_groups mapped HOLD hold_share%")
    for cls in sorted({m["class"] for m in mapping}):
        sub = [m for m in mapping if m["class"] == cls]
        h = sum(1 for m in sub if not m["entry_date"])
        print(f"  {cls}: groups={len(sub)} mapped={len(sub)-h} hold={h} hold_share={h/len(sub)*100:.4f}%")

    print("\n[by_class_x_signal] class signal -> entry groups")
    for (cls, sd) in sorted({(m["class"], m["signal_date"]) for m in mapping}, key=lambda x: (x[1], x[0])):
        sub = [m for m in mapping if m["class"] == cls and m["signal_date"] == sd]
        nd = next_verified(sd)
        print(f"  {cls} {sd} -> {nd or 'HOLD'} groups={len(sub)}")

    print("\n[by_entry_date] entry_date: groups")
    for ed, n in sorted(Counter(m["entry_date"] or "HOLD" for m in mapping).items()):
        print(f"  {ed}: {n}")

    # 入场日行存在 + isST 覆盖 (fail-closed口径描述, 不测收益)
    print("\n[entry_row_audit] mapped groups only: code row on entry_date? isST value?")
    present = absent = 0
    isst_counter = Counter()
    absent_list = []
    for m in mapped:
        key = (m["code"], m["entry_date"])
        if key in row_isst:
            present += 1
            v = (row_isst[key] or "").strip()
            isst_counter[v if v != "" else "<empty>"] += 1
            m["entry_row_present"] = 1; m["entry_isST_raw"] = v
        else:
            absent += 1
            absent_list.append(m)
            m["entry_row_present"] = 0; m["entry_isST_raw"] = ""
    for m in hold:
        m["entry_row_present"] = ""; m["entry_isST_raw"] = ""
    print(f"  mapped={len(mapped)} entry_row_present={present} entry_row_absent={absent}")
    print(f"  entry_isST_raw_distribution={dict(sorted(isst_counter.items()))}")
    print("  note: isST空=点时ST状态未核实, 按统一标准fail-closed不得当非ST (本项不据此剔除/不测收益, 只审计)")
    for m in absent_list:
        print(f"  absent code={m['code']} class={m['class']} signal={m['signal_date']} entry={m['entry_date']}")

    # signal日行存在 (对照, 描述性)
    sp = sum(1 for m in mapping if (m["code"], m["signal_date"]) in row_isst)
    print(f"[signal_row_audit] D_groups={len(mapping)} signal_row_present={sp} signal_row_absent={len(mapping)-sp}")

    # HOLD组逐行 (signal=最大已核实日者)
    print(f"\n[hold_groups] n={len(hold)} (next day would be {PROVISIONAL_DATE} provisional未核实, 不得编入场日)")
    for m in hold:
        print(f"  HOLD code={m['code']} class={m['class']} signal={m['signal_date']} rows_in_group={m['rows_in_group']}")

    out_csv = os.path.join(HERE, "mapping.csv")
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["code","class","signal_date","rows_in_group","entry_date","entry_status","entry_row_present","entry_isST_raw"])
        w.writeheader(); w.writerows(mapping)
    print(f"\nmapping_csv={out_csv} rows={len(mapping)}")
    print("formal_pass=0 (mapping audit only, no return test, no split-half pass claimed)")

if __name__ == "__main__":
    main()
