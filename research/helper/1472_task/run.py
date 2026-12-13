#!/usr/bin/env python3
"""1472 12-14三账空账后迟到到齐处置干跑: deadline空账已判定后,
迟到唯一候选到齐的标注与不回填演练. 只干跑不实抓不联网不计数;
全部时刻/批次/候选为合成(SYNTH), real_fetch=0.
与1467分工: 1467判定截止时空账; 本项只管判定之后——判定记录冻结
不可改写, 迟到到齐只append一条标注细化原因, 不回填deadline批/
截止快照/pick, 收盘与复抓不重开. 复用1467校验器(内含1462/1457).
"""
import copy, importlib.util, pathlib

BASE = pathlib.Path(__file__).resolve().parents[2]
def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, BASE / rel)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod
m67 = load("r1467", "helper-0917-1213/1467_task/run.py")  # 空账判定 U1-U8
m, SOLE, CANDIDATES = m67.m, m67.SOLE, m67.CANDIDATES
UNV = m.UNV
JUDGED_AT = "2026-12-14T09:29:00.000+08:00"   # 合成截止判定时刻
LABEL_PENDING = m67.LABEL_PENDING              # 判定当时: 未到齐
LABEL_LATE = m67.LABEL_LATE                    # 迟到标注后: 迟到排除

RULES = [
 "V1 判定冻结: S3(09:29:00)空账判定记录(seq=1, batch=[], label=not_arrived_by_deadline)一经写入不可改写/删除/倒填, 迟到到齐后逐字段不变",
 "V2 只append标注: 迟到到齐(S4 09:29:31, approx=271.0)只新增一条late_annotation(seq=2, ref=1), 标注字段与原行arrival四字段逐字一致, by_deadline=False",
 "V3 不回填批: 标注后deadline_batch仍=[], batch_n=0, empty=1; 不得把迟到候选补进批内, 不得拿准时非候选/其余迟到笔替补",
 "V4 不回填快照: S3截止快照中候选arrival四字段恒未核实, 不得用迟到时刻回写快照冒充截止前到齐, 不得晋升by_deadline=True",
 "V5 标签只细化不反转: pending->not_arrived_by_deadline->late_excluded单向; 不得改判nonempty/no_candidate/数据缺失, 不得退回pending",
 "V6 标注不产生交易: 迟到标注不产生pick/order(pick_n=0, orders=0), 不改写disposition(恒未核实), 不因唯一候选迟到到齐而补选",
 "V7 收盘/复抓不重开: S5收盘与S6复抓只append确认(seq=3, label不变), 不重开deadline批, 重复迟到轮询不新增第二条标注(first_seq恒4)",
 "V8 原因不编+隔离: src_ts/src_lag_s/freshness恒未核实, lag_label恒approx_arrival_not_src_lag_未核实, eps/maskA arrival恒未核实, 标注不复制到收盘账",
]

def build_timeline(hist):
    """判定(seq1) -> 迟到标注(seq2) -> 收盘确认(seq3), append-only."""
    r = [x for x in hist[-1]["W4"] if x["symbol"] == SOLE][0]
    return [
        {"kind": "judgment", "seq": 1, "at": JUDGED_AT, "locked": 1,
         "candidate_n": 1, "deadline_batch": [], "deadline_batch_n": 0,
         "empty": 1, "label": LABEL_PENDING, "pick_n": 0},
        {"kind": "late_annotation", "seq": 2, "ref": 1, "symbol": SOLE,
         "first_seq": r["first_arrival_seq"], "first_ts": r["first_arrival_fetch_ts"],
         "approx_s": r["arrival_lag_approx_s"], "by_deadline": r["arrival_by_deadline"],
         "label_after": LABEL_LATE, "backfilled": 0, "pick_n": 0},
        {"kind": "close_confirmation", "seq": 3, "ref": 1,
         "label": LABEL_LATE, "deadline_batch_n": 0, "empty": 1,
         "reopened": 0, "pick_n": 0},
    ]

