#!/usr/bin/env python3
"""4041 回购已解析600篇合并字段表：4026+4036两格合并去重校验与覆盖率总账。

只落表不测收益。输入（只读，相对本目录 ../）：
  ../4026_task/parsed_fields.csv   第一格300篇解析字段（无4031分类列）
  ../4031_task/cleaned_fields.csv  第一格300篇4031标题分类（无amt_low_wan列）
  ../4036_task/parsed_fields2.csv  第二格300篇解析字段（含class4031/group4031列）
复跑：cd 4041_task && python3 run.py > output.txt
副产物：同目录 merged_fields_600.csv（600行，含来源格与分类列；每次运行覆写）。

合并口径：第一格字段取4026、分类取4031（按art_code对齐并校验字段一致）；
第二格字段与分类均取4036。另按4031 RULES（顺序首命中）对600篇标题重分类，
与两格存储分类逐篇比对，校验分类口径一致。
覆盖率三口径（4031定义）：未清洗=全部600；主口径=只剔污染类
（restricted_stock/supplement/correction）；严格口径=污染+异类
（first_buyback/dividend_subst/perf_comp）全剔、只留keep。
both=amt_high_wan与cap_yuan皆非空。
"""
import csv
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
P4026 = HERE.parent / "4026_task" / "parsed_fields.csv"
P4031 = HERE.parent / "4031_task" / "cleaned_fields.csv"
P4036 = HERE.parent / "4036_task" / "parsed_fields2.csv"
OUT_CSV = HERE / "merged_fields_600.csv"

# 4031 RULES 原样：(类别键, 组别, 关键词清单)，顺序即判定优先级
RULES = [
    ("restricted_stock", "pollution", ["限制性股票"]),
    ("supplement", "pollution", ["补充公告"]),
    ("correction", "pollution", ["更正公告"]),
    ("first_buyback", "hetero", ["首次回购", "首次实施回购"]),
    ("dividend_subst", "hetero", ["替代分红"]),
    ("perf_comp", "hetero", ["业绩补偿"]),
]


def classify(title):
    for key, group, kws in RULES:
        if any(kw in title for kw in kws):
            return key, group
    return "keep", "keep"


def load(p):
    with open(p, newline="", encoding="utf-8") as f:
        rdr = csv.DictReader(f)
        return rdr.fieldnames, list(rdr)


def has(r, c):
    return r.get(c) not in (None, "", "None")


def cov(rows):
    n = len(rows)
    amt = sum(1 for r in rows if has(r, "amt_high_wan"))
    cap = sum(1 for r in rows if has(r, "cap_yuan"))
    both = sum(1 for r in rows if has(r, "amt_high_wan") and has(r, "cap_yuan"))
    return n, amt, cap, both


def fmt(label, rows):
    n, amt, cap, both = cov(rows)
    if n == 0:
        return f"{label} n=0"
    return (f"{label} n={n} amt_high={amt}/{n}={amt/n:.4f} "
            f"cap={cap}/{n}={cap/n:.4f} both={both}/{n}={both/n:.4f}")


def calibers(rows):
    return [
        ("uncleaned", rows),
        ("main_excl_pollution", [r for r in rows if r["title_group"] != "pollution"]),
        ("strict_keep_only", [r for r in rows if r["title_group"] == "keep"]),
    ]


