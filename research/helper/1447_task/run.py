#!/usr/bin/env python3
"""1447 12-14竞价 fetch_ts 近似口径冻结: 按1442时间戳缺口冻结记录格式与
src_lag 未核实标注规则. 只冻结+合成校验, 不实抓不联网.
1442缺口: eltdx正式撮合行只有date无日内ts; mootdx分笔time为HH:MM无秒无日期
=> src_ts=未核实, src_lag无字段可算, 只记本机fetch_ts(Asia/Shanghai)+轮询序号,
到齐时刻只能近似并标注, 不得冒充源时间戳/源延迟.
"""
import copy, re
from datetime import datetime, timezone, timedelta

UNV = "未核实"
TZ8 = timezone(timedelta(hours=8))
TRADE_DATE = "2026-12-14"
NOMINAL_MATCH = datetime(2026, 12, 14, 9, 25, 0, tzinfo=TZ8)   # 名义撮合时刻, 非源时间戳
DEADLINE = datetime(2026, 12, 14, 9, 29, 0, tzinfo=TZ8)        # 沿1437干跑截止
LAG_LABEL = "approx_arrival_not_src_lag_未核实"
FETCH_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}\+08:00$")

# 冻结的记录格式: 字段 -> (类型/格式, 口径, 缺失/违规处置)
SPEC = {
 "trade_date": ("str YYYY-MM-DD", "固定2026-12-14, 与1442行date一致", "不一致->整行未核实不入S2"),
 "code": ("str 6位", "沿1442/1432账内代码, 本项不新增", "缺失->missing_symbol未核实"),
 "fetch_start_ts": ("str ISO8601毫秒+08:00", "本机发起该次轮询时刻(Asia/Shanghai本地钟)", "缺失->该轮记录未核实, 不得用fetch_ts倒推"),
 "fetch_ts": ("str ISO8601毫秒+08:00", "本机收到并解析完响应时刻; [fetch_start_ts,fetch_ts]为到齐不确定区间", "缺失/无毫秒/无+08:00->未核实, 不得补造"),
 "fetch_seq": ("int>=1", "本轮运行内全局轮询序号, 严格递增, 每轮每源一次", "缺失/重复/倒退->时序未核实, 到齐判定降级未核实"),
 "src_ts": ("str字面量未核实", "1442: 真实源无日内时间戳字段", "出现任何具体时刻->违规, 整行未核实"),
 "src_lag_s": ("str字面量未核实", "src_ts未核实故源延迟不可算; 1437的src_lag<=30s在真实源上不可验", "出现任何数值->违规, 不得判新鲜度过/不过"),
 "arrival_lag_approx_s": ("float秒(1位小数)或未核实", "近似量=first_arrival_fetch_ts-2026-12-14T09:25:00+08:00名义时刻; 只是本机到齐晚于名义时刻的量, 不是源延迟", "未到齐->未核实; 负值->未到齐(09:25前不得记正式撮合到齐)"),
 "lag_label": ("str字面量", f"固定{ LAG_LABEL }, 与arrival_lag_approx_s同行出现", "缺失/改写->近似量未核实, 不得单独引用数值"),
 "first_arrival_fetch_ts": ("str ISO8601毫秒+08:00或未核实", "该code首次行齐且date=2026-12-14且err空那轮的fetch_ts, 一经写入不可回改/不可被后续轮次覆盖", "未到齐->未核实; 被改小->违规整行未核实"),
 "first_arrival_seq": ("int>=1或未核实", "first_arrival对应的fetch_seq, 不可回改", "与first_arrival_fetch_ts不一致->未核实"),
 "arrival_by_deadline": ("bool或未核实", "本机口径: first_arrival_fetch_ts<=09:29:00+08:00; 只判本机到齐是否赶上截止, 不判源新鲜度", "未到齐->未核实(过截止记pending_source, 沿1442 delay分支)"),
 "freshness_verdict": ("str字面量未核实", "源新鲜度因src_ts缺失恒未核实; arrival近似量与deadline均不得升级为新鲜度通过", "出现pass/fail/新鲜/陈旧断言->违规"),
}

