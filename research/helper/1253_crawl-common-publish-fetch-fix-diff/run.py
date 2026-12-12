#!/usr/bin/env python3
"""1253: 1248 设计落成 crawl/common.py publish/fetch 最小修复 diff 草案 + 本地模拟。

离线: 内嵌 HEAD common.py 快照 (blob 567d2bd6) 与补丁后全文, mock gh/sleep,
不联网、不 dispatch、不改 crawl/ 代码。补丁文件 common_publish_fetch_fix.diff
须与本文件同目录。403/429 立即停、fetch 失败不覆盖、正常路径不变逐项计数。
"""
import ast, difflib, hashlib, os, tempfile, types

ORIG = '"""爬虫公共工具：日期、交易日判断、主板过滤、Release 读写、按键去重累积。"""\nimport os, subprocess, datetime as dt, time\nimport pandas as pd\n\nCN = dt.timezone(dt.timedelta(hours=8))\nMAIN = ("600", "601", "603", "605", "000", "001", "002", "003")\nDATA = "data"\nON_GH = bool(os.environ.get("GITHUB_ACTIONS"))\nos.makedirs(DATA, exist_ok=True)\n\n\ndef is_main(code):\n    return str(code).zfill(6)[:3] in MAIN\n\n\ndef today_cn():\n    return dt.datetime.now(CN).date()\n\n\ndef target_date():\n    s = (os.environ.get("DATE") or "").strip().replace("-", "")\n    return dt.datetime.strptime(s, "%Y%m%d").date() if s else today_cn()\n\n\ndef is_trading(d):\n    """先用通达信(eltdx)交易日历，失败用 baostock，最后退回工作日判断。"""\n    try:\n        import eltdx\n        c = eltdx.Client()\n        return bool(c.workdays.is_workday(d))\n    except Exception as e:\n        print("eltdx workday fail:", e, flush=True)\n    try:\n        import baostock as bs\n        bs.login(); rs = bs.query_trade_dates(start_date=str(d), end_date=str(d))\n        rows = []\n        while rs.error_code == "0" and rs.next(): rows.append(rs.get_row_data())\n        bs.logout()\n        if rows: return rows[0][1] == "1"\n    except Exception as e:\n        print("baostock calendar fail:", e, flush=True)\n    return d.weekday() < 5\n\n\ndef exit_if_not_trading(d):\n    if os.environ.get("FORCE") == "1":\n        return\n    if not is_trading(d):\n        print(f"{d} 不是交易日，退出", flush=True)\n        raise SystemExit(0)\n\n\ndef gh(*args, check=False):\n    return subprocess.run(["gh", *args], capture_output=True, text=True, check=check)\n\n\ndef fetch_asset(tag, name):\n    """从 Release 下载已有文件到 data/（不存在就返回 None）。"""\n    p = os.path.join(DATA, name)\n    if ON_GH:\n        gh("release", "download", tag, "-p", name, "-D", DATA, "--clobber")\n    return p if os.path.exists(p) else None\n\n\ndef publish(tag, files, note="auto data"):\n    files = [f for f in files if f and os.path.exists(f)]\n    if not files:\n        print("nothing to publish"); return\n    if not ON_GH:\n        print("local run, skip publish:", files); return\n    if gh("release", "view", tag).returncode != 0:\n        gh("release", "create", tag, "-t", tag, "-n", note)\n    for i in range(0, len(files), 20):\n        for k in range(3):\n            r = gh("release", "upload", tag, *files[i:i + 20], "--clobber")\n            if r.returncode == 0: break\n            print("upload retry", r.stderr, flush=True); time.sleep(5 * (k + 1))\n        else:\n            raise SystemExit("upload failed: " + r.stderr)\n    print("published", tag, [os.path.basename(f) for f in files], flush=True)\n\n\ndef upsert(tag, name, df, keys):\n    """把 df 合并进 Release 上的 name（按 keys 去重，新数据覆盖旧数据），返回本地路径。"""\n    p = fetch_asset(tag, name)\n    if p:\n        old = pd.read_parquet(p)\n        df = pd.concat([old, df], ignore_index=True)\n    df = df.drop_duplicates(keys, keep="last").reset_index(drop=True)\n    p = os.path.join(DATA, name)\n    try:\n        df.to_parquet(p, index=False, compression="zstd")\n    except Exception as e:\n        print("parquet type fix:", e, flush=True)\n        for c in df.columns:\n            if df[c].dtype == object or str(df[c].dtype).startswith("str"):\n                df[c] = df[c].map(lambda v: None if v is None or (isinstance(v, float) and v != v) else str(v))\n        df.to_parquet(p, index=False, compression="zstd")\n    print(f"{name}: {len(df)} rows", flush=True)\n    return p\n\n\ndef retry(fn, n=4, wait=2):\n    for k in range(n):\n        try:\n            return fn()\n        except Exception as e:\n            if k == n - 1: raise\n            print("retry:", type(e).__name__, e, flush=True); time.sleep(wait * (k + 1))\n'
PATCHED = '"""爬虫公共工具：日期、交易日判断、主板过滤、Release 读写、按键去重累积。"""\nimport os, re, subprocess, datetime as dt, time\nimport pandas as pd\n\nCN = dt.timezone(dt.timedelta(hours=8))\nMAIN = ("600", "601", "603", "605", "000", "001", "002", "003")\nDATA = "data"\nON_GH = bool(os.environ.get("GITHUB_ACTIONS"))\nos.makedirs(DATA, exist_ok=True)\n\n\ndef is_main(code):\n    return str(code).zfill(6)[:3] in MAIN\n\n\ndef today_cn():\n    return dt.datetime.now(CN).date()\n\n\ndef target_date():\n    s = (os.environ.get("DATE") or "").strip().replace("-", "")\n    return dt.datetime.strptime(s, "%Y%m%d").date() if s else today_cn()\n\n\ndef is_trading(d):\n    """先用通达信(eltdx)交易日历，失败用 baostock，最后退回工作日判断。"""\n    try:\n        import eltdx\n        c = eltdx.Client()\n        return bool(c.workdays.is_workday(d))\n    except Exception as e:\n        print("eltdx workday fail:", e, flush=True)\n    try:\n        import baostock as bs\n        bs.login(); rs = bs.query_trade_dates(start_date=str(d), end_date=str(d))\n        rows = []\n        while rs.error_code == "0" and rs.next(): rows.append(rs.get_row_data())\n        bs.logout()\n        if rows: return rows[0][1] == "1"\n    except Exception as e:\n        print("baostock calendar fail:", e, flush=True)\n    return d.weekday() < 5\n\n\ndef exit_if_not_trading(d):\n    if os.environ.get("FORCE") == "1":\n        return\n    if not is_trading(d):\n        print(f"{d} 不是交易日，退出", flush=True)\n        raise SystemExit(0)\n\n\ndef gh(*args, check=False):\n    return subprocess.run(["gh", *args], capture_output=True, text=True, check=check)\n\n\ndef _gh_err(r):\n    return ((r.stderr or "") + (r.stdout or "")).strip()\n\n\ndef _is_rate(r):\n    e = _gh_err(r).lower()\n    return bool(re.search(r"\\b(403|429)\\b", e)) or "rate limit" in e\n\n\ndef _is_not_found(r):\n    # 草案措辞, 落地前须以 gh 真实 stderr 校准 (1248 未核实项)\n    e = _gh_err(r).lower()\n    return bool(re.search(r"\\b404\\b|not found|no assets? (match|found)|could not find", e))\n\n\ndef fetch_asset(tag, name):\n    """从 Release 下载已有文件到 data/（明确不存在才返回 None）。\n\n    403/429 立即停 (本地有旧文件也不返回旧基底); 其他下载失败响亮停,\n    不再与资产不存在混同, 防 upsert+publish --clobber 静默覆盖旧资产。\n    """\n    p = os.path.join(DATA, name)\n    if not ON_GH:\n        return p if os.path.exists(p) else None\n    r = gh("release", "download", tag, "-p", name, "-D", DATA, "--clobber")\n    if r.returncode == 0:\n        if os.path.exists(p):\n            return p\n        raise SystemExit(f"LOUD_FAIL_FETCH {tag}/{name}: download rc=0 but file missing")\n    if _is_rate(r):\n        raise SystemExit(f"RATE_LIMIT_STOP fetch {tag}/{name}: {_gh_err(r)}")\n    if _is_not_found(r):\n        return p if os.path.exists(p) else None\n    raise SystemExit(f"LOUD_FAIL_FETCH {tag}/{name}: {_gh_err(r)}")\n\n\ndef publish(tag, files, note="auto data"):\n    files = [f for f in files if f and os.path.exists(f)]\n    if not files:\n        print("nothing to publish"); return\n    if not ON_GH:\n        print("local run, skip publish:", files); return\n    r = gh("release", "view", tag)\n    if r.returncode != 0:\n        if _is_rate(r):\n            raise SystemExit(f"RATE_LIMIT_STOP view {tag}: {_gh_err(r)}")\n        r = gh("release", "create", tag, "-t", tag, "-n", note)\n        if r.returncode != 0:\n            if _is_rate(r):\n                raise SystemExit(f"RATE_LIMIT_STOP create {tag}: {_gh_err(r)}")\n            # create 非限流失败 (如 already exists): 复查 view, 成功才继续 (保留旧兜底)\n            r2 = gh("release", "view", tag)\n            if r2.returncode != 0:\n                if _is_rate(r2):\n                    raise SystemExit(f"RATE_LIMIT_STOP view {tag}: {_gh_err(r2)}")\n                raise SystemExit(f"LOUD_FAIL_CREATE {tag}: {_gh_err(r)} | view: {_gh_err(r2)}")\n    for i in range(0, len(files), 20):\n        for k in range(3):\n            r = gh("release", "upload", tag, *files[i:i + 20], "--clobber")\n            if r.returncode == 0: break\n            if _is_rate(r):\n                raise SystemExit(f"RATE_LIMIT_STOP upload {tag}: {_gh_err(r)}")\n            if k == 2:\n                raise SystemExit("upload failed: " + _gh_err(r))\n            print("upload retry", _gh_err(r), flush=True); time.sleep(5 * (k + 1))\n    print("published", tag, [os.path.basename(f) for f in files], flush=True)\n\n\ndef upsert(tag, name, df, keys):\n    """把 df 合并进 Release 上的 name（按 keys 去重，新数据覆盖旧数据），返回本地路径。"""\n    p = fetch_asset(tag, name)\n    if p:\n        old = pd.read_parquet(p)\n        df = pd.concat([old, df], ignore_index=True)\n    df = df.drop_duplicates(keys, keep="last").reset_index(drop=True)\n    p = os.path.join(DATA, name)\n    try:\n        df.to_parquet(p, index=False, compression="zstd")\n    except Exception as e:\n        print("parquet type fix:", e, flush=True)\n        for c in df.columns:\n            if df[c].dtype == object or str(df[c].dtype).startswith("str"):\n                df[c] = df[c].map(lambda v: None if v is None or (isinstance(v, float) and v != v) else str(v))\n        df.to_parquet(p, index=False, compression="zstd")\n    print(f"{name}: {len(df)} rows", flush=True)\n    return p\n\n\ndef retry(fn, n=4, wait=2):\n    for k in range(n):\n        try:\n            return fn()\n        except Exception as e:\n            if k == n - 1: raise\n            print("retry:", type(e).__name__, e, flush=True); time.sleep(wait * (k + 1))\n'

