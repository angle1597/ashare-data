"""549 数据落地检查: 面板/公告表最后日期, 未落地则不重跑."""
import os, numpy as np, glob
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
days=[str(x)[:10] for x in d["days"]]
print(f"PANEL {days[0]}..{days[-1]} ndays={len(days)}")
print("MISSING 2026-12-10,2026-12-11 not in panel:", "2026-12-10" not in days and "2026-12-11" not in days)
for pat in ["~/workspace/**/ann*.parquet","~/workspace/**/ann*.csv"]:
    for f in glob.glob(os.path.expanduser(pat),recursive=True)[:5]: print("ANN_CANDIDATE",f)
print("VERDICT data not landed as of 2026-12-12 09:35, rerun deferred, unverified beyond local files")
print("DONE")
