"""交叉核对：HuggingFace 1分钟数据集的 09:30 bar vs 通达信分笔 09:25 竞价成交。
用法: python3 xcheck_hf_tdx.py 600000 000001 ...（parquet 先下载到 /tmp/hf/）"""
import sys, os, urllib.request, random
sys.path.insert(0, "/workspace/work/ashare/r18w3_data")
import pandas as pd
from tdx_speed import first_page
from tdx_auction import auction
from mootdx.quotes import Quotes
HF = "https://huggingface.co/datasets/vessel888/china-a-share-1min-ohlcv/resolve/main/data/stock_1m/{ex}/{code}.parquet"
os.makedirs("/tmp/hf", exist_ok=True)
c = Quotes.factory(market="std", timeout=15)
random.seed(1)
rows = []
for code in sys.argv[1:]:
    ex = "SH" if code.startswith("6") else "SZ"
    p = f"/tmp/hf/{code}.parquet"
    if not os.path.exists(p): urllib.request.urlretrieve(HF.format(ex=ex, code=code), p)
    df = pd.read_parquet(p); df["d"] = df.timestamp.dt.strftime("%Y%m%d")
    b930 = df[df.timestamp.dt.strftime("%H:%M") == "09:30"].set_index("d")
    days = [d for d in b930.index if d >= "20210101"]
    for d in random.sample(days, 4):
        t = first_page(c, code, d); a = auction(t) if t is not None else {}
        h = b930.loc[d]
        rows.append(dict(code=code, d=d, hf_open=h.open, hf_close=h.close, hf_vol=int(h.volume), hf_amt=h.turnover,
                         tdx_px=a.get("auc_price"), tdx_vol=(a.get("auc_vol_lots") or 0) * 100, tdx_amt=a.get("auc_amt_est")))
r = pd.DataFrame(rows); r["vol_ratio"] = (r.hf_vol / r.tdx_vol).round(3)
print(r.to_string())
r.to_csv("/workspace/work/ashare/r18w3_data/xcheck_hf_tdx.csv", index=False)
