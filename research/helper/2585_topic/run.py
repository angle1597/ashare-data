#!/usr/bin/env python3
"""2585 H00852 tax-basis verification.

Reproducible check only: (1) verify 2575 landed H00852 csv (sha/rows/terminal)
if present, (2) cross-check 2575/2579 stated facts embedded below,
(3) validate the source-search log structure, (4) scenario arithmetic for
materiality (hypothetical withholding fractions, NOT a claim about H00852).
No network access in this script. Official methodology text was searched
2026-12-14 via browser.search/open (see SOURCES); tax basis remains unverified.
"""
import csv, hashlib, json, os, sys

EXPECTED_SHA = "2ed802a3602dd7ba56f56458c844e0a41c74378ee713360c3f81e82bbecdf8b7"
PRICE_TERMINAL = 0.9426071282951702   # 2575/2579, 2020-12-31->2026-11-30
TR_TERMINAL = 1.007319445368092       # 2575/2579 H00852
TR_BASE, TR_END = 7217.76, 7270.59

SOURCES = [
    {"query": "中证指数 H00852 中证1000全收益指数 编制方案 分红 税",
     "result": "no csindex.com.cn methodology document returned; fund prospectuses only, pointing to csindex site"},
    {"query": "site:csindex.com.cn 全收益指数 分红 税后 税前 编制方案",
     "result": "no results"},
    {"query": "中证全收益指数计算 分红再投资 税前 税后",
     "result": "no official tax-treatment statement; fund prospectuses only"},
    {"query": "CSI 1000 Total Return Index H00852 methodology dividend tax",
     "result": "no official methodology document returned"},
    {"query": "\"H00852\" 全收益",
     "result": "no relevant result"},
    {"query": "中证指数 计算与维护细则 全收益指数 现金分红 除数修正",
     "result": "prospectuses cite 计算与维护细则 on csindex site; text itself not returned"},
    {"query": "\"中证1000指数编制方案\" 全收益",
     "result": "no methodology text with tax treatment returned"},
    {"query": "\"全收益指数\" \"中证指数有限公司\" 分红 再投资 除息",
     "result": "no official tax-treatment statement returned"},
    {"query": "\"CSI 1000 Total Return\" index factsheet",
     "result": "no official factsheet returned"},
    {"query": "\"计算与维护细则\" 中证指数 pdf 现金分红",
     "result": "细则 text not returned"},
    {"query": "沪深300全收益 H00300 分红 税前",
     "result": "no analogous official statement returned"},
    {"url": "https://www.csindex.com.cn/",
     "result": "browser.open timed out (no HTTP status, no 403/429); not retried"},
]

