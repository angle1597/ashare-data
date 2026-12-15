#!/usr/bin/env python3
"""4849: 公告121组已映射入场可执行性预检 (续4843).
复刻4843口径: 4834 entry_list verified 188条 -> D组(code+class+signal_date)141组
-> 已核实次交易日映射121组 / HOLD 20组(signal 2026-12-15, 下一日12-16 provisional未核实)
-> 入场行存在117组 / 缺行4组.
本项: 117组逐组核封板代理/停牌代理/isST缺失fail-closed计数, 20组HOLD隔离.
不测收益(不算前向收益/终值), 不扫参. 纯标准库.

代理定义(预先固定, 非真实封板/停牌核实):
- 理论涨停价代理 = round(prev_close*1.10, 2). prev_close为上一交易日close推导,
  非官方preclose(见data-3y manifest), 除权除息日差异未核实; isST缺失时涨跌幅档位
  亦未核实. 故以下均为代理计数, 真实封板(盘口封单/首封/炸板)未核实/HOLD.
- one_word_limitup_proxy: open=high=low=close 且 close>=理论涨停价-0.005 (一字涨停代理, 开盘不可买代理)
- close_at_limitup_proxy: close>=理论涨停价-0.005 且非一字 (收盘封板代理, 盘中可否成交未核实)
- open_at_limitup_opened_proxy: open>=理论涨停价-0.005 且 low<open (开盘涨停后打开代理)
- one_word_limitdown_proxy: open=high=low=close 且 close<=round(prev_close*0.90,2)+0.005
- susp_proxy_zero_vol: volume缺失或<=0 (停牌代理; 真实停牌原因未核实)
- susp_proxy_flat: open=high=low=close 且未达涨跌停代理 (无波动代理, 单独计数不直接判停牌)
- 入场行缺失(4组, 在121内117外): 停牌/未上市等原因未核实, 单独计数不得静默删除.
fail-closed可执行候选 = 入场行存在 且 isST原值='0' 且 volume>0 且 OHLC/prev_close有效>0
  且非一字涨停代理. isST='1'判真实ST剔除; isST空判fail-closed HOLD(不得当非ST).
"""
import csv, gzip, hashlib, os
from collections import Counter
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ENTRY = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-0627-1216/4834_item/entry_list.csv")
DAILY = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
PROVISIONAL_DATE = "2026-12-16"

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None

