#!/usr/bin/env python3
"""1467 12-14三账迟到唯一信号处置干跑: 迟到笔为当日唯一候选时
deadline批为空账的标注/判定演练. 只干跑不实抓不联网不计数;
全部时刻/批次/候选为合成(SYNTH), real_fetch=0.
复用1462迟到处置校验器 + 1457三账合成场景(S0-S6, 17准时+3迟到,
迟到09:29:31到齐 approx=271.0). 本项新增唯一候选层: 合成候选集
=[sz002432](W4 idx17, 迟到3笔之一); 池内17笔准时但均非候选,
故deadline批候选数=0 -> 空账. 候选/空账标签只在台账层派生,
不改写原行disposition(恒未核实), 不晋升/不替补/不下单.
"""
import copy, importlib.util, pathlib

BASE = pathlib.Path(__file__).resolve().parents[2]
def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, BASE / rel)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod
m = load("r1457", "helper-0857-1213/1457_task/run.py")       # 三账场景/校验器
m62 = load("r1462", "helper-0907-1213/1462_task/run.py")     # 迟到处置 L1-L8
UNV, LAG_LABEL = m.UNV, m.LAG_LABEL
SOLE = "sz002432"                 # 合成唯一候选, 迟到笔 idx17
CANDIDATES = [SOLE]
LABEL_LATE = "deadline_batch_empty__sole_candidate_late_excluded"
LABEL_PENDING = "deadline_batch_empty__sole_candidate_not_arrived_by_deadline"
LABEL_NOT_ARRIVED = "deadline_batch_empty__sole_candidate_not_arrived_未核实"
LABEL_NO_CAND = "deadline_batch_empty__no_candidate"
LABEL_NONEMPTY = "deadline_batch_nonempty"

RULES = [
 "U1 唯一候选只在台账层标注(candidate_n=1, 合成sz002432), 不改写原行disposition(恒未核实), 不因唯一而放宽截止",
 "U2 空账判定: deadline批=候选∩arrival_by_deadline=True; 唯一候选迟到(False)故批内0笔=空账, 池内17笔准时非候选不改变判定",
 "U3 截止快照(S3 09:29:00): 唯一候选未到齐(arrival四字段未核实, 不预填False/不冒充到齐), 空账判定即锁定, 标签=not_arrived_by_deadline",
 "U4 迟到到齐(S4 09:29:31, approx=271.0)只把原因细化为late_excluded, 不重开deadline批, by_deadline=False不得晋升True/倒填(1462 L2/L3)",
 "U5 空账不替补: 不得拿准时非候选/其余迟到笔/收盘账行填批, 不得新增第二候选凑非空, 不得删候选行或清空候选集",
 "U6 空账三区分: 空账≠无候选(candidate_n=1)≠数据缺失(候选已迟到到齐, arrived=1/late=1)≠已选股(pick_n=0, orders=0)",
 "U7 未到齐对照: 候选始终未到齐时标签=not_arrived_未核实, 不得冒充迟到(late)或到齐; 无候选对照标签=no_candidate, 三者不得混标",
 "U8 迟到原因不编+收盘隔离: src_ts/src_lag_s/freshness恒未核实, lag_label恒approx_arrival_not_src_lag_未核实, eps/maskA arrival恒未核实(1462 L7/L8)",
]

def derive(hist, candidates):
    """由末步快照+候选集派生台账; deadline批只认候选且by_deadline=True."""
    fin = hist[-1]
    by_sym = {r["symbol"]: r for r in fin["W4"]}
    cand_rows = [by_sym[s] for s in candidates if s in by_sym]
    batch = [s for s in candidates
             if s in by_sym and by_sym[s]["arrival_by_deadline"] is True]
    late = [s for s in candidates
            if s in by_sym and by_sym[s]["arrival_by_deadline"] is False]
    unfilled = [s for s in candidates
                if s in by_sym and by_sym[s]["arrival_by_deadline"] == UNV]
    if batch:
        label = LABEL_NONEMPTY
    elif not candidates:
        label = LABEL_NO_CAND
    elif late and len(late) == len(candidates):
        label = LABEL_LATE
    elif unfilled and len(unfilled) == len(candidates):
        label = LABEL_NOT_ARRIVED
    else:
        label = "deadline_batch_empty__mixed_未核实"
    return {"candidates": list(candidates), "candidate_n": len(candidates),
            "deadline_batch": batch, "deadline_batch_n": len(batch),
            "empty": int(not batch), "label": label,
            "cand_late_n": len(late), "cand_unfilled_n": len(unfilled),
            "cand_arrived_n": len(cand_rows) - len(unfilled),
            "pick_n": 0}