checks = fails = 0
def check(name, cond, detail=""):
    global checks, fails
    checks += 1
    if not cond:
        fails += 1
    print(f"[{'OK' if cond else 'FAIL'}] {name} {detail}".rstrip())

print("orig_sha256", hashlib.sha256(ORIG.encode()).hexdigest(), "orig_lines", ORIG.count("\n"))
print("patched_sha256", hashlib.sha256(PATCHED.encode()).hexdigest(), "patched_lines", PATCHED.count("\n"))
diff = "".join(difflib.unified_diff(ORIG.splitlines(True), PATCHED.splitlines(True),
                                     fromfile="a/crawl/common.py", tofile="b/crawl/common.py"))
print("diff_lines", diff.count("\n"),
      "added", sum(1 for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++")),
      "removed", sum(1 for l in diff.splitlines() if l.startswith("-") and not l.startswith("---")))
patch_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "common_publish_fetch_fix.diff")
check("patch_file_matches_embedded_diff",
      os.path.exists(patch_path) and open(patch_path).read() == diff, patch_path)
try:
    compile(PATCHED, "patched_common.py", "exec"); check("patched_compiles", True)
except SyntaxError as e:
    check("patched_compiles", False, str(e))

# 未触碰函数逐字不变 (正常路径不变的静态证据)
def segs(src):
    tree = ast.parse(src)
    return {n.name: ast.get_source_segment(src, n) for n in tree.body if isinstance(n, ast.FunctionDef)}
