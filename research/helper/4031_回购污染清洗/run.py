#!/usr/bin/env python3
"""4031 回购子集污染清洗与覆盖率复核（只清洗、不测收益、不分档）。

输入依赖（只读，不修改）：../4026_task/parsed_fields.csv
  4026 批量解析的 300 篇标准方案/报告书子集逐篇字段
  （announce_date, code, name, art_code, title, http_status, body_chars,
    amt_low_wan, amt_high_wan, amt_rule, cap_yuan, cap_rule）。
  可用命令行参数覆盖输入路径：python3 run.py [parsed_fields.csv 路径]
复跑：cd 4031_task && python3 run.py > output.txt
副产物：同目录 cleaned_fields.csv（300 篇逐篇标题分类，供审计；每次运行覆写）。

标题层剔除口径（事前按标题判定，不看解析结果挑剔除对象；顺序即优先级，
首个命中类别归类，一篇只计一次）：
  污染类（主口径剔除——标题即非标准回购方案/报告书，本无拟回购金额上限+
  价上限双字段的披露义务）：
    1. restricted_stock : 标题含「限制性股票」
       （限制性股票激励计划授予股份回购价格调整类）
    2. supplement       : 标题含「补充公告」
    3. correction       : 标题含「更正公告」
  口径异类（标题可判、但字段口径与标准方案不同，是否剔除含糊，故给
  含/不含两口径；主口径不剔、严格口径剔）：
    4. first_buyback    : 标题含「首次回购」或「首次实施回购」
       （首次实施类公告，披露重点是已实施情况而非方案双字段）
    5. dividend_subst   : 标题含「替代分红」
       （以股份回购方式替代分红承诺类）
    6. perf_comp        : 标题含「业绩补偿」
       （业绩补偿承诺暨回购类）
  其余标题一律保留（含「调整…回购…方案」「变更…回购资金总额」
  「增加股份回购金额」等——标题仍是方案类公告，事前不剔，避免按结果清洗）。

覆盖率定义与 4026 一致：amt_high = amt_high_wan 非空；
cap = cap_yuan 非空；both = 两者皆非空。
"""
import csv
import sys
from collections import Counter, OrderedDict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_INPUT = HERE.parent / "4026_task" / "parsed_fields.csv"

# (类别键, 中文名, 组别, 关键词清单) —— 顺序即判定优先级，写死于此
RULES = [
    ("restricted_stock", "限制性股票激励计划回购价格调整", "pollution", ["限制性股票"]),
    ("supplement", "补充公告", "pollution", ["补充公告"]),
    ("correction", "更正公告", "pollution", ["更正公告"]),
    ("first_buyback", "首次回购/首次实施回购", "hetero", ["首次回购", "首次实施回购"]),
    ("dividend_subst", "替代分红承诺回购", "hetero", ["替代分红"]),
    ("perf_comp", "业绩补偿承诺回购", "hetero", ["业绩补偿"]),
]


def classify(title):
    """按 RULES 顺序首个命中归类；未命中返回 (None, None, 'keep', None)。"""
    for key, zh, group, kws in RULES:
        for kw in kws:
            if kw in title:
                return key, zh, group, kw
    return None, None, "keep", None


def has(row, col):
    return row.get(col) not in (None, "", "None")


def coverage(rows):
    n = len(rows)
    amt = sum(1 for r in rows if has(r, "amt_high_wan"))
    cap = sum(1 for r in rows if has(r, "cap_yuan"))
    both = sum(1 for r in rows if has(r, "amt_high_wan") and has(r, "cap_yuan"))
    return n, amt, cap, both


def fmt_cov(label, rows):
    n, amt, cap, both = coverage(rows)
    if n == 0:
        return f"{label} n=0"
    return (
        f"{label} n={n} amt_high={amt}/{n}={amt/n:.4f} "
        f"cap={cap}/{n}={cap/n:.4f} both={both}/{n}={both/n:.4f}"
    )


