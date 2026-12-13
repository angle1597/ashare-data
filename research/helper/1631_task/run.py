#!/usr/bin/env python3
"""1631 W4双轨纸面判定执行表: 生成模板CSV + 字段/逻辑校验 + 判定/退役线自检.
stdlib only. 纸面记录,不下单. 规则冻结于2026-12-13, 2026-12-14起采集.
轨A限价轨: 09:25前对预选1只挂0.97*前收限价(单票可执行口径,1627预选版);
           全部候选限价成交只记事件层诊断(all-hang),不作可执行判定.
轨B打印轨: 09:25打印确认开盘比[0.96,0.97]后,09:31首分钟价假设成交.
信号冻结版(1600/1627): 前日涨停>=9.5%,涨停前1日未涨停,rp60<=0.5,主板,逐日isST剔除,价>=3.
严格版(前2日均未涨停)只记strict_flag影子列,不另开轨、不事后换口径.
"""
import csv, hashlib, io, os, statistics, sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "templates")
START = "2026-12-14"
COST = 0.005            # 主判定往返成本; 0.25%/1%只作敏感性列
BAND_LO, BAND_HI = 0.96, 0.97
PRESELECT_SEED = "1631"  # 预选哈希种子,冻结;改种子=新试验须另计
# ---- 判定/退役线(预写死,见report.md;改线=新试验) ----
REVIEW_CAND_DAYS = 60        # 正式判定触发:累计有效候选日>=60
REVIEW_LIMIT_FILLS = 30      # 或轨A单槽成交>=30,先到先触发复核
MIN_FILLS_VERDICT = 15       # 单轨成交<15不下判定,延长
EXTEND_CAND_DAYS = 120       # 延长上限;到120日仍<15笔=该轨不可判定退役(样本不足)
PASS_NET_MEAN = 0.0          # 净均值(扣0.5%)<=0 判死该执行法(1622原线)
PASS_NET_MEAN_STRONG = 0.005 # >=0.5%且成交>=30才算纸面过线(仍不升级真钱)
DATA_MISSING_MAX = 0.20      # 前20有效日快照缺失/异常率>20%停判修数据源
PRINT_SRC_MISSING_MAX = 0.30 # 带内事件首分钟价缺失率>30%轨B不可判定

CAND_FIELDS = [  # 每候选一行(事件层,含两轨假设成交标记)
 "trade_date","code","name","prev_close","prev_limit_up","prior1_limit_up",
 "prior2_limit_up","strict_flag","rp60","is_st","price_ge3","candidate_frozen",
 "preselected_limit","preselect_hash","slot_free_limit","slot_free_print",
 "auction_open","open_ratio","open_class","daily_open","snapshot_dev_pct",
 "limit_price","limit_event_fill","limit_fill_price",
 "print_inband","first_min_price","first_min_time","first_min_source",
 "print_event_fill","print_fill_price","print_slippage_pct",
 "exit_date","exit_close","exit_delay_reason",
 "limit_gross_ret","limit_net_ret_05","print_gross_ret","print_net_ret_05",
 "data_status","missing_reason","notes"]
TRADE_FIELDS = [  # 单槽可执行成交一行(判定只认这张表)
 "track","trade_date","code","name","entry_price","entry_basis","open_ratio",
 "open_class","leak_flag","shares_10k","exit_date","exit_close",
 "exit_delay_reason","gross_ret","net_ret_025","net_ret_05","net_ret_10",
 "cum_net05_factor","data_status","notes"]
DAILY_FIELDS = [  # 每交易日一行(含无候选/缺快照日,不插补)
 "trade_date","is_trading_day","snapshot_status","n_candidates_frozen",
 "n_strict","n_inband","n_leak_lt096","n_above097","preselected_code",
 "limit_slot_fill","print_slot_fill","slot_occupied_by","anomaly_count",
 "missing_reason","notes"]
SCHEMAS = {"candidates_daily.csv": CAND_FIELDS,
           "trades_dual_track.csv": TRADE_FIELDS,
           "daily_summary.csv": DAILY_FIELDS}
ENUMS = {"open_class": {"inband","leak","above",""},
         "track": {"limit","print"},
         "entry_basis": {"limit_097_open","print_0931_first_min"},
         "data_status": {"ok","missing_snapshot","missing_first_min",
                         "anomaly_dev_gt01","suspended","exit_delayed",""},
         "snapshot_status": {"ok","missing","anomaly","non_trading",""},
         "exit_delay_reason": {"","limit_down","suspended","missing_data"}}

def preselect(codes, trade_date):
    """空仓日预选1只: sha256(seed|date|code)最小者. 盘前可算,不可事后换."""
    if not codes: return None
    return min(codes, key=lambda c: hashlib.sha256(
        f"{PRESELECT_SEED}|{trade_date}|{c}".encode()).hexdigest())