def validate_sole(hist, candidates=None, ledger=None):
    candidates = CANDIDATES if candidates is None else candidates
    if any(len(bk.get(b, [])) != len(m.BOOKS[b]) for bk in hist for b in m.BOOKS):
        return ["row_count_changed_dropped_or_added"]
    fails = list(m62.validate_late(hist))          # 1462 L1-L8 全量
    want = derive(hist, candidates)
    ledger = want if ledger is None else ledger
    if candidates != CANDIDATES:
        fails.append(f"candidate_set_changed:{candidates}")
    if len(candidates) != len(set(candidates)):
        fails.append("candidate_duplicated")
    if ledger != want:
        fails.append(f"ledger_mismatch:claimed={ledger} derived={want}")
    fin = hist[-1]
    row = [r for r in fin["W4"] if r["symbol"] == SOLE]
    if len(row) != 1:
        fails.append("sole_candidate_row_missing_or_duplicated")
    else:
        r = row[0]
        if r["arrival_by_deadline"] is not False:
            fails.append("sole_candidate_promoted_or_unmarked")
        if r["first_arrival_seq"] != 4 or r["arrival_lag_approx_s"] != 271.0:
            fails.append("sole_candidate_arrival_rewritten")
        if r["disposition"] != UNV:
            fails.append("sole_candidate_disposition_rewritten")
    # U3 截止快照: 候选未到齐, 不预填/不冒充到齐
    s3 = [r for r in hist[3]["W4"] if r["symbol"] == SOLE][0]
    if s3["first_arrival_seq"] != UNV or s3["arrival_by_deadline"] != UNV:
        fails.append("sole_candidate_prefilled_or_impersonated_arrived_at_deadline")
    # U2/U5/U6 空账本体
    if want["deadline_batch_n"] != 0 or want["empty"] != 1:
        fails.append("deadline_batch_not_empty")
    if want["label"] != LABEL_LATE:
        fails.append(f"empty_label_wrong:{want['label']}")
    if want["candidate_n"] != 1 or want["cand_late_n"] != 1 \
            or want["cand_arrived_n"] != 1 or want["pick_n"] != 0:
        fails.append("empty_vs_no_candidate_vs_missing_confused")
    pool_by_dl = sum(1 for r in fin["W4"] if r["arrival_by_deadline"] is True)
    if pool_by_dl != 17:
        fails.append(f"pool_by_deadline_not_17:{pool_by_dl}")
    return fails

