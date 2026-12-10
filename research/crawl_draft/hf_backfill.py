"""历史回填：HuggingFace 数据集 vessel888/china-a-share-1min-ohlcv（Apache-2.0，2010-01-04 ~ 2026-08-06/07）
抽主板（含退市）每日 09:30 bar（=竞价；沪市精确，深市混入 9:30 首笔连续竞价 → auc_exact=False）和 5 分钟线。
边下边删。分片：SHARD=i NSHARD=n。产物 Release `hf-backfill`：hf_auc_sXX.parquet, hf_m5_sXX.parquet。LIMIT=k 只做前 k 只（测试）。"""
import os, time, threading, queue, urllib.request
import pandas as pd, pyarrow as pa, pyarrow.parquet as pq
from huggingface_hub import HfApi
from common import *

TAG = "hf-backfill"
REPO = "vessel888/china-a-share-1min-ohlcv"
URL = "https://huggingface.co/datasets/" + REPO + "/resolve/main/data/stock_1m/{ex}/{code}.parquet"
START = pd.Timestamp(os.environ.get("START", "2021-01-01"))
TMP = "/tmp/hfx"; os.makedirs(TMP, exist_ok=True)


def list_codes():
    api, out = HfApi(), []
    for ex in ("SH", "SZ"):
        for f in api.list_repo_tree(REPO, path_in_repo=f"data/stock_1m/{ex}", repo_type="dataset"):
            code = f.path.rsplit("/", 1)[-1].split(".")[0]
            if is_main(code) and len(code) == 6: out.append(code)
    return sorted(set(out))


def process(code):
    ex = "SH" if code.startswith("6") else "SZ"
    p = f"{TMP}/{code}.parquet"
    retry(lambda: urllib.request.urlretrieve(URL.format(ex=ex, code=code), p), n=4, wait=5)
    df = pd.read_parquet(p); os.remove(p)
    df = df[df.timestamp >= START]
    if df.empty: return None, None
    hm = df.timestamp.dt.strftime("%H:%M")
    auc = df[hm == "09:30"][["timestamp", "open", "volume", "turnover"]].copy()
    auc["date"] = auc.timestamp.dt.strftime("%Y-%m-%d"); auc = auc.drop(columns="timestamp")
    auc.columns = ["auc_price", "auc_vol_sh", "auc_amt", "date"]
    auc["auc_exact"] = ex == "SH"; auc.insert(0, "code", code)
    x = df.set_index("timestamp")
    m5 = x.resample("5min", closed="right", label="right").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum", "turnover": "sum"}).dropna(subset=["open"])
    m5 = m5.reset_index(); m5.insert(0, "code", code)
    for c in ("open", "high", "low", "close"): m5[c] = m5[c].astype("float32")
    m5["volume"] = m5.volume.astype("int64"); m5["turnover"] = m5.turnover.astype("float64")
    return auc.reset_index(drop=True), m5


if __name__ == "__main__":
    i, n = int(os.environ.get("SHARD", "0")), int(os.environ.get("NSHARD", "20"))
    codes = list_codes(); print("main-board files:", len(codes), flush=True)
    codes = codes[i::n]
    if os.environ.get("LIMIT"): codes = codes[:int(os.environ["LIMIT"])]
    auc_p, m5_p = f"{DATA}/hf_auc_s{i:02d}.parquet", f"{DATA}/hf_m5_s{i:02d}.parquet"
    q = queue.Queue(); [q.put(c) for c in codes]; lock = threading.Lock(); aucs, errs = [], []; writer = [None]; t0 = time.time(); done = [0]

    def w():
        while True:
            try: c = q.get_nowait()
            except queue.Empty: return
            try: a, m = process(c)
            except Exception as e:
                with lock: errs.append((c, str(e)[:100])); continue
            with lock:
                done[0] += 1
                if a is not None:
                    aucs.append(a); t = pa.Table.from_pandas(m, preserve_index=False)
                    if writer[0] is None: writer[0] = pq.ParquetWriter(m5_p, t.schema, compression="zstd")
                    writer[0].write_table(t)
                if done[0] % 50 == 0: print(f"{done[0]}/{len(codes)} {time.time()-t0:.0f}s", flush=True)
    ths = [threading.Thread(target=w) for _ in range(8)]; [x.start() for x in ths]; [x.join() for x in ths]
    if writer[0]: writer[0].close()
    pd.concat(aucs, ignore_index=True).to_parquet(auc_p, index=False, compression="zstd")
    pd.Series([f"{c}\t{e}" for c, e in errs], dtype=str).to_csv(f"{DATA}/hf_err_s{i:02d}.csv", index=False)
    print(f"shard {i}: {len(codes)} codes, ok {done[0]}, errors {len(errs)} {errs[:5]}, {time.time()-t0:.0f}s", flush=True)
    publish(TAG, [auc_p, m5_p, f"{DATA}/hf_err_s{i:02d}.csv"], "HF 1分钟数据集抽取：主板竞价(09:30 bar)+5分钟线，2021起，分片")