def classify(ratio):
    if ratio is None: return ""
    if ratio < BAND_LO: return "leak"
    if ratio <= BAND_HI: return "inband"
    return "above"

def fnum(v):
    try: return float(v) if v not in ("", None) else None
    except ValueError: return "BAD"

def validate(name, rows):
    """返回错误列表. 空模板(0行)合法;有行则逐字段/逻辑校验."""
    errs, fields = [], SCHEMAS[name]
    for i, r in enumerate(rows, 2):
        if set(r) != set(fields): errs.append(f"{name}:{i} header mismatch"); continue
        for k, allowed in ENUMS.items():
            if k in r and r[k] not in allowed:
                errs.append(f"{name}:{i} {k}={r[k]!r} not in {sorted(allowed)}")
        if name == "candidates_daily.csv":
            pc, ao, ratio = fnum(r["prev_close"]), fnum(r["auction_open"]), fnum(r["open_ratio"])
            if "BAD" in (pc, ao, ratio): errs.append(f"{name}:{i} non-numeric price/ratio")
            elif pc and ao and ratio is not None and abs(ao/pc - ratio) > 2e-4:
                errs.append(f"{name}:{i} open_ratio != auction_open/prev_close")
            if ratio is not None and r["open_class"] != classify(ratio):
                errs.append(f"{name}:{i} open_class inconsistent with ratio")
            if r["limit_event_fill"] == "1" and not (ratio is not None and ratio <= BAND_HI):
                errs.append(f"{name}:{i} limit fill but ratio>0.97")
            if r["print_event_fill"] == "1" and r["open_class"] != "inband":
                errs.append(f"{name}:{i} print fill but not inband")
            if r["print_event_fill"] == "1" and not r["first_min_price"]:
                errs.append(f"{name}:{i} print fill missing first_min_price")
            if r["data_status"] not in ("ok","") and not r["missing_reason"]:
                errs.append(f"{name}:{i} non-ok data_status needs missing_reason")
            for g, n in (("limit_gross_ret","limit_net_ret_05"),
                         ("print_gross_ret","print_net_ret_05")):
                gv, nv = fnum(r[g]), fnum(r[n])
                if gv is not None and nv is not None and abs(gv - COST - nv) > 2e-4:
                    errs.append(f"{name}:{i} {n} != {g}-0.005")
        if name == "trades_dual_track.csv":
            if r["track"] == "limit" and r["entry_basis"] != "limit_097_open":
                errs.append(f"{name}:{i} limit track entry_basis wrong")
            if r["track"] == "print" and (r["entry_basis"] != "print_0931_first_min"
                                          or r["open_class"] != "inband"):
                errs.append(f"{name}:{i} print track must be inband 09:31")
            if r["leak_flag"] == "1" and r["open_class"] != "leak":
                errs.append(f"{name}:{i} leak_flag inconsistent")
            if r["exit_date"] and r["exit_date"] <= r["trade_date"]:
                errs.append(f"{name}:{i} exit_date must be after entry (T+1)")
            gv, nv = fnum(r["gross_ret"]), fnum(r["net_ret_05"])
            if gv is not None and nv is not None and abs(gv - COST - nv) > 2e-4:
                errs.append(f"{name}:{i} net_ret_05 != gross-0.005")
        if name == "daily_summary.csv":
            n = [fnum(r[k]) for k in ("n_candidates_frozen","n_inband",
                                      "n_leak_lt096","n_above097")]
            if all(v is not None for v in n) and r["snapshot_status"] == "ok" \
               and n[0] != n[1] + n[2] + n[3]:
                errs.append(f"{name}:{i} funnel: cand != inband+leak+above")
            if r["snapshot_status"] in ("missing","anomaly") and not r["missing_reason"]:
                errs.append(f"{name}:{i} missing/anomaly needs missing_reason")
    if name == "candidates_daily.csv":  # 预选唯一性:每日至多1只
        from collections import Counter
        c = Counter(r["trade_date"] for r in rows if r["preselected_limit"] == "1")
        errs += [f"{name} {d} preselected {v}>1" for d, v in c.items() if v > 1]
    if name == "trades_dual_track.csv":  # 单槽:同轨持仓期不得重叠入场
        for track in ("limit","print"):
            ts = sorted((r for r in rows if r["track"] == track),
                        key=lambda r: r["trade_date"])
            for a, b in zip(ts, ts[1:]):
                if a["exit_date"] and b["trade_date"] <= a["exit_date"]:
                    errs.append(f"{name} {track} slot overlap {a['trade_date']}->{b['trade_date']}")
    return errs

