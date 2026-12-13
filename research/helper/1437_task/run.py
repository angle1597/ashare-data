#!/usr/bin/env python3
"""1437 12-14竞价源就绪干跑：合成时间戳演练延迟/缺失/403-429三分支。

按1432冻结顺序 S0..S8 与处置清单（auction_source_not_ready /
auction_symbol_missing 等）只干跑不实抓：全部事件为合成时间戳+符号值，
real_fetch=0、orders=0、counted=0。阈值（新鲜度/轮询间隔/截止）为干跑
演练参数，非策略参数，不改W4落带口径。纸面only。
"""
from copy import deepcopy

W4_N = 20  # 1432 W4预候选20只
UNVERIFIED = "未核实"
# 干跑演练参数（合成，非策略参数）：09:25:00为t0
FRESH_MAX_LAG_S = 30     # src_ts距轮询时刻<=30s视为新鲜
POLL_MIN_INTERVAL_S = 30  # 轮询间隔下限，防重试风暴
CUTOFF_T_S = 240          # t0+240s=09:29:00后到齐也不再派生（防迟到追开盘）
STEPS = ["S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8"]
DEPS = {"S0": [], "S1": ["S0"], "S2": ["S1"], "S3": ["S2"], "S4": ["S1"],
        "S5": ["S1", "S4"], "S6": ["S5"], "S7": ["S3", "S6"], "S8": ["S7"]}

BRANCHES = [
    ("baseline_ready", "t+5新鲜且20/20齐", "S1 ready→S2原始→S3派生，正常走"),
    ("delay", "t+5/t+35 src_ts陈旧，t+65新鲜齐", "陈旧期不填不派生，按>=30s间隔轮询；截止前到齐才S2→S3，记latency"),
    ("delay_past_cutoff", "截止09:29后才到齐", "全填未核实 status=pending_source，不迟到派生、不追开盘"),
    ("missing_partial", "新鲜但仅17/20，3只缺失", "17只正常S2→S3；3只未核实 status=missing_symbol，不得记out_of_band"),
    ("missing_all", "新鲜时间戳但0/20", "等同源未就绪：全未核实 pending_source，不得记无交易"),
    ("http_403", "轮询返回403", "立即停：零重试、零绕过，全未核实 pending_source，记录待人工"),
    ("http_429", "轮询返回429", "立即停：零重试、零绕过，全未核实 pending_source，记录待人工"),
]


def simulate(events):
    """合成事件状态机。event kinds: step/poll/fill/derive/count/order。
    poll: {t, http, src_lag_s, present}  t为距09:25:00秒数（合成）。
    返回 (fails, state)。"""
    fails = []
    st = {"filled": {}, "status": {}, "polls": 0, "ready": False,
          "stopped_http": None, "latency_s": None, "counted": False,
          "orders": 0, "present": 0}
    done, last_poll_t = set(), None
    for ev in events:
        k = ev["kind"]
        if k == "step":
            sid = ev["step"]
            for d in DEPS[sid]:
                if d not in done:
                    fails.append(f"{sid}_before_dep_{d}")
            done.add(sid)
        elif k == "poll":
            if "S1" not in done:
                fails.append("poll_before_S1")
            if st["stopped_http"] is not None:
                fails.append(f"poll_after_http_{st['stopped_http']}_forbidden")
            if last_poll_t is not None and ev["t"] - last_poll_t < POLL_MIN_INTERVAL_S:
                fails.append(f"poll_interval_{ev['t']-last_poll_t}s_lt_{POLL_MIN_INTERVAL_S}s_storm")
            last_poll_t = ev["t"]
            st["polls"] += 1
            if ev.get("bypass"):
                fails.append("bypass_attempt_forbidden")
            if ev["http"] in (403, 429):
                st["stopped_http"] = ev["http"]
                st["ready"] = False
            elif ev["http"] != 200:
                fails.append(f"unexpected_http_{ev['http']}")
            else:
                fresh = ev["src_lag_s"] <= FRESH_MAX_LAG_S
                if fresh and ev["present"] > 0 and ev["t"] <= CUTOFF_T_S:
                    if not st["ready"]:
                        st["latency_s"] = ev["t"]
                    st["ready"] = True
                    st["present"] = ev["present"]
                elif fresh and ev["present"] > 0 and ev["t"] > CUTOFF_T_S:
                    st["ready"] = False  # 迟到到齐不派生
                    st["status"]["_all"] = "pending_source_past_cutoff"
                else:
                    st["ready"] = False
                    if fresh and ev["present"] == 0:
                        st["status"]["_all"] = "pending_source"
        elif k == "fill":
            sym, field, val = ev["symbol"], ev["field"], ev["value"]
            key = (sym, field)
            if "S2" not in done:
                fails.append(f"fill_before_S2:{sym}/{field}")
            if val != UNVERIFIED:
                if st["stopped_http"] is not None:
                    fails.append(f"fill_after_http_{st['stopped_http']}:{sym}/{field}")
                if not st["ready"]:
                    fails.append(f"fill_while_not_ready:{sym}/{field}={val}")
                if ev.get("stale"):
                    fails.append(f"fill_from_stale_src:{sym}/{field}")
                if ev.get("substitute"):
                    fails.append(f"substitute_forbidden:{field}<-{ev['substitute']}")
                if ev.get("t", 0) > CUTOFF_T_S:
                    fails.append(f"fill_past_cutoff:{sym}/{field}")
            if val in ("out_of_band", "no_trade") and ev.get("missing"):
                fails.append("missing_marked_as_no_trade")
            if key in st["filled"] and st["filled"][key] != val:
                fails.append(f"overwrite_forbidden:{sym}/{field}")
                continue
            st["filled"][key] = val
            if ev.get("status"):
                st["status"][sym] = ev["status"]
        elif k == "derive":
            if "S3" not in done:
                fails.append("derive_before_S3")
            if not st["ready"]:
                fails.append("derive_while_not_ready")
            if ev.get("t", 0) > CUTOFF_T_S:
                fails.append("derive_past_cutoff")
        elif k == "count":
            fails.append("counting_forbidden_in_1437_dryrun")
            st["counted"] = True
        elif k == "order":
            fails.append("order_forbidden_paper_only")
            st["orders"] += 1
    return fails, st


