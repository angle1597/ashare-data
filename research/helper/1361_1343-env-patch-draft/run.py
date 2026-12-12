#!/usr/bin/env python3
"""1361:按1354规格生成1343脚本DAILY_BS等env覆盖补丁稿并本地校验。
只读1343原脚本(不改),在本目录生成 1343_env_override.patch + run_patched_draft.py。
校验:静态(替换各恰1处/默认值原样/仅目标行变化/两版可编译/原文件hash不变)
+dry-run(env未设与原版stdout逐字一致;env显式设为默认值亦一致;env改值确实生效)。
不联网(--live不跑),不推GitHub,不改TODO/workflow。
规格(1354 report「门4路径参数化方案」脚本侧补丁):
 SAMPLE=os.environ.get("PILOT_CODES",现五只逗号串).split(",")
 START=os.environ.get("PILOT_START","2015-01-01");END=os.environ.get("PILOT_END","2018-08-31")
 DAILY_BS=os.environ.get("DAILY_BS",原硬编码f-string)
"""
import difflib, hashlib, json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ORIG = os.path.normpath(os.path.join(
    HERE, "..", "..", "helper-0557-1213", "1343_2015-backfill-pilot", "run.py"))
PATCH = os.path.join(HERE, "1343_env_override.patch")
DRAFT = os.path.join(HERE, "run_patched_draft.py")
ENV_KEYS = ("PILOT_CODES", "PILOT_START", "PILOT_END", "DAILY_BS")
DEFAULT_CODES = "sh.600000,sz.000001,sh.601021,sh.600432,sz.000511"

REPLACEMENTS = [
    ('START, END = "2015-01-01", "2018-08-31"',
     'START = os.environ.get("PILOT_START", "2015-01-01")\n'
     'END = os.environ.get("PILOT_END", "2018-08-31")'),
    ('SAMPLE = ["sh.600000", "sz.000001", "sh.601021", "sh.600432", "sz.000511"]',
     f'SAMPLE = os.environ.get("PILOT_CODES", "{DEFAULT_CODES}").split(",")'),
    ('DAILY_BS = f"{H}/workspace/18w-work/data/daily_bs.parquet"',
     'DAILY_BS = os.environ.get("DAILY_BS", f"{H}/workspace/18w-work/data/daily_bs.parquet")'),
]

checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok)))
    print(f"check {name}={bool(ok)}" + (f" {detail}" if detail else ""))

def sha(b):
    return hashlib.sha256(b).hexdigest()

def run_dry(script, extra_env):
    env = {k: v for k, v in os.environ.items() if k not in ENV_KEYS}
    env.update(extra_env)
    p = subprocess.run([sys.executable, "-u", script], capture_output=True,
                       text=True, env=env, timeout=60)
    return p.returncode, p.stdout, p.stderr

def constants(script, extra_env):
    env = {k: v for k, v in os.environ.items() if k not in ENV_KEYS}
    env.update(extra_env)
    code = ("import importlib.util as u,json;"
            f"s=u.spec_from_file_location('m',{script!r});m=u.module_from_spec(s);s.loader.exec_module(m);"
            "print(json.dumps([m.SAMPLE,m.START,m.END,m.DAILY_BS]))")
    p = subprocess.run([sys.executable, "-c", code], capture_output=True,
                       text=True, env=env, timeout=60)
    return p.returncode, p.stdout.strip(), p.stderr.strip()

