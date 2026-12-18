#!/usr/bin/env python3
lines=["HELPER 6994 本批汇总",
 "6990-6993全打勾无新过线6712/6725未收口,DAILY已补记,formal_pass=0"]
print("\n".join(lines))
from pathlib import Path
(Path(__file__).parent/"output.txt").write_text("\n".join(lines)+"\n")
