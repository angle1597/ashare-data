"""1365 HF逐票流式试点脚本稿:单票流式过滤(整文件流式口径1360),只交稿不批量下载。
依赖:pyarrow(本地未装,未核实);无pyarrow时用csv分块同逻辑校验。真实拉取须限速,403/429即停。
用法(落地后): python run.py --ticker sh600000 --dates 2024-01-02,2024-01-03 --out out.csv
"""
import argparse, csv, io, sys
KEEP_COLS=["datetime","open","high","low","close","volume"]
def stream_filter(rows, want_dates):
    """rows:可迭代dict(模拟流式分块);只留目标日期行,不全量载入。"""
    kept=seen=0
    for r in rows:
        seen+=1
        if str(r["datetime"])[:10] in want_dates:
            kept+=1
            yield {k:r[k] for k in KEEP_COLS}
    print(f"seen={seen} kept={kept}", file=sys.stderr)
def hf_stream(ticker, want_dates):  # 落地接口,本稿不执行网络下载
    try:
        import pyarrow.parquet as pq  # noqa
    except ImportError:
        raise SystemExit("pyarrow未装未核实:落地环境先装pyarrow再跑真实流式")
    raise SystemExit("只交稿:真实HF拉取须另行批准+限速,403/429即停")
def selftest():
    sample=[{"datetime":f"2024-01-0{d} 09:{m:02d}","open":10,"high":10.1,"low":9.9,"close":10.05,"volume":1000,"extra":"x"}
            for d in (2,3,4) for m in range(30,35)]
    buf=io.StringIO(); w=csv.DictWriter(buf,fieldnames=KEEP_COLS); w.writeheader()
    n=0
    for r in stream_filter(iter(sample),{"2024-01-02","2024-01-04"}):
        w.writerow(r); n+=1
    assert n==10, n
    assert "extra" not in buf.getvalue().splitlines()[0]
    print(f"selftest kept={n}/15 cols={KEEP_COLS} PASS")
    print("verdict=脚本稿就绪,pyarrow与HF真实流式未核实,不批量下载;无过线")
if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--ticker"); ap.add_argument("--dates"); ap.add_argument("--out")
    a=ap.parse_args()
    if a.ticker: hf_stream(a.ticker,set((a.dates or "").split(",")))
    else: selftest()
