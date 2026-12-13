#!/usr/bin/env python3
"""1649: extract conclusion sentence verbatim from 1640-1644 report.md and verify.
Source: ~/workspace/<n>_task/report.md (local present for all five; if missing,
task says fetch via gh_pat.py get-file -- not needed here, missing is reported).
Checks: (1) extracted sentence found verbatim in its source report;
(2) extracted sentence found verbatim in ~/workspace/1649_task/report.md
(increment draft). Prints x/5. No new numbers are computed."""
import pathlib, re, sys

HOME = pathlib.Path.home()
ITEMS = [1640, 1641, 1642, 1643, 1644]

def extract_conclusion(text):
    m = re.search(r"^## 结论\s*\n+(.+?)\s*$", text, re.S | re.M)
    if not m:
        return None
    # first non-empty paragraph after the heading, whitespace-normalised only
    # for line joins; source paragraphs are single lines, so this is verbatim.
    para = m.group(1).strip().split("\n\n")[0].strip()
    return " ".join(para.splitlines()).strip()

def main():
    own_report = HOME / "workspace/1649_task/report.md"
    own_text = own_report.read_text(encoding="utf-8") if own_report.exists() else ""
    ok = 0
    for n in ITEMS:
        src = HOME / f"workspace/{n}_task/report.md"
        if not src.exists():
            print(f"{n} MISSING_SOURCE {src} (fallback: gh_pat.py get-file angle1597 ashare-data research/helper/{n}_task/report.md)")
            continue
        text = src.read_text(encoding="utf-8")
        sent = extract_conclusion(text)
        if sent is None:
            print(f"{n} NO_CONCLUSION_SECTION")
            continue
        in_src = sent in text
        in_own = sent in own_text
        print(f"{n} in_source={in_src} in_1649_report={in_own} chars={len(sent)}")
        print(f"{n} SENTENCE: {sent}")
        if in_src and in_own:
            ok += 1
    print(f"VERIFY {ok}/5")
    print("OVERLINE_COUNT new_in_1640_1644=0 existing_1636_candidate=1_downgrade_annotated (per 292 threshold; 1641 single-slot five-line pass without split-half not reported, 1640 revised version without split-half not newly reported)")
    return 0 if ok == 5 else 1

if __name__ == "__main__":
    sys.exit(main())
