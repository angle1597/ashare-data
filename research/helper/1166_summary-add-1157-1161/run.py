#!/usr/bin/env python3
"""1166 SUMMARY补1157-1161: 关键数字逐字溯源校验(只读,不联网)。
每个 token 须逐字出现在对应原项 report.md(raw/<项>.md,PAT get-file 解码原文)
且出现在更新后 SUMMARY.md;另核行数54->59、五行在位、正式过线短语。
"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
CHECKS = {
 1157: ["0.5682","0.3476","0.6118","3/6笔","2个入场日","0.8662","2.9115",
        "0.3030","0.2935","0.9301","8/31笔","8个不同入场日","4个入场月","5.5614"],
 1158: ["-0.0500","0.0056","433只跌停","-0.0670","0.3473","-0.0437","同日其他W4为0笔"],
 1159: ["-0.0185","-0.0700","25.20%","-0.0176","95.49%","-0.0011","1.9868<2"],
 1160: ["exit=0","1152双exit=0","rows=2","real_0925=0/2","n_real_0925==rows>0"],
 1161: ["49行→54行","33个关键数字","fails=0"],
}
def rows(text):
    return [l for l in text.splitlines()
            if l.startswith("| ") and not l.startswith("| 来源") and not l.startswith("|---")]
def main():
    base = (HERE/"raw/SUMMARY_base.md").read_text()
    new = (HERE/"SUMMARY.md").read_text()
    fails = 0; checks = 0
    for item, tokens in CHECKS.items():
        src = (HERE/f"raw/{item}.md").read_text()
        for tok in tokens:
            checks += 1
            in_src, in_new = tok in src, tok in new
            ok = in_src and in_new
            if not ok: fails += 1
            print(f"CHECK1166 item={item} token={tok!r} in_report={in_src} in_summary={in_new} {'PASS' if ok else 'FAIL'}")
    rb, rn = len(rows(base)), len(rows(new))
    print(f"ROWS1166 base={rb} new={rn} expect=54->59 {'PASS' if (rb,rn)==(54,59) else 'FAIL'}")
    if (rb, rn) != (54, 59): fails += 1
    for item in CHECKS:
        present = any(l.startswith(f"| {item} |") for l in new.splitlines())
        print(f"ROW1166 item={item} present={present} {'PASS' if present else 'FAIL'}")
        if not present: fails += 1
    formal = "正式过线候选：**0**" in new and "正式过线仍为0（无）" in new
    print(f"FORMAL1166 formal_pass=0 phrase={formal} {'PASS' if formal else 'FAIL'}")
    if not formal: fails += 1
    print(f"RESULT1166 checks={checks} fails={fails} formal_pass=0 new_backtest=none rows={rb}->{rn}")
    return 1 if fails else 0
if __name__ == "__main__":
    sys.exit(main())
