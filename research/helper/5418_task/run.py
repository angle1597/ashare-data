#!/usr/bin/env python3
"""5418 数据缺口修复路线: isST/amount替代源清单与可行性(只读本地证据).
不联网、不抓取、不绕403/429、不注册、不编造. 未实测项标未核实. formal_pass=0."""
import csv, gzip, importlib.util, os, re
from collections import Counter
import numpy as np
W = os.path.expanduser("~/workspace")
GAP = ["2026-12-09","2026-12-10","2026-12-11","2026-12-14","2026-12-15","2026-12-16"]

# 1) 缺口实测 + amount代理误差(缺口前有真值行: close*volume vs amount)
rows=Counter(); empty=Counter(); proxy_err=[]; pre_amt_empty=0; total=0
with gzip.open(f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz","rt",newline="") as f:
    for r in csv.DictReader(f):
        total+=1; dt=r["date"][:10]
        if dt in GAP:
            rows[dt]+=1
            if not (r.get("isST") or "").strip(): empty["isST"]+=1
            if not (r.get("amount") or "").strip(): empty["amount"]+=1
            if not (r.get("turnover") or "").strip(): empty["turnover"]+=1
        elif not (r.get("amount") or "").strip():
            pre_amt_empty+=1
        elif dt>="2026-11-01" and r.get("volume") and r.get("close"):
            amt=float(r["amount"]); proxy=float(r["close"])*float(r["volume"])
            if amt>0: proxy_err.append(abs(proxy/amt-1))
gap_total=sum(rows.values())
print(f"data3y total_rows={total} gap_days={len(rows)} gap_rows={gap_total} "
      f"isST_empty={empty['isST']} amount_empty={empty['amount']} turnover_empty={empty['turnover']} "
      f"pre_gap_amount_scattered_empty={pre_amt_empty}")
assert gap_total==19146 and empty["isST"]==19146 and empty["amount"]==19146
e=np.array(proxy_err)
print(f"amount_proxy close*volume vs true amount (2026-11-01..12-08有真值行 n={len(e)}): "
      f"median_abs_rel_err={np.median(e):.4f} p90={np.percentile(e,90):.4f} max={e.max():.4f} "
      f"(代理非真值, 仅量级证据)")

# 2) 面板截止
for name in ["bs_aligned_9y","bs_aligned_v2"]:
    b=np.load(f"{W}/18w-work/{name}.npz"); days=[str(x)[:10] for x in b["days"]]
    print(f"panel {name} shape={b['isST'].shape} {days[0]}..{days[-1]} keys={sorted(b.files)} "
          f"ST_lastday={int(b['isST'][-1].sum())} amt_finite_lastday={int(np.isfinite(b['amt'][-1]).sum())}")

# 3) 源A Baostock: 本地脚本字段 + 模块/原始parquet状态(不联网实测)
src=open(f"{W}/ashare-data/fetch_bs.py").read()
fields=re.search(r'FIELDS = "([^"]+)"',src).group(1)
print(f"sourceA_baostock fetch_bs.py FIELDS={fields} has_isST={'isST' in fields} has_amount={'amount' in fields} "
      f"has_turn={'turn' in fields} adjustflag3={'adjustflag=\"3\"' in src} END=today({'END = dt.date.today' in src})")
print(f"sourceA_baostock module_installed={importlib.util.find_spec('baostock') is not None} "
      f"pyarrow_installed={importlib.util.find_spec('pyarrow') is not None} (本机未装=本地不可直接复跑/读parquet, 未核实联网可用性)")
p=f"{W}/18w-work/data/daily_bs.parquet"
print(f"sourceA daily_bs.parquet exists={os.path.exists(p)} size={os.path.getsize(p)} mtime={os.path.getmtime(p):.0f} (原始Baostock落盘, 截止日未核实-无pyarrow未读)")

# 4) 源B 新浪K线(现行增量): gap文件表头
for d in ["20261214","20261215","20261216"]:
    with open(f"{W}/data-3y/gap_{d}.csv") as f: hdr=f.readline().strip()
    print(f"sourceB_sina gap_{d}.csv header={hdr} has_isST={'isST' in hdr} has_amount={'amount' in hdr}")

# 5) 源C meta.csv现名快照(非PIT)
with open(f"{W}/18w-work/data/meta.csv",newline="") as f:
    meta=list(csv.DictReader(f))
st_name=[r for r in meta if "ST" in r["name"]]
print(f"sourceC_meta meta.csv rows={len(meta)} cols={list(meta[0])} name_contains_ST={len(st_name)} "
      f"has_date_col={any('date' in c.lower() and c not in ('ipoDate','outDate') for c in meta[0])} (现名快照无生效日, 非PIT)")

# 6) 源D 东财涨停池zt(仅涨跌停池子集, 非全市场)
zt=open(f"{W}/ashare-data/crawl/zt.py").read()
print(f"sourceD_eastmoney_zt push2ex={'push2ex' in zt} pools_only={'getTopicZTPool' in zt} "
      f"rename_has_amount={'amount=\"amount\"' in zt} rename_has_isST={'isST' in zt} "
      f"local_zt_2026.parquet_size={os.path.getsize(W+'/.crawl-tmp/run/zt/data/zt_2026.parquet')} (池外股票无行, 不能补全市场)")

# 7) 源E/F 饲料截止(fin_bs可读csv.gz; ann parquet不可读只报文件)
mx=""
with gzip.open(f"{W}/18w-work/data/fin_bs.csv.gz","rt",newline="") as f:
    for r in csv.DictReader(f): mx=max(mx,r["pubDate"][:10])
print(f"feed fin_bs max_pubDate={mx} ann_202612.parquet_size={os.path.getsize(W+'/.crawl-tmp/run/ann/data/ann_202612.parquet')} "
      f"ann_max_date=未核实(无pyarrow未读; 5289引用2026-12-01)")

# 8) 本地爬虫脚本清单(字段相关性grep)
for fn in sorted(os.listdir(f"{W}/ashare-data/crawl")):
    if fn.endswith(".py"):
        t=open(f"{W}/ashare-data/crawl/{fn}").read()
        print(f"crawl_script {fn} mentions_isST={'isST' in t} mentions_amount={'amount' in t} mentions_baostock={'baostock' in t}")
print("blocked_local_record: TDX TCP7709/eastmoney push2/push2his沙箱阻断(ashare-18w-notes.md:108引用, 本项未联网复测=未核实当前状态)")
print("unverified: baostock当前联网可用性/限速/2026-12-09后数据是否已更新=未核实(本项禁联网); akshare/tushare/efinance本地未装未查=未核实; 交易所官方ST名单本地无文件=未核实")
print("formal_pass=0 (替代源可行性审计; 不跑收益, 不解冻, 不改冻结)")