so, sp = segs(ORIG), segs(PATCHED)
for fn in ["is_main", "today_cn", "target_date", "is_trading", "exit_if_not_trading", "gh", "upsert", "retry"]:
    check(f"unchanged_{fn}", so.get(fn) == sp.get(fn))
check("only_fetch_publish_changed_plus_helpers",
      {k for k in so if so[k] != sp.get(k)} == {"fetch_asset", "publish"}
      and set(sp) - set(so) == {"_gh_err", "_is_rate", "_is_not_found"},
      str(sorted(set(sp) - set(so))))

# ---- mock 环境 ----
tmp = tempfile.mkdtemp(prefix="helper1253_")
ns = {"__name__": "patched_common"}
exec(compile(PATCHED, "patched_common.py", "exec"), ns)
ns["DATA"] = tmp
sleeps = []
ns["time"] = types.SimpleNamespace(sleep=lambda s: sleeps.append(s))
calls, queue = [], []
class R:
    def __init__(self, rc, stderr="", stdout=""):
        self.returncode, self.stderr, self.stdout = rc, stderr, stdout
def mock_gh(*args, check=False):
    calls.append(args)
    item = queue.pop(0)
    return item() if callable(item) else item
ns["gh"] = mock_gh

def reset(on_gh=True, items=()):
    calls.clear(); queue[:] = list(items); sleeps.clear(); ns["ON_GH"] = on_gh
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
def expect_exit(name, fn, substr):
    try:
        fn(); check(name, False, "no SystemExit")
    except SystemExit as e:
        check(name, substr in str(e), f"exit={e} gh_calls={len(calls)} sleeps={sleeps}")

