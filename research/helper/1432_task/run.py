#!/usr/bin/env python3
"""1432 三账首日实填顺序冻结（只冻结不计数，不实填真实2026-12-14数据）。

背景（1422/1427）：eps 1只 sz001234（maskA 4只中仅其 PIT epsTTM=0.4494>0）、
maskA 4只研究池、W4 20只预候选，三账空表25行，防混记校验 ok。
本脚本冻结 12-14 开盘后字段回填顺序与缺失/竞价源未就绪处置，
并以合成事件（符号值，非真实价格）校验顺序依赖与变异抓错。
纸面 only，不下单，不推仓库。
"""
from copy import deepcopy

EPS = ["sz001234"]
MASKA = ["sh603378", "sz001234", "sz002743", "sz002816"]  # 1422 BOOKS1422
W4 = ["sh600127", "sh600149", "sh600396", "sh600682", "sh600706",
      "sh600719", "sh600818", "sh601086", "sh603696", "sh603755",
      "sh603825", "sh603991", "sh605011", "sz000759", "sz001219",
      "sz001230", "sz002162", "sz002432", "sz002623", "sz003039"]  # 1422 BOOKS1422
BOOKS = {"eps": EPS, "maskA": MASKA, "W4": W4}
UNVERIFIED = "未核实"

# 冻结顺序：(步号, 名称, 账, 字段, 前置步, 时点/说明)
STEPS = [
    ("S0", "identity_freeze", "eps+maskA+W4", "book,symbol,row_id", "-", "开盘前；25行名单冻结，增删即停"),
    ("S1", "source_readiness", "all", "auction_ready,daily_ready,isST_ready,src_ts", "S0", "开盘前/09:25前；源未就绪先登记，不填值"),
    ("S2", "w4_auction_raw", "W4", "prev_close_1211,auction_price,open_price", "S1", "09:25竞价后；时效最先，只填原始值"),
    ("S3", "w4_derived", "W4", "open_ratio,in_band,disposition", "S2", "原始齐且源就绪才派生；落带口径用既有W4规则，本项不改"),
    ("S4", "maskA_close_raw", "maskA", "traded_1214,close_1214,isST_1214,sealed_LU_1214", "S1", "收盘后；研究池登记，无入场价字段"),
    ("S5", "eps_entry_raw", "eps", "traded_1214,close_1214,isST_1214,sealed_LU_1214", "S1,S4", "收盘后；与maskA同名行原始值须一致"),
    ("S6", "eps_derived", "eps", "entry_eligible,entry_price_close,disposition", "S5", "traded且非封涨停且close齐才填入场价"),
    ("S7", "cross_book_validate", "eps+maskA+W4", "counts,overlaps,leak_check", "S3,S6", "三账齐/缺失清单齐后才校验"),
    ("S8", "snapshot_missing_list", "all", "snapshot_ts,missing_list,pending_list", "S7", "冻结快照；不计数、不算收益、不下单"),
]
STEP_IDS = [s[0] for s in STEPS]
DEPS = {s[0]: ([] if s[4] == "-" else s[4].split(",")) for s in STEPS}

# 缺失/未就绪处置：(情形, 涉及字段, 处置, 禁止动作)
DISPOSITIONS = [
    ("identity_extra_or_missing", "book,symbol", "全账halt，先过防混记校验再谈回填", "不得静默增删行"),
    ("auction_source_not_ready", "auction_price,open_ratio,in_band,disposition", f"全填{UNVERIFIED}，status=pending_source", "不得用close/盘中价/昨收替代，不得记未落带/无交易"),
    ("auction_symbol_missing", "auction_price,open_ratio,in_band", f"该行{UNVERIFIED}，status=missing_symbol", "不得记out_of_band"),
    ("prev_close_missing", "open_ratio,in_band", f"ratio与in_band={UNVERIFIED}，原始auction价可留", "不得用其他日收盘替代"),
    ("daily_source_not_ready", "traded,close,sealed_LU", f"eps/maskA相关字段{UNVERIFIED}，status=pending_source", "不得用open/竞价价替代close"),
    ("traded_or_sealed_missing", "entry_eligible,entry_price_close", f"eligible={UNVERIFIED}，entry_price留空", "不得默认可入场"),
    ("close_missing", "entry_price_close", "entry_price留空，status=pending_close", "不得用open替代"),
    ("isST_placeholder_or_not_ready", "isST_1214", f"isST={UNVERIFIED}并带占位风险标记", "不得断言非ST（12-09..11占位False先例）"),
    ("maskA_eps_raw_mismatch", "sz001234 traded/close/isST/sealed", "S7校验fail，回查原始源", "不得两账各填一值"),
    ("duplicate_or_overwrite", "any filled field", "拒绝覆盖，保留首填并登记conflict", "不得后填覆盖先填"),
    ("out_of_order_fill", "derived/disposition/entry_price", "拒绝该次回填，回到前置步", "不得先派生后补原始"),
]