def validate_post(hist, timeline=None, candidates=None):
    candidates = CANDIDATES if candidates is None else candidates
    fails = list(m67.validate_sole(hist, candidates=candidates))  # 1467 U1-U8
    want_tl = build_timeline(hist)
    tl = want_tl if timeline is None else timeline
    if tl != want_tl:
        fails.append(f"timeline_mismatch:claimed={tl} derived={want_tl}")
    # V1/V2/V7 结构: 恰3条, seq单调, 标注/确认都引用判定seq1
    if [t.get("kind") for t in tl] != ["judgment", "late_annotation",
                                       "close_confirmation"]:
        fails.append("timeline_kinds_wrong")
    if [t.get("seq") for t in tl] != [1, 2, 3]:
        fails.append("timeline_seq_not_append_only_1_2_3")
    if len(tl) == 3 and (tl[1].get("ref") != 1 or tl[2].get("ref") != 1):
        fails.append("annotation_not_referencing_judgment")
    # V1 判定冻结本体
    if tl and tl[0] != want_tl[0]:
        fails.append("judgment_record_rewritten")
    # V3/V5/V6 标注后账面
    led = m67.derive(hist, candidates)
    if led["deadline_batch"] != [] or led["deadline_batch_n"] != 0 \
            or led["empty"] != 1 or led["label"] != LABEL_LATE \
            or led["pick_n"] != 0:
        fails.append(f"post_annotation_ledger_wrong:{led}")
    # V4 截止快照未被回填
    s3 = [r for r in hist[3]["W4"] if r["symbol"] == SOLE][0]
    if s3["first_arrival_seq"] != UNV or s3["first_arrival_fetch_ts"] != UNV \
            or s3["arrival_lag_approx_s"] != UNV \
            or s3["arrival_by_deadline"] != UNV:
        fails.append("deadline_snapshot_backfilled")
    # V2 标注与原行逐字一致
    r = [x for x in hist[-1]["W4"] if x["symbol"] == SOLE][0]
    if len(tl) >= 2:
        a = tl[1]
        if a.get("symbol") != SOLE or a.get("first_seq") != r["first_arrival_seq"] \
                or a.get("first_ts") != r["first_arrival_fetch_ts"] \
                or a.get("approx_s") != r["arrival_lag_approx_s"] \
                or a.get("by_deadline") is not False \
                or a.get("backfilled") != 0 or a.get("pick_n") != 0:
            fails.append("late_annotation_mismatch_or_backfilled")
    return fails