fetch, publish = ns["fetch_asset"], ns["publish"]
asset = os.path.join(tmp, "x.parquet")

print("== fetch_asset ==")
reset(on_gh=False); check("fetch_local_missing_none", fetch("t", "x.parquet") is None and not calls)
reset(on_gh=False); open(asset, "w").write("old")
check("fetch_local_existing_path", fetch("t", "x.parquet") == asset and not calls)
def dl_ok():
    open(asset, "w").write("new"); return R(0)
reset(items=[dl_ok]); check("fetch_download_ok", fetch("t", "x.parquet") == asset and len(calls) == 1)
reset(items=[R(1, "HTTP 403: rate limit exceeded")])
expect_exit("fetch_403_stop_no_none", lambda: fetch("t", "x.parquet"), "RATE_LIMIT_STOP")
check("fetch_403_one_call", len(calls) == 1)
reset(items=[R(1, "HTTP 429 too many requests")]); open(asset, "w").write("old")
expect_exit("fetch_429_old_file_not_returned", lambda: fetch("t", "x.parquet"), "RATE_LIMIT_STOP")
check("fetch_429_old_file_intact", open(asset).read() == "old")
reset(items=[R(1, "", "HTTP 403 forbidden")])  # 错误只在 stdout
expect_exit("fetch_403_stdout_only_stop", lambda: fetch("t", "x.parquet"), "RATE_LIMIT_STOP")
reset(items=[R(1, "API rate limit exceeded")])
expect_exit("fetch_rate_limit_text_stop", lambda: fetch("t", "x.parquet"), "RATE_LIMIT_STOP")
reset(items=[R(1, "release not found")])
check("fetch_not_found_none_first_build", fetch("t", "x.parquet") is None and len(calls) == 1)
reset(items=[R(1, "HTTP 404: Not Found")]); open(asset, "w").write("old")
check("fetch_not_found_local_base_kept", fetch("t", "x.parquet") == asset)
reset(items=[R(1, "HTTP 500 server error")])
expect_exit("fetch_500_loud_not_none", lambda: fetch("t", "x.parquet"), "LOUD_FAIL_FETCH")
reset(items=[R(1, "error 4030 weird")])  # 词界: 4030 不是 403
expect_exit("fetch_4030_not_rate_but_loud", lambda: fetch("t", "x.parquet"), "LOUD_FAIL_FETCH")
reset(items=[R(0)])
expect_exit("fetch_rc0_no_file_loud", lambda: fetch("t", "x.parquet"), "LOUD_FAIL_FETCH")

