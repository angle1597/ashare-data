#!/usr/bin/env python3
"""1654: DAILY_2026-12-13 increment 1645-1649 verbatim conclusion check.
Only reads ~/workspace/1645_task..1649_task/report.md and this report.md.
1647 has no '## 结论' section; its closing sensitivity paragraph is extracted
verbatim instead and flagged as such. No new numbers computed."""
import pathlib, re, sys
HOME = pathlib.Path.home()
ITEMS = [1645, 1646, 1647, 1648, 1649]
FALLBACK_1647 = "以上仅为成本敏感性事实，不构成过线/不过线判定，不据此选档下结论。真实可执行滑点水平未核实，需实盘/纸面成交记录另行核对。"

def extract(text, n):
    m = re.search(r"^## 结论\s*\n+(.+?)\s*$", text, re.S | re.M)
    if m:
        para = m.group(1).strip().split("\n\n")[0].strip()
        return " ".join(para.splitlines()).strip(), "conclusion_section"
    if n == 1647 and FALLBACK_1647 in text:
        return FALLBACK_1647, "no_conclusion_section_fallback_closing_paragraph"
    return None, "none"

def main():
    own = HOME / "workspace/1654_task/report.md"
    own_text = own.read_text(encoding="utf-8") if own.exists() else ""
    ok = 0
    for n in ITEMS:
        src = HOME / f"workspace/{n}_task/report.md"
        if not src.exists():
            print(f"{n} MISSING_SOURCE {src}"); continue
        text = src.read_text(encoding="utf-8")
        sent, how = extract(text, n)
        if sent is None:
            print(f"{n} NO_CONCLUSION_SECTION"); continue
        in_src, in_own = sent in text, sent in own_text
        print(f"{n} extract={how} in_source={in_src} in_1654_report={in_own} chars={len(sent)}")
        print(f"{n} SENTENCE: {sent}")
        ok += bool(in_src and in_own)
    print(f"VERIFY {ok}/5")
    print("OVERLINE_COUNT increment_1645_1649_meeting_292=2 (1645 single-slot split-half both 5/5, downgrade: even-half 1.5890<2; 1646 elig[t-1] split-half both 5/5, downgrade: 8-slot not single-stock, odd-half 1.8486<2); 1647 no overline claim, 1648 execution sheet, 1649 prior increment; not two independent new strategies, 1646 completes 1640/1636 revision")
    return 0 if ok == 5 else 1

if __name__ == "__main__":
    sys.exit(main())