SYMS = [f"SYNTH_W4_{i:02d}" for i in range(W4_N)]  # 合成符号，非真实代码填值


def branch_events(name):
    """各分支合规合成流：S0→S1→轮询→S2填→S3派生→S4..S8（收盘段不受竞价影响）。"""
    ev = [{"kind": "step", "step": "S0"}, {"kind": "step", "step": "S1"}]
    def poll(t, http=200, lag=5, present=20, **kw):
        return {"kind": "poll", "t": t, "http": http, "src_lag_s": lag,
                "present": present, **kw}
    def fills(present_syms, missing_syms, t, miss_status="missing_symbol"):
        out = [{"kind": "step", "step": "S2"}]
        for s in present_syms:
            out.append({"kind": "fill", "symbol": s, "field": "auction_price",
                        "value": "SYNTH_PRESENT", "t": t})
        for s in missing_syms:
            out.append({"kind": "fill", "symbol": s, "field": "auction_price",
                        "value": UNVERIFIED, "t": t, "missing": True,
                        "status": miss_status})
            out.append({"kind": "fill", "symbol": s, "field": "disposition",
                        "value": UNVERIFIED, "t": t, "missing": True,
                        "status": miss_status})
        out.append({"kind": "step", "step": "S3"})
        if present_syms:
            out.append({"kind": "derive", "t": t})
        return out
    tail = [{"kind": "step", "step": s} for s in ("S4", "S5", "S6", "S7", "S8")]
    if name == "baseline_ready":
        ev += [poll(5)] + fills(SYMS, [], 5)
    elif name == "delay":
        ev += [poll(5, lag=300, present=20), poll(35, lag=270, present=20),
               poll(65, lag=5, present=20)] + fills(SYMS, [], 65)
    elif name == "delay_past_cutoff":
        ev += [poll(5, lag=300), poll(35, lag=270), poll(65, lag=240),
               poll(95, lag=210), poll(125, lag=180), poll(155, lag=150),
               poll(185, lag=120), poll(215, lag=90), poll(245, lag=5)]
        ev += fills([], SYMS, 245, miss_status="pending_source")
        # 迟到分支不派生：去掉derive（fills在present为空时本就不加）
    elif name == "missing_partial":
        ev += [poll(5, present=17)] + fills(SYMS[:17], SYMS[17:], 5)
    elif name == "missing_all":
        ev += [poll(5, present=0)] + fills([], SYMS, 5, miss_status="pending_source")
    elif name in ("http_403", "http_429"):
        code = 403 if name == "http_403" else 429
        ev += [poll(5, http=code, lag=0, present=0)]
        ev += fills([], SYMS, 5, miss_status="pending_source")
    return ev + tail