def main():
    c26, r26 = load(P4026)
    c31, r31 = load(P4031)
    c36, r36 = load(P4036)
    print(f"INPUT 4026 {P4026} rows={len(r26)} cols={c26}")
    print(f"INPUT 4031 {P4031} rows={len(r31)} cols={c31}")
    print(f"INPUT 4036 {P4036} rows={len(r36)} cols={c36}")
    print(f"NOTE 4036_has_class4031={'class4031' in c36} 4031_has_amt_low={'amt_low_wan' in c31}")

    # ---- 4031 与 4026 对齐校验（art_code 集合、逐字段一致）----
    by31 = {r["art_code"]: r for r in r31}
    set26 = [r["art_code"] for r in r26]
    print(f"ALIGN_4031_4026 art_code_set_equal={set(set26) == set(by31)} "
          f"same_order={set26 == [r['art_code'] for r in r31]}")
    for col in ["announce_date", "code", "name", "title", "amt_high_wan",
                "cap_yuan", "amt_rule", "cap_rule"]:
        mism = sum(1 for r in r26 if r[col] != by31[r["art_code"]][col])
        print(f"ALIGN_4031_4026 col={col} mismatches={mism}")

    # ---- 合并600行 ----
    merged = []
    for r in r26:
        c = by31[r["art_code"]]
        merged.append({
            "source_grid": "4026", "announce_date": r["announce_date"],
            "code": r["code"], "name": r["name"], "art_code": r["art_code"],
            "title": r["title"], "title_cat": c["title_cat"],
            "title_group": c["title_group"], "http_status": r["http_status"],
            "body_chars": r["body_chars"], "amt_low_wan": r["amt_low_wan"],
            "amt_high_wan": r["amt_high_wan"], "amt_rule": r["amt_rule"],
            "cap_yuan": r["cap_yuan"], "cap_rule": r["cap_rule"],
        })
    for r in r36:
        merged.append({
            "source_grid": "4036", "announce_date": r["announce_date"],
            "code": r["code"], "name": r["name"], "art_code": r["art_code"],
            "title": r["title"], "title_cat": r["class4031"],
            "title_group": r["group4031"], "http_status": r["http_status"],
            "body_chars": r["body_chars"], "amt_low_wan": r["amt_low_wan"],
            "amt_high_wan": r["amt_high_wan"], "amt_rule": r["amt_rule"],
            "cap_yuan": r["cap_yuan"], "cap_rule": r["cap_rule"],
        })
    for r in merged:
        r["both_fields"] = "1" if has(r, "amt_high_wan") and has(r, "cap_yuan") else "0"
    merged.sort(key=lambda r: (r["announce_date"], r["code"], r["art_code"]))
    g26 = [r for r in merged if r["source_grid"] == "4026"]
    g36 = [r for r in merged if r["source_grid"] == "4036"]
    dates = [r["announce_date"] for r in merged]
    print(f"MERGED rows={len(merged)} grid4026={len(g26)} grid4036={len(g36)} "
          f"announce_date {min(dates)}~{max(dates)}")

    # ---- art_code 去重校验 ----
    for label, rows in [("4026", g26), ("4036", g36), ("merged600", merged)]:
        codes = [r["art_code"] for r in rows]
        dup = [k for k, v in Counter(codes).items() if v > 1]
        print(f"DEDUP {label} rows={len(rows)} unique_art_code={len(set(codes))} "
              f"duplicate_art_code={len(dup)} dup_list={dup}")
    inter = set(r["art_code"] for r in g26) & set(r["art_code"] for r in g36)
    print(f"DEDUP intersection_4026_4036={len(inter)} list={sorted(inter)}")
    empty_art = sum(1 for r in merged if not has(r, "art_code"))
    print(f"DEDUP empty_art_code={empty_art} unique_stock_code={len(set(r['code'] for r in merged))}")

    # ---- 分类口径复核：4031 RULES 重分类 vs 存储分类 ----
    mism_cat = [r for r in merged if classify(r["title"]) != (r["title_cat"], r["title_group"])]
    print(f"CLASS_RECHECK rules_reclassify_mismatches={len(mism_cat)}/600 "
          f"{[(r['art_code'], r['title_cat'], classify(r['title'])[0]) for r in mism_cat]}")
    for label, rows in [("4026", g26), ("4036", g36), ("merged600", merged)]:
        cc = Counter(r["title_cat"] for r in rows)
        gg = Counter(r["title_group"] for r in rows)
        print(f"CLASS {label} by_cat={dict(sorted(cc.items()))} by_group={dict(sorted(gg.items()))}")

    # ---- 字段完整性 ----
    for label, rows in [("4026", g26), ("4036", g36), ("merged600", merged)]:
        n = len(rows)
        parts = []
        for col in ["amt_low_wan", "amt_high_wan", "cap_yuan"]:
            k = sum(1 for r in rows if has(r, col))
            parts.append(f"{col}={k}/{n}={k/n:.4f}")
        amt_any = sum(1 for r in rows if has(r, "amt_low_wan") or has(r, "amt_high_wan"))
        amt_both = sum(1 for r in rows if has(r, "amt_low_wan") and has(r, "amt_high_wan"))
        both = sum(1 for r in rows if r["both_fields"] == "1")
        print(f"COMPLETENESS {label} " + " ".join(parts) +
              f" amt_any={amt_any}/{n}={amt_any/n:.4f} amt_low_and_high={amt_both}/{n}={amt_both/n:.4f}"
              f" both_fields={both}/{n}={both/n:.4f}")
    # 合理性区间（沿用4026/4036口径：金额上限100万~200亿元即100~2000000万元、下限<=上限；价上限0.5~2000元）
    ah = [r for r in merged if has(r, "amt_high_wan")]
    ah_sane = sum(1 for r in ah if 100 <= float(r["amt_high_wan"]) <= 2000000
                  and (not has(r, "amt_low_wan") or float(r["amt_low_wan"]) <= float(r["amt_high_wan"])))
    cp = [r for r in merged if has(r, "cap_yuan")]
    cp_sane = sum(1 for r in cp if 0.5 <= float(r["cap_yuan"]) <= 2000)
    print(f"SANITY merged600 amount_high_sane={ah_sane}/{len(ah)} cap_sane={cp_sane}/{len(cp)}")
    print(f"RULES merged600 amt_rule={dict(sorted(Counter(r['amt_rule'] for r in merged).items()))} "
          f"cap_rule={dict(sorted(Counter(r['cap_rule'] for r in merged).items()))}")
    body_ok = sum(1 for r in merged if int(r["body_chars"] or 0) > 200)
    print(f"BODY merged600 body_chars_gt200={body_ok}/600={body_ok/600:.4f} "
          f"http_status={dict(sorted(Counter(r['http_status'] for r in merged).items()))}")

    # ---- 三口径覆盖率总账（合并 + 分格）----
    for label, rows in [("merged600", merged), ("grid4026", g26), ("grid4036", g36)]:
        for cal, sub in calibers(rows):
            print("COVERAGE " + fmt(f"{label} {cal}", sub))
    pol = [r for r in merged if r["title_group"] == "pollution"]
    het = [r for r in merged if r["title_group"] == "hetero"]
    print("COVERAGE " + fmt("merged600 pollution_only_for_reference", pol))
    print("COVERAGE " + fmt("merged600 hetero_only_for_reference", het))
    print("RECONCILE expected_from_reports uncleaned_both=560/600=0.9333 "
          "main_both=560/585=0.9573 strict_both=557/577=0.9653 "
          "(4026: 276/300,276/291,274/284; 4036: 284/300,284/294,283/293)")

    # ---- 逐年表（合并，三口径 both + 主口径 amt/cap）----
    for y in sorted(set(d[:4] for d in dates)):
        rows = [r for r in merged if r["announce_date"][:4] == y]
        cells = []
        for cal, sub in calibers(rows):
            n, amt, cap, both = cov(sub)
            cells.append(f"{cal} n={n} both={both}/{n}={both/n:.4f}" if n else f"{cal} n=0")
        n, amt, cap, both = cov([r for r in rows if r["title_group"] != "pollution"])
        ep = sum(1 for r in rows if r["title_group"] == "pollution")
        eh = sum(1 for r in rows if r["title_group"] == "hetero")
        print(f"YEAR {y} excl_pollution={ep} excl_hetero={eh} | " + " | ".join(cells) +
              f" | main amt_high={amt}/{n}={amt/n:.4f} cap={cap}/{n}={cap/n:.4f}")

    # ---- miss 构成 ----
    miss = [r for r in merged if r["both_fields"] == "0"]
    amt_only = [r for r in miss if not has(r, "amt_high_wan") and has(r, "cap_yuan")]
    cap_only = [r for r in miss if has(r, "amt_high_wan") and not has(r, "cap_yuan")]
    both_miss = [r for r in miss if not has(r, "amt_high_wan") and not has(r, "cap_yuan")]
    print(f"MISS merged600 total={len(miss)}/600 amt_only_miss={len(amt_only)} "
          f"cap_only_miss={len(cap_only)} both_miss={len(both_miss)}")
    print(f"MISS by_grid={dict(sorted(Counter(r['source_grid'] for r in miss).items()))} "
          f"by_group={dict(sorted(Counter(r['title_group'] for r in miss).items()))} "
          f"by_cat={dict(sorted(Counter(r['title_cat'] for r in miss).items()))}")
    for cal, sub in calibers(merged):
        m = [r for r in sub if r["both_fields"] == "0"]
        print(f"MISS {cal} miss={len(m)}/{len(sub)} "
              f"amt_only={sum(1 for r in m if not has(r,'amt_high_wan') and has(r,'cap_yuan'))} "
              f"cap_only={sum(1 for r in m if has(r,'amt_high_wan') and not has(r,'cap_yuan'))} "
              f"both_miss={sum(1 for r in m if not has(r,'amt_high_wan') and not has(r,'cap_yuan'))}")
    print("MISS_LIST (announce_date code name art_code grid cat amt_rule cap_rule)")
    for r in miss:
        print(f"  {r['announce_date']} {r['code']} {r['name']} {r['art_code']} "
              f"grid={r['source_grid']} cat={r['title_cat']} "
              f"amt_rule={r['amt_rule']} cap_rule={r['cap_rule']}")

    # ---- 落合并表 ----
    fields = ["source_grid", "announce_date", "code", "name", "art_code", "title",
              "title_cat", "title_group", "http_status", "body_chars",
              "amt_low_wan", "amt_high_wan", "amt_rule", "cap_yuan", "cap_rule",
              "both_fields"]
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(merged)
    print(f"WROTE {OUT_CSV} rows={len(merged)} cols={fields}")
    print("POOL standard_subset=2101 parsed=600 remaining=1501 (2101-600, per 4026/4036 reports)")
    print("formal_pass=0 (field merge only, no return test)")


if __name__ == "__main__":
    main()
