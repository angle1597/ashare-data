#!/usr/bin/env python3
"""1161: verify numbers added to SUMMARY.md appear verbatim in source reports.
Reads raw/*.txt (PAT get-file decoded content) and ./SUMMARY.md. No network."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
SRC = {
 1152: "raw/research_helper_1152_recorder-venv-rerun_report.md.txt",
 1153: "raw/research_helper_1153_eps-two-leg-exbest5-yearly_report.md.txt",
 1154: "raw/research_helper_1154_w4-exit-intraday-deferred9_report.md.txt",
 1155: "raw/research_helper_1155_cold-eps-removed-202404-sameday-kept_report.md.txt",
 1156: "raw/research_helper_1156_summary-add-1147-1151_report.md.txt",
}
CHECKS = {
 1152: ["exit=0","diff_fields=1","diff_fields=0","closed_n=0","open_n=2","real_0925=0"],
 1153: ["0.1848/0.2044/0.0342/0.2790/0.1893/0.0881","0.4323/0.5677","top2=0.5101","4.7736","28/30","0.3855","0.5682","0.3030"],
 1154: ["-0.7758","9/255","-0.7609","-0.6207","-0.1402","-0.0149","+1.1419","+0.3661"],
 1155: ["5/5","-0.0696","0.3450","0.7746","0.3812","0.0295","-0.0185","1.9868<2"],
 1156: ["44行→49行","30个关键数字","fails=0"],
}
def datarows(t):
    return sum(1 for l in t.splitlines() if l.startswith("| ") and not l.startswith("| 来源"))
def main():
    summary = (HERE/"SUMMARY.md").read_text()
    base = (HERE/"raw/research_helper_SUMMARY.md.txt").read_text()
    fails = 0; checks = 0
    for item, tokens in CHECKS.items():
        src = (HERE/SRC[item]).read_text()
        for tok in tokens:
            checks += 1
            in_src, in_sum = tok in src, tok in summary
            ok = in_src and in_sum
            if not ok: fails += 1
            print(f"CHECK item={item} token={tok!r} in_report={in_src} in_summary={in_sum} ok={ok}")
    for item in CHECKS:
        present = f"| {item} |" in summary
        print(f"ROW item={item} present={present}")
        if not present: fails += 1
    print(f"ROWS base={datarows(base)} new={datarows(summary)}")
    if not (datarows(base)==49 and datarows(summary)==54): fails += 1
    formal0 = "正式过线候选：**0**" in summary and "正式过线仍为0（无）" in summary
    print(f"FORMAL_PASS_ZERO phrase_present={formal0}")
    if not formal0: fails += 1
    print(f"RESULT1161 checks={checks} fails={fails} formal_pass=0 new_backtest=none rows=49->54")
    return 1 if fails else 0
if __name__ == "__main__":
    sys.exit(main())