def main():
    inp = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_INPUT
    with open(inp, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    print(f"INPUT {inp} rows={len(rows)}")
    dates = [r["announce_date"] for r in rows]
    print(f"RANGE announce_date {min(dates)}~{max(dates)}")

    # 原始关键词命中（不分顺序，用于核对类别间重叠）
    print("RAW_KEYWORD_HITS (before ordering, overlaps possible)")
    for key, zh, group, kws in RULES:
        hits = sum(1 for r in rows if any(kw in r["title"] for kw in kws))
        print(f"  {key} group={group} keywords={kws} hits={hits}")

    # 按顺序分类
    for r in rows:
        key, zh, group, kw = classify(r["title"])
        r["_cat"] = key or "keep"
        r["_cat_zh"] = zh or "保留（标准方案/报告书标题）"
        r["_group"] = group
        r["_kw"] = kw or ""
    cat_counts = Counter(r["_cat"] for r in rows)
    print("FUNNEL ordered_first_match")
    for key, zh, group, kws in RULES:
        print(f"  {key} group={group} n={cat_counts.get(key, 0)}")
    print(f"  keep n={cat_counts.get('keep', 0)}")

    pollution = [r for r in rows if r["_group"] == "pollution"]
    hetero = [r for r in rows if r["_group"] == "hetero"]
    main_clean = [r for r in rows if r["_group"] != "pollution"]       # 主口径：只剔污染类
    strict_clean = [r for r in rows if r["_group"] == "keep"]          # 严格口径：污染+异类全剔
    print(
        f"EXCLUDED pollution={len(pollution)} hetero={len(hetero)} "
        f"pollution_plus_hetero={len(pollution) + len(hetero)}"
    )

    print("COVERAGE")
    print("  " + fmt_cov("uncleaned", rows))
    print("  " + fmt_cov("main_clean_excl_pollution_only", main_clean))
    print("  " + fmt_cov("strict_clean_excl_pollution_and_hetero", strict_clean))
    print("  " + fmt_cov("hetero_only_for_reference", hetero))
    print("  " + fmt_cov("pollution_only_for_reference", pollution))

    print("YEARLY uncleaned / main_clean / strict_clean")
    years = sorted({r["announce_date"][:4] for r in rows})
    for y in years:
        yr = [r for r in rows if r["announce_date"][:4] == y]
        ym = [r for r in main_clean if r["announce_date"][:4] == y]
        ys = [r for r in strict_clean if r["announce_date"][:4] == y]
        excl_p = sum(1 for r in yr if r["_group"] == "pollution")
        excl_h = sum(1 for r in yr if r["_group"] == "hetero")
        print(
            f"YEAR {y} excl_pollution={excl_p} excl_hetero={excl_h} | "
            + fmt_cov("uncleaned", yr) + " | "
            + fmt_cov("main", ym) + " | "
            + fmt_cov("strict", ys)
        )

    # 剔除清单（事后描述字段状态，不作为剔除依据）
    print(f"EXCLUDED_LIST pollution n={len(pollution)}")
    for r in pollution:
        print(
            f"  EXCL {r['announce_date']} {r['code']} cat={r['_cat']} kw={r['_kw']} "
            f"amt_high={'Y' if has(r,'amt_high_wan') else 'miss'} "
            f"cap={'Y' if has(r,'cap_yuan') else 'miss'} title={r['title']}"
        )
    print(f"HETERO_LIST n={len(hetero)} (main keeps, strict excludes)")
    for r in hetero:
        print(
            f"  HETERO {r['announce_date']} {r['code']} cat={r['_cat']} kw={r['_kw']} "
            f"amt_high={'Y' if has(r,'amt_high_wan') else 'miss'} "
            f"cap={'Y' if has(r,'cap_yuan') else 'miss'} title={r['title']}"
        )

    # 清洗后仍 miss = 真解析 miss（与污染剔除区分）
    for label, subset in [("main_clean", main_clean), ("strict_clean", strict_clean)]:
        miss = [r for r in subset if not (has(r, "amt_high_wan") and has(r, "cap_yuan"))]
        amt_only_miss = [r for r in miss if not has(r, "amt_high_wan") and has(r, "cap_yuan")]
        cap_only_miss = [r for r in miss if has(r, "amt_high_wan") and not has(r, "cap_yuan")]
        both_miss = [r for r in miss if not has(r, "amt_high_wan") and not has(r, "cap_yuan")]
        print(
            f"TRUE_PARSE_MISS {label} n={len(miss)}/{len(subset)} "
            f"amt_only_miss={len(amt_only_miss)} cap_only_miss={len(cap_only_miss)} "
            f"both_miss={len(both_miss)}"
        )
        for r in miss:
            print(
                f"  MISS {r['announce_date']} {r['code']} cat={r['_cat']} "
                f"amt_high={'Y' if has(r,'amt_high_wan') else 'miss'} "
                f"cap={'Y' if has(r,'cap_yuan') else 'miss'} "
                f"amt_rule={r['amt_rule']} cap_rule={r['cap_rule']} title={r['title']}"
            )

    # 审计副产物：逐篇分类
    out_csv = HERE / "cleaned_fields.csv"
    fields = [
        "announce_date", "code", "name", "art_code", "title",
        "amt_high_wan", "cap_yuan", "amt_rule", "cap_rule",
        "title_cat", "title_cat_zh", "title_group", "matched_keyword",
    ]
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(fields)
        for r in rows:
            w.writerow([
                r["announce_date"], r["code"], r["name"], r["art_code"], r["title"],
                r["amt_high_wan"], r["cap_yuan"], r["amt_rule"], r["cap_rule"],
                r["_cat"], r["_cat_zh"], r["_group"], r["_kw"],
            ])
    print(f"WROTE {out_csv} rows={len(rows)}")
    print("NOTE no returns tested, no buckets, formal_pass=0")


if __name__ == "__main__":
    main()