RULES = [
 "R1 fetch_ts/fetch_start_ts/first_arrival_fetch_ts一律Asia/Shanghai ISO8601毫秒+08:00, 禁UTC裸值/无时区/仅HH:MM/仅date冒充",
 "R2 src_ts与src_lag_s恒为字面量未核实(非null非0非空串), 任何数值化即违规",
 "R3 arrival_lag_approx_s必须与lag_label同行, 引用时必须带approx/未核实标注, 禁简写为src_lag/延迟/新鲜度",
 "R4 09:25:00前fetch到的行不记first_arrival(正式撮合未发生), arrival近似量不得为负后仍记到齐",
 "R5 first_arrival一经写入不可回改, 后续轮次只追加新fetch记录不覆盖首次到齐",
 "R6 fetch_seq全局严格递增, 同seq不得对应两个fetch_ts, 时序靠seq+fetch_ts双记",
 "R7 arrival_by_deadline只判本机09:29截止, freshness_verdict恒未核实, 二者不得混同",
 "R8 本机钟未校时核实前, fetch_ts只作本机相对时序与到齐记录, 不得宣称与交易所时钟的绝对偏差",
]

def parse_ts(s):
    if not isinstance(s, str) or not FETCH_TS_RE.match(s):
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S.%f%z")
    except ValueError:
        return None

def validate_spec(spec, rules):
    fails = []
    for k in SPEC:
        if k not in spec:
            fails.append(f"missing_field:{k}")
    for k, row in spec.items():
        if len(row) != 3 or not all(row):
            fails.append(f"bad_row:{k}")
    if len(rules) < 8:
        fails.append("rules_truncated")
    joined = " ".join(rules) + " " + " ".join(" ".join(r) for r in spec.values())
    for token in ["Asia/Shanghai", "+08:00", "毫秒", "未核实", "approx", "不可回改", "严格递增", "09:29", "09:25"]:
        if token not in joined:
            fails.append(f"spec_token_missing:{token}")
    return fails

def validate_record(r):
    """单条合成记录校验, 返回fails列表."""
    fails = []
    if set(r) != set(SPEC):
        fails.append(f"field_set_mismatch:{sorted(set(r)^set(SPEC))}")
        return fails
    if r["trade_date"] != TRADE_DATE:
        fails.append("trade_date_mismatch")
    if not (isinstance(r["code"], str) and re.fullmatch(r"\d{6}", r["code"])):
        fails.append("code_bad")
    fs, fe = parse_ts(r["fetch_start_ts"]), parse_ts(r["fetch_ts"])
    if fs is None: fails.append("fetch_start_ts_format")
    if fe is None: fails.append("fetch_ts_format")
    if fs and fe and fe < fs: fails.append("fetch_ts_before_start")
    if not (isinstance(r["fetch_seq"], int) and not isinstance(r["fetch_seq"], bool) and r["fetch_seq"] >= 1):
        fails.append("fetch_seq_bad")
    if r["src_ts"] != UNV: fails.append("src_ts_fabricated")
    if r["src_lag_s"] != UNV: fails.append("src_lag_numeric_fabricated")
    if r["freshness_verdict"] != UNV: fails.append("freshness_verdict_asserted")
    if r["lag_label"] != LAG_LABEL: fails.append("lag_label_missing_or_rewritten")
    fa = r["first_arrival_fetch_ts"]
    if fa == UNV:
        if r["arrival_lag_approx_s"] != UNV: fails.append("approx_without_arrival")
        if r["first_arrival_seq"] != UNV: fails.append("first_seq_without_arrival")
        if r["arrival_by_deadline"] != UNV: fails.append("deadline_without_arrival")
    else:
        fat = parse_ts(fa)
        if fat is None:
            fails.append("first_arrival_format")
        else:
            if fat < NOMINAL_MATCH: fails.append("arrival_before_0925")
            expect = round((fat - NOMINAL_MATCH).total_seconds(), 1)
            if r["arrival_lag_approx_s"] != expect: fails.append("approx_value_mismatch")
            if isinstance(r["arrival_lag_approx_s"], (int, float)) and r["arrival_lag_approx_s"] < 0:
                fails.append("approx_negative")
            if r["arrival_by_deadline"] != (fat <= DEADLINE): fails.append("deadline_verdict_mismatch")
        if not (isinstance(r["first_arrival_seq"], int) and r["first_arrival_seq"] >= 1):
            fails.append("first_seq_bad")
    return fails