def find_csv():
    if len(sys.argv) > 1:
        return sys.argv[1]
    for p in ["index_H00852_raw.csv", "../2575_topic/index_H00852_raw.csv",
              os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1337/2575_topic/index_H00852_raw.csv")]:
        if os.path.exists(p):
            return p
    return None

def main():
    lines = []
    csv_path = find_csv()
    csv_info = {"found": bool(csv_path), "path": csv_path}
    if csv_path:
        data = open(csv_path, "rb").read()
        sha = hashlib.sha256(data).hexdigest()
        rows = list(csv.DictReader(data.decode("utf-8").splitlines()))
        by_date = {r["date"]: float(r["close"]) for r in rows}
        terminal = by_date["2026-11-30"] / by_date["2020-12-31"]
        csv_info.update(sha256=sha, sha_match=(sha == EXPECTED_SHA), rows=len(rows),
                        first=rows[0]["date"], last=rows[-1]["date"],
                        base_close=by_date["2020-12-31"], end_close=by_date["2026-11-30"],
                        terminal=terminal)
        assert sha == EXPECTED_SHA, "sha mismatch vs 2575"
        assert len(rows) == 1522
        assert abs(by_date["2020-12-31"] - TR_BASE) < 1e-9
        assert abs(by_date["2026-11-30"] - TR_END) < 1e-9
        assert abs(terminal - TR_TERMINAL) < 1e-12
        lines.append(f"CSV {csv_path} sha256={sha} match2575=True rows=1522 "
                     f"{rows[0]['date']}..{rows[-1]['date']}")
        lines.append(f"TR_TERMINAL {TR_END}/{TR_BASE}={terminal:.4f} expect=1.0073")
    else:
        lines.append("CSV not found locally; using 2575/2579 embedded values only (未核实本地复算)")

    ratio = TR_TERMINAL / PRICE_TERMINAL
    lines.append(f"PRICE_TERMINAL={PRICE_TERMINAL:.4f} TR_OVER_PRICE={ratio:.4f} DIFF_PP={TR_TERMINAL-PRICE_TERMINAL:+.4f}")

    # Scenario arithmetic ONLY: if H00852 were gross and a withholding fraction
    # t applied to the whole dividend-reinvestment excess (ratio-1), the net
    # terminal would be approx price_terminal*(1+(ratio-1)*(1-t)). Compounding
    # path ignored; t values are hypothetical, not asserted tax rates.
    scenarios = {}
    for t in (0.10, 0.20):
        net = PRICE_TERMINAL * (1 + (ratio - 1) * (1 - t))
        scenarios[str(t)] = {"approx_net_terminal_if_gross": net,
                             "delta_vs_reported_tr": net - TR_TERMINAL}
        lines.append(f"SCENARIO hypothetical_withholding={t:.0%} approx_net_terminal={net:.4f} "
                     f"delta_vs_H00852={net-TR_TERMINAL:+.4f} (scenario only, tax basis unverified)")

    for s in SOURCES:
        key = s.get("query") or s.get("url")
        lines.append(f"SOURCE {key} -> {s['result']}")
    lines.append("TAX_BASIS unverified: no official csindex methodology/计算与维护细则 text "
                 "stating pre-/post-tax dividend treatment was obtained; no 403/429 encountered")
    lines.append("VERDICT H00852=中证1000全收益指数(2575核实) 分红税前/税后=未核实 formal_pass=0")
    lines.append("DONE")

    out = "\n".join(lines) + "\n"
    here = os.path.dirname(os.path.abspath(__file__))
    open(os.path.join(here, "output.txt"), "w").write(out)
    results = {
        "task": "2585 H00852 dividend tax-basis verification (2579 unverified item), diagnostic, formal_pass=0",
        "formal_pass": 0,
        "status": "unverified",
        "index": {"code": "H00852", "name": "中证1000全收益指数",
                  "name_en": "CSI 1000 Total Return Index",
                  "price_code": "000852", "price_name": "中证1000指数",
                  "verified_by": "2575 (csindex interface name fields)"},
        "tax_basis": "未核实 (pre-tax vs post-tax dividend reinvestment not confirmed from official methodology text)",
        "searched_at": "2026-12-14",
        "sources": SOURCES,
        "official_urls_attempted": ["https://www.csindex.com.cn/"],
        "prior_reports": [
            "https://raw.githubusercontent.com/angle1597/ashare-data/main/research/helper/2575_topic/report.md",
            "https://raw.githubusercontent.com/angle1597/ashare-data/main/research/helper/2579_topic/report.md",
        ],
        "http_403_429": "none encountered (csindex homepage fetch timed out, no HTTP status)",
        "csv_check": csv_info,
        "terminals_2020-12-31_to_2026-11-30": {
            "price_000852": PRICE_TERMINAL, "total_return_H00852": TR_TERMINAL,
            "ratio": ratio, "diff_pp": TR_TERMINAL - PRICE_TERMINAL},
        "hypothetical_withholding_scenarios": scenarios,
        "scenario_note": "arithmetic materiality bound only; withholding fractions hypothetical, not asserted rates, compounding path ignored",
        "implication": "2579 excess vs H00852 stands as computed; if H00852 is gross, true net benchmark is lower and excess understated by at most scenario delta; direction does not upgrade any conclusion",
    }
    json.dump(results, open(os.path.join(here, "results.json"), "w"),
              ensure_ascii=False, indent=2)
    print(out, end="")

if __name__ == "__main__":
    main()
