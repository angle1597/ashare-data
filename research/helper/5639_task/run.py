#!/usr/bin/env python3
"""5639 isST替代源探活3: 查本地既有venv/工具链有无akshare/baostock可用环境。
约束: find ~/workspace -maxdepth 3 -name 'python*' 逐个试import, 限时; 不新装不pip。
有可用则5只样本探活2026-12-09后isST口径, 403/429/连接失败立停记录;
无可用记录未核实。不以当前快照回填历史、不解冻, HOLD 0/30维持。formal_pass=0。
"""
import os, subprocess, sys

HOME = os.path.expanduser("~")
WS = os.path.join(HOME, "workspace")
IMPORT_TIMEOUT = 15   # 秒/解释器/包
PROBE_TIMEOUT = 60    # 秒/探活子进程
SAMPLES = ["001234", "600053", "600079", "600000", "000001"]  # 沿5629/5634: 2只12-08 isST=1 + 3只普通
START, END = "2026-12-09", "2026-12-16"
STOP_MARKERS = ("403", "429", "ConnectionError", "ConnectTimeout", "ReadTimeout",
                "Connection reset", "Connection refused", "RemoteDisconnected",
                "NameResolutionError", "Max retries exceeded")

def run(cmd, timeout):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()
    except subprocess.TimeoutExpired:
        return -9, "", f"TIMEOUT>{timeout}s"

# 1) 枚举: find ~/workspace -maxdepth 3 -name 'python*'
rc, out, err = run(["find", WS, "-maxdepth", "3", "-name", "python*"], 30)
found = [l for l in out.splitlines() if l.strip()]
print(f"find_cmd=find ~/workspace -maxdepth 3 -name 'python*' rc={rc} found={len(found)}")
for p in found:
    print(f"  found {p} executable_file={os.path.isfile(p) and os.access(p, os.X_OK)}")

interpreters = [p for p in found if os.path.isfile(p) and os.access(p, os.X_OK)
                and os.path.basename(p).startswith("python")]
# 系统工具链一并试(既有环境, 非新装)
for p in ("/usr/bin/python3",):
    if os.path.isfile(p) and p not in interpreters:
        interpreters.append(p)
print(f"funnel found={len(found)} interpreters={len(interpreters)}")

# 2) 逐个试 import akshare / baostock (限时, 不pip)
usable = {}  # pkg -> (interp, version)
for interp in interpreters:
    rc, ver, _ = run([interp, "--version"], IMPORT_TIMEOUT)
    print(f"interp {interp} version_rc={rc} version={ver or '未核实'}")
    for pkg in ("akshare", "baostock"):
        code = (f"import {pkg}; print(getattr({pkg}, '__version__', 'no__version__'))")
        rc, out, err = run([interp, "-c", code], IMPORT_TIMEOUT)
        last = (err.splitlines()[-1] if err else "")[:160]
        ok = (rc == 0)
        print(f"  import {pkg}: rc={rc} ok={int(ok)} version={out if ok else 'n/a'} err={last if not ok else ''}")
        if ok and pkg not in usable:
            usable[pkg] = (interp, out)
print(f"usable={ {k: v[0] + ' v' + v[1] for k, v in usable.items()} } pip_install_attempted=0")

# 3) 有可用才探活5只; 403/429/连接失败立停
queried, rows, stopped = 0, 0, ""
if "baostock" in usable:
    interp, _ = usable["baostock"]
    codes = ",".join(
        ("sh." if c.startswith("6") else "sz.") + c for c in SAMPLES)
    probe = f"""
import baostock as bs, sys
lg = bs.login()
print(f"login error_code={{lg.error_code}} error_msg={{lg.error_msg}}")
if lg.error_code != '0':
    sys.exit(3)
for code in "{codes}".split(","):
    rs = bs.query_history_k_data_plus(code, "date,code,isST",
        start_date="{START}", end_date="{END}", frequency="d", adjustflag="3")
    print(f"query {{code}} error_code={{rs.error_code}} error_msg={{rs.error_msg}}")
    if rs.error_code != '0':
        sys.exit(4)
    n = 0
    while rs.next():
        print("ROW", rs.get_row_data()); n += 1
    print(f"rows {{code}} {{n}}")
bs.logout()
"""
    rc, out, err = run([interp, "-c", probe], PROBE_TIMEOUT)
    print(f"probe baostock interp={interp} rc={rc}")
    print(out if out else "(no stdout)")
    if err:
        print("probe_stderr_last:", err.splitlines()[-1][:200])
    rows = sum(1 for l in out.splitlines() if l.startswith("ROW"))
    queried = sum(1 for l in out.splitlines() if l.startswith("rows "))
    if rc != 0 or any(m in (out + err) for m in STOP_MARKERS):
        stopped = f"baostock探活失败/立停 rc={rc} (403/429/连接失败不重试)"
elif "akshare" in usable:
    interp, _ = usable["akshare"]
    # 本地接口清单(不发网): 有无逐日isST类函数
    intro = """
import akshare as ak, inspect
names = [n for n in dir(ak) if not n.startswith("_")]
print("akshare_funcs", len(names))
print("st_funcs", [n for n in names if "_st_" in n or n.endswith("_st") or "is_st" in n])
fn = getattr(ak, "stock_zh_a_hist", None)
print("has_stock_zh_a_hist", fn is not None)
if fn is not None:
    print("stock_zh_a_hist_sig", inspect.signature(fn))
"""
    rc, out, err = run([interp, "-c", intro], IMPORT_TIMEOUT)
    print(f"introspect akshare rc={rc}")
    print(out if out else "(no stdout)")
    if err:
        print("introspect_stderr_last:", err.splitlines()[-1][:200])
    # 只查个股名称变更史(历史口径线索); ST名单为当前快照, 不回填历史, 故不以其充逐日isST
    for code in SAMPLES:
        probe = f"""
import akshare as ak
fn = getattr(ak, "stock_info_change_name", None)
print("has_stock_info_change_name", fn is not None)
if fn is None:
    raise SystemExit(5)
df = fn(symbol="{code}")
print("shape", df.shape)
print(df.tail(5).to_string())
"""
        rc, out, err = run([interp, "-c", probe], PROBE_TIMEOUT)
        print(f"probe akshare {code} rc={rc}")
        print(out if out else "(no stdout)")
        if err:
            print("probe_stderr_last:", err.splitlines()[-1][:200])
        if rc != 0 or any(m in (out + err) for m in STOP_MARKERS):
            stopped = f"akshare探活{code}失败/立停 rc={rc} (403/429/连接失败不重试, 后续样本不查)"
            break
        queried += 1
else:
    print("probe=未做(无可用akshare/baostock环境) samples_queried=0 rows=0 isST口径=未核实")

if stopped:
    print("stopped:", stopped)
print(f"samples_queried={queried} rows={rows} range={START}..{END}")
print("snapshot_backfill=0 unfreeze=0 paper_HOLD=0/30 formal_pass=0")
print("conclusion=" + ("有可用环境已探活(见上), 不回填不解冻 HOLD维持 formal_pass=0"
      if usable else "本地既有venv/工具链无akshare/baostock可用环境, 探活未做记录未核实, HOLD 0/30维持 formal_pass=0"))
sys.exit(0)