print("== publish ==")
f1 = os.path.join(tmp, "a.txt")
reset(); publish("t", []); check("publish_empty_no_gh", not calls)
reset(on_gh=False); open(f1, "w").write("x"); publish("t", [f1])
check("publish_local_skip_no_gh", not calls)
reset(items=[R(0), R(0)]); open(f1, "w").write("x"); publish("t", [f1])
check("publish_normal_view_upload", [c[1] for c in calls] == ["view", "upload"] and not sleeps)
reset(items=[R(1, "release not found"), R(0), R(0)]); open(f1, "w").write("x"); publish("t", [f1])
check("publish_create_then_upload", [c[1] for c in calls] == ["view", "create", "upload"])
reset(items=[R(1, "HTTP 403 rate limit")]); open(f1, "w").write("x")
expect_exit("publish_view_403_stop", lambda: publish("t", [f1]), "RATE_LIMIT_STOP")
check("publish_view_403_one_call_no_create_upload", len(calls) == 1 and not sleeps)
reset(items=[R(1, "not found"), R(1, "HTTP 429")]); open(f1, "w").write("x")
expect_exit("publish_create_429_stop", lambda: publish("t", [f1]), "RATE_LIMIT_STOP")
check("publish_create_429_no_upload", [c[1] for c in calls] == ["view", "create"])
reset(items=[R(1, "not found"), R(1, "already exists"), R(0), R(0)])
open(f1, "w").write("x"); publish("t", [f1])
check("publish_create_exists_recheck_view_ok",
      [c[1] for c in calls] == ["view", "create", "view", "upload"])
reset(items=[R(1, "not found"), R(1, "create boom", "out-detail"), R(1, "still missing")])
open(f1, "w").write("x")
expect_exit("publish_create_fail_view_fail_loud", lambda: publish("t", [f1]), "LOUD_FAIL_CREATE")
check("publish_create_fail_no_upload", [c[1] for c in calls] == ["view", "create", "view"])
reset(items=[R(0), R(1, "HTTP 429 rate limit")]); open(f1, "w").write("x")
expect_exit("publish_upload_429_stop", lambda: publish("t", [f1]), "RATE_LIMIT_STOP")
check("publish_upload_429_zero_retry_zero_sleep", len(calls) == 2 and not sleeps)
reset(items=[R(0), R(1, "", "HTTP 403")]); open(f1, "w").write("x")
expect_exit("publish_upload_403_stdout_stop", lambda: publish("t", [f1]), "RATE_LIMIT_STOP")
check("publish_upload_403_zero_sleep", len(calls) == 2 and not sleeps)
reset(items=[R(0), R(1, "HTTP 500"), R(1, "HTTP 500"), R(0)]); open(f1, "w").write("x")
publish("t", [f1])
check("publish_upload_500_retry_recovers", len(calls) == 4 and sleeps == [5, 10], f"sleeps={sleeps}")
reset(items=[R(0), R(1, "HTTP 500", "detail-a"), R(1, "HTTP 500"), R(1, "HTTP 500", "detail-z")])
open(f1, "w").write("x")
expect_exit("publish_upload_500_exhausted", lambda: publish("t", [f1]), "detail-z")
check("publish_upload_no_sleep_after_last", sleeps == [5, 10], f"sleeps={sleeps}")
files21 = []
reset(items=[R(0), R(0), R(0)])
for i in range(21):
    p = os.path.join(tmp, f"f{i}.txt"); open(p, "w").write("x"); files21.append(p)
publish("t", files21)
ups = [c for c in calls if c[1] == "upload"]
check("publish_21_files_two_batches_20_1",
      len(ups) == 2 and len(ups[0]) == 3 + 20 + 1 and len(ups[1]) == 3 + 1 + 1,
      f"batch_sizes={[len(u) - 4 for u in ups]}")

print("== upsert 覆盖链 (fetch 失败不写不发) ==")
published = []
def caller():
    p = ns["upsert"]("t", "x.parquet", object(), ["d"])  # fetch 先抛, df 不被触碰
    published.append(p); publish("t", [p])
reset(items=[R(1, "HTTP 403 rate limit")]); published.clear()
expect_exit("upsert_fetch_403_stop", caller, "RATE_LIMIT_STOP")
check("upsert_fetch_403_no_file_no_publish",
      not os.path.exists(asset) and not published and len(calls) == 1)
reset(items=[R(1, "HTTP 429")]); open(asset, "wb").write(b"OLD-BYTES"); published.clear()
expect_exit("upsert_fetch_429_stop", caller, "RATE_LIMIT_STOP")
check("upsert_fetch_429_old_bytes_intact_no_publish",
      open(asset, "rb").read() == b"OLD-BYTES" and not published)
reset(items=[R(1, "HTTP 500")]); open(asset, "wb").write(b"OLD-BYTES"); published.clear()
expect_exit("upsert_fetch_500_loud_stop", caller, "LOUD_FAIL_FETCH")
check("upsert_fetch_500_old_bytes_intact_no_publish",
      open(asset, "rb").read() == b"OLD-BYTES" and not published)

print(f"checks={checks} fails={fails}")
raise SystemExit(1 if fails else 0)