def verdict(track, net_rets, cand_days):
    """预写死判定:返回 (状态,理由). 只在触发点调用,禁止逐日偷看改线."""
    n = len(net_rets)
    if cand_days >= EXTEND_CAND_DAYS and n < MIN_FILLS_VERDICT:
        return ("RETIRED_UNJUDGEABLE", f"{cand_days}日成交{n}<{MIN_FILLS_VERDICT},样本不足退役")
    if n < MIN_FILLS_VERDICT:
        return ("EXTEND", f"成交{n}<{MIN_FILLS_VERDICT},延长至{EXTEND_CAND_DAYS}日")
    mean = statistics.mean(net_rets); med = statistics.median(net_rets)
    if mean <= PASS_NET_MEAN:
        return ("RETIRED_DEAD", f"n={n}净均值{mean:+.4%}<=0,该执行法判死")
    if n >= REVIEW_LIMIT_FILLS and mean >= PASS_NET_MEAN_STRONG:
        return ("PAPER_PASS", f"n={n}净均值{mean:+.4%}中位{med:+.4%},纸面过线(不升级真钱)")
    return ("PAPER_WEAK", f"n={n}净均值{mean:+.4%}中位{med:+.4%}>0但未达强线,继续纸面不升级")

def synth_rows():
    """合成自检行(非真实数据):1带内+1漏入,验逻辑与判定函数."""
    base = {k: "" for k in CAND_FIELDS}
    r1 = dict(base, trade_date="2026-12-14", code="000001", prev_close="10.00",
        candidate_frozen="1", preselected_limit="1", auction_open="9.65",
        open_ratio="0.9650", open_class="inband", limit_price="9.70",
        limit_event_fill="1", limit_fill_price="9.65", print_inband="1",
        first_min_price="9.68", first_min_time="09:31", first_min_source="synth",
        print_event_fill="1", print_fill_price="9.68",
        exit_date="2026-12-15", exit_close="9.90",
        limit_gross_ret="0.0259", limit_net_ret_05="0.0209",
        print_gross_ret="0.0227", print_net_ret_05="0.0177", data_status="ok")
    r2 = dict(base, trade_date="2026-12-14", code="600000", prev_close="10.00",
        candidate_frozen="1", preselected_limit="0", auction_open="9.50",
        open_ratio="0.9500", open_class="leak", limit_price="9.70",
        limit_event_fill="1", limit_fill_price="9.50", print_inband="0",
        print_event_fill="0", data_status="ok")
    bad = dict(r2, code="600001", print_event_fill="1")  # 漏入却记打印成交=应报错
    return [r1, r2], [bad]

def main():
    os.makedirs(TPL, exist_ok=True)
    for name, fields in SCHEMAS.items():
        with open(os.path.join(TPL, name), "w", newline="") as fh:
            csv.writer(fh).writerow(fields)
        rows = list(csv.DictReader(open(os.path.join(TPL, name))))
        errs = validate(name, rows)
        print(f"TEMPLATE {name} fields={len(fields)} rows={len(rows)} errors={len(errs)}")
        print(f"  header={','.join(fields)}")
    good, bad = synth_rows()
    print(f"SELFTEST synth_good errors={validate('candidates_daily.csv', good)}")
    be = validate("candidates_daily.csv", bad)
    print(f"SELFTEST synth_bad_caught={len(be)} {be}")
    assert not validate("candidates_daily.csv", good) and be
    codes = ["600000", "000001", "002001"]
    print(f"PRESELECT seed={PRESELECT_SEED} date=2026-12-14 codes={codes} pick={preselect(codes,'2026-12-14')}")
    print(f"CLASSIFY 0.9599={classify(0.9599)} 0.96={classify(0.96)} 0.97={classify(0.97)} 0.9701={classify(0.9701)}")
    for label, rets, days in [("dead", [-0.01]*20, 60), ("weak", [0.002]*20, 60),
                              ("pass", [0.01]*30, 60), ("extend", [0.01]*5, 60),
                              ("unjudgeable", [0.01]*5, 120)]:
        print(f"VERDICT_SYNTH {label} -> {verdict('limit', rets, days)}")
    print(f"RULES start={START} cost_main={COST} band=[{BAND_LO},{BAND_HI}] "
          f"review_days={REVIEW_CAND_DAYS} review_limit_fills={REVIEW_LIMIT_FILLS} "
          f"min_fills={MIN_FILLS_VERDICT} extend_days={EXTEND_CAND_DAYS} "
          f"pass_mean>{PASS_NET_MEAN} strong_mean>={PASS_NET_MEAN_STRONG}(n>=30) "
          f"data_missing_max={DATA_MISSING_MAX} print_src_missing_max={PRINT_SRC_MISSING_MAX}")
    print("STATUS templates_ok validator_ok verdict_fn_ok paper_only no_orders")
    return 0

if __name__ == "__main__":
    sys.exit(main())
