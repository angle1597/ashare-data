"""从 HuggingFace 开源 1 分钟数据集（vessel888/china-a-share-1min-ohlcv，镜像 neigezhu/…，Apache-2.0）
批量下载主板个股 → 抽取 ①09:30 竞价 bar（仅沪市等于竞价成交；深市混入 9:30 首笔连续竞价，需用通达信替换）
②聚合为 5 分钟线（右闭右标签，09:30 竞价单独成一根 09:30 bar），只保留 >= START。下载后原文件即删，不占盘。
用法: python3 hf_extract.py <codes_file 每行一个代码> <out_dir> [threads=8] [start=2021-01-01]
本任务只做吞吐测试，未全量运行。"""
import sys, os, time, urllib.request, threading, queue
import pandas as pd
HF = "https://huggingface.co/datasets/vessel888/china-a-share-1min-ohlcv/resolve/main/data/stock_1m/{ex}/{code}.parquet"

def process(code, out_dir, start, tmp="/tmp/hfx"):
    ex = "SH" if code.startswith("6") else "SZ"
    os.makedirs(tmp, exist_ok=True); p = f"{tmp}/{code}.parquet"
    urllib.request.urlretrieve(HF.format(ex=ex, code=code), p)
    df = pd.read_parquet(p); os.remove(p)
    df = df[df.timestamp >= start]
    if df.empty: return 0
    hm = df.timestamp.dt.strftime("%H:%M")
    auc = df[hm == "09:30"][["timestamp", "open", "volume", "turnover"]].copy()
    auc["date"] = auc.timestamp.dt.date; auc = auc.drop(columns="timestamp")
    auc.columns = ["auc_price", "auc_vol_sh", "auc_amt", "date"]
    auc["auc_exact"] = ex == "SH"
    auc.insert(0, "code", code)
    # 5 分钟：右闭右标签，09:30 竞价 bar 并入 09:35
    x = df.set_index("timestamp")
    agg = x.resample("5min", closed="right", label="right").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum", "turnover": "sum"}).dropna(subset=["open"])
    agg.insert(0, "code", code)
    os.makedirs(f"{out_dir}/auction", exist_ok=True); os.makedirs(f"{out_dir}/m5", exist_ok=True)
    auc.to_parquet(f"{out_dir}/auction/{code}.parquet", index=False)
    agg.reset_index().to_parquet(f"{out_dir}/m5/{code}.parquet", index=False)
    return len(df)

if __name__ == "__main__":
    codes = [l.strip() for l in open(sys.argv[1]) if l.strip()]
    out = sys.argv[2]; nt = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    start = pd.Timestamp(sys.argv[4] if len(sys.argv) > 4 else "2021-01-01")
    q = queue.Queue(); [q.put(c) for c in codes]; done = []; lock = threading.Lock()
    def w():
        while True:
            try: c = q.get_nowait()
            except queue.Empty: return
            try: n = process(c, out, start)
            except Exception as e: n = f"ERR {e}"
            with lock: done.append((c, n))
    t = time.time(); ths = [threading.Thread(target=w) for _ in range(nt)]
    [x.start() for x in ths]; [x.join() for x in ths]
    dt = time.time() - t
    print(f"{len(codes)} files in {dt:.1f}s = {dt/len(codes):.2f}s/file; errors={[d for d in done if isinstance(d[1], str)]}")