def validate_books(eps, maska, w4):
    """1422 风格防混记校验。"""
    fails = []
    if sorted(eps) != EPS:
        fails.append(f"eps_book!={EPS} got={sorted(eps)}")
    if len(maska) != 4:
        fails.append(f"maskA_n={len(maska)}!=4")
    if len(w4) != 20:
        fails.append(f"w4_n={len(w4)}!=20")
    if not set(eps) <= set(maska):
        fails.append("eps_not_subset_maskA")
    for a, b, na, nb in [(eps, w4, "eps", "W4"), (maska, w4, "maskA", "W4")]:
        ov = sorted(set(a) & set(b))
        if ov:
            fails.append(f"{na}_{nb}_overlap_unregistered={ov}")
    return fails


def validate_order(seq):
    """seq 为步号序列；前置步未出现或重复步即 fail。"""
    fails, seen = [], set()
    for sid in seq:
        if sid not in DEPS:
            fails.append(f"unknown_step={sid}")
            continue
        if sid in seen:
            fails.append(f"duplicate_step={sid}")
        for d in DEPS[sid]:
            if d not in seen:
                fails.append(f"{sid}_before_dep_{d}")
        seen.add(sid)
    return fails


def simulate(events):
    """合成回填状态机。events: list of dict，符号值 only。
    返回 (fails, state)。规则即冻结处置清单的可执行版。"""
    fails = []
    state = {"filled": {}, "status": {}, "counted": False}
    done_steps = set()
    src = {}
    for ev in events:
        kind = ev["kind"]
        if kind == "step":
            sid = ev["step"]
            for d in DEPS[sid]:
                if d not in done_steps:
                    fails.append(f"{sid}_before_dep_{d}")
            if sid == "S8" and ev.get("count"):
                fails.append("counting_at_snapshot_forbidden")
            done_steps.add(sid)
        elif kind == "source":
            if "S1" not in done_steps:
                fails.append("source_before_S1")
            src[ev["name"]] = ev["ready"]
        elif kind == "fill":
            book, sym, field, val = ev["book"], ev["symbol"], ev["field"], ev["value"]
            key = (book, sym, field)
            if "S0" not in done_steps:
                fails.append(f"fill_before_S0:{book}/{sym}/{field}")
            if sym not in BOOKS.get(book, []):
                fails.append(f"symbol_not_in_book:{book}/{sym}")
            if book == "maskA" and field == "entry_price_close":
                fails.append("maskA_entry_price_leak")
            if book == "W4" and field in ("auction_price", "open_ratio", "in_band", "disposition"):
                if not src.get("auction", False) and val != UNVERIFIED:
                    fails.append(f"w4_fill_while_auction_not_ready:{field}={val}")
                if ev.get("substitute"):
                    fails.append(f"w4_substitute_forbidden:{field}<-{ev['substitute']}")
                if val in ("out_of_band", "no_trade") and ev.get("missing"):
                    fails.append("missing_marked_as_no_trade")
            if field in ("open_ratio", "in_band") and ("W4", sym, "auction_price") not in state["filled"]:
                if val != UNVERIFIED:
                    fails.append(f"derived_before_raw:{field}")
            if field == "entry_price_close" and val not in ("", UNVERIFIED):
                for req in ("traded_1214", "sealed_LU_1214", "close_1214"):
                    if ("eps", sym, req) not in state["filled"]:
                        fails.append(f"entry_price_before_{req}")
                if ev.get("substitute"):
                    fails.append(f"entry_price_substitute_forbidden:<-{ev['substitute']}")
            if key in state["filled"] and state["filled"][key] != val:
                fails.append(f"overwrite_forbidden:{book}/{sym}/{field}")
                continue
            state["filled"][key] = val
        elif kind == "count":
            if "S7" not in done_steps:
                fails.append("count_before_cross_book_validate")
            fails.append("counting_forbidden_in_1432_freeze")
            state["counted"] = True
        elif kind == "books":
            fails += validate_books(ev["eps"], ev["maskA"], ev["W4"])
    return fails, state


