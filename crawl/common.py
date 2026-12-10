"""爬虫公共工具：日期、交易日判断、主板过滤、Release 读写、按键去重累积。"""
import os, subprocess, datetime as dt, time
import pandas as pd

CN = dt.timezone(dt.timedelta(hours=8))
MAIN = ("600", "601", "603", "605", "000", "001", "002", "003")
DATA = "data"
ON_GH = bool(os.environ.get("GITHUB_ACTIONS"))
os.makedirs(DATA, exist_ok=True)


def is_main(code):
    return str(code).zfill(6)[:3] in MAIN


def today_cn():
    return dt.datetime.now(CN).date()


def target_date():
    s = (os.environ.get("DATE") or "").strip().replace("-", "")
    return dt.datetime.strptime(s, "%Y%m%d").date() if s else today_cn()


def is_trading(d):
    """先用通达信(eltdx)交易日历，失败用 baostock，最后退回工作日判断。"""
    try:
        import eltdx
        c = eltdx.Client()
        return bool(c.workdays.is_workday(d))
    except Exception as e:
        print("eltdx workday fail:", e, flush=True)
    try:
        import baostock as bs
        bs.login(); rs = bs.query_trade_dates(start_date=str(d), end_date=str(d))
        rows = []
        while rs.error_code == "0" and rs.next(): rows.append(rs.get_row_data())
        bs.logout()
        if rows: return rows[0][1] == "1"
    except Exception as e:
        print("baostock calendar fail:", e, flush=True)
    return d.weekday() < 5


def exit_if_not_trading(d):
    if os.environ.get("FORCE") == "1":
        return
    if not is_trading(d):
        print(f"{d} 不是交易日，退出", flush=True)
        raise SystemExit(0)


def gh(*args, check=False):
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=check)


def fetch_asset(tag, name):
    """从 Release 下载已有文件到 data/（不存在就返回 None）。"""
    p = os.path.join(DATA, name)
    if ON_GH:
        gh("release", "download", tag, "-p", name, "-D", DATA, "--clobber")
    return p if os.path.exists(p) else None


def publish(tag, files, note="auto data"):
    files = [f for f in files if f and os.path.exists(f)]
    if not files:
        print("nothing to publish"); return
    if not ON_GH:
        print("local run, skip publish:", files); return
    if gh("release", "view", tag).returncode != 0:
        gh("release", "create", tag, "-t", tag, "-n", note)
    for i in range(0, len(files), 20):
        for k in range(3):
            r = gh("release", "upload", tag, *files[i:i + 20], "--clobber")
            if r.returncode == 0: break
            print("upload retry", r.stderr, flush=True); time.sleep(5 * (k + 1))
        else:
            raise SystemExit("upload failed: " + r.stderr)
    print("published", tag, [os.path.basename(f) for f in files], flush=True)


def upsert(tag, name, df, keys):
    """把 df 合并进 Release 上的 name（按 keys 去重，新数据覆盖旧数据），返回本地路径。"""
    p = fetch_asset(tag, name)
    if p:
        old = pd.read_parquet(p)
        df = pd.concat([old, df], ignore_index=True)
    df = df.drop_duplicates(keys, keep="last").reset_index(drop=True)
    p = os.path.join(DATA, name)
    try:
        df.to_parquet(p, index=False, compression="zstd")
    except Exception as e:
        print("parquet type fix:", e, flush=True)
        for c in df.columns:
            if df[c].dtype == object or str(df[c].dtype).startswith("str"):
                df[c] = df[c].map(lambda v: None if v is None or (isinstance(v, float) and v != v) else str(v))
        df.to_parquet(p, index=False, compression="zstd")
    print(f"{name}: {len(df)} rows", flush=True)
    return p


def retry(fn, n=4, wait=2):
    for k in range(n):
        try:
            return fn()
        except Exception as e:
            if k == n - 1: raise
            print("retry:", type(e).__name__, e, flush=True); time.sleep(wait * (k + 1))