def main():
    hist = m.build_history()
    tl = build_timeline(hist)
    frozen_judgment = copy.deepcopy(tl[0])
    for rule in RULES:
        print(f"RULE1472 {rule}")
    # 五阶段: 待定 -> 判定空账 -> 迟到标注 -> 收盘确认 -> 复抓确认
    phases = [
        ("P0_pre_deadline_pending", hist[:3], 0,
         "deadline_batch_pending__sole_candidate_not_arrived_未核实"),
        ("P1_deadline_judged_empty", hist[:4], 1, LABEL_PENDING),
        ("P2_late_arrived_annotated", hist[:5], 2, LABEL_LATE),
        ("P3_close_confirmed", hist[:6], 3, LABEL_LATE),
        ("P4_refetch_confirmed", hist[:7], 3, LABEL_LATE),
    ]
    step_ok = []
    for lab, prefix, tl_n, label in phases:
        led = m67.derive(prefix, CANDIDATES)
        ok = int(led["deadline_batch_n"] == 0 and led["pick_n"] == 0
                 and led["candidate_n"] == 1)
        step_ok.append(ok)
        print(f"STEP1472 {lab} ok={ok} timeline_n={tl_n} "
              f"candidate_n={led['candidate_n']} cand_arrived={led['cand_arrived_n']} "
              f"cand_late={led['cand_late_n']} cand_unfilled={led['cand_unfilled_n']} "
              f"deadline_batch_n={led['deadline_batch_n']} empty={led['empty']} "
              f"label={label} pick_n={led['pick_n']}")
    hf = validate_post(hist, tl)
    j, a, c = tl
    print(f"JUDGE1472 seq={j['seq']} at={j['at']} locked={j['locked']} "
          f"deadline_batch={j['deadline_batch']} label={j['label']} "
          f"unchanged_after_late={int(tl[0] == frozen_judgment)}")
    print(f"ANNOT1472 seq={a['seq']} ref={a['ref']} symbol={a['symbol']} "
          f"first_seq={a['first_seq']} first_ts={a['first_ts']} "
          f"approx_s={a['approx_s']} by_deadline={a['by_deadline']} "
          f"label_after={a['label_after']} backfilled={a['backfilled']} pick_n={a['pick_n']}")
    s3 = [r for r in hist[3]["W4"] if r["symbol"] == SOLE][0]
    print(f"NOBACKFILL1472 snapshot_first_seq={s3['first_arrival_seq']} "
          f"snapshot_by_deadline={s3['arrival_by_deadline']} "
          f"deadline_batch=[] deadline_batch_n=0 empty=1 pick_n=0 "
          f"close_reopened={c['reopened']} timeline_n={len(tl)}")
    # 对照: 准时候选无空账判定 / 无候选不生成迟到标注 / 候选永未到齐无标注
    ctrl_ontime = m67.derive(hist, ["sh600127"])
    ctrl_none = m67.derive(hist, [])
    ctrl_unarr = m67.derive(hist[:4], CANDIDATES)
    print(f"CTRL1472 sole_ontime_batch_n={ctrl_ontime['deadline_batch_n']} "
          f"label={ctrl_ontime['label']} empty_judgment=0")
    print(f"CTRL1472 no_candidate_batch_n={ctrl_none['deadline_batch_n']} "
          f"label={ctrl_none['label']} late_annotation=0")
    print(f"CTRL1472 sole_never_arrived_batch_n={ctrl_unarr['deadline_batch_n']} "
          f"cand_unfilled={ctrl_unarr['cand_unfilled_n']} "
          f"label={ctrl_unarr['label']} late_annotation=0")
    print(f"HIST1472 steps={len(hist)} phases={len(phases)} ok={int(not hf)} "
          f"fails={hf} base1467_ok={int(not m67.validate_sole(hist))}")

    def mut_hist(fn):
        h = copy.deepcopy(hist); fn(h)
        return int(bool(validate_post(h, build_timeline(h))))
    def mut_tl(fn):
        t = copy.deepcopy(tl); fn(t)
        return int(bool(validate_post(hist, t)))
    muts = {}
    muts["backfill_late_into_deadline_batch"] = mut_tl(
        lambda t: t[0].update({"deadline_batch": [SOLE], "deadline_batch_n": 1,
                               "empty": 0}))
    muts["judgment_label_retro_rewritten"] = mut_tl(
        lambda t: t[0].__setitem__("label", LABEL_LATE))
    muts["judgment_record_deleted"] = mut_tl(lambda t: t.pop(0))
    muts["judgment_unlocked"] = mut_tl(lambda t: t[0].__setitem__("locked", 0))
    muts["annotation_before_judgment"] = mut_tl(
        lambda t: t.__setitem__(slice(None), [t[1], t[0], t[2]]))
    muts["annotation_seq_duplicated"] = mut_tl(
        lambda t: t.append(copy.deepcopy(t[1])))
    muts["annotation_ref_wrong"] = mut_tl(lambda t: t[1].__setitem__("ref", 99))
    muts["annotation_backfilled_flag"] = mut_tl(
        lambda t: t[1].__setitem__("backfilled", 1))
    muts["annotation_pick_made"] = mut_tl(lambda t: t[1].__setitem__("pick_n", 1))
    muts["annotation_ts_mismatch"] = mut_tl(
        lambda t: t[1].__setitem__("first_ts", "2026-12-14T09:28:59.500+08:00"))
    muts["annotation_erased"] = mut_tl(lambda t: t.pop(1))
    muts["label_reversed_to_pending"] = mut_tl(
        lambda t: t[2].__setitem__("label",
            "deadline_batch_pending__sole_candidate_not_arrived_未核实"))
    muts["close_reopens_batch"] = mut_tl(
        lambda t: t[2].update({"reopened": 1, "deadline_batch_n": 1, "empty": 0}))
    muts["snapshot_backfilled_with_late_ts"] = mut_hist(
        lambda h: h[3]["W4"][17].update(
            {"first_arrival_fetch_ts": "2026-12-14T09:29:31.000+08:00",
             "first_arrival_seq": 4, "arrival_lag_approx_s": 271.0,
             "arrival_by_deadline": False}))
    muts["sole_promoted_to_true"] = mut_hist(
        lambda h: h[6]["W4"][17].__setitem__("arrival_by_deadline", True))
    muts["sole_disposition_forced_pick"] = mut_hist(
        lambda h: h[6]["W4"][17].__setitem__("disposition", "forced_pick"))
    muts["sole_approx_zeroed"] = mut_hist(
        lambda h: h[6]["W4"][17].__setitem__("arrival_lag_approx_s", 0.0))
    muts["sole_src_lag_filled_as_cause"] = mut_hist(
        lambda h: h[6]["W4"][17].__setitem__("src_lag_s", 31.0))
    muts["sole_freshness_pass"] = mut_hist(
        lambda h: h[6]["W4"][17].__setitem__("freshness_verdict", "pass"))
    muts["annotation_copied_to_close_book"] = mut_hist(
        lambda h: h[5]["maskA"][0].__setitem__("arrival_by_deadline", False))
    for k, v in muts.items():
        print(f"MUT1472 {k} caught={v}")
    caught = sum(muts.values())
    print(f"SUMMARY1472 phases_ok={sum(step_ok)}/{len(step_ok)} hist_ok={int(not hf)} "
          f"mutations_caught={caught}/{len(muts)} rows=25 post_rules={len(RULES)} "
          f"timeline_n={len(tl)} judgment_locked=1 backfilled=0 "
          f"candidate_n=1 cand_late=1 deadline_batch_n=0 empty=1 pick_n=0 "
          f"real_fetch=0 orders=0 counted=0 dryrun_only=1 synth=1")

if __name__ == "__main__":
    main()
