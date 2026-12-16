#!/usr/bin/env python3
"""5629 isST补数小闭环探活：baostock 5只主板样本，查 2026-12-09..2026-12-16 日线 isST/amount。

约束：登录1次、每只最多1次查询；登录/查询报错（403/429/登录失败等）立停记录，不重试；
不全量、不解冻（即使探活成功，62/548/632 纸面仍 HOLD 0/30）。
前置：pip install baostock（PyPI 正式包；本机系统环境 externally-managed，实测用 /tmp venv）。
"""
import socket
import sys

SAMPLES = [
    # (baostock code, 选取理由；本地 data-3y 2026-12-08 isST 实测)
    ("sz.001234", "普通主板，5623账本候选泰慕士，本地12-08 isST=0"),
    ("sh.600053", "ST样本，本地12-08 isST=1"),
    ("sh.600079", "ST样本，本地12-08 isST=1"),
    ("sh.600000", "普通主板，本地12-08 isST=0"),
    ("sz.000001", "普通主板，本地12-08 isST=0"),
]
START, END = "2026-12-09", "2026-12-16"
FIELDS = "date,code,open,high,low,close,volume,amount,turn,tradestatus,isST"


def main():
    print(f"probe_range={START}..{END} samples={len(SAMPLES)} fields={FIELDS}")
    try:
        import baostock as bs
    except Exception as e:
        print(f"IMPORT_FAIL baostock: {type(e).__name__}: {e}")
        print("conclusion=探活未通(baostock未装) HOLD维持 formal_pass=0")
        return 0
    print(f"baostock_version={getattr(bs, '__version__', '未核实')}")
    socket.setdefaulttimeout(30)
    try:
        lg = bs.login()
    except Exception as e:
        print(f"LOGIN_EXCEPTION {type(e).__name__}: {e}")
        print("conclusion=探活未通(登录异常,立停不重试) HOLD维持 formal_pass=0")
        return 0
    print(f"login error_code={lg.error_code} error_msg={lg.error_msg}")
    if lg.error_code != "0":
        print("conclusion=探活未通(登录失败,立停不重试) HOLD维持 formal_pass=0")
        return 0
    total_rows = total_isst = total_amount = 0
    try:
        for code, why in SAMPLES:
            print(f"--- {code} {why}")
            try:
                rs = bs.query_history_k_data_plus(
                    code, FIELDS, start_date=START, end_date=END,
                    frequency="d", adjustflag="3")
            except Exception as e:
                print(f"QUERY_EXCEPTION {code} {type(e).__name__}: {e}")
                print("stop_on_error=1 (立停,不重试,不查其余样本)")
                break
            print(f"query {code} error_code={rs.error_code} error_msg={rs.error_msg}")
            if rs.error_code != "0":
                print("stop_on_error=1 (立停,不重试,不查其余样本)")
                break
            rows = []
            while rs.next():
                rows.append(rs.get_row_data())
            print(f"fields={rs.fields}")
            for r in rows:
                print("row " + ",".join(r))
            idx = {f: i for i, f in enumerate(rs.fields)}
            n_isst = sum(1 for r in rows if r[idx["isST"]].strip() != "")
            n_amt = sum(1 for r in rows if r[idx["amount"]].strip() != "")
            dates = [r[idx["date"]] for r in rows]
            print(f"summary {code} rows={len(rows)} dates={dates} "
                  f"isST_nonempty={n_isst} amount_nonempty={n_amt}")
            total_rows += len(rows)
            total_isst += n_isst
            total_amount += n_amt
    finally:
        try:
            lo = bs.logout()
            print(f"logout error_code={lo.error_code} error_msg={lo.error_msg}")
        except Exception as e:
            print(f"LOGOUT_EXCEPTION {type(e).__name__}: {e}")
    print(f"TOTAL rows={total_rows} isST_nonempty={total_isst} amount_nonempty={total_amount}")
    if total_rows > 0 and total_isst == total_rows and total_amount == total_rows:
        print("conclusion=探活通(5只样本12-09后isST/amount均有值;仅探活结论,不全量不解冻,纸面仍HOLD 0/30) formal_pass=0")
    elif total_rows > 0:
        print("conclusion=探活部分通(有行但isST/amount不全;不全量不解冻,纸面仍HOLD 0/30) formal_pass=0")
    else:
        print("conclusion=探活未通(无数据行;HOLD维持) formal_pass=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
