#!/usr/bin/env python3
"""568 EXACT preclose229 影子台账模板自检：只建模板，不启动判定。
字段 = 550的34字段 + 559插入2字段(limit_price_source/limit_price_official_raw)
     + 影子专属6字段(preclose_raw,preclose_source,is_first_row,entry_ref_type,
       shadow_prereg_id,shadow_start_date) = 42字段。
"""
import csv, io, math, statistics
from decimal import Decimal, ROUND_HALF_UP

FIELDS = ("signal_id,ledger_version,strategy_variant,is_example,count_for_judge,signal_date,entry_date,symbol,is_st_pit,prev_close_adj,signal_close_adj,signal_ret,limit_rule,limit_threshold,limit_price_raw,limit_price_source,limit_price_official_raw,limit_hit,prev2_limit_hit,rp60,open_ratio,band_low,band_high,band_hit,entry_open,exit_date_planned,exit_date_actual,exit_close,gross_ret,cost_rate,net_ret,exit_deferred,status,week_id,recorded_at,note,preclose_raw,preclose_source,is_first_row,entry_ref_type,shadow_prereg_id,shadow_start_date").split(",")
VARIANT = "EXACT_SHADOW_PRECLOSE229"
VERSION = "568-v1-shadow-template"
RULE = "EXACT_SHADOW_CLOSE_RAW>=RHU_DECIMAL(preclose_raw*(1+rate),2),EXCL_FIRST_ROW"

