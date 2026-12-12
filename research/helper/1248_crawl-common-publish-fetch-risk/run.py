#!/usr/bin/env python3
"""1248: crawl/common.py publish/fetch_asset 既有风险逐路径只读核对（离线复跑）。
读同目录快照 head_common.py/head_auction.py/draft_patch_1238.diff/head_meta.json。
mock gh/time.sleep，不联网、不 dispatch、不推仓库、不改代码。
[OK] = 风险行为被实测复现（特征化测试），不代表行为正确。WARN = 已确认风险。"""
import ast, hashlib, importlib.util, io, json, os, re, sys, tempfile
from contextlib import redirect_stdout
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = FAILS = WARNS = 0

def check(ok, label, detail=""):
    global CHECKS, FAILS
    CHECKS += 1
    if not ok: FAILS += 1
    print(f"  [{'OK' if ok else 'FAIL'}] {label}" + (f" :: {detail}" if detail else ""))
    return ok

def warn(label, detail=""):
    global WARNS
    WARNS += 1
    print(f"  [WARN] {label}" + (f" :: {detail}" if detail else ""))

def read(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f: return f.read()

meta = json.loads(read("head_meta.json"))
common_src, auction_src, draft = read("head_common.py"), read("head_auction.py"), read("draft_patch_1238.diff")
added = "\n".join(l[1:] for l in draft.splitlines() if l.startswith("+") and not l.startswith("+++"))

print(f"rechecked {meta['pulled_at_cst']} CST repo={meta['repo']} method={meta['method']}")
print(f"  crawl/common.py status={meta['status']} blob={meta['blob_sha']} same_as_1243={meta['same_as_1243_blob']} "
      f"lines={common_src.count(chr(10))} sha256={hashlib.sha256(common_src.encode()).hexdigest()}")
check(meta["status"] == 200 and meta["same_as_1243_blob"], "HEAD 未漂移: blob 与 1243 快照一致, 无 403/429", meta["blob_sha"])
check(hashlib.sha256(common_src.encode()).hexdigest() == meta["snapshot_sha256"], "快照 sha256 与 meta 一致")

# ---- 静态结构 ----
tree = ast.parse(common_src)
funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
def seg(name): return ast.get_source_segment(common_src, funcs[name])
print("\n== 0. 静态结构 (行号源于快照) ==")
for name in ("gh", "fetch_asset", "publish", "upsert", "retry"):
    n = funcs[name]
    print(f"  def {name} lines {n.lineno}-{n.end_lineno}")
check("403" not in seg("publish") and "429" not in seg("publish"), "publish 全文无 403/429 字面/分类")
check("403" not in seg("fetch_asset") and "429" not in seg("fetch_asset"), "fetch_asset 全文无 403/429 字面/分类")
fa = seg("fetch_asset")
check(re.search(r"^\s+gh\(\"release\", \"download\"", fa, re.M) is not None
      and "returncode" not in fa and "os.path.exists(p)" in fa,
      "fetch_asset: gh 下载返回值未赋值, 只看本地文件存在与否", f"lines {funcs['fetch_asset'].lineno}-{funcs['fetch_asset'].end_lineno}")
pub = seg("publish")
check('gh("release", "view", tag).returncode != 0' in pub, "publish: view 只分 rc==0/!=0 (403 与不存在同路)")
check(re.search(r"^\s+gh\(\"release\", \"create\"", pub, re.M) is not None,
      "publish: create 返回值未检查")
check("for k in range(3):" in pub and "time.sleep(5 * (k + 1))" in pub and '"--clobber"' in pub,
      "publish: upload 每批最多 3 次, 失败 sleep 5*(k+1), --clobber 覆盖")
check("range(0, len(files), 20)" in pub, "publish: 每批 20 文件分批上传")
check("p = fetch_asset(tag, name)" in seg("upsert") and "if p:" in seg("upsert"),
      "upsert: fetch_asset 返回 None 即按无旧数据处理 (只写新 df)")

# ---- 载入模块 (tmp cwd, DATA=data 落 tmp) ----
tmp = tempfile.mkdtemp(prefix="h1248_")
os.chdir(tmp)
spec = importlib.util.spec_from_file_location("head_common", os.path.join(HERE, "head_common.py"))
common = importlib.util.module_from_spec(spec); spec.loader.exec_module(common)
pd = common.pd
sleeps = []
common.time = SimpleNamespace(sleep=lambda s: sleeps.append(s))
calls = []

class R:
    def __init__(self, rc=0, stdout="", stderr=""): self.returncode, self.stdout, self.stderr = rc, stdout, stderr

def scripted(plan):
    """plan: list of R 或 callable(args)->R, 按调用顺序消费。"""
    calls.clear(); sleeps.clear(); it = iter(plan)
    def fake_gh(*args, **kw):
        calls.append(args)
        r = next(it)
        return r(args) if callable(r) else r
    common.gh = fake_gh

def run_capture(fn):
    buf = io.StringIO(); exc = None; ret = None
    try:
        with redirect_stdout(buf): ret = fn()
    except BaseException as e: exc = e
    return ret, exc, buf.getvalue()

def mkfile(name, content="x"):
    p = os.path.join(tmp, name)
    with open(p, "w") as f: f.write(content)
    return p

def subcmds(): return [c[1] for c in calls]  # release <sub>

print("\n== 1. publish 逐路径 (mock gh) ==")
common.ON_GH = True
scripted([]); ret, exc, out = run_capture(lambda: common.publish("t", [None, "", os.path.join(tmp, "nope")]))
check(exc is None and calls == [] and "nothing to publish" in out, "P1 空/不存在文件过滤后直接返回, 不调 gh")
common.ON_GH = False
f1 = mkfile("a.parquet")
scripted([]); ret, exc, out = run_capture(lambda: common.publish("t", [f1]))
check(exc is None and calls == [] and "skip publish" in out, "P2 本地 (ON_GH=False) 跳过发布, 不调 gh")
common.ON_GH = True
scripted([R(0), R(0)]); ret, exc, out = run_capture(lambda: common.publish("t", [f1], "note"))
check(exc is None and subcmds() == ["view", "upload"] and "--clobber" in calls[1],
      "P3 view 成功+upload 成功: 2 次 gh, --clobber",
      str([(c[0], c[1], c[2], os.path.basename(c[3]), c[4]) if c[1] == "upload" else c for c in calls]))
scripted([R(1, stderr="release not found"), R(0), R(0)])
ret, exc, out = run_capture(lambda: common.publish("t", [f1]))
check(exc is None and subcmds() == ["view", "create", "upload"], "P4 view 非零->create->upload (Release 不存在正道)")
scripted([R(1, stderr="HTTP 403: API rate limit exceeded"), R(1, stderr="HTTP 403"),
          R(1, stderr="HTTP 403"), R(1, stderr="HTTP 403"), R(1, stderr="HTTP 403")])
ret, exc, out = run_capture(lambda: common.publish("t", [f1]))
check(isinstance(exc, SystemExit) and subcmds() == ["view", "create", "upload", "upload", "upload"]
      and sleeps == [5, 10, 15],
      "P5 view 403 被误判为不存在->create(403 被忽略)->upload 再试 3 次: 共 5 次 gh + sleep 5/10/15",
      f"calls={len(calls)} sleeps={sleeps} exit={exc}")
warn("publish 403 全程不分类: view/create/upload 共 5 次请求打在限流上", "与 403/429 停不重试纪律冲突")
scripted([R(0), R(1, stderr="HTTP 429"), R(1, stderr="HTTP 429"), R(1, stderr="HTTP 429")])
ret, exc, out = run_capture(lambda: common.publish("t", [f1]))
check(isinstance(exc, SystemExit) and subcmds() == ["view", "upload", "upload", "upload"] and sleeps == [5, 10, 15],
      "P6 upload 429 同样重试满 3 次, sleep 含末次失败后无谓的 15s", f"calls={len(calls)} sleeps={sleeps}")
warn("publish upload 429 重试 3 次不立即停", "末次失败后仍 sleep 15s 才抛")
scripted([R(0), R(1, stderr="HTTP 500"), R(1, stderr="HTTP 500"), R(0)])
ret, exc, out = run_capture(lambda: common.publish("t", [f1]))
check(exc is None and sleeps == [5, 10] and subcmds().count("upload") == 3,
      "P7 非限流瞬时失败 (500x2 后成功) 重试有效: 修复须保留非 403/429 重试")
scripted([R(0)] + [R(1, stdout="only-in-stdout", stderr="")] * 3)
ret, exc, out = run_capture(lambda: common.publish("t", [f1]))
check(isinstance(exc, SystemExit) and "only-in-stdout" not in str(exc),
      "P8 失败信息只取 stderr: 错误只在 stdout 时 SystemExit 信息为空尾", repr(str(exc)))
files21 = [mkfile(f"f{i:02d}.parquet") for i in range(21)]
scripted([R(0), R(0)] + [R(1, stderr="HTTP 403")] * 3)
ret, exc, out = run_capture(lambda: common.publish("t", files21))
ups = [c for c in calls if c[1] == "upload"]
check(isinstance(exc, SystemExit) and len(ups) == 4 and len(ups[0]) == 3 + 20 + 1 and len(ups[1]) == 3 + 1 + 1,
      "P9 21 文件分 2 批: 第 1 批 20 个已 --clobber 落 Release 后第 2 批才失败 = 部分发布",
      f"upload_calls={len(ups)} batch_files={[len(u)-4 for u in ups]}")
warn("publish 分批部分发布: 前批已覆盖、后批失败, Release 处于新旧混合态", "最小修复不解决, 残余风险")
scripted([R(1, stderr="transient"), R(1, stderr="already exists"), R(0)])
ret, exc, out = run_capture(lambda: common.publish("t", [f1]))
check(exc is None and subcmds() == ["view", "create", "upload"],
      "P10 create 失败被忽略且 upload 成功则照常发布 (view 瞬时失败+Release 已存在时靠此兜底)")

print("\n== 2. fetch_asset 逐路径 (mock gh) ==")
def datafile(name):
    return os.path.join(tmp, "data", name)
def clear_data(name):
    p = datafile(name)
    if os.path.exists(p): os.remove(p)
name = "aucseries_202612.parquet"; clear_data(name)
common.ON_GH = False
scripted([]); ret, exc, out = run_capture(lambda: common.fetch_asset("auction", name))
check(ret is None and calls == [], "F1 本地无文件+ON_GH=False -> None, 不调 gh")
mkfile(os.path.join("data", name), "local")
scripted([]); ret, exc, out = run_capture(lambda: common.fetch_asset("auction", name))
check(ret == os.path.join("data", name) and calls == [], "F2 本地有文件+ON_GH=False -> 返回本地路径")
common.ON_GH = True; clear_data(name)
def dl_ok(args):
    mkfile(os.path.join("data", name), "remote"); return R(0)
scripted([dl_ok]); ret, exc, out = run_capture(lambda: common.fetch_asset("auction", name))
check(ret == os.path.join("data", name) and subcmds() == ["download"], "F3 ON_GH 下载成功 -> 返回路径")
clear_data(name)
scripted([R(1, stderr="HTTP 403: rate limit")]); ret403, exc, out403 = run_capture(lambda: common.fetch_asset("auction", name))
scripted([R(1, stderr="HTTP 429")]); ret429, exc, out429 = run_capture(lambda: common.fetch_asset("auction", name))
scripted([R(1, stderr="no assets match")]); ret404, exc, out404 = run_capture(lambda: common.fetch_asset("auction", name))
check(ret403 is None and ret429 is None and ret404 is None and out403 == out429 == out404 == "",
      "F4 下载 403/429/资产不存在+本地无文件 -> 三者同为 None 且无任何打印, 调用方无法区分")
warn("fetch_asset 403/429 与资产真不存在不可区分 -> upsert 按新建处理", "覆盖旧资产的历史丢失主路")
mkfile(os.path.join("data", name), "stale-local")
scripted([R(1, stderr="HTTP 429")]); ret, exc, out = run_capture(lambda: common.fetch_asset("auction", name))
check(ret == os.path.join("data", name) and open(datafile(name)).read() == "stale-local" and out == "",
      "F5 下载 429 失败但本地有旧文件 -> 静默返回旧文件 (无警告), 基底可能是过期版")
warn("fetch_asset 失败+本地旧文件静默用旧基底合并", "Release 上更新的行会被旧基底+新批覆盖丢失")
clear_data(name)
scripted([R(0)]); ret, exc, out = run_capture(lambda: common.fetch_asset("auction", name))
check(ret is None, "F6 下载 rc=0 但文件未落盘 (pattern 不匹配等) -> 同样 None")
def dl_missing(args): raise FileNotFoundError("gh")
scripted([dl_missing]); ret, exc, out = run_capture(lambda: common.fetch_asset("auction", name))
check(isinstance(exc, FileNotFoundError), "F7 gh 本体不存在 -> 异常响亮上抛 (此路不静默)")

print("\n== 3. upsert 链: None/旧基底 -> 写新文件 -> publish --clobber 覆盖 ==")
captured = {}
orig_to_parquet = pd.DataFrame.to_parquet
def fake_to_parquet(self, path, **kw): captured["df"] = self.copy(); captured["path"] = path
pd.DataFrame.to_parquet = fake_to_parquet
try:
    clear_data(name)
    new = pd.DataFrame({"date": ["2026-12-12"], "code": ["600000"], "time": ["09:25"]})
    scripted([R(1, stderr="HTTP 403")])
    ret, exc, out = run_capture(lambda: common.upsert("auction", name, new, ["date", "code", "time"]))
    check(exc is None and len(captured["df"]) == 1,
          "U1 下载 403+本地无文件: upsert 不报错, 只写新批 1 行 (Release 旧历史行不在合并内)",
          f"rows={len(captured['df'])}")
    warn("U1 后 publish --clobber 即以新批覆盖 Release 旧资产, 历史静默丢失", "全程无报错/无警告")
    mkfile(os.path.join("data", name), "stale")
    orig_read = pd.read_parquet
    pd.read_parquet = lambda p, **kw: pd.DataFrame(
        {"date": ["2026-12-10"], "code": ["600000"], "time": ["09:25"]})
    try:
        scripted([R(1, stderr="HTTP 429")])
        ret, exc, out = run_capture(lambda: common.upsert("auction", name, new, ["date", "code", "time"]))
        check(exc is None and sorted(captured["df"]["date"]) == ["2026-12-10", "2026-12-12"],
              "U2 下载 429+本地旧基底: 合并旧基底+新批 (Release 独有更新行不在内, 发布后丢失)",
              f"dates={sorted(captured['df']['date'])}")
        def bad_read(p, **kw): raise ValueError("corrupt parquet")
        pd.read_parquet = bad_read
        scripted([R(0)])
        ret, exc, out = run_capture(lambda: common.upsert("auction", name, new, ["date", "code", "time"]))
        check(isinstance(exc, ValueError), "U3 本地文件损坏: read_parquet 响亮上抛, 发布前停 (此路安全)")
    finally:
        pd.read_parquet = orig_read
finally:
    pd.DataFrame.to_parquet = orig_to_parquet
check('publish(TAG, out' in auction_src and '"--clobber"' in pub,
      "U4 auction publish(TAG,out) + common upload --clobber: upsert 写出的文件直接覆盖同名旧资产")

print("\n== 4. auction 暴露面: auc vs aucseries (HEAD + 1238 草案) ==")
for pat in (r'upsert\(TAG, f"\{pref\}auc_\{ym\}\.parquet"', r'upsert\(TAG, f"\{pref\}aucseries_\{ym\}\.parquet"',
            r'publish\(TAG, out'):
    m = re.search(pat, auction_src)
    ln = auction_src[:m.start()].count("\n") + 1 if m else -1
    print(f"  head_auction.py:{ln} {pat}")
    check(m is not None, f"HEAD auction 调用点存在 :: {pat}", f"line={ln}")
check("aucseries" not in added and 'f"{pref}auc_{y}{m:02d}.parquet"' in added,
      "1238 草案 _asset_dates 只预下载 auc_ 资产, 新增代码无 aucseries 预下载")
check('"403" in err or "429" in err' in added and "RATE_LIMIT_STOP" in added,
      "1238 草案预下载路已分 403/429 立即停 (auc 基底在本地, upsert 再下载失败也返回该基底)")
warn("aucseries 无预下载: GH 新 runner 本地必无文件, 下载失败即 U1 覆盖丢失路", "auc 有草案预下载兜底, series 没有")
check("def retry(fn, n=4, wait=2)" in common_src,
      "相邻 retry() 通用重试同样不分异常类型 (本项范围外, 仅记录)",
      f"line={funcs['retry'].lineno}")

print("\n== 5. 最小修复设计草案的分类器真值表 (仅设计验证, 未落地) ==")
def is_rate(r):  # 草案: stderr+stdout 查 403/429/rate limit, 与 1238 草案同口径
    err = ((r.stderr or "") + (r.stdout or "")).lower()
    return bool(re.search(r"\b(403|429)\b", err)) or "rate limit" in err
cases = [(R(1, stderr="HTTP 403: API rate limit exceeded"), True),
         (R(1, stderr="HTTP 429"), True),
         (R(1, stdout="secondary rate limit"), True),
         (R(1, stderr="HTTP 500"), False),
         (R(1, stderr="release not found"), False),
         (R(1, stderr="no assets match auc_202612.parquet"), False),
         (R(0), False)]
for r, want in cases:
    check(is_rate(r) == want, f"分类器 rc={r.returncode} err={r.stderr or r.stdout!r} -> rate={want}")
print("  注: gh 真实 stderr 措辞本项未联网实测 (未核实); 落地前须以真实缺失资产/限流样本校准 not-found 判定")

print(f"\nCHECKS={CHECKS} FAILS={FAILS} WARNS={WARNS} trials=0")
print("VERDICT: 两条 WARN 均属实且可复现 (publish 403/429 不停重试; fetch_asset 失败不可区分 -> upsert+publish --clobber 可静默覆盖旧资产); 最小修复只写设计草案, 未改代码")
sys.exit(1 if FAILS else 0)
