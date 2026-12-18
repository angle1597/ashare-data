#!/usr/bin/env python3
"""6568 548四月窗备账模板落盘（PREP-1）。

机制：季报epsTTM负转正披露后重定价、主窗2027年4月。
只备模板不接源不跑收益；只打印合成校验，不读真实数据、不下单。
依据（6563）：548五线+分半5/5（1.9259x）纸面0/30，10日+50%命中0.65%，
fin_bs最新pubDate=2026-11-02，58.48%披露在4月、2027-03备账、2027-04-01窗开启。
"""
from __future__ import annotations

from datetime import date, timedelta

TEMPLATE_VERSION = "548-disclosure-template-v1"

# 表头字段顺序固定；版本号入账本表头（template_version为首列且须与定版一致）
# (字段, 类型, 空值规则, 说明)
TEMPLATE_FIELDS = [
    ("template_version", "str", "必填非空且等于定版版本号", "版本号入账本表头"),
    ("code", "str", "必填非空", "股票代码；去重键之一"),
    ("report_period", "date(YYYY-MM-DD)", "必填非空", "报告期；去重键之一，不得冒充信号日"),
    ("eps_ttm_prev", "float", "必填非空", "epsTTM前值；负转正判定须前后齐全"),
    ("eps_ttm_curr", "float", "必填非空", "epsTTM后值；负转正判定须前后齐全"),
    ("pub_date", "date(YYYY-MM-DD)", "必填非空", "实际披露日pubDate；信号日口径"),
    ("disclosure_timing", "enum(pre/intraday/post/unknown)", "必填非空", "披露时点口径；post或unknown次日可记"),
    ("signal_date", "date(YYYY-MM-DD)", "必填非空且须等于pub_date", "信号日=实际披露日pubDate，不用报告期冒充"),
    ("is_revision", "bool", "必填非空", "修订版标识位"),
    ("original_pub_date", "date(YYYY-MM-DD)|null", "is_revision=true时必填；false时须为空", "原披露日；信号只认首次"),
    ("revision_pub_date", "date(YYYY-MM-DD)|null", "is_revision=true时必填；false时须为空", "修订披露日；修订不重触发"),
    ("revision_seq", "int|null", "可空；同键多行无修订序则整键剔除", "修订先后序"),
]
FIELD_NAMES = [f[0] for f in TEMPLATE_FIELDS]
DEDUP_KEY = ("code", "report_period")
SIGNAL_RULE = "信号日=实际披露日pubDate；报告期冒充信号日拒绝；盘后(post)次日可记；时点不可区分(unknown)保守次日可记；修订版保留原/修订披露日、信号只认首次"
EPS_RULE = "计数须eps_ttm_prev<0且eps_ttm_curr>0（负转正）；非负转正不计数"


def parse_date(v):
    if isinstance(v, date):
        return v
    return date.fromisoformat(str(v))


def validate_row(row: dict) -> tuple[str, list[str], dict]:
    """返回 (status, reasons, derived)。status: PASS/REJECT/NOT_COUNT。"""
    reasons: list[str] = []
    # 缺字段/空值（按模板空值规则；可空字段除外）
    for name, _typ, null_rule, _note in TEMPLATE_FIELDS:
        if name not in row:
            reasons.append(f"缺字段:{name}")
            continue
        v = row[name]
        nullable = name in ("original_pub_date", "revision_pub_date", "revision_seq")
        if not nullable and (v is None or v == ""):
            reasons.append(f"必填为空:{name}")
    if reasons:
        return "REJECT", reasons, {}
    if row["template_version"] != TEMPLATE_VERSION:
        reasons.append("版本号与定版不一致")
    if row["disclosure_timing"] not in ("pre", "intraday", "post", "unknown"):
        reasons.append("disclosure_timing非法枚举")
    # 类型可解析
    try:
        report_period = parse_date(row["report_period"])
        pub_date = parse_date(row["pub_date"])
        signal_date = parse_date(row["signal_date"])
        eps_prev = float(row["eps_ttm_prev"])
        eps_curr = float(row["eps_ttm_curr"])
    except Exception as e:  # noqa: BLE001 - 合成校验只报拒绝原因
        return "REJECT", reasons + [f"类型不可解析:{e}"], {}
    # 信号日规则：只认实际披露日，报告期冒充拒绝
    if signal_date != pub_date:
        if signal_date == report_period:
            reasons.append("报告期冒充信号日")
        else:
            reasons.append("signal_date!=pub_date")
    # 修订版标识位空值规则
    if row["is_revision"] is True:
        if not row["original_pub_date"] or not row["revision_pub_date"]:
            reasons.append("修订版须保留原披露日与修订披露日")
        elif parse_date(row["original_pub_date"]) != pub_date:
            reasons.append("修订版信号只认首次:pub_date须等于original_pub_date")
    elif row["is_revision"] is False:
        if row["original_pub_date"] or row["revision_pub_date"]:
            reasons.append("非修订版original/revision_pub_date须为空")
    else:
        reasons.append("is_revision须为bool")
    if reasons:
        return "REJECT", reasons, {}
    # 可记日：盘后/时点不可区分保守次日（合成用自然日+1；真实交易日历衔接未核实）
    recordable = pub_date + timedelta(days=1) if row["disclosure_timing"] in ("post", "unknown") else pub_date
    derived = {"signal_date": signal_date.isoformat(), "recordable_date": recordable.isoformat()}
    if not (eps_prev < 0 < eps_curr):
        return "NOT_COUNT", [f"epsTTM非负转正(prev={eps_prev},curr={eps_curr})不计数"], derived
    return "PASS", ["合格"], derived


