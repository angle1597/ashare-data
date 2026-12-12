#!/usr/bin/env python3
"""1243: crawl/common.py HEAD 签名 vs 1238 草案兼容性只读核对（离线复跑）。
读同目录快照: head_common.py / head_auction.py / head_wf_*.yml / draft_patch_1238.diff / head_meta.json
不联网、不 dispatch、不推仓库。checks/fails 计数，WARN 为残余风险（不计 fail）。"""
import ast, datetime as dt, hashlib, importlib.util, inspect, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = FAILS = WARNS = 0

def check(ok, label, detail=""):
    global CHECKS, FAILS
    CHECKS += 1
    if not ok:
        FAILS += 1
    print(f"  [{'OK' if ok else 'FAIL'}] {label}" + (f" :: {detail}" if detail else ""))
    return ok

def warn(label, detail=""):
    global WARNS
    WARNS += 1
    print(f"  [WARN] {label}" + (f" :: {detail}" if detail else ""))

def read(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read()

meta = json.loads(read("head_meta.json"))
common_src, auction_src = read("head_common.py"), read("head_auction.py")
wf_src, wf0930_src = read("head_wf_crawl-auction.yml"), read("head_wf_auction-0930.yml")
draft = read("draft_patch_1238.diff")
added = "\n".join(l[1:] for l in draft.splitlines() if l.startswith("+") and not l.startswith("+++"))

print(f"pulled {meta['pulled_at_cst']} CST repo={meta['repo']} method={meta['method']}")
for path, info in meta["files"].items():
    snap = read(info["snapshot"])
    print(f"  {path} status={info['status']} blob={info['blob_sha']} snapshot={info['snapshot']} "
          f"lines={snap.count(chr(10)) + (0 if snap.endswith(chr(10)) else 1)} sha256={hashlib.sha256(snap.encode()).hexdigest()}")

print("\n== 1. 基线未漂移 ==")
check(hashlib.sha256(auction_src.encode()).hexdigest()
      == "783ac71581e52e50fe635b9ebba67d4fb698173bfa9a80ebfb6886943d883281",
      "crawl/auction.py HEAD 与 1238 基线逐字节一致 (blob bae85087)")

print("\n== 2. common.py AST: 定义与签名 ==")
tree = ast.parse(common_src)
assigns, funcs = {}, {}
for node in tree.body:
    if isinstance(node, ast.Assign):
        for t in node.targets:
            if isinstance(t, ast.Name):
                assigns[t.id] = ast.get_source_segment(common_src, node.value)
    elif isinstance(node, ast.FunctionDef):
        funcs[node.name] = node
print("  assigns:", assigns)
for name, node in funcs.items():
    print(f"  def {name}({ast.unparse(node.args)})  line {node.lineno}")
check(assigns.get("DATA") == '"data"', "DATA = \"data\" (相对路径 str)", assigns.get("DATA", ""))
check(assigns.get("ON_GH") == 'bool(os.environ.get("GITHUB_ACTIONS"))',
      "ON_GH = bool(os.environ.get(\"GITHUB_ACTIONS\"))", assigns.get("ON_GH", ""))
check("__all__" not in assigns, "无 __all__: from common import * 导出全部非下划线名")
expected_sigs = {
    "is_main": "code", "today_cn": "", "target_date": "", "is_trading": "d",
    "exit_if_not_trading": "d", "gh": "*args, check=False", "fetch_asset": "tag, name",
    "publish": "tag, files, note='auto data'", "upsert": "tag, name, df, keys",
    "retry": "fn, n=4, wait=2",
}
for name, sig in expected_sigs.items():
    got = ast.unparse(funcs[name].args) if name in funcs else "<missing>"
    check(got == sig, f"签名 {name}({sig})", f"got ({got})")
check('os.makedirs(DATA, exist_ok=True)' in common_src, "import 时 makedirs(DATA): 草案 join(DATA,name) 目录必存在")

print("\n== 3. 草案+HEAD 依赖的 common 符号逐项存在 ==")
# 草案新增代码直接用: DATA ON_GH gh today_cn target_date; HEAD 保留用: is_main retry upsert publish today_cn
for sym in ["DATA", "ON_GH", "gh", "today_cn", "target_date"]:
    check(re.search(rf"\b{sym}\b", added) is not None, f"草案新增代码引用 {sym}")
    check(sym in assigns or sym in funcs, f"common 定义 {sym}")
for sym in ["is_main", "retry", "upsert", "publish", "today_cn"]:
    check(re.search(rf"\b{sym}\(", auction_src) is not None, f"HEAD auction.py 调用 {sym}()")
    check(sym in funcs, f"common 定义 {sym}()")

print("\n== 4. import * 实测 + gh 调用形状 (mock subprocess, 不真跑 gh) ==")
spec = importlib.util.spec_from_file_location("head_common", os.path.join(HERE, "head_common.py"))
mod = importlib.util.module_from_spec(spec)
cwd0 = os.getcwd()
with tempfile.TemporaryDirectory() as td:
    os.chdir(td)  # DATA 相对路径: makedirs 落临时目录, 不污染交付目录
    try:
        spec.loader.exec_module(mod)
        ns = {}
        exec("from head_common import *", {"head_common": mod}, ns) if False else None
        star = {k: getattr(mod, k) for k in dir(mod) if not k.startswith("_")}
        for sym in ["DATA", "ON_GH", "gh", "today_cn", "target_date", "is_main", "retry", "upsert", "publish"]:
            check(sym in star, f"import * 可见 {sym}", type(star.get(sym)).__name__)
        check(mod.DATA == "data" and os.path.isdir(os.path.join(td, "data")),
              "DATA=='data' 且 import 建目录", f"cwd={td}")
        check(mod.ON_GH is False, "本地 (无 GITHUB_ACTIONS) ON_GH is False", repr(mod.ON_GH))
        # gh: 草案原样参数
        calls = []
        real_run = mod.subprocess.run
        def fake_run(argv, **kw):
            calls.append((argv, kw))
            return subprocess.CompletedProcess(argv, 1, stdout="out403", stderr="err429")
        mod.subprocess.run = fake_run
        try:
            r = mod.gh("release", "download", "auction", "-p", "auc_202612.parquet",
                       "-D", mod.DATA, "--clobber")  # 草案 _asset_dates 原样调用 (TAG="auction")
        finally:
            mod.subprocess.run = real_run
        argv, kw = calls[0]
        print(f"  gh argv={argv} kw={kw} -> rc={r.returncode} stdout={r.stdout!r} stderr={r.stderr!r}")
        check(argv == ["gh", "release", "download", "auction", "-p", "auc_202612.parquet", "-D", "data", "--clobber"],
              "gh(*args) 透传 argv 与草案参数逐项一致")
        check(kw == {"capture_output": True, "text": True, "check": False},
              "gh 默认 check=False+capture_output+text: 非零不抛, 草案可读 returncode/stderr/stdout", str(kw))
        check(r.returncode == 1 and "403" in ((r.stderr or "") + (r.stdout or "")),
              "草案 err 拼接 ((r.stderr or '')+(r.stdout or '')) 可用且含 403/429 字面")
        check(str(inspect.signature(mod.gh)) == "(*args, check=False)", "inspect gh 签名", str(inspect.signature(mod.gh)))
        # today_cn / target_date 行为
        check(isinstance(mod.today_cn(), dt.date), "today_cn() -> date (无参)")
        for val, want in [("20261211", dt.date(2026, 12, 11)), ("2026-12-11", dt.date(2026, 12, 11)), ("", None)]:
            os.environ["DATE"] = val
            got = mod.target_date()
            check(got == (want or mod.today_cn()), f"target_date() DATE={val!r}", str(got))
        os.environ["DATE"] = "2026/12/11"
        try:
            mod.target_date(); check(False, "target_date() DATE 畸形应响亮抛错")
        except ValueError as e:
            check(True, "target_date() DATE 畸形响亮 ValueError (不静默)", str(e)[:60])
        os.environ.pop("DATE", None)
        check(mod.is_main("600000") and mod.is_main("000001") and not mod.is_main("300750") and not mod.is_main("688001"),
              "is_main 主板口径未变 (600/000 入, 300/688 出)")
    finally:
        os.chdir(cwd0)
# ON_GH 在 GH 环境: 子进程实测
out = subprocess.run([sys.executable, "-c",
                      "import importlib.util,sys; s=importlib.util.spec_from_file_location('c',sys.argv[1]);"
                      "m=importlib.util.module_from_spec(s); s.loader.exec_module(m); print(m.ON_GH, m.DATA)",
                      os.path.join(HERE, "head_common.py")],
                     env={**os.environ, "GITHUB_ACTIONS": "true"}, capture_output=True, text=True,
                     cwd=tempfile.gettempdir())
check(out.stdout.strip() == "True data", "GITHUB_ACTIONS=true 时 ON_GH=True, DATA=data", out.stdout.strip() + out.stderr.strip()[:80])

print("\n== 5. 调用形状与 common 既有用法对照 ==")
check('gh("release", "download", TAG, "-p", name, "-D", DATA, "--clobber")' in added,
      "草案 gh 下载调用文本存在")
check('gh("release", "download", tag, "-p", name, "-D", DATA, "--clobber")' in common_src,
      "common.fetch_asset 同形状调用 (仅 tag/TAG 变量名差): 草案与既有用法一致")
check("os.path.join(DATA, name)" in added and "os.path.join(DATA, name)" in common_src,
      "草案与 common 同为 os.path.join(DATA, name)")
check('upsert(TAG, f"{pref}auc_{ym}.parquet", g, ["date", "code"])' in auction_src,
      "HEAD upsert(tag,name,df,keys) 4 参 = common 签名")
check('publish(TAG, out, "主板 09:25 正式撮合 + 竞价过程快照（含未匹配量）")' in auction_src,
      "HEAD publish(tag,files,note) 3 参 = common 签名")
check("exit_if_not_trading" in funcs, "exit_if_not_trading 仍在 common (草案删调用不破 common, 其他脚本不受影响)")

print("\n== 6. schedule LIMIT/CODES_SHARD (crawl-auction.yml HEAD) ==")
for tok, label in [('- cron: "30 1 * * 1-5"', "schedule 北京 9:30 周一至周五"),
                   ('- cron: "30 8 * * 1-5"', "schedule 北京 16:30 周一至周五"),
                   ('DATE: "${{ inputs.date }}"', "job env DATE=inputs.date"),
                   ('FORCE: "${{ inputs.force }}"', "job env FORCE=inputs.force"),
                   ('LIMIT: "${{ inputs.limit }}"', "job env LIMIT=inputs.limit"),
                   ("cd crawl && python auction.py", "cwd=crawl 后跑 auction.py (DATA=crawl/data, 草案/common 同进程同目录)"),
                   ("timeout-minutes: 120", "timeout 120 分钟")]:
    check(tok in wf_src, label, tok)
for absent in ["CODES_SHARD", "START", "END:", "SERIES", "OUT_PREFIX", "MARKET", "NCLI"]:
    check(absent not in wf_src, f"workflow 未设 {absent} (草案/HEAD 默认值路径)")
check('elif os.environ.get("DATE"):' in added, "草案 DATE 分支条件: 空串为假 -> schedule 路径")
check('if os.environ.get("LIMIT") or os.environ.get("CODES_SHARD"):' in added,
      "草案 schedule 拦截条件: LIMIT/CODES_SHARD 非空才 LOUD_FAIL_PARTIAL")
# 分支矩阵镜像 (条件与草案文本逐字对应, 上两 check 绑定)
def branch(env):
    if env.get("START"): return "START回填"
    if env.get("DATE"): return "DATE手动单日"
    if env.get("LIMIT") or env.get("CODES_SHARD"): return "LOUD_FAIL_PARTIAL"
    return "schedule缺口回补"
matrix = [
    ("schedule 9:30/16:30 (inputs 空 -> DATE/FORCE/LIMIT 全空串)", {"DATE": "", "FORCE": "", "LIMIT": ""}, "schedule缺口回补"),
    ("dispatch 只填 limit 不填 date (HEAD 旧行为=今天限量跑)", {"DATE": "", "FORCE": "0", "LIMIT": "50"}, "LOUD_FAIL_PARTIAL"),
    ("dispatch date+limit (测试正道)", {"DATE": "20261211", "FORCE": "0", "LIMIT": "50"}, "DATE手动单日"),
    ("dispatch 只填 date", {"DATE": "20261211", "FORCE": "0", "LIMIT": ""}, "DATE手动单日"),
    ("dispatch force=1 不填 date (FORCE 在 schedule 路径被忽略)", {"DATE": "", "FORCE": "1", "LIMIT": ""}, "schedule缺口回补"),
    ("dispatch 全空 (=schedule 同路)", {"DATE": "", "FORCE": "0", "LIMIT": ""}, "schedule缺口回补"),
]
for label, env, want in matrix:
    got = branch(env)
    print(f"  matrix {label}: env={env} -> {got}")
    check(got == want, f"分支矩阵: {label}", got)
check("crawl/auction.py" not in wf0930_src and "LIMIT" not in wf0930_src and "CODES_SHARD" not in wf0930_src,
      "auction-0930.yml 不跑 crawl/auction.py 且无 LIMIT/CODES_SHARD (不受草案影响)")

print("\n== 7. 残余风险 (WARN, 非签名不兼容) ==")
if "for k in range(3):" in common_src and "upload retry" in common_src:
    warn("publish 上传失败重试 3 次 (sleep 5/10/15s), 不分 403/429",
         "与 403/429 停纪律冲突, common 既有行为, 草案未改; 落地时是否顺带改由父级定")
if re.search(r"def fetch_asset.*?gh\(\"release\", \"download\".*?\n\s+return p if", common_src, re.S):
    warn("fetch_asset 忽略 gh 下载 returncode (含 403/429/资产不存在一律按本地有无)",
         "upsert 经此合并: auc 已被草案 _asset_dates 预下载到本地故基底在; aucseries 未预下载, "
         "下载失败且本地无文件时会以新批覆盖 Release 旧资产 (common 既有风险, 非草案引入)")
warn("ON_GH=bool(env): GITHUB_ACTIONS='false' 非空串也为 True",
     "GH 官方恒设 'true', 实际无碍; 仅本地误设该变量时草案会走 gh 下载路径")
n_today = added.count("today_cn()")
warn(f"草案多次调用 today_cn() (新增代码 {n_today} 处), common 无缓存",
     "跨午夜瞬间 missing_hist 判定可能把当日 pending 误判历史日 -> LOUD_FAIL_EMPTY 响亮失败 (不静默, 下跑自愈)")
warn("gh CLI 本体在 ubuntu-latest 是否预装未在本项实测",
     "既有 fetch_asset/publish 已依赖 gh, 非草案新增依赖; 未核实")
warn("schedule 时 inputs 上下文为空串为 GitHub Actions 平台语义, 本项未 dispatch 实测",
     "按文档语义 + env 模板推断; 未核实 (不 dispatch 是本项约束)")

print(f"\nCHECKS={CHECKS} FAILS={FAILS} WARNS={WARNS} trials=0")
print("VERDICT: " + ("COMPATIBLE (签名/调用形状/schedule 环境均兼容, 残余 WARN 见上)" if FAILS == 0
                      else "INCOMPATIBLE 项存在, 见 FAIL"))
sys.exit(1 if FAILS else 0)
