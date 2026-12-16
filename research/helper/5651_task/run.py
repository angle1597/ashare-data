#!/usr/bin/env python3
"""5651 沪市名称变更日期源探活（只读探活，不回填不解冻）。

背景：5644 深交所简称变更表至2026-12-15仅深市，沪市无源；
纸面 HOLD 缺口 12-09 后 isST 全空，HOLD 0/30 维持。本项只探活沪市
名称变更/戴摘帽日期源是否可达、字段是否含变更日期，不回填、不解冻。

探活对象（akshare 1.20.76，.venv-realtime）：
  A. stock_info_change_name(symbol)  新浪财经-股票曾用名（逐股）
  B. stock_info_sh_name_code('主板A股') 上交所官网股票列表（query.sse.com.cn）
注：akshare 无沪市版简称变更函数（只有 stock_info_sz_change_name 深市版，
    源码核对）；stock_zh_a_st_em 走东财 push2，沙箱已知阻断（既有记录），
    本项不重试、不绕过。
纪律：任一调用异常文本含 403/429 立即停全部后续调用并记录；每调用
30s 超时（SIGALRM）；只读 5 只沪市主板样本；不新装包。
可复跑：~/workspace/.venv-realtime/bin/python run.py > output.txt
"""
import signal
import sys
import time

SAMPLES = ["600715", "600145", "600209", "600600", "601398"]  # 沪市主板5只
STOP = {"hit": False, "reason": ""}


class Timeout(Exception):
    pass


def _alarm(sig, frm):
    raise Timeout("30s timeout")


def probe(label, fn):
    """单次探活；403/429 置 STOP。返回 (ok, df_or_none, note)。"""
    if STOP["hit"]:
        print(f"[SKIP] {label}（已因 {STOP['reason']} 立停）")
        return False, None, "skipped_stop"
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(30)
    t0 = time.time()
    try:
        df = fn()
        signal.alarm(0)
        dt = time.time() - t0
        if df is None:
            print(f"[OK] {label} 返回 None 用时{dt:.1f}s")
            return True, None, "none"
        print(f"[OK] {label} shape={df.shape} 用时{dt:.1f}s 列={list(df.columns)}")
        print(df.head(8).to_string(index=False))
        return True, df, "ok"
    except Exception as e:  # noqa: BLE001 探活需记录一切失败
        signal.alarm(0)
        dt = time.time() - t0
        msg = f"{type(e).__name__}: {e}"
        print(f"[FAIL] {label} 用时{dt:.1f}s {msg[:300]}")
        if "403" in msg or "429" in msg:
            STOP["hit"] = True
            STOP["reason"] = msg[:120]
            print("[STOP] 命中403/429，立停后续全部调用，不重试不绕过")
        return False, None, msg[:200]


def main():
    import akshare as ak

    print(f"akshare={ak.__version__}")
    print("函数存在性: stock_info_sz_change_name=",
          hasattr(ak, "stock_info_sz_change_name"),
          " stock_info_sh_change_name=",
          hasattr(ak, "stock_info_sh_change_name"),
          " stock_info_change_name=",
          hasattr(ak, "stock_info_change_name"),
          " stock_info_sh_name_code=",
          hasattr(ak, "stock_info_sh_name_code"))

    results = {}
    for code in SAMPLES:
        ok, df, note = probe(
            f"A stock_info_change_name({code})",
            lambda c=code: ak.stock_info_change_name(symbol=c))
        results[code] = (ok, None if df is None else len(df), note)

    ok_b, df_b, note_b = probe(
        "B stock_info_sh_name_code(主板A股)",
        lambda: ak.stock_info_sh_name_code(symbol="主板A股"))
    if ok_b and df_b is not None and len(df_b):
        cols = list(df_b.columns)
        st_like = [c for c in cols if any(k in str(c) for k in
                   ("ST", "风险", "状态", "变更", "日期"))]
        print(f"B 列中疑似ST/状态/日期字段: {st_like}")
        # 样本5只在上交所列表中的当前简称（只读核对，不回填）
        code_col = cols[0]
        sub = df_b[df_b[code_col].astype(str).isin(SAMPLES)]
        print(f"B 样本命中 {len(sub)}/5 行:")
        print(sub.to_string(index=False) if len(sub) else "(无命中)")

    print("=== 汇总 ===")
    for code, (ok, n, note) in results.items():
        print(f"A {code}: ok={ok} rows={n} note={note}")
    print(f"B 上交所列表: ok={ok_b} rows="
          f"{None if df_b is None else len(df_b)} note={note_b}")
    print(f"STOP命中={STOP['hit']} {STOP['reason']}")
    print("纪律: 只读探活，未回填、未解冻，HOLD 0/30 维持")
    return 0


if __name__ == "__main__":
    sys.exit(main())