def base_events(auction_ready=True):
    """合规合成流：符号值 SYNTH_*，非真实价格。"""
    ev = [{"kind": "step", "step": "S0"},
          {"kind": "books", "eps": EPS, "maskA": MASKA, "W4": W4},
          {"kind": "step", "step": "S1"},
          {"kind": "source", "name": "auction", "ready": auction_ready},
          {"kind": "source", "name": "daily", "ready": True},
          {"kind": "step", "step": "S2"}]
    for sym in W4:
        if auction_ready:
            ev.append({"kind": "fill", "book": "W4", "symbol": sym,
                       "field": "auction_price", "value": "SYNTH_PRESENT"})
        else:
            ev.append({"kind": "fill", "book": "W4", "symbol": sym,
                       "field": "auction_price", "value": UNVERIFIED})
    ev.append({"kind": "step", "step": "S3"})
    for sym in W4:
        v = "SYNTH_PRESENT" if auction_ready else UNVERIFIED
        ev.append({"kind": "fill", "book": "W4", "symbol": sym,
                   "field": "open_ratio", "value": v})
        ev.append({"kind": "fill", "book": "W4", "symbol": sym,
                   "field": "disposition",
                   "value": "SYNTH_PENDING_RULE" if auction_ready else UNVERIFIED})
    ev.append({"kind": "step", "step": "S4"})
    for sym in MASKA:
        for f in ("traded_1214", "close_1214", "sealed_LU_1214"):
            ev.append({"kind": "fill", "book": "maskA", "symbol": sym,
                       "field": f, "value": "SYNTH_PRESENT"})
        ev.append({"kind": "fill", "book": "maskA", "symbol": sym,
                   "field": "isST_1214", "value": UNVERIFIED})
    ev.append({"kind": "step", "step": "S5"})
    for f in ("traded_1214", "close_1214", "sealed_LU_1214"):
        ev.append({"kind": "fill", "book": "eps", "symbol": "sz001234",
                   "field": f, "value": "SYNTH_PRESENT"})
    ev.append({"kind": "fill", "book": "eps", "symbol": "sz001234",
               "field": "isST_1214", "value": UNVERIFIED})
    ev += [{"kind": "step", "step": "S6"},
           {"kind": "fill", "book": "eps", "symbol": "sz001234",
            "field": "entry_price_close", "value": "SYNTH_CLOSE"},
           {"kind": "step", "step": "S7"},
           {"kind": "step", "step": "S8"}]
    return ev


