#!/usr/bin/env python3
"""6540: aucseries_202612 资产追加 vs 逐日覆盖判定（只诊断，不改工作流）。

证据两路：
1) Release tag `auction` 资产元数据（gh_pat.py get-release）；
2) 采集源码上传逻辑（crawl/auction.py + crawl/common.py + crawl-auction.yml）。
403/429 立停记录，不重试。
"""
import json
import os
import subprocess
import sys
import tempfile

GH = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
OWNER, REPO, TAG = "angle1597", "ashare-data", "auction"
TARGET = "aucseries_202612.parquet"


def run_gh(*args):
    r = subprocess.run([sys.executable, GH, *args], capture_output=True, text=True)
    try:
        payload = json.loads(r.stdout)
    except Exception:
        print(f"gh_pat_unparseable args={args} rc={r.returncode} err={r.stderr[:200]}")
        raise SystemExit(1)
    status = payload.get("status")
    if status in (403, 429):
        print(f"STOP status={status} args={args} (403/429 立停，不重试)")
        raise SystemExit(2)
    return payload


def fetch_text(path, tmp):
    out = os.path.join(tmp, path.replace("/", "_"))
    run_gh("get-file", OWNER, REPO, path, "--out", out)
    with open(out, encoding="utf-8", errors="replace") as f:
        return f.read().splitlines()


def show(lines, path, keywords):
    hits = []
    for i, line in enumerate(lines, 1):
        if any(k in line for k in keywords):
            hits.append((i, line.rstrip()))
            print(f"src {path}:{i}: {line.strip()}")
    return hits


def main():
    rel = run_gh("get-release", OWNER, REPO, TAG)["payload"]
    assets = rel.get("assets", [])
    print(f"release_tag={rel.get('tag_name')} created_at={rel.get('created_at')} "
          f"assets_returned={len(assets)}")
    tgt = [a for a in assets if a["name"] == TARGET]
    print(f"target_asset_count={len(tgt)}")
    for a in tgt:
        print(f"asset name={a['name']} size={a['size']} created_at={a['created_at']} "
              f"updated_at={a['updated_at']} download_count={a.get('download_count')}")
    non_bf = [a["name"] for a in assets if not a["name"].startswith("bf_")]
    print(f"non_bf_assets_in_returned_list={non_bf}")
    print("note_assets_list_may_truncate_at_1000=unverified_total_count")

    with tempfile.TemporaryDirectory() as tmp:
        auction = fetch_text("crawl/auction.py", tmp)
        common = fetch_text("crawl/common.py", tmp)
        wf = fetch_text(".github/workflows/crawl-auction.yml", tmp)

    show(wf, ".github/workflows/crawl-auction.yml", ["cron:", "auction.py", "concurrency"])
    show(auction, "crawl/auction.py", ["upsert(TAG", "publish(TAG"])
    show(common, "crawl/common.py",
         ["def fetch_asset", "release\", \"download\"", "def upsert", "pd.concat",
          "drop_duplicates", "def publish", "\"upload\"", "--clobber"])

    text = "\n".join(common)
    has_fetch = "release\", \"download\"" in text
    has_concat = "pd.concat([old, df]" in text
    has_dedup = 'drop_duplicates(keys, keep="last")' in text
    has_clobber = '"--clobber"' in text
    # fetch_asset 函数体内是否检查下载返回码
    start = text.index("def fetch_asset")
    end = text.index("def publish")
    fetch_block = text[start:end]
    fetch_checks_rc = "returncode" in fetch_block
    print(f"logic fetch_existing={has_fetch} concat_old_new={has_concat} "
          f"dedup_keep_last={has_dedup} publish_clobber={has_clobber} "
          f"fetch_checks_returncode={fetch_checks_rc}")
    verdict = "append_upsert_by_design" if (has_fetch and has_concat and has_dedup) else "unverified"
    print(f"verdict={verdict}")
    print("risk=fetch_asset_ignores_download_returncode_silent_fresh_start_then_clobber_wipes_history"
          if not fetch_checks_rc else "risk=none_on_fetch_returncode")
    print("asset_content_days=1 (6535实查2026-12-17单日3179只末快照; 本项未重下parquet)")
    print("formal_pass=0")


if __name__ == "__main__":
    main()
