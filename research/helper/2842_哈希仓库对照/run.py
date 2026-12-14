#!/usr/bin/env python3
"""2842 判据哈希仓库对照: 2837 本地16文件 sha256 vs 仓库 research/helper/ 对应文件(只读拉取)。
仓库路径 = research/helper/<本地父目录名>/<文件名>。403/429 停并记录, 不重试。
"""
import hashlib, os, subprocess, sys, tempfile

SRC = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-2217-1214/work/out/2837_判据哈希/output.txt")
GH = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")

def sha(b): return hashlib.sha256(b).hexdigest()
def norm(b): return b.replace(b"\r\n", b"\n").replace(b"\r", b"\n")

rows = []
for line in open(SRC, encoding="utf-8"):
    parts = line.rstrip("\n").split("\t")
    if len(parts) == 5 and len(parts[3]) == 64:
        rows.append(parts)  # version, label, bytes, sha256, local_path
print(f"== 2842 哈希仓库对照 (2837本地16文件 vs angle1597/ashare-data research/helper/) ==")
print(f"parsed_rows={len(rows)}")

same = diff = missing_local = missing_repo = stopped = 0
checks = total = 0
with tempfile.TemporaryDirectory() as td:
    for ver, label, nbytes, frozen, local in rows:
        repo_path = f"research/helper/{os.path.basename(os.path.dirname(local))}/{os.path.basename(local)}"
        if not os.path.exists(local):
            missing_local += 1
            print(f"{ver}\t{label}\tLOCAL_MISSING\t{local}")
            continue
        lb = open(local, "rb").read()
        lsha = sha(lb)
        total += 1; checks += int(lsha == frozen and len(lb) == int(nbytes))
        out = os.path.join(td, "f.out")
        r = subprocess.run([sys.executable, GH, "get-file", "angle1597", "ashare-data",
                            repo_path, "--out", out], capture_output=True, text=True)
        blob = (r.stdout + r.stderr)
        if "403" in blob or "429" in blob:
            stopped += 1
            print(f"{ver}\t{label}\tSTOP_403_429\t{repo_path}\t{blob.strip()[:200]}")
            break
        if r.returncode != 0 or not os.path.exists(out):
            missing_repo += 1
            print(f"{ver}\t{label}\tREPO_FETCH_FAIL rc={r.returncode}\t{repo_path}\t{blob.strip()[:200]}")
            continue
        rb = open(out, "rb").read()
        rsha = sha(rb)
        if rb == lb:
            same += 1; verdict = "SAME_BYTES"
            extra = ""
        else:
            diff += 1; verdict = "DIFF"
            i = next((k for k in range(min(len(lb), len(rb))) if lb[k] != rb[k]),
                     min(len(lb), len(rb)))
            extra = (f"\tfirst_diff_offset={i}\tnorm_crlf_same={norm(lb)==norm(rb)}"
                     f"\tlocal_crlf={lb.count(bytes([13,10]))} repo_crlf={rb.count(bytes([13,10]))}")
        print(f"{ver}\t{label}\t{verdict}\tlocal_bytes={len(lb)} repo_bytes={len(rb)}"
              f"\tlocal_sha={lsha}\trepo_sha={rsha}\t{repo_path}{extra}")

total += 3
checks += int(len(rows) == 16) + int(missing_local == 0) + int(stopped == 0)
print(f"\nsame_bytes={same} diff={diff} missing_local={missing_local} "
      f"missing_repo={missing_repo} stopped_403_429={stopped} of={len(rows)}")
print(f"checks={checks}/{total}")
print("formal_pass=0")
print("note=只读拉取不推仓库不改HELPER_TODO; 哈希同字节只证本地冻结版与仓库版一致, 不证判据正确/过线")
sys.exit(0 if checks == total and stopped == 0 else 1)