def main():
    print("FREEZE1432 signal_day=2026-12-11 fill_day=2026-12-14 "
          "eps_n=1 maskA_n=4 W4_n=20 rows=25 freeze_only=1 count=0 real_1214_filled=0")
    print("BOOKS1432 eps=['sz001234'] epsTTM_PIT_sz001234=0.4494(from1422) "
          f"maskA={sorted(MASKA)} W4_n={len(W4)}")
    for sid, name, book, fields, deps, note in STEPS:
        print(f"STEP1432 {sid} {name} book={book} fields={fields} deps={deps} note={note}")
    for case, fields, action, forbid in DISPOSITIONS:
        print(f"DISPOSE1432 case={case} fields={fields} action={action} forbid={forbid}")

    bf = validate_books(EPS, MASKA, W4)
    print(f"VALIDATE1432 case=books_real_1211 ok={int(not bf)} fails={bf}")
    of = validate_order(STEP_IDS)
    print(f"VALIDATE1432 case=frozen_order ok={int(not of)} fails={of} seq={','.join(STEP_IDS)}")

    for label, ready in [("synth_all_ready", True), ("synth_auction_not_ready", False)]:
        fails, st = simulate(base_events(auction_ready=ready))
        w4_unv = sum(1 for (b, s, f), v in st["filled"].items()
                     if b == "W4" and v == UNVERIFIED)
        print(f"SIM1432 case={label} ok={int(not fails)} fails={fails} "
              f"filled={len(st['filled'])} w4_unverified_fields={w4_unv} counted={int(st['counted'])}")

    # 变异：错序 / 混账 / 假填 / 替代 / 提前计数，须全抓
    muts = {}
    muts["order_S3_before_S2"] = validate_order(["S0", "S1", "S3", "S2", "S4", "S5", "S6", "S7", "S8"])
    muts["order_S6_before_S5"] = validate_order(["S0", "S1", "S2", "S3", "S4", "S6", "S5", "S7", "S8"])
    muts["order_skip_S1_source"] = validate_order(["S0", "S2", "S3", "S4", "S5", "S6", "S7", "S8"])
    muts["order_S8_before_S7"] = validate_order(["S0", "S1", "S2", "S3", "S4", "S5", "S6", "S8", "S7"])
    e = base_events(auction_ready=False)
    e.insert(6, {"kind": "fill", "book": "W4", "symbol": W4[0],
                 "field": "auction_price", "value": "SYNTH_FAKE"})
    muts["auction_not_ready_fake_fill"] = simulate(e)[0]
    e = base_events(auction_ready=False)
    e.insert(6, {"kind": "fill", "book": "W4", "symbol": W4[0], "field": "auction_price",
                 "value": "SYNTH_CLOSE", "substitute": "close"})
    muts["auction_substitute_close"] = simulate(e)[0]
    e = base_events()
    e.insert(6, {"kind": "fill", "book": "W4", "symbol": W4[0], "field": "disposition",
                 "value": "out_of_band", "missing": True})
    muts["missing_marked_out_of_band"] = simulate(e)[0]
    e = base_events()
    e.insert(6, {"kind": "fill", "book": "eps", "symbol": "sh603378",
                 "field": "close_1214", "value": "SYNTH_PRESENT"})
    muts["maskA_name_leaks_eps"] = simulate(e)[0]
    e = base_events()
    e.insert(6, {"kind": "fill", "book": "eps", "symbol": W4[0],
                 "field": "close_1214", "value": "SYNTH_PRESENT"})
    muts["w4_name_leaks_eps"] = simulate(e)[0]
    e = base_events()
    e.append({"kind": "fill", "book": "maskA", "symbol": "sh603378",
              "field": "entry_price_close", "value": "SYNTH_CLOSE"})
    muts["maskA_entry_price"] = simulate(e)[0]
    e = base_events()
    e.append({"kind": "fill", "book": "eps", "symbol": "sz001234",
              "field": "close_1214", "value": "SYNTH_OTHER"})
    muts["overwrite_close"] = simulate(e)[0]
    e = [{"kind": "step", "step": "S0"}, {"kind": "step", "step": "S1"},
         {"kind": "source", "name": "auction", "ready": True},
         {"kind": "fill", "book": "eps", "symbol": "sz001234",
          "field": "entry_price_close", "value": "SYNTH_CLOSE"}]
    muts["entry_price_before_raw"] = simulate(e)[0]
    e = base_events()
    e.insert(2, {"kind": "count"})
    muts["count_before_validate"] = simulate(e)[0]
    muts["books_eps_leak"] = validate_books(["sh603378", "sz001234"], MASKA, W4)
    muts["books_w4_overlap_eps"] = validate_books(EPS, MASKA, W4[:-1] + ["sz001234"])

    caught = 0
    for name, fails in muts.items():
        ok = bool(fails)
        caught += ok
        print(f"MUT1432 case={name} caught={int(ok)} fails={fails}")
    print(f"SUMMARY1432 steps={len(STEPS)} dispositions={len(DISPOSITIONS)} rows=25 "
          f"eps=1 maskA=4 W4=20 books_ok={int(not bf)} order_ok={int(not of)} "
          f"mutations_caught={caught}/{len(muts)} freeze_only=1 counted=0")
    print("NOTE1432 freeze only: no real 2026-12-14 values filled, no counting, "
          "no passing candidate; auction not ready => W4 fields unverified, never substituted. Paper only.")
    print("DONE1432")


if __name__ == "__main__":
    main()
