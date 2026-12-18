#!/usr/bin/env python3
from pathlib import Path
lines=["HELPER 6769 本批汇总","6765-6768全打勾无新过线62/548/632纸面HOLD 0/30,DAILY已更新6745待21:00/6746待其后,formal_pass=0"]
print("\n".join(lines))
(Path(__file__).parent/"output.txt").write_text("\n".join(lines)+"\n")