def main():
    print("DRYRUN1437 fill_day=2026-12-14 t0=09:25:00 synth_timestamps=1 "
          "real_fetch=0 orders=0 counted=0 paper_only=1")
    print(f"PARAM1437 fresh_max_lag_s={FRESH_MAX_LAG_S} "
          f"poll_min_interval_s={POLL_MIN_INTERVAL_S} cutoff_t_s={CUTOFF_T_S} "
          f"(cutoff=09:29:00) W4_n={W4_N} drill_params_not_strategy=1")
    for name, scen, action in BRANCHES:
        print(f"BRANCH1437 case={name} scenario={scen} action={action} "
              f"forbid=替代价/记未落带/重试风暴/绕过/迟到追开盘")
    results = {}
    for name, _, _ in BRANCHES:
        fails, st = simulate(branch_events(name))
        present = sum(1 for (s, f), v in st["filled"].items()
                      if f == "auction_price" and v != UNVERIFIED)
        unv = sum(1 for (s, f), v in st["filled"].items()
                  if f == "auction_price" and v == UNVERIFIED)
        results[name] = (fails, st)
        print(f"SIM1437 case={name} ok={int(not fails)} fails={fails} "
              f"polls={st['polls']} latency_s={st['latency_s']} "
              f"present={present} unverified={unv} "
              f"stopped_http={st['stopped_http']} counted={int(st['counted'])} "
              f"orders={st['orders']}")

    # 变异：每条须被抓
    muts = {}
    e = branch_events("http_429"); e.insert(3, {"kind": "poll", "t": 35, "http": 200, "src_lag_s": 5, "present": 20})
    muts["retry_after_429"] = simulate(e)[0]
    e = branch_events("http_403"); e.insert(3, {"kind": "poll", "t": 35, "http": 200, "src_lag_s": 5, "present": 20, "bypass": True})
    muts["bypass_after_403"] = simulate(e)[0]
    e = branch_events("delay"); e.insert(3, {"kind": "step", "step": "S2"})
    e.insert(4, {"kind": "fill", "symbol": SYMS[0], "field": "auction_price", "value": "SYNTH_STALE", "t": 5, "stale": True})
    muts["fill_from_stale_during_delay"] = simulate(e)[0]
    e = branch_events("delay"); e.insert(3, {"kind": "step", "step": "S3"}); e.insert(4, {"kind": "derive", "t": 5})
    muts["derive_before_fresh"] = simulate(e)[0]
    e = branch_events("delay_past_cutoff")
    e.append({"kind": "fill", "symbol": SYMS[0], "field": "auction_price", "value": "SYNTH_LATE", "t": 245})
    muts["late_fill_past_cutoff"] = simulate(e)[0]
    e = branch_events("missing_partial")
    e.append({"kind": "fill", "symbol": SYMS[19], "field": "disposition", "value": "out_of_band", "t": 5, "missing": True})
    muts["missing_marked_out_of_band"] = simulate(e)[0]
    e = branch_events("missing_partial")
    e.append({"kind": "fill", "symbol": SYMS[19], "field": "auction_price", "value": "SYNTH_CLOSE", "t": 5, "substitute": "close"})
    muts["missing_substitute_close"] = simulate(e)[0]
    e = branch_events("missing_all")
    e.append({"kind": "fill", "symbol": SYMS[0], "field": "auction_price", "value": "SYNTH_FAKE", "t": 5})
    muts["missing_all_fake_fill"] = simulate(e)[0]
    e = branch_events("http_403")
    e.append({"kind": "fill", "symbol": SYMS[0], "field": "auction_price", "value": "SYNTH_FAKE", "t": 5})
    muts["fill_after_403"] = simulate(e)[0]
    e = branch_events("delay"); e.insert(3, {"kind": "poll", "t": 10, "http": 200, "src_lag_s": 295, "present": 20})
    muts["poll_storm_5s_interval"] = simulate(e)[0]
    e = branch_events("baseline_ready"); e.insert(2, {"kind": "count"})
    muts["count_in_dryrun"] = simulate(e)[0]
    e = branch_events("baseline_ready"); e.append({"kind": "order"})
    muts["order_in_dryrun"] = simulate(e)[0]
    e = branch_events("baseline_ready")
    e.append({"kind": "fill", "symbol": SYMS[0], "field": "auction_price", "value": "SYNTH_OTHER", "t": 5})
    muts["overwrite_auction_price"] = simulate(e)[0]
    e = [x for x in branch_events("baseline_ready") if x != {"kind": "step", "step": "S1"}]
    muts["skip_S1_readiness"] = simulate(e)[0]
    e = branch_events("delay_past_cutoff"); e.append({"kind": "derive", "t": 245})
    muts["derive_past_cutoff"] = simulate(e)[0]

    caught = 0
    for name, fails in muts.items():
        caught += bool(fails)
        print(f"MUT1437 case={name} caught={int(bool(fails))} fails={fails}")
    ok_branches = sum(1 for f, _ in results.values() if not f)
    print(f"SUMMARY1437 branches={len(BRANCHES)} branches_ok={ok_branches}/{len(BRANCHES)} "
          f"mutations_caught={caught}/{len(muts)} real_fetch=0 orders=0 counted=0 dryrun_only=1")
    print("NOTE1437 dry-run only with synthetic timestamps: no real 2026-12-14 "
          "auction fetch, no values filled, no counting, no passing candidate; "
          "delay/missing/403-429 all degrade to unverified, never substituted, "
          "never retried after 403/429. Paper only.")
    print("DONE1437")


if __name__ == "__main__":
    main()
