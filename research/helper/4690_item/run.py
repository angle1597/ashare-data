# 4690: extract 4671-4689 check status from HELPER_TODO.md (see report.md); rerun logic in parent run 2026-12-16 01:54
import re,sys
txt=open(sys.argv[1]).read().splitlines()
for l in txt:
 m=re.match(r"(46[7-8]\d)\.\s",l)
 if m and 4671<=int(m.group(1))<=4689: print(m.group(1), "done=" , "✅" in l)