def dedup(rows: list[dict]) -> tuple[list[dict], list[tuple]]:
    """去重键code+report_period；同键冲突且无修订序整键剔除。"""
    groups: dict[tuple, list[dict]] = {}
    for r in rows:
        groups.setdefault((r.get("code"), r.get("report_period")), []).append(r)
    kept, excluded = [], []
    for key, grp in groups.items():
        if len(grp) == 1:
            kept.extend(grp)
            continue
        seqs = [g.get("revision_seq") for g in grp]
        # 内容冲突判定：pub_date/eps前后值不一致
        signatures = {(g.get("pub_date"), g.get("eps_ttm_prev"), g.get("eps_ttm_curr")) for g in grp}
        if len(signatures) > 1 and (any(s is None for s in seqs) or len(set(seqs)) != len(seqs)):
            excluded.append(key)  # 无修订序整键剔除
        else:
            kept.append(sorted(grp, key=lambda g: g.get("revision_seq") or 0)[0])
    return kept, excluded


def base_row(**over) -> dict:
    row = {
        "template_version": TEMPLATE_VERSION,
        "code": "SYN001",  # 合成代码，非真实股票
        "report_period": "2026-12-31",
        "eps_ttm_prev": -0.10,
        "eps_ttm_curr": 0.05,
        "pub_date": "2027-04-15",
        "disclosure_timing": "pre",
        "signal_date": "2027-04-15",
        "is_revision": False,
        "original_pub_date": None,
        "revision_pub_date": None,
        "revision_seq": None,
    }
    row.update(over)
    return row


def main() -> int:
    print("6568 548四月窗备账模板落盘（PREP-1，只备模板不接源不跑收益）")
    print("机制：季报epsTTM负转正披露后重定价、主窗2027年4月；2027-03备账、2027-04-01窗开启")
    print("依据（6563）：548五线+分半5/5（1.9259x）纸面0/30，10日+50%命中0.65%，fin_bs最新pubDate=2026-11-02，58.48%披露在4月")
    print(f"模板版本号（入账本表头）: {TEMPLATE_VERSION}")
    print("表头字段顺序: " + ",".join(FIELD_NAMES))
    print("模板定义（字段|类型|空值规则|说明）:")
    for name, typ, null_rule, note in TEMPLATE_FIELDS:
        print(f"  {name} | {typ} | {null_rule} | {note}")
    print(f"去重键: {'+'.join(DEDUP_KEY)}；同键冲突且无修订序整键剔除")
    print(f"信号日规则: {SIGNAL_RULE}")
    print(f"epsTTM规则: {EPS_RULE}")
    print()
    print("合成校验（只打印合成，SYN为合成代码）:")

    cases = []

    # 1 合格行通过
    st, rs, dv = validate_row(base_row())
    cases.append(("合格行通过", st == "PASS", f"status={st} reasons={rs} derived={dv}"))

    # 2 缺字段拒绝
    r = base_row()
    del r["eps_ttm_curr"]
    st, rs, dv = validate_row(r)
    cases.append(("缺字段拒绝", st == "REJECT" and any("eps_ttm_curr" in x for x in rs),
                  f"status={st} reasons={rs}"))

    # 3 报告期冒充信号日拒绝
    st, rs, dv = validate_row(base_row(signal_date="2026-12-31"))
    cases.append(("报告期冒充信号日拒绝", st == "REJECT" and any("冒充" in x for x in rs),
                  f"status={st} reasons={rs}"))

    # 4 同键冲突剔除（同code+报告期、eps冲突、无修订序）
    kept, excluded = dedup([base_row(), base_row(eps_ttm_curr=0.09, pub_date="2027-04-16", signal_date="2027-04-16")])
    cases.append(("同键冲突剔除", kept == [] and excluded == [("SYN001", "2026-12-31")],
                  f"kept={len(kept)} excluded_keys={excluded}"))

    # 5 盘后次日可记
    st, rs, dv = validate_row(base_row(disclosure_timing="post"))
    cases.append(("盘后次日可记", st == "PASS" and dv.get("recordable_date") == "2027-04-16",
                  f"status={st} derived={dv}（合成自然日+1）"))

    # 6 epsTTM非负转正不计数
    st, rs, dv = validate_row(base_row(eps_ttm_prev=0.10, eps_ttm_curr=0.20))
    cases.append(("epsTTM非负转正不计数", st == "NOT_COUNT", f"status={st} reasons={rs}"))

    # 7 时点不可区分保守次日（附加）
    st, rs, dv = validate_row(base_row(disclosure_timing="unknown"))
    cases.append(("时点不可区分保守次日", st == "PASS" and dv.get("recordable_date") == "2027-04-16",
                  f"status={st} derived={dv}"))

    # 8 修订版信号只认首次（附加）
    st, rs, dv = validate_row(base_row(is_revision=True, original_pub_date="2027-04-15",
                                       revision_pub_date="2027-04-20", revision_seq=1))
    cases.append(("修订版信号只认首次", st == "PASS" and dv.get("signal_date") == "2027-04-15",
                  f"status={st} derived={dv} reasons={rs}"))

    ok = 0
    for name, passed, detail in cases:
        print(f"  [{'PASS' if passed else 'FAIL'}] {name}: {detail}")
        ok += int(passed)
    print()
    print(f"合成校验汇总: {ok}/{len(cases)} 通过")
    print("未核实：修订版标识与披露时点字段源端有无未核实；低位冷票衔接未核实；可记日真实交易日历衔接未核实（合成自然日+1）；本项不接源、不跑收益、纸面0/30不变")
    assert ok == len(cases), "合成校验未全过"
    print("SELF-CHECK PASS")
    print("formal_pass=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
