#!/usr/bin/env python3
"""1462 12-14三账fetch迟到笔处置干跑: 按1457迟到3笔合成场景
(W4 idx17-19, first_seq=4, 09:29:31到齐, approx=271.0s, 逾09:29:00截止)
演练迟到标注与并入顺序. 只干跑不实抓不联网不计数; 全部时刻/批次为
合成(SYNTH), 不是12-14真实fetch, real_fetch=0.
复用1457 run.py 的三账合成场景/校验器(build_history/validate_history),
本项只新增迟到处置层: 派生标注不改写原行disposition/arrival四字段.
"""
import copy, importlib.util, pathlib

SRC = (pathlib.Path(__file__).resolve().parents[2]
       / "helper-0857-1213" / "1457_task" / "run.py")
spec = importlib.util.spec_from_file_location("r1457", SRC)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
UNV, LAG_LABEL = m.UNV, m.LAG_LABEL
LATE_SYMS = m.W4[17:20]          # 1457 S4迟到3笔
ONTIME_SYMS = m.W4[:17]

RULES = [
 "L1 截止快照(09:29:00): 只认first_arrival<=09:29:00的17笔进deadline批; 未到齐3笔arrival四字段保持未核实, 不预填False/不冒充到齐",
 "L2 迟到标注: 迟到笔到齐时一次性实填arrival四字段, arrival_by_deadline=False, approx=(first_arrival-09:25:00)秒如实记(合成271.0), 不回填改小/不倒填截止前时刻",
 "L3 不得晋升: 迟到笔后续轮询/收盘/复抓只许更新fetch三件套, first_arrival与by_deadline=False一经锁定不得改True/覆盖/撤回(1457 Q4)",
 "L4 并入顺序: 按first_arrival_seq升序并入(seq2批12 -> seq3批5 -> seq4迟到批3), 迟到3笔恒排并入序第18-20位, 不得插队到准时批之前",
 "L5 计数口径: by_deadline计数恒17、late恒3、arrived恒20; 迟到笔不进deadline批计数, 也不得删行凑数(三账恒25行)",
 "L6 派生处置标签只在台账层(late_arrived_excluded_from_deadline_batch), 不改写原行disposition(恒未核实, 待真实规则处置)",
 "L7 迟到原因不编: src_ts/src_lag_s/freshness_verdict恒未核实, lag_label恒approx_arrival_not_src_lag_未核实, 不因迟到填源延迟/新鲜度结论",
 "L8 收盘账隔离: eps/maskA arrival四字段恒未核实, 迟到标注不复制到收盘账; sz001234两账共享seq不变(1457 Q6/Q8)",
]

def merge_order(fin):
    rows = sorted(fin["W4"], key=lambda r: (r["first_arrival_seq"], r["symbol"]))
    return [r["symbol"] for r in rows]

def validate_late(hist, order=None, deadline_batch_n=17):
    if any(len(bk.get(b, [])) != len(m.BOOKS[b]) for bk in hist for b in m.BOOKS):
        return ["row_count_changed_dropped_or_added"]
    fails = list(m.validate_history(hist))
    fin = hist[-1]
    order = merge_order(fin) if order is None else order
    late = [r for r in fin["W4"] if r["symbol"] in LATE_SYMS]
    ontime = [r for r in fin["W4"] if r["symbol"] in ONTIME_SYMS]
    if len(late) != 3 or len(fin["W4"]) != 20:
        fails.append("late_rows_dropped_or_added")
    for r in late:
        if r["arrival_by_deadline"] is not False:
            fails.append(f"late_promoted_or_unmarked:{r['symbol']}")
        if r["first_arrival_seq"] != 4:
            fails.append(f"late_first_seq_not_4:{r['symbol']}")
        if r["arrival_lag_approx_s"] != 271.0:
            fails.append(f"late_approx_not_271:{r['symbol']}")
        if r["disposition"] != UNV:
            fails.append(f"late_disposition_rewritten:{r['symbol']}")
    for r in ontime:
        if r["arrival_by_deadline"] is not True:
            fails.append(f"ontime_not_true:{r['symbol']}")
    # L1: S3(截止前最后一轮)迟到3笔未到齐
    for r in hist[3]["W4"][17:20]:
        if r["first_arrival_seq"] != UNV or r["arrival_by_deadline"] != UNV:
            fails.append(f"late_prefilled_before_arrival:{r['symbol']}")
    if sum(1 for r in hist[3]["W4"] if r["arrival_by_deadline"] is True) != 17:
        fails.append("deadline_snapshot_not_17")
    # L4/L5 并入顺序与计数
    if sorted(order) != sorted(m.W4) or len(order) != 20:
        fails.append("merge_order_not_all20")
    elif set(order[17:20]) != set(LATE_SYMS) or set(order[:17]) != set(ONTIME_SYMS):
        fails.append("late_merged_before_ontime")
    if deadline_batch_n != 17:
        fails.append(f"deadline_batch_count_wrong:{deadline_batch_n}")
    if sum(1 for r in fin["W4"] if r["arrival_by_deadline"] is True) != 17:
        fails.append("by_deadline_not_17")
    if sum(1 for r in fin["W4"] if r["arrival_by_deadline"] is False) != 3:
        fails.append("late_count_not_3")
    return fails

