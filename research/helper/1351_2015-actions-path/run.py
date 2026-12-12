#!/usr/bin/env python3
"""1351 2015小闭环Actions路径核实:只用PAT helper get-file/list-runs,只核实不dispatch不推仓库。
核查:仓库 angle1597/ashare-data 现有workflow能否跑1343 --live五只(触发/输入/产物)。
"""
import json, os, re, subprocess, sys

H = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
OWNER, REPO = "angle1597", "ashare-data"

def call(*args):
    r = subprocess.run([sys.executable, H, *args], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        print(f"STOP helper {' '.join(args)} rc={r.returncode} err={r.stderr[:300]}")
        sys.exit(2)
    return json.loads(r.stdout)

def get(path):
    d = call("get-file", OWNER, REPO, path)
    return d

print("== 1351 Actions path check (get-file/list-runs only, no dispatch) ==")
lst = get(".github/workflows")
wfs = sorted(x["name"] for x in lst["payload"])
print(f"workflows_status={lst['status']} n_workflows={len(wfs)} {wfs}")

contents = {}
for name in wfs:
    d = get(f".github/workflows/{name}")
    c = d.get("content", "")
    contents[name] = c
    dispatch = "workflow_dispatch" in c
    schedule = bool(re.search(r"^\s*schedule:", c, re.M))
    inputs = re.findall(r"^\s{6}(\w+): \{description:", c, re.M)
    runs = [ln.strip() for ln in c.splitlines() if re.match(r"\s*- run:", ln)]
    artifacts = re.findall(r"upload-artifact@v4\s*\n(?:.*\n)*?\s*with: \{name: \"([^\"]+)\", path: ([^,}]+)", c)
    art_names = re.findall(r"name: ([a-z0-9\-]+-\$\{\{[^}]+\}\}|[a-z0-9\-]+)\n\s*path:", c)
    baostock = "baostock" in c
    ref1343 = "1343" in c
    print(f"[{name}] sha={d.get('sha','')[:12]} dispatch={dispatch} schedule={schedule} "
          f"inputs={inputs} baostock_pip_or_ref={baostock} ref1343={ref1343}")
    for r_ in runs:
        print(f"    {r_[:140]}")
    if artifacts or art_names:
        print(f"    artifacts_inline={artifacts} artifacts_block={art_names}")

print("\n== fetch-daily.yml full ==")
print(contents["fetch-daily.yml"])

fb = get("fetch_bs.py")
fbc = fb.get("content", "")
print(f"== fetch_bs.py status={fb['status']} sha={fb.get('sha','')[:12]} ==")
for pat in [r"START = .*", r"END = .*", r"codes = .*", r"add_argument\(.*", r"outDate.*START.*", r"to_parquet\(.*", r"bs\.login\(\)"]:
    for m in re.findall(pat, fbc):
        print(" ", m.strip()[:160])
print(f"fetch_bs has --codes/--limit/--sample: {any(k in fbc for k in ['--codes','--limit','--sample','CODES','LIMIT'])}")

pilot = get("research/helper/1343_2015-backfill-pilot/run.py")
pc = pilot.get("content", "")
print(f"\n== 1343 in repo: status={pilot['status']} sha={pilot.get('sha','')[:12]} bytes={len(pc)} ==")
for pat in [r"SAMPLE = .*", r"START, END = .*", r"META = .*", r"DAILY_BS = .*", r"add_argument\(.*"]:
    for m in re.findall(pat, pc):
        print(" ", m.strip()[:160])
print(f"1343 live reads META: {'open(META' in pc.split('def live')[1] if 'def live' in pc else '未核实'}"
      f" (dry only); gate4 DAILY_BS in try/except: {'[gate4] ERR' in pc}")

runs = call("list-runs", OWNER, REPO)
p = runs["payload"]
print(f"\n== list-runs status={runs['status']} total_count={p['total_count']} returned={len(p['workflow_runs'])} ==")
for r in p["workflow_runs"]:
    print(f" {r['created_at']} {r['name']} event={r['event']} status={r['status']} "
          f"conclusion={r['conclusion']} id={r['id']} branch={r['head_branch']}")

fd = contents["fetch-daily.yml"]
checks = {
    "any_workflow_refs_1343": any("1343" in c for c in contents.values()),
    "fetch_daily_dispatch": "workflow_dispatch" in fd,
    "fetch_daily_inputs_only_start": re.findall(r"^\s{6}(\w+): \{description:", fd, re.M) == ["start"],
    "fetch_daily_matrix_10_shards": "matrix: {i: [0,1,2,3,4,5,6,7,8,9]}" in fd,
    "fetch_daily_installs_baostock": "pip install -q baostock pandas pyarrow" in fd,
    "fetch_daily_runs_fetch_bs_shard": "python fetch_bs.py --shard ${{ matrix.i }} --n 10" in fd,
    "fetch_daily_artifact_shard_out_retention3": 'name: "shard-${{ matrix.i }}", path: out/, retention-days: 3' in fd,
    "fetch_daily_merge_clobbers_release": "gh release upload data-latest daily_bs.parquet meta.csv --clobber" in fd,
    "fetch_bs_no_sample_arg": not any(k in fbc for k in ["--codes", "--limit", "--sample"]),
    "fetch_bs_end_is_today": "END = dt.date.today().isoformat()" in fbc,
    "pilot_script_in_repo": pilot["status"] == 200 and "--live" in pc,
    "pilot_daily_bs_path_hardcoded_local": "workspace/18w-work/data/daily_bs.parquet" in pc,
    "recent_fetch_daily_success": any(r["name"] == "fetch-daily" and r["conclusion"] == "success"
                                      for r in p["workflow_runs"]),
}
print("\n== checks ==")
for k, v in checks.items():
    print(f" {k}={v}")
print("\nVERDICT: 现有workflow无一能跑1343 --live五只小样本(无1343引用/无codes输入);"
      "fetch-daily dispatch start=2015-01-01是10分片全量回填+merge覆盖data-latest release,"
      "不是小闭环,过门前不可dispatch;须新增专用pilot workflow(或给fetch_bs加codes/limit)后才能在Actions跑五只,"
      "且门4需另供daily_bs.parquet并改硬编码路径,否则门4未核实。")