def main():
    orig_bytes = open(ORIG, "rb").read()
    orig = orig_bytes.decode("utf-8")
    print(f"orig={ORIG} bytes={len(orig_bytes)} sha256={sha(orig_bytes)}")

    patched = orig
    for i, (old, new) in enumerate(REPLACEMENTS, 1):
        n = patched.count(old)
        check(f"replace{i}_old_occurs_exactly_once", n == 1, f"count={n} old={old!r}")
        patched = patched.replace(old, new)
        check(f"replace{i}_new_present_once", patched.count(new) == 1, f"new={new!r}")

    # 静态:默认值原样保留在补丁行内(env未设即回退现值)
    for token in (DEFAULT_CODES, '"2015-01-01"', '"2018-08-31"',
                  'f"{H}/workspace/18w-work/data/daily_bs.parquet"',
                  '"PILOT_CODES"', '"PILOT_START"', '"PILOT_END"', '"DAILY_BS"'):
        check(f"default_or_env_token_present[{token}]", token in patched)
    # 静态:除3处替换外无其他改动——把补丁逆替换回原样须与原文逐字相等
    reverted = patched
    for old, new in REPLACEMENTS:
        reverted = reverted.replace(new, old)
    check("only_target_lines_changed_revert_equals_orig", reverted == orig)
    diff = list(difflib.unified_diff(orig.splitlines(keepends=True),
                                     patched.splitlines(keepends=True),
                                     fromfile="a/research/helper/1343_2015-backfill-pilot/run.py",
                                     tofile="b/research/helper/1343_2015-backfill-pilot/run.py"))
    minus = [l for l in diff if l.startswith("-") and not l.startswith("---")]
    plus = [l for l in diff if l.startswith("+") and not l.startswith("+++")]
    print(f"diff_minus_lines={len(minus)} diff_plus_lines={len(plus)}")
    check("diff_is_3_minus_4_plus", len(minus) == 3 and len(plus) == 4)
    for name, src in (("orig", orig), ("patched", patched)):
        try:
            compile(src, name, "exec"); ok = True
        except SyntaxError:
            ok = False
        check(f"{name}_compiles", ok)

    with open(PATCH, "w", encoding="utf-8") as f:
        f.writelines(diff)
    with open(DRAFT, "w", encoding="utf-8") as f:
        f.write(patched)
    print(f"patch_written={PATCH} bytes={os.path.getsize(PATCH)}")
    print(f"draft_written={DRAFT} bytes={os.path.getsize(DRAFT)}")

    # 常量层:env未设,补丁版四常量须与原版逐项相等
    rc1, c_orig, e1 = constants(ORIG, {})
    rc2, c_patch, e2 = constants(DRAFT, {})
    print(f"constants_orig={c_orig}")
    print(f"constants_patched_no_env={c_patch}")
    check("constants_no_env_identical", rc1 == rc2 == 0 and c_orig == c_patch and c_orig != "",
          f"rc={rc1}/{rc2} err={e1!r}/{e2!r}")

    # dry-run:env未设,stdout逐字一致(不联网)
    rc1, out_orig, err1 = run_dry(ORIG, {})
    rc2, out_patch, err2 = run_dry(DRAFT, {})
    print(f"dry_orig_rc={rc1} stdout_bytes={len(out_orig.encode())} stderr_bytes={len(err1.encode())}")
    print(f"dry_patched_no_env_rc={rc2} stdout_bytes={len(out_patch.encode())} stderr_bytes={len(err2.encode())}")
    check("dry_no_env_stdout_identical", rc1 == rc2 == 0 and out_orig == out_patch and out_orig != "")
    check("dry_no_env_stderr_identical", err1 == err2)

    # dry-run:env显式设为默认值,仍与原版逐字一致(workflow默认输入路径)
    home = os.path.expanduser("~")
    rc3, out_def, _ = run_dry(DRAFT, {
        "PILOT_CODES": DEFAULT_CODES, "PILOT_START": "2015-01-01",
        "PILOT_END": "2018-08-31",
        "DAILY_BS": f"{home}/workspace/18w-work/data/daily_bs.parquet"})
    print(f"dry_patched_env_equals_defaults_rc={rc3} stdout_bytes={len(out_def.encode())}")
    check("dry_env_equals_defaults_stdout_identical", rc3 == 0 and out_def == out_orig)

    # dry-run:env改值确实生效(Actions路径模拟:换codes/区间/门4源到不存在的runner路径)
    rc4, out_custom, _ = run_dry(DRAFT, {
        "PILOT_CODES": "sh.600000,sz.000001", "PILOT_START": "2016-01-01",
        "PILOT_END": "2016-12-31", "DAILY_BS": "/tmp/pilot_ref/daily_bs.parquet"})
    plan = [l for l in out_custom.splitlines() if l.startswith("plan:")]
    dbs = [l for l in out_custom.splitlines() if l.startswith("daily_bs exists:")]
    print(f"dry_custom_rc={rc4} plan_line={plan} daily_bs_line={dbs}")
    check("dry_env_custom_codes_and_range_in_plan",
          rc4 == 0 and plan == ["plan: 1x query_stock_basic + 2x query_history_k_data_plus 2016-01-01..2016-12-31"])
    check("dry_env_custom_daily_bs_path_used",
          dbs == ["daily_bs exists: False /tmp/pilot_ref/daily_bs.parquet"])
    rc5, c_custom, _ = constants(DRAFT, {"PILOT_CODES": "sh.600000,sz.000001",
                                         "DAILY_BS": "/tmp/pilot_ref/daily_bs.parquet"})
    print(f"constants_patched_custom={c_custom}")
    parsed = json.loads(c_custom) if rc5 == 0 and c_custom else []
    check("constants_env_custom_applied",
          parsed == [["sh.600000", "sz.000001"], "2015-01-01", "2018-08-31",
                     "/tmp/pilot_ref/daily_bs.parquet"])

    # patch文件可真实apply到原脚本副本,且apply结果与draft逐字一致(临时目录,不碰原脚本)
    with tempfile.TemporaryDirectory() as td:
        target = os.path.join(td, "research", "helper", "1343_2015-backfill-pilot", "run.py")
        os.makedirs(os.path.dirname(target))
        shutil.copyfile(ORIG, target)
        p = subprocess.run(["git", "apply", "--check", PATCH], cwd=td,
                           capture_output=True, text=True, timeout=60)
        check("patch_git_apply_check_ok", p.returncode == 0, f"rc={p.returncode} err={p.stderr.strip()!r}")
        p = subprocess.run(["git", "apply", PATCH], cwd=td,
                           capture_output=True, text=True, timeout=60)
        applied = open(target, encoding="utf-8").read() if p.returncode == 0 else ""
        check("patch_applied_equals_draft", p.returncode == 0 and applied == patched,
              f"rc={p.returncode}")

    # 原脚本未被改动
    after = open(ORIG, "rb").read()
    check("orig_file_unchanged_sha256", sha(after) == sha(orig_bytes),
          f"sha256_after={sha(after)}")

    passed = sum(ok for _, ok in checks)
    print(f"checks_pass={passed}/{len(checks)}")
    print("note: META仍硬编码本地路径,仅dry()用;--live不用META,Actions跑--live不受影响(未核实Actions实跑)")
    print("note: PILOT_CODES带空格/空串时split不清洗,靠1354 workflow输入校验步先行拦截(恰5只/主板正则)")
    return 0 if passed == len(checks) else 1

if __name__ == "__main__":
    sys.exit(main())
