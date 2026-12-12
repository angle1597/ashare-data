#!/usr/bin/env python3
"""865 数据落地复查五十: 本地12-10/11完整性 + 851-860前提抽查计数. 不跑回测."""
import csv, gzip, os, re
from collections import Counter, defaultdict

CSV = os.environ.get("DAILY_CSV", os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src851_860")
# 2026-12-12 PAT get-file research/data 清单快照(18项), 无12-10/11日线新文件
REPO_DATA = ["README.md","cache_bk_members.pkl","cache_bkflow_hist.pkl","cache_cyq5.npz",
 "cache_events5.pkl","cache_fin_bs.parquet","cache_float.pkl","cache_full5.npz.part00",
 "cache_full5.npz.part01","cache_full5.npz.part02","cache_full5.npz.part03",
 "cache_full5.npz.part04","cache_gdhs_res.pkl","cache_inst_res.pkl",
 "cache_pre_top.pkl.part00","cache_pre_top.pkl.part01","r18w_dragon_sentiment.npz","v2"]

def main():
    total=0; dates=set(); dmin=dmax=None
    per=defaultdict(Counter)  # date>=2026-12-01
    with gzip.open(CSV,"rt",newline="") as f:
        r=csv.DictReader(f)
        print("HEADER", ",".join(r.fieldnames))
        for row in r:
            total+=1; d=row["date"]; dates.add(d)
            dmin=d if dmin is None or d<dmin else dmin
            dmax=d if dmax is None or d>dmax else dmax
            if d>="2026-12-01":
                c=per[d]; c["rows"]+=1
                for k in ("open","high","low","close","volume","amount","prev_close","isST","turnover"):
                    if row.get(k,"") in ("",None): c[f"empty_{k}"]+=1
                c[f"source_{row.get('source','')}"]+=1
    print(f"TOTAL rows={total} trading_days={len(dates)} range={dmin}..{dmax}")
    for d in sorted(per):
        c=per[d]
        print(f"DAY {d} rows={c['rows']} empty_amount={c['empty_amount']} "
              f"empty_isST={c['empty_isST']} empty_turnover={c['empty_turnover']} "
              f"empty_close={c['empty_close']} empty_volume={c['empty_volume']} "
              f"sources={ {k[7:]:v for k,v in c.items() if k.startswith('source_')} }")
    for d in ("2026-12-10","2026-12-11"):
        c=per.get(d,Counter()); n=c["rows"]
        complete = n>0 and c["empty_amount"]==0 and c["empty_isST"]==0 and c["empty_turnover"]==0
        print(f"COMPLETE {d} rows={n} amount/isST/turnover全空="
              f"{c['empty_amount']}/{c['empty_isST']}/{c['empty_turnover']} complete={complete}")
    new=[x for x in REPO_DATA if re.search(r"1210|1211|202612|daily",x)]
    print(f"REPO research/data entries={len(REPO_DATA)} new_daily_like={new}")
    print("VERDICT complete_landed=False (12-10/11有OHLCV行但amount/isST/turnover全空, 仓库无新日线文件; 不真复跑)")
    # 851-860 前提抽查计数
    keys=["2026-12-08","2026-11-30","3446","point-in-time","PIT","未核实"]
    for i in range(851,861):
        p=os.path.join(SRC,f"{i}.md")
        if not os.path.exists(p):
            print(f"ITEM {i} MISSING src"); continue
        t=open(p,encoding="utf-8").read()
        cnt={k:t.count(k) for k in keys}
        m=re.search(r"\| 区间 \| ([^|]{0,120})",t)
        print(f"ITEM {i} chars={len(t)} counts={cnt} interval_head={m.group(1).strip()[:110] if m else 'NA'}")
if __name__=="__main__":
    main()