def rhu_limit(preclose, rate):
    """十进制分位 round_half_up（562要求，消除float半分边界差；官方取整方向未核实）。"""
    return float((Decimal(str(preclose)) * (Decimal(1) + Decimal(str(rate)))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

def limit_hit(close_raw, preclose, is_st, is_first_row):
    if is_first_row: return 0  # 上市首行剔除（557：5个误报全为首行）
    if preclose is None or not math.isfinite(preclose) or preclose <= 0: return None  # 未核实，不编
    rate = 0.05 if is_st else 0.10
    return 1 if close_raw >= rhu_limit(preclose, rate) - 1e-9 else 0

def validate(row):
    errs = []
    if list(row.keys()) != FIELDS: errs.append("field_order/count")
    if row["strategy_variant"] != VARIANT: errs.append("variant_mix:只许EXACT_SHADOW_PRECLOSE229,禁442的EXACT/92的A95_W4混入")
    if row["ledger_version"] != VERSION: errs.append("ledger_version")
    if not row["signal_id"].startswith("SHADOW568-"): errs.append("signal_id_prefix")
    if row["limit_price_official_raw"] != "": errs.append("official恒空:官方价到手属更新口径须再另立,禁填")
    if row["limit_price_raw"] != "" and row["limit_price_source"] != "derived_preclose": errs.append("derived标注缺失/冒充")
    if row["is_first_row"] == "1" and (row["limit_hit"] == "1" or row["count_for_judge"] == "1"): errs.append("首行不得触发/计数")
    started = bool(row["shadow_prereg_id"]) and bool(row["shadow_start_date"]) and row["entry_ref_type"] not in ("", "TBD_PREREG")
    if row["count_for_judge"] == "1" and not started: errs.append("未启动(无预注册/启动日/入场参考价未定)禁count_for_judge=1")
    if row["count_for_judge"] == "1" and row["entry_date"] < row["shadow_start_date"]: errs.append("入场早于影子启动日禁计数")
    if row["is_example"] == "1" and row["count_for_judge"] == "1": errs.append("示例禁计数")
    return errs

def judge(rows):
    """独立满50判定（模板公式，未启动恒PENDING_NOT_STARTED，不产生结论）。"""
    started = any(r["shadow_prereg_id"] and r["shadow_start_date"] and r["entry_ref_type"] not in ("", "TBD_PREREG") for r in rows)
    if not started: return "PENDING_NOT_STARTED", 0, None, None
    cnt = [r for r in rows if r["strategy_variant"] == VARIANT and r["count_for_judge"] == "1" and r["status"] == "CLOSED"][:50]
    if len(cnt) < 50: return "PENDING_LT50", len(cnt), None, None
    nets = [float(r["net_ret"]) for r in cnt]; mean = statistics.mean(nets)
    weeks = {}
    for r in cnt: weeks.setdefault(r["week_id"], []).append(float(r["net_ret"]))
    wv = [statistics.mean(v) for v in weeks.values()]
    t = statistics.mean(wv) / (statistics.stdev(wv) / math.sqrt(len(wv))) if len(wv) >= 2 and statistics.stdev(wv) > 0 else None
    if mean <= 0: v = "RETIRE"
    elif mean >= 0.004 and t is not None and t >= 1.00: v = "MAINTAIN"
    else: v = "GAP_UNDEFINED"  # 不升级、不自创动作
    return v, 50, mean, t

def example_row():
    r = {f: "" for f in FIELDS}
    r.update(signal_id="SHADOW568-EXAMPLE-000001", ledger_version=VERSION, strategy_variant=VARIANT,
             is_example="1", count_for_judge="0", signal_date="EXAMPLE", entry_date="EXAMPLE", symbol="EXAMPLE",
             is_st_pit="0", limit_rule=RULE, limit_threshold="0.1", preclose_raw="7.85",
             preclose_source="daily_bs.parquet:preclose(除权参考价,557数据内证据)", is_first_row="0",
             limit_price_raw=f"{rhu_limit(7.85,0.10):.2f}", limit_price_source="derived_preclose",
             limit_price_official_raw="", limit_hit="1", prev2_limit_hit="0", band_low="0.96", band_high="0.97",
             cost_rate="0.005", status="EXAMPLE_DRYRUN", entry_ref_type="TBD_PREREG",
             shadow_prereg_id="", shadow_start_date="",
             note="模板示例非真信号;未另立预注册不启动判定;limit_price_raw=preclose推算derived_preclose非官方涨停价,official恒空;与442/92互不混用")
    return r

def main():
    print(f"FIELDS count={len(FIELDS)} (550的34+559的2+影子专属6=42)")
    print("HEADER " + ",".join(FIELDS))
    # 公式自测：十进制半分进位（557的float边界例 4.35*1.1=4.785 -> 4.79）
    tests = [(7.85,0.10,8.64),(4.35,0.10,4.79),(10.10,0.05,10.61),(3.00,0.10,3.30),(3.00,0.05,3.15)]
    for pc, rate, exp in tests:
        got = rhu_limit(pc, rate); assert got == exp, (pc, rate, got, exp)
        print(f"RHU preclose={pc} rate={rate} limit={got:.2f} expect={exp:.2f} PASS")
    assert limit_hit(8.64, 7.85, 0, 0) == 1 and limit_hit(8.63, 7.85, 0, 0) == 0
    assert limit_hit(99.0, 7.85, 0, 1) == 0, "首行必须剔除"
    assert limit_hit(8.64, None, 0, 0) is None
    print("LIMIT_HIT exact=1 below=0 first_row_excluded=0 preclose_missing=None(未核实不编) PASS")
    net = 10.0/9.5 - 1 - 0.005
    print(f"NET_RET exit10/entry9.5-1-0.005={net:.6f} PASS")
    ex = example_row(); assert validate(ex) == [], validate(ex)
    print("EXAMPLE validate=PASS count_for_judge=0 status=EXAMPLE_DRYRUN")
    # 负例：混账/官方混入/未启动计数/首行计数 必须全拒
    negs = []
    for k, v in [("strategy_variant","EXACT"),("strategy_variant","A95_W4"),
                 ("limit_price_official_raw","8.64"),("limit_price_source","official"),
                 ("count_for_judge","1")]:
        r = dict(ex); r[k] = v; negs.append(validate(r) != [])
    r = dict(ex); r["is_first_row"] = "1"; negs.append(validate(r) != [])
    assert all(negs); print(f"NEGATIVE {sum(negs)}/{len(negs)} rejected (442/92混入,official填值,source冒充,未启动计数,首行触发) PASS")
    # 未启动：即使塞50笔合成CLOSED也不判定
    synth = []
    for i in range(50):
        r = dict(ex); r.update(is_example="0", count_for_judge="0", status="CLOSED",
                               net_ret="0.01", week_id=f"2027-W{i//5+1:02d}", signal_id=f"SHADOW568-SYNTH-{i}")
        synth.append(r)
    v, n, m, t = judge(synth); assert v == "PENDING_NOT_STARTED"
    print(f"JUDGE_NOT_STARTED verdict={v} n_counted={n} (合成50笔也不判定,模板不启动) PASS")
    # 公式自测（假设已预注册启动，仅验公式非收益证据）
    for label, net_ret, expect in [("maintain","0.01","MAINTAIN"),("retire","-0.001","RETIRE"),("gap","0.002","GAP_UNDEFINED")]:
        rows = []
        for i in range(50):
            r = dict(ex); r.update(is_example="0", count_for_judge="1", status="CLOSED", net_ret=net_ret,
                                   entry_date="2027-01-05", week_id=f"2027-W{i//5+1:02d}",
                                   entry_ref_type="PREREG_FILLED", shadow_prereg_id="PREREG-EXAMPLE",
                                   shadow_start_date="2027-01-01", signal_id=f"SHADOW568-SYNTH-{i}")
            # 周均值需有方差才能算t：maintain组加微扰
            if label == "maintain": r["net_ret"] = str(0.01 + (0.0005 if (i//5) % 2 == 0 else -0.0005))
            rows.append(r)
        v, n, m, t = judge(rows); assert v == expect, (label, v, m, t)
        print(f"JUDGE_FORMULA {label}: verdict={v} n={n} mean={m:.4%} weekly_t={t if t is None else round(t,3)} PASS (合成,非收益证据)")
    # CSV模板与字段一致性
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=FIELDS); w.writeheader(); w.writerow(ex)
    lines = buf.getvalue().strip().splitlines()
    assert lines[0].split(",") == FIELDS and len(lines) == 2
    print("CSV_TEMPLATE header42+example1行 与FIELDS一致 PASS")
    print("VERDICT 模板自检全过;状态=NOT_STARTED(未另立预注册);独立满50线已写死但不启动;与442(adj220)/92(A95)互不混用;无过线候选")

if __name__ == "__main__":
    main()