def main():
    print(f"entry_list={ENTRY}")
    print(f"entry_list_sha256={sha256(ENTRY)}")
    print(f"daily={DAILY}")
    print(f"daily_exists={os.path.exists(DAILY)} daily_size={os.path.getsize(DAILY) if os.path.exists(DAILY) else 'NA'}")

    with open(ENTRY, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    verified = [r for r in rows if r["status"] == "verified"]
    provisional = [r for r in rows if r["status"] != "verified"]
    groups = {}
    for r in verified:
        k = (r["code"], r["class"], r["signal_date"])
        groups[k] = groups.get(k, 0) + 1
    print(f"\n[funnel] input_rows={len(rows)} verified={len(verified)} provisional_isolated={len(provisional)}")
    for r in provisional:
        print(f"  provisional_isolated code={r['code']} class={r['class']} signal={r['signal_date']} primary_included=0")
    print(f"[funnel] D_groups={len(groups)} W_rows={len(verified)} unique_codes={len({k[0] for k in groups})}")

    # 日线: 已核实日历(实际有行日期) + 目标代码2026-12-01起整行
    cal_counts = Counter()
    want_codes = {k[0] for k in groups}
    daily_row = {}
    total = 0
    with gzip.open(DAILY, "rt", encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        print(f"daily_fields={rd.fieldnames}")
        for row in rd:
            total += 1
            d = row["date"]
            if d >= "2026-11-01":
                cal_counts[d] += 1
                if row["code"] in want_codes and d >= "2026-12-01":
                    daily_row[(row["code"], d)] = row
    cal = sorted(cal_counts)
    print(f"daily_total_rows_scanned={total}")
    print(f"[calendar] max_verified_date={cal[-1] if cal else 'NA'} provisional {PROVISIONAL_DATE} rows={cal_counts.get(PROVISIONAL_DATE,0)} verified={PROVISIONAL_DATE in cal_counts}")
    for d in cal:
        if d >= "2026-12-01":
            print(f"  calendar {d} rows={cal_counts[d]} weekday={date.fromisoformat(d).strftime('%a')}")

    def next_verified(d):
        for c in cal:
            if c > d:
                return c
        return None

    mapping = []
    for (code, cls, sd), n in sorted(groups.items(), key=lambda kv: (kv[0][2], kv[0][1], kv[0][0])):
        nd = next_verified(sd)
        mapping.append(dict(code=code, **{"class": cls}, signal_date=sd, rows_in_group=n,
                            entry_date=nd or "", entry_status="verified_next" if nd else "HOLD_no_verified_next"))
    mapped = [m for m in mapping if m["entry_date"]]
    hold = [m for m in mapping if not m["entry_date"]]
    print(f"\n[funnel] D_groups={len(mapping)} mapped={len(mapped)} HOLD={len(hold)}")
    print(f"[replicate_4843] expect D=141 mapped=121 HOLD=20 match={len(mapping)==141 and len(mapped)==121 and len(hold)==20}")

    # 逐组可执行性预检 (仅mapped 121; HOLD 20隔离不查入场)
    for m in mapped:
        r = daily_row.get((m["code"], m["entry_date"]))
        m["entry_row_present"] = 1 if r else 0
        if not r:
            m.update(isST_raw="", verdict="ABSENT_ROW_HOLD", flags="absent_row")
            continue
        o, h, l, c = (fnum(r.get(k)) for k in ("open", "high", "low", "close"))
        vol, amt, prev = fnum(r.get("volume")), fnum(r.get("amount")), fnum(r.get("prev_close"))
        isst = (r.get("isST") or "").strip()
        m.update(isST_raw=isst, open=o, high=h, low=l, close=c, volume=vol,
                 amount_raw=(r.get("amount") or "").strip(), prev_close=prev,
                 turnover_raw=(r.get("turnover") or "").strip(), source=r.get("source", ""))
        flags = []
        ohlc_ok = None not in (o, h, l, c) and min(o, h, l, c) > 0
        if not ohlc_ok:
            flags.append("ohlc_missing_or_nonpos")
        elif h < l or not (l - 1e-9 <= o <= h + 1e-9) or not (l - 1e-9 <= c <= h + 1e-9):
            flags.append("ohlc_inconsistent")
        if prev is None or prev <= 0:
            flags.append("prev_close_missing_or_nonpos")
        if vol is None or vol <= 0:
            flags.append("susp_proxy_zero_vol")
        if amt is None:
            flags.append("amount_missing")
        if m["turnover_raw"] == "":
            flags.append("turnover_missing")
        if ohlc_ok and prev and prev > 0:
            lim_up = round(prev * 1.10, 2)
            lim_dn = round(prev * 0.90, 2)
            m["limit_up_proxy_price"] = lim_up
            one_word = (o == h == l == c)
            if one_word and c >= lim_up - 0.005:
                flags.append("one_word_limitup_proxy")
            elif c >= lim_up - 0.005:
                flags.append("close_at_limitup_proxy")
            if o >= lim_up - 0.005 and l < o:
                flags.append("open_at_limitup_opened_proxy")
            if one_word and c <= lim_dn + 0.005:
                flags.append("one_word_limitdown_proxy")
            if one_word and "one_word_limitup_proxy" not in flags and "one_word_limitdown_proxy" not in flags:
                flags.append("susp_proxy_flat_one_word")
        if isst == "1":
            flags.append("isST_1_real_ST_exclude")
        elif isst == "":
            flags.append("isST_empty_fail_closed")
        elif isst != "0":
            flags.append(f"isST_other_{isst}")
        m["flags"] = ";".join(flags)
        # verdict 层级: 缺行>真实ST>isST空fail-closed>一字涨停代理>零量>其余通过预检
        if "isST_1_real_ST_exclude" in flags:
            m["verdict"] = "EXCLUDE_real_ST"
        elif "isST_empty_fail_closed" in flags or any(x.startswith("isST_other") for x in flags):
            m["verdict"] = "HOLD_isST_fail_closed"
        elif "one_word_limitup_proxy" in flags:
            m["verdict"] = "UNBUYABLE_one_word_limitup_proxy"
        elif "susp_proxy_zero_vol" in flags or "ohlc_missing_or_nonpos" in flags or "prev_close_missing_or_nonpos" in flags:
            m["verdict"] = "HOLD_susp_or_invalid_proxy"
        else:
            m["verdict"] = "PASS_precheck_isST0"
    for m in hold:
        m.update(entry_row_present="", isST_raw="", verdict="HOLD_no_verified_next_isolated", flags="hold_20_isolated")

    present = [m for m in mapped if m["entry_row_present"] == 1]
    absent = [m for m in mapped if m["entry_row_present"] == 0]
    print(f"[funnel] mapped={len(mapped)} entry_row_present={len(present)} entry_row_absent={len(absent)}")
    print(f"[replicate_4843] expect present=117 absent=4 match={len(present)==117 and len(absent)==4}")
    for m in absent:
        print(f"  absent code={m['code']} class={m['class']} signal={m['signal_date']} entry={m['entry_date']} verdict={m['verdict']}")

    print("\n[isST] present117 isST_raw_distribution=" +
          str(dict(sorted(Counter(m["isST_raw"] or "<empty>" for m in present).items()))))
    for ed in sorted({m["entry_date"] for m in present}):
        sub = [m for m in present if m["entry_date"] == ed]
        print(f"  entry {ed} present={len(sub)} isST=" +
              str(dict(sorted(Counter(m["isST_raw"] or "<empty>" for m in sub).items()))))
    for cls in sorted({m["class"] for m in present}):
        sub = [m for m in present if m["class"] == cls]
        print(f"  class {cls} present={len(sub)} isST=" +
              str(dict(sorted(Counter(m["isST_raw"] or "<empty>" for m in sub).items()))))

    flag_names = ["one_word_limitup_proxy", "close_at_limitup_proxy", "open_at_limitup_opened_proxy",
                  "one_word_limitdown_proxy", "susp_proxy_zero_vol", "susp_proxy_flat_one_word",
                  "ohlc_missing_or_nonpos", "ohlc_inconsistent", "prev_close_missing_or_nonpos",
                  "amount_missing", "turnover_missing", "isST_1_real_ST_exclude", "isST_empty_fail_closed"]
    print("\n[flags] present117逐旗计数(可重叠):")
    for fn in flag_names:
        sub = [m for m in present if fn in m["flags"].split(";")]
        print(f"  {fn}={len(sub)} ({len(sub)/len(present)*100:.4f}% of present117)" if present else f"  {fn}=0")
        for m in sub:
            if fn not in ("amount_missing", "turnover_missing", "isST_empty_fail_closed"):
                print(f"    {fn} code={m['code']} class={m['class']} signal={m['signal_date']} entry={m['entry_date']} "
                      f"O={m.get('open')} H={m.get('high')} L={m.get('low')} C={m.get('close')} prev={m.get('prev_close')} "
                      f"lim_up_proxy={m.get('limit_up_proxy_price')} vol={m.get('volume')} isST={m['isST_raw'] or '<empty>'}")

    print("\n[verdict] mapped121 verdict分布=" + str(dict(sorted(Counter(m["verdict"] for m in mapped).items()))))
    print("[verdict] present117 verdict分布=" + str(dict(sorted(Counter(m["verdict"] for m in present).items()))))
    for cls in sorted({m["class"] for m in mapped}):
        sub = [m for m in mapped if m["class"] == cls]
        print(f"  class {cls} mapped={len(sub)} verdict=" + str(dict(sorted(Counter(m["verdict"] for m in sub).items()))))
    for ed in sorted({m["entry_date"] for m in mapped}):
        sub = [m for m in mapped if m["entry_date"] == ed]
        print(f"  entry {ed} mapped={len(sub)} verdict=" + str(dict(sorted(Counter(m["verdict"] for m in sub).items()))))
    passed = [m for m in present if m["verdict"] == "PASS_precheck_isST0"]
    print(f"\n[pass] fail_closed_pass={len(passed)}")
    for m in passed:
        print(f"  PASS code={m['code']} class={m['class']} signal={m['signal_date']} entry={m['entry_date']} "
              f"O={m.get('open')} H={m.get('high')} L={m.get('low')} C={m.get('close')} prev={m.get('prev_close')} vol={m.get('volume')} isST=0 flags={m['flags'] or '-'}")
    isst0 = [m for m in present if m["isST_raw"] == "0"]
    print(f"[isST0_detail] n={len(isst0)}")
    for m in isst0:
        print(f"  isST0 code={m['code']} class={m['class']} signal={m['signal_date']} entry={m['entry_date']} verdict={m['verdict']} flags={m['flags'] or '-'}")
    print(f"[source] present117 source分布=" + str(dict(sorted(Counter(m.get('source','') for m in present).items()))))

    print(f"\n[hold_isolated] n={len(hold)} (signal 2026-12-15, 下一日{PROVISIONAL_DATE} provisional未核实, 不查入场不编入场日)")
    for m in hold:
        print(f"  HOLD code={m['code']} class={m['class']} signal={m['signal_date']} rows_in_group={m['rows_in_group']}")

    out_csv = os.path.join(HERE, "executability.csv")
    fields = ["code", "class", "signal_date", "rows_in_group", "entry_date", "entry_status",
              "entry_row_present", "isST_raw", "open", "high", "low", "close", "prev_close",
              "limit_up_proxy_price", "volume", "amount_raw", "turnover_raw", "source", "flags", "verdict"]
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(mapping)
    print(f"\nexecutability_csv={out_csv} rows={len(mapping)}")
    print("formal_pass=0 (executability precheck only, no return test, no split-half pass claimed)")

if __name__ == "__main__":
    main()
