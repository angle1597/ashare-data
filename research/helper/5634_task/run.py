#!/usr/bin/env python3
"""5634 isST替代源小闭环探活2：akshare ST名单快照/个股历史字段 5只样本探活 2026-12-09后口径。

约束：先查本地是否装 akshare；没装不 pip 大装、记录未核实即止；
装了只查 5 只样本小闭环（ST名单快照1次 + 个股历史每只最多1次）；
403/429/连接失败立停记录、不重试风暴、不绕过；
不以当前快照回填历史、不解冻（62/548/632 纸面 HOLD 0/30 维持）。
"""
import sys

SAMPLES = [
    ("001234", "普通主板，5623账本候选，本地12-08 isST=0（沿5629）"),
    ("600053", "ST样本，本地12-08 isST=1（沿5629）"),
    ("600079", "ST样本，本地12-08 isST=1（沿5629）"),
    ("600000", "普通主板，本地12-08 isST=0（沿5629）"),
    ("000001", "普通主板，本地12-08 isST=0（沿5629）"),
]
START, END = "20261209", "20261216"


def is_stop_error(e):
    s = f"{type(e).__name__}: {e}"
    return any(k in s for k in ("403", "429", "Connection", "connection",
                                "Timeout", "timeout", "Max retries"))


def main():
    print(f"probe_range=2026-12-09..2026-12-16 samples={len(SAMPLES)} source=akshare")
    try:
        import akshare as ak
    except Exception as e:
        print(f"IMPORT_FAIL akshare: {type(e).__name__}: {e}")
        print("installed=0 pip_install_attempted=0 (按约束没装不pip大装)")
        print("samples_queried=0 rows=0 st_snapshot=未核实 individual_history_isST=未核实")
        print("conclusion=探活未做(akshare未装,记录未核实) HOLD维持 formal_pass=0")
        return 0
    print(f"akshare_version={getattr(ak, '__version__', '未核实')}")
    # 1) ST名单快照（仅当前快照，绝不回填历史）
    st_codes = None
    try:
        df = ak.stock_zh_a_st_em()
        print(f"st_snapshot_rows={len(df)} columns={list(df.columns)}")
        code_col = next((c for c in df.columns if "代码" in str(c)), None)
        if code_col is not None:
            st_codes = set(df[code_col].astype(str).str.zfill(6))
            for code, why in SAMPLES:
                print(f"st_snapshot {code} in_st_list={int(code in st_codes)} {why}")
        else:
            print("st_snapshot_code_column=未核实(无代码列)")
    except Exception as e:
        print(f"ST_SNAPSHOT_EXCEPTION {type(e).__name__}: {e}")
        print("stop_on_error=1 (立停,不重试,不查个股历史)")
        print("conclusion=探活未通(ST快照失败,立停不重试) HOLD维持 formal_pass=0")
        return 0
    # 2) 个股历史字段：查有无逐日 isST 类字段（每只1次，报错立停）
    total_rows = 0
    for code, why in SAMPLES:
        print(f"--- {code} {why}")
        try:
            df = ak.stock_zh_a_hist(symbol=code, period="daily",
                                    start_date=START, end_date=END, adjust="")
        except Exception as e:
            print(f"QUERY_EXCEPTION {code} {type(e).__name__}: {e}")
            print("stop_on_error=1 (立停,不重试,不查其余样本)")
            break
        cols = list(df.columns)
        isst_cols = [c for c in cols if "ST" in str(c).upper() or "isST" in str(c)]
        print(f"history {code} rows={len(df)} columns={cols} isST_like_columns={isst_cols}")
        total_rows += len(df)
    print(f"TOTAL history_rows={total_rows}")
    print("note=ST名单为当前快照,不得回填2026-12-09后逐日历史;不全量不解冻,纸面仍HOLD 0/30")
    print("conclusion=探活完成(仅小闭环结论,不回填不解冻) formal_pass=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