def validate_sequence(records):
    """多轮记录: seq严格递增, first_arrival不可回改(同code首次到齐恒定)."""
    fails = []
    seqs = [r["fetch_seq"] for r in records]
    if seqs != sorted(seqs) or len(set(seqs)) != len(seqs):
        fails.append("fetch_seq_not_strictly_increasing")
    first = {}
    for r in records:
        if r["first_arrival_fetch_ts"] != UNV:
            key = r["code"]
            val = (r["first_arrival_fetch_ts"], r["first_arrival_seq"])
            if key in first and first[key] != val:
                fails.append(f"first_arrival_rewritten:{key}")
            first.setdefault(key, val)
    return fails

def synth(code, seq, start, end, first=None, first_seq=None):
    if first is None:
        approx, deadline = UNV, UNV
    else:
        fat = parse_ts(first)
        approx = round((fat - NOMINAL_MATCH).total_seconds(), 1)
        deadline = fat <= DEADLINE
    return {"trade_date": TRADE_DATE, "code": code, "fetch_start_ts": start, "fetch_ts": end,
            "fetch_seq": seq, "src_ts": UNV, "src_lag_s": UNV,
            "arrival_lag_approx_s": approx, "lag_label": LAG_LABEL,
            "first_arrival_fetch_ts": first if first else UNV,
            "first_arrival_seq": first_seq if first_seq else UNV,
            "arrival_by_deadline": deadline, "freshness_verdict": UNV}