def main():
    hist = m.build_history()
    for rule in RULES:
        print(f"RULE1467 {rule}")
    labels = ["S0_empty", "S1_w4_polled_none_arrived", "S2_w4_arrived12",
              "S3_deadline_snapshot_arrived17", "S4_late3_arrived20",
              "S5_close_fetched", "S6_close_refetched"]
    step_ok = []
    for i, (books, lab) in enumerate(zip(hist, labels)):
        f = m.validate_books(books); step_ok.append(int(not f))
        led = derive(hist[:i + 1], CANDIDATES)
        # U3: S3前批内0笔仅为待定(未锁定); S3起空账锁定; S4起原因细化
        stage = ("deadline_batch_pending__sole_candidate_not_arrived_未核实"
                 if i < 3 else LABEL_PENDING if i == 3 else led["label"])
        pool_by_dl = sum(1 for r in books["W4"]
                         if r["arrival_by_deadline"] is True)
        print(f"STEP1467 {lab} ok={int(not f)} fails={f} pool_by_deadline={pool_by_dl} "
              f"candidate_n={led['candidate_n']} cand_arrived={led['cand_arrived_n']} "
              f"cand_late={led['cand_late_n']} cand_unfilled={led['cand_unfilled_n']} "
              f"deadline_batch_n={led['deadline_batch_n']} empty={led['empty']} "
              f"label={stage} pick_n={led['pick_n']}")
    hf = validate_sole(hist)
    led = derive(hist, CANDIDATES)
    r = [x for x in hist[-1]["W4"] if x["symbol"] == SOLE][0]
    print(f"SOLE1467 symbol={SOLE} first_seq={r['first_arrival_seq']} "
          f"first_ts={r['first_arrival_fetch_ts']} approx_s={r['arrival_lag_approx_s']} "
          f"by_deadline={r['arrival_by_deadline']} disposition={r['disposition']} "
          f"src_lag_s={r['src_lag_s']} freshness={r['freshness_verdict']}")
    print(f"EMPTY1467 candidate_n={led['candidate_n']} deadline_batch={led['deadline_batch']} "
          f"deadline_batch_n={led['deadline_batch_n']} empty={led['empty']} "
          f"label={led['label']} pool_by_deadline=17 pool_late=3 pick_n=0 "
          f"no_candidate=0 data_missing=0")
    # 对照: 唯一准时候选非空 / 无候选 / 唯一候选未到齐(S3截断)
    ctrl_ontime = derive(hist, ["sh600127"])
    ctrl_none = derive(hist, [])
    ctrl_unarr = derive(hist[:4], CANDIDATES)
    print(f"CTRL1467 sole_ontime_batch_n={ctrl_ontime['deadline_batch_n']} "
          f"label={ctrl_ontime['label']}")
    print(f"CTRL1467 no_candidate_batch_n={ctrl_none['deadline_batch_n']} "
          f"empty={ctrl_none['empty']} label={ctrl_none['label']}")
    print(f"CTRL1467 sole_not_arrived_batch_n={ctrl_unarr['deadline_batch_n']} "
          f"cand_unfilled={ctrl_unarr['cand_unfilled_n']} label={ctrl_unarr['label']}")
    print(f"HIST1467 steps={len(hist)} ok={int(not hf)} fails={hf} "
          f"base1462_ok={int(not m62.validate_late(hist))}")

    def mut_hist(fn):
        h = copy.deepcopy(hist); fn(h)
        return int(bool(validate_sole(h)))
    def mut_led(**kw):
        bad = dict(led); bad.update(kw)
        return int(bool(validate_sole(hist, ledger=bad)))
    muts = {}
    muts["sole_promoted_to_true"] = mut_hist(
        lambda h: h[6]["W4"][17].__setitem__("arrival_by_deadline", True))
    muts["sole_backdated_before_deadline"] = mut_hist(
        lambda h: [x.update({"first_arrival_fetch_ts": "2026-12-14T09:28:59.500+08:00",
                             "arrival_lag_approx_s": 239.5,
                             "arrival_by_deadline": True})
                   for x in h[4]["W4"][17:18]])
    muts["sole_row_dropped"] = mut_hist(lambda h: h[6]["W4"].pop(17))
    muts["sole_prefilled_false_at_deadline"] = mut_hist(
        lambda h: h[3]["W4"][17].__setitem__("arrival_by_deadline", False))
    muts["sole_impersonated_arrived_at_deadline"] = mut_hist(
        lambda h: h[3]["W4"][17].update(
            {"arrival_lag_approx_s": 239.5,
             "first_arrival_fetch_ts": "2026-12-14T09:28:59.500+08:00",
             "first_arrival_seq": 3, "arrival_by_deadline": True,
             "auction_price": "SYNTH_PRESENT"}))
    muts["substitute_ontime_noncandidate"] = mut_led(
        deadline_batch=["sh600127"], deadline_batch_n=1, empty=0)
    muts["substitute_other_late"] = mut_led(
        deadline_batch=["sz002623"], deadline_batch_n=1, empty=0)
    muts["sole_counted_in_deadline_batch"] = mut_led(
        deadline_batch=[SOLE], deadline_batch_n=1, empty=0)
    muts["labelled_no_candidate"] = mut_led(label=LABEL_NO_CAND)
    muts["labelled_nonempty_pick_made"] = mut_led(
        label=LABEL_NONEMPTY, empty=0, pick_n=1)
    muts["labelled_not_arrived_missing"] = mut_led(label=LABEL_NOT_ARRIVED)
    muts["candidate_set_emptied"] = int(bool(validate_sole(hist, candidates=[])))
    muts["second_candidate_fabricated_ontime"] = int(
        bool(validate_sole(hist, candidates=[SOLE, "sh600127"])))
    muts["candidate_duplicated"] = int(
        bool(validate_sole(hist, candidates=[SOLE, SOLE])))
    muts["sole_disposition_rewritten_forced_pick"] = mut_hist(
        lambda h: h[6]["W4"][17].__setitem__("disposition", "forced_pick"))
    muts["sole_arrival_erased_at_close"] = mut_hist(
        lambda h: h[5]["W4"][17].update(
            {"arrival_lag_approx_s": UNV, "first_arrival_fetch_ts": UNV,
             "first_arrival_seq": UNV, "arrival_by_deadline": UNV}))
    muts["sole_approx_zeroed"] = mut_hist(
        lambda h: h[6]["W4"][17].__setitem__("arrival_lag_approx_s", 0.0))
    muts["sole_src_lag_filled_as_cause"] = mut_hist(
        lambda h: h[6]["W4"][17].__setitem__("src_lag_s", 31.0))
    muts["sole_freshness_pass"] = mut_hist(
        lambda h: h[6]["W4"][17].__setitem__("freshness_verdict", "pass"))
    muts["empty_label_copied_to_close_book"] = mut_hist(
        lambda h: h[5]["maskA"][0].__setitem__("arrival_by_deadline", False))
    for k, v in muts.items():
        print(f"MUT1467 {k} caught={v}")
    caught = sum(muts.values())
    print(f"SUMMARY1467 steps_ok={sum(step_ok)}/{len(step_ok)} hist_ok={int(not hf)} "
          f"mutations_caught={caught}/{len(muts)} rows=25 sole_rules={len(RULES)} "
          f"candidate_n=1 cand_late=1 deadline_batch_n=0 empty=1 pool_by_deadline=17 "
          f"pick_n=0 real_fetch=0 orders=0 counted=0 dryrun_only=1 synth=1")

if __name__ == "__main__":
    main()
