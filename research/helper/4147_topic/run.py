#!/usr/bin/env python3
"""4147 竞价快照成本实测续：本地既有竞价快照盘点，9:25填充率与滑点分布。
口径：真实9:25快照 = snapshot_time 在09:25附近(09:20-09:30)且非test_mode的
主板全市场快照元数据；15:36/13:29快照、开盘价代理、单股历史样本均不冒用。
无真实9:25数据 -> 填充率0、滑点未核实。不联网、不下单。"""
import csv, json, os
HOME = os.path.expanduser("~")
CANDS = [
    ("goals/goal/hidden_files/repo-data/auction/auction_2026-12-14.json", "snapshot_meta"),
    ("helper-02-auction/results/auction_2026-12-11_test.json", "snapshot_meta"),
    ("goals/goal-4/hidden_files/helper-64/64_auction_paper/cold_auction_2026-12-09.json", "proxy"),
    ("ashare-data/research/18w/data/sample_hf_auction_600519.csv", "sample_csv"),
]
def main():
    print("4147 auction snapshot fill/slippage (local only)")
    n_real0925_files = 0; n_real0925_rows = 0; universe_ref = None
    for rel, kind in CANDS:
        p = os.path.join(HOME, "workspace", rel)
        if not os.path.exists(p):
            print(f"file={rel} exists=0"); continue
        if kind == "snapshot_meta":
            d = json.load(open(p)); st = str(d.get("snapshot_time", ""))
            rows = d.get("rows_main_board")
            if universe_ref is None and rows: universe_ref = rows
            is0925 = ("09:2" in st or st.startswith("09:30")) and not d.get("test_mode")
            print(f"file={rel} date={d.get('date')} snapshot_time={st} test_mode={d.get('test_mode')} "
                  f"rows_main_board={rows} rows_before_filter={d.get('rows_before_filter')} "
                  f"unverified={d.get('unverified')} is_real_0925={int(is0925)}")
            if is0925: n_real0925_files += 1; n_real0925_rows += rows or 0
        elif kind == "proxy":
            d = json.load(open(p)); g = d.get("gap_stats", {})
            print(f"file={rel} auction_snapshot={d.get('auction_snapshot')!r} "
                  f"n_rows={g.get('n_rows')} n_real_0925={g.get('n_real_0925')} n_proxy_gap={g.get('n_proxy_gap')} is_real_0925=0")
        else:
            rows = list(csv.DictReader(open(p)))
            dates = sorted(r["date"] for r in rows); codes = sorted({r["code"] for r in rows})
            print(f"file={rel} rows={len(rows)} codes={codes} date_min={dates[0]} date_max={dates[-1]} "
                  f"cols={list(rows[0])} note=single-stock historical auc sample, no snapshot_time, not universe 0925 snapshot is_real_0925=0")
    # parquet 伴随文件仅登记存在（本机无 pyarrow，不读内容、不冒用）
    for rel in ["goals/goal/hidden_files/repo-data/auction/auction_2026-12-14.parquet",
                "helper-02-auction/results/auction_2026-12-11_test.parquet"]:
        p = os.path.join(HOME, "workspace", rel)
        print(f"parquet={rel} exists={int(os.path.exists(p))} bytes={os.path.getsize(p) if os.path.exists(p) else 0} content_read=0")
    fill = (n_real0925_rows / universe_ref) if universe_ref else 0
    print(f"FUNNEL candidates={len(CANDS)} real_0925_files={n_real0925_files} real_0925_rows={n_real0925_rows} "
          f"universe_ref_rows_main_board={universe_ref} fill_rate={fill:.4f}")
    print("slippage_n=0 slippage_median=未核实 slippage_p10=未核实 slippage_p90=未核实")
    print("conclusion: 本地无真实9:25主板快照（15:36快照3191行与13:29 test快照均非9:25竞价量，不得冒用），填充率0，滑点分布未核实")
    print("formal_pass=0")
if __name__ == "__main__":
    main()