def main():
    spec_fails = validate_spec(SPEC, RULES)
    print(f"SPEC1447 fields={len(SPEC)} rules={len(RULES)} ok={int(not spec_fails)} fails={spec_fails}")
    for k, r in SPEC.items():
        print(f"FIELD1447 {k} type={r[0]} caliber={r[1]} dispose={r[2]}")
    for rule in RULES:
        print(f"RULE1447 {rule}")

    # 合成记录(非实抓): 09:25后到齐 / 未到齐 / 过截止到齐 三例
    records = [
        synth("600000", 1, "2026-12-14T09:25:05.000+08:00", "2026-12-14T09:25:06.250+08:00",
              first="2026-12-14T09:25:06.250+08:00", first_seq=1),
        synth("000001", 2, "2026-12-14T09:26:00.000+08:00", "2026-12-14T09:26:01.500+08:00"),
        synth("600000", 3, "2026-12-14T09:30:00.000+08:00", "2026-12-14T09:30:02.000+08:00",
              first="2026-12-14T09:25:06.250+08:00", first_seq=1),
        synth("000002", 4, "2026-12-14T09:30:10.000+08:00", "2026-12-14T09:30:11.000+08:00",
              first="2026-12-14T09:30:11.000+08:00", first_seq=4),
    ]
    rec_fails = [f for r in records for f in validate_record(r)] + validate_sequence(records)
    for r in records:
        print(f"REC1447 code={r['code']} seq={r['fetch_seq']} fetch_ts={r['fetch_ts']} src_ts={r['src_ts']} "
              f"src_lag_s={r['src_lag_s']} arrival_lag_approx_s={r['arrival_lag_approx_s']} lag_label={r['lag_label']} "
              f"first_arrival={r['first_arrival_fetch_ts']} by_deadline={r['arrival_by_deadline']} freshness={r['freshness_verdict']}")
    print(f"RECORDS1447 n={len(records)} ok={int(not rec_fails)} fails={rec_fails}")

    base = copy.deepcopy(records[0])
    muts = {}
    def mut(name, fn, seq_mode=False):
        if seq_mode:
            rs = copy.deepcopy(records); fn(rs)
            muts[name] = int(bool(validate_sequence(rs) + [f for r in rs for f in validate_record(r)]))
        else:
            r = copy.deepcopy(base); fn(r)
            muts[name] = int(bool(validate_record(r)))
    mut("src_ts_fabricated", lambda r: r.__setitem__("src_ts", "2026-12-14T09:25:00.000+08:00"))
    mut("src_lag_numeric", lambda r: r.__setitem__("src_lag_s", 6.2))
    mut("src_lag_zero", lambda r: r.__setitem__("src_lag_s", 0))
    mut("lag_label_dropped", lambda r: r.__setitem__("lag_label", "src_lag"))
    mut("freshness_pass_claimed", lambda r: r.__setitem__("freshness_verdict", "pass_<=30s"))
    mut("fetch_ts_no_tz", lambda r: r.__setitem__("fetch_ts", "2026-12-14T09:25:06.250"))
    mut("fetch_ts_no_ms", lambda r: r.__setitem__("fetch_ts", "2026-12-14T09:25:06+08:00"))
    mut("fetch_ts_utc_offset", lambda r: r.__setitem__("fetch_ts", "2026-12-14T01:25:06.250+00:00"))
    mut("fetch_ts_hhmm_only", lambda r: r.__setitem__("fetch_ts", "09:25"))
    mut("approx_value_wrong", lambda r: r.__setitem__("arrival_lag_approx_s", 1.0))
    mut("arrival_before_0925", lambda r: (r.__setitem__("first_arrival_fetch_ts", "2026-12-14T09:24:50.000+08:00"),
                                          r.__setitem__("arrival_lag_approx_s", -10.0),
                                          r.__setitem__("arrival_by_deadline", True)))
    mut("deadline_verdict_wrong", lambda r: r.__setitem__("arrival_by_deadline", False))
    mut("fetch_seq_zero", lambda r: r.__setitem__("fetch_seq", 0))
    mut("trade_date_wrong", lambda r: r.__setitem__("trade_date", "2026-12-11"))
    mut("extra_src_field", lambda r: r.__setitem__("exchange_ts", "2026-12-14T09:25:00.000+08:00"))
    mut("seq_duplicate", lambda rs: rs[1].__setitem__("fetch_seq", 1), seq_mode=True)
    mut("first_arrival_rewritten", lambda rs: rs[2].__setitem__("first_arrival_fetch_ts", "2026-12-14T09:25:01.000+08:00"), seq_mode=True)
    # 规格层变异
    spec_muts = {}
    def smut(name, fn):
        s, ru = copy.deepcopy(SPEC), list(RULES); fn(s, ru)
        spec_muts[name] = int(bool(validate_spec(s, ru)))
    smut("spec_drop_src_lag", lambda s, ru: s.pop("src_lag_s"))
    smut("spec_drop_rules", lambda s, ru: ru.clear())
    for k, v in {**muts, **spec_muts}.items():
        print(f"MUT1447 {k} caught={v}")
    total = len(muts) + len(spec_muts)
    caught = sum(muts.values()) + sum(spec_muts.values())
    print(f"SUMMARY1447 spec_ok={int(not spec_fails)} records_ok={int(not rec_fails)} "
          f"mutations_caught={caught}/{total} fields={len(SPEC)} rules={len(RULES)} "
          f"real_fetch=0 orders=0 counted=0 freeze_only=1")

if __name__ == "__main__":
    main()