def main():
    hist = m.build_history()
    for rule in RULES:
        print(f"RULE1462 {rule}")
    labels = ["S0_empty", "S1_w4_polled_none_arrived", "S2_w4_arrived12",
              "S3_deadline_snapshot_arrived17", "S4_late3_arrived20",
              "S5_close_fetched", "S6_close_refetched"]
    step_ok = []
    for i, (books, lab) in enumerate(zip(hist, labels)):
        f = m.validate_books(books); step_ok.append(int(not f))
        arrived = sum(1 for r in books["W4"] if r["first_arrival_seq"] != UNV)
        by_dl = sum(1 for r in books["W4"] if r["arrival_by_deadline"] is True)
        late = sum(1 for r in books["W4"] if r["arrival_by_deadline"] is False)
        late_unfilled = sum(1 for r in books["W4"][17:20]
                            if r["arrival_by_deadline"] == UNV)
        annot = sum(1 for rows in books.values() for r in rows
                    if r["src_ts"] == UNV and r["src_lag_s"] == UNV
                    and r["freshness_verdict"] == UNV and r["lag_label"] == LAG_LABEL)
        print(f"STEP1462 {lab} ok={int(not f)} fails={f} w4_arrived={arrived}/20 "
              f"by_deadline={by_dl} late={late} late3_unfilled={late_unfilled} "
              f"annot_ok_rows={annot}/25")
    hf = validate_late(hist)
    fin = hist[-1]; order = merge_order(fin)
    for pos, sym in enumerate(order, 1):
        r = [x for x in fin["W4"] if x["symbol"] == sym][0]
        tag = ("late_arrived_excluded_from_deadline_batch"
               if sym in LATE_SYMS else "in_deadline_batch")
        if sym in LATE_SYMS:
            print(f"LATE1462 merge_pos={pos} symbol={sym} first_seq={r['first_arrival_seq']} "
                  f"first_ts={r['first_arrival_fetch_ts']} approx_s={r['arrival_lag_approx_s']} "
                  f"by_deadline={r['arrival_by_deadline']} disposition={r['disposition']} "
                  f"derived={tag} src_lag_s={r['src_lag_s']} freshness={r['freshness_verdict']}")
    print(f"MERGE1462 order_n={len(order)} batches=seq2:12,seq3:5,seq4_late:3 "
          f"late_positions=18,19,20 deadline_batch_n=17 late_n=3 arrived_n=20")
    print(f"HIST1462 steps={len(hist)} ok={int(not hf)} fails={hf} "
          f"late_syms={','.join(LATE_SYMS)}")

    def mut(fn, **kw):
        h = copy.deepcopy(hist); fn(h)
        return int(bool(validate_late(h, **kw)))
    muts = {}
    muts["late_promoted_to_true"] = mut(
        lambda h: h[6]["W4"][17].__setitem__("arrival_by_deadline", True))
    muts["late_backdated_before_deadline"] = mut(
        lambda h: [r.update({"first_arrival_fetch_ts": "2026-12-14T09:28:59.500+08:00",
                             "arrival_lag_approx_s": 239.5,
                             "arrival_by_deadline": True})
                   for r in h[4]["W4"][17:20]])
    muts["late_row_dropped"] = mut(lambda h: h[6]["W4"].pop(19))
    bad_order = LATE_SYMS + ONTIME_SYMS
    muts["late_merged_before_ontime"] = int(bool(validate_late(hist, order=bad_order)))
    muts["late_counted_in_deadline_batch"] = int(
        bool(validate_late(hist, deadline_batch_n=20)))
    muts["late_arrival_erased_at_close"] = mut(
        lambda h: h[5]["W4"][18].update(
            {"arrival_lag_approx_s": UNV, "first_arrival_fetch_ts": UNV,
             "first_arrival_seq": UNV, "arrival_by_deadline": UNV}))
    muts["late_prefilled_false_before_arrival"] = mut(
        lambda h: h[3]["W4"][17].__setitem__("arrival_by_deadline", False))
    muts["late_approx_zeroed"] = mut(
        lambda h: h[6]["W4"][19].__setitem__("arrival_lag_approx_s", 0.0))
    muts["late_first_seq_reordered_to_3"] = mut(
        lambda h: h[6]["W4"][17].__setitem__("first_arrival_seq", 3))
    muts["late_src_lag_filled_as_cause"] = mut(
        lambda h: h[6]["W4"][17].__setitem__("src_lag_s", 31.0))
    muts["late_freshness_pass"] = mut(
        lambda h: h[6]["W4"][18].__setitem__("freshness_verdict", "pass"))
    muts["late_disposition_rewritten"] = mut(
        lambda h: h[6]["W4"][19].__setitem__("disposition", "buy_anyway"))
    muts["late_label_copied_to_close_book"] = mut(
        lambda h: h[5]["maskA"][0].__setitem__("arrival_by_deadline", False))
    muts["ontime_demoted_to_make_room"] = mut(
        lambda h: h[6]["W4"][0].__setitem__("arrival_by_deadline", False))
    for k, v in muts.items():
        print(f"MUT1462 {k} caught={v}")
    caught = sum(muts.values())
    print(f"SUMMARY1462 steps_ok={sum(step_ok)}/{len(step_ok)} hist_ok={int(not hf)} "
          f"mutations_caught={caught}/{len(muts)} rows=25 late_rules={len(RULES)} "
          f"by_deadline=17 late=3 arrived=20 late_first_seq=4 late_approx_s=271.0 "
          f"real_fetch=0 orders=0 counted=0 dryrun_only=1 synth=1")

if __name__ == "__main__":
    main()
