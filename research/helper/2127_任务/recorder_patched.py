#!/usr/bin/env python3
"""2127 记录器HF口径固化补丁版（2115 recorder + 2122结论固化）。

补丁（相对2115，只加口径硬闸，20字段/公式/汇总不变）：
- bar_label默认=end（不变，1665口径）。
- HF 1分钟源（vessel888/china-a-share-1min-ohlcv，2122本地样本实测：
  连续bar以结束时刻标记 + 09:30特殊竞价bar）bar_label=start 硬禁用：
  extract_first_min/build_leg/CLI 直接抛ValueError拒绝记录，不降级为
  missing、不静默改end——start会误取09:30竞价bar收盘≈竞价价，
  把滑点系统性压到约0（2122实测）。
- 非HF源start亦须显式 bar_label_verified=true（2122：新浪/东财/
  baostock/Tushare等标记方式未核实，须先用该源真实样本核对再声明）；
  未声明核实证据的start一律抛ValueError。HF源即使声明verified，
  start仍禁用（已有实测证据为end，声明与证据冲突时以证据为准）。
- 源标识取 spec 的 source/data_source/source_id，或腿级同名字段；
  直给 first_min_price 时 first_min_source 含HF+start字样同样拒绝。
- 未知源+end（默认）：允许但发UserWarning并在first_min_source留痕
  source_label_unverified（标记方式未核实，不冒充已核实）。
实时可达性、2026-08-07后HF覆盖、其他源标记方式仍未核实（沿2122）。

2115 W4竞价滑点逐腿记录器 + 09:31首分钟抽取（补2110缺口）。

只做本地记录：输入调用方已取得的快照（dict / JSON文件），输出1665预注册
20字段逐腿行（CSV）。不联网、不抓取、不装工作流、不下单。
口径沿1665/2110，不新设阈值：
- first_min_price = 09:31首根1分钟bar收盘价（bar以结束时刻09:31标记）；
  逐笔源则取09:31:00前最后一笔（last_trade）。两种定义逐腿标注、不混用。
- 买 slippage_pct = (first_min_price - auction_price) / auction_price * 100
- 卖 slippage_pct = (auction_price - first_min_price) / auction_price * 100
  带符号、不取绝对值、不截断；全精度计算。
- dev_auction_signal_pct = auction_price/signal_price - 1（1665原式，记录用）
- dev_close_first_pct    = close_price/first_min_price - 1（1665原式，记录用）
- auction/first_min任一缺失、封死/停牌/未执行、价格<=0异常：
  valid_flag=0 + missing_reason必填，不插补、不用日线open/close冒充。
- W4单独分层（strategy_id=W4），1665未给W4自身判死线/门槛（未核实）：
  本脚本只汇总记录，summarize()不输出任何判定/过线结论，不借62的0.15%线。

用法（本地文件进出，无网络）：
  python3 recorder.py --input snapshot.json --output legs.csv
snapshot.json: {"legs": [ {leg输入}, ... ]} 或直接 [ {...}, ... ]
每腿输入字段：
  trade_id, leg_id, strategy_id(默认W4), signal_date, leg_date,
  side(buy|sell), code(6位), signal_price, auction_price, auction_source,
  close_price, price_source, notes,
  status(可选: sealed_limit|suspended|not_executed),
  first_min 二选一（或直接给 first_min_price+first_min_source）：
    {"definition":"bar_close","bar_label":"end"|"start",
     "bars":[{"time":"09:31","close":9.70}, ...]}
    {"definition":"last_trade",
     "ticks":[{"time":"09:30:59","price":9.69}, ...]}
  bar_label="end"（默认，1665口径）取time=09:31的bar；
  bar_label="start"（源以起始时刻标记）取time=09:30的bar，须显式声明
  且 bar_label_verified=true，HF源start硬禁用（2122）；
  不声明时09:30标记的bar不会被误当09:31首分钟价。
  spec可带 source/data_source/source_id 标识数据源（如"hf_1min"）。
"""
import argparse
import csv
import json
import math
import os
import sys
import warnings

FIELDS = [
    "trade_id", "leg_id", "strategy_id", "signal_date", "leg_date",
    "side", "code", "signal_price", "auction_price", "auction_source",
    "first_min_price", "first_min_source", "close_price", "price_source",
    "dev_auction_signal_pct", "dev_close_first_pct", "slippage_pct",
    "valid_flag", "missing_reason", "notes",
]
assert len(FIELDS) == 20

STATUS_REASONS = ("sealed_limit", "suspended", "not_executed")

# 2122实测: HF 1分钟源(vessel888/china-a-share-1min-ohlcv)为end标记
# 连续bar + 09:30特殊竞价bar; start会误取竞价价、滑点压到约0, 硬禁用。
HF_SOURCE_ALIASES = (
    "hf", "hf_1min", "hf-1min", "hf1min", "vessel888",
    "china-a-share-1min-ohlcv", "china_a_share_1min_ohlcv",
)


def _norm_source(source):
    return str(source or "").strip().lower()


def is_hf_source(source):
    """源标识是否指向2122已核实的HF 1分钟源（别名/包含匹配）。"""
    s = _norm_source(source)
    if not s:
        return False
    return s in HF_SOURCE_ALIASES or "vessel888" in s or (
        "china" in s and "1min" in s) or s.startswith("hf_")


def _spec_source(spec, leg=None):
    for d in (spec or {}, leg or {}):
        for k in ("source", "data_source", "source_id"):
            if d.get(k):
                return d[k]
    return None


def _guard_bar_label(bar_label, source, verified):
    """2127硬闸：违规抛ValueError拒绝记录，不降级missing、不静默改end。

    返回留痕字符串（''或 source_label_unverified）。
    """
    if bar_label not in ("end", "start"):
        raise ValueError(f"bad bar_label={bar_label!r}, must be end/start")
    if bar_label == "start":
        if is_hf_source(source):
            raise ValueError(
                "bar_label=start forbidden for HF 1min source "
                f"({source!r}): 2122 verified end-labelled continuous "
                "bars + special 09:30 auction bar; start would take the "
                "auction bar and crush slippage to ~0. Use bar_label=end.")
        if verified is not True:
            raise ValueError(
                "bar_label=start requires bar_label_verified=true with "
                "evidence from that source's real sample (2122: other "
                "sources' labelling unverified); refusing to guess. "
                f"source={source!r}")
        return ""
    # end（默认）：HF已核实；未知/其他源标记方式未核实，警告+留痕
    if is_hf_source(source):
        return ""
    warnings.warn(
        f"bar_label=end assumed for source={source!r}; labelling "
        "unverified for non-HF sources (2122), verify with real sample",
        UserWarning, stacklevel=3)
    return " source_label_unverified"


def _num(x):
    """None/'' -> None；可转float且有限 -> float；其余 -> nan标记异常。"""
    if x is None or x == "":
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return float("nan")
    return v


def _hhmmss(t):
    """'09:31'/'09:31:00'/'2026-12-14 09:31:00' -> (h,m,s) 或 None。"""
    if t is None:
        return None
    s = str(t).strip()
    if " " in s:
        s = s.rsplit(" ", 1)[-1]
    if "T" in s:
        s = s.rsplit("T", 1)[-1]
    parts = s.split(":")
    try:
        h, m = int(parts[0]), int(parts[1])
        sec = int(float(parts[2])) if len(parts) > 2 else 0
    except (ValueError, IndexError):
        return None
    return (h, m, sec)


def extract_first_min(spec, leg=None):
    """按预先固定定义抽09:31首分钟价。返回 (price|None, source_str)。

    spec=None -> (None, '')，由调用方记 missing_first_min。
    定义不明/无目标bar/无09:31:00前逐笔 -> (None, 说明)，不拿相邻分钟冒充。
    2127硬闸：HF源start、未核实start、坏bar_label -> 抛ValueError拒绝，
    不返回missing（配置错误不得伪装成数据缺失）。
    """
    if not spec:
        return None, ""
    definition = spec.get("definition")
    if definition == "bar_close":
        bar_label = spec.get("bar_label", "end")  # 默认end（1665/2122）
        source = _spec_source(spec, leg)
        note = _guard_bar_label(
            bar_label, source, spec.get("bar_label_verified"))
        target = (9, 31, 0) if bar_label == "end" else (9, 30, 0)
        for bar in spec.get("bars") or []:
            t = _hhmmss(bar.get("time"))
            if t is not None and t[:2] == target[:2]:
                price = _num(bar.get("close"))
                src = (f"bar_close bar_label={bar_label} "
                       f"source={source} bar_time={bar.get('time')}{note}")
                return price, src
        return None, (f"bar_close bar_label={bar_label} source={source} "
                      f"target={target[0]:02d}:{target[1]:02d} "
                      f"not_found{note}")
    if definition == "last_trade":
        best, best_t = None, None
        for tick in spec.get("ticks") or []:
            t = _hhmmss(tick.get("time"))
            # 09:30:00 <= t < 09:31:00（1665: 09:31:00前最后一笔）
            if t is None or not ((9, 30, 0) <= t < (9, 31, 0)):
                continue
            if best_t is None or t >= best_t:
                best_t, best = t, _num(tick.get("price"))
        if best_t is None:
            return None, "last_trade no_tick_before_09:31:00"
        return best, (f"last_trade tick_time="
                      f"{best_t[0]:02d}:{best_t[1]:02d}:{best_t[2]:02d}")
    return None, f"unknown_definition={definition}"


def build_leg(inp):
    """一腿输入dict -> 20字段dict（值均为CSV可写标量，缺失为空串）。"""
    side = inp.get("side")
    if side not in ("buy", "sell"):
        raise ValueError(f"side must be buy/sell, got {side!r}")
    code = str(inp.get("code", ""))
    if not (len(code) == 6 and code.isdigit()):
        raise ValueError(f"code must be 6 digits, got {code!r}")

    signal = _num(inp.get("signal_price"))
    auction = _num(inp.get("auction_price"))
    close = _num(inp.get("close_price"))

    if inp.get("first_min") is not None:
        first, first_src = extract_first_min(inp.get("first_min"), leg=inp)
        if inp.get("first_min_source"):
            first_src = f"{inp['first_min_source']} | {first_src}"
    else:
        first = _num(inp.get("first_min_price"))
        first_src = inp.get("first_min_source") or ""
        # 2127: 直给价格不得绕过硬闸——来源串自述HF+start即拒绝
        low = first_src.lower()
        if "start" in low and (is_hf_source(_spec_source(None, inp))
                               or "hf" in low or "vessel888" in low):
            raise ValueError(
                "first_min_price with HF bar_label=start source refused "
                f"(2122): {first_src!r}; re-extract with bar_label=end")

    notes = [str(inp["notes"])] if inp.get("notes") else []
    status = inp.get("status")

    # valid/missing判定，优先级：未成交状态 > 缺竞价 > 缺首分钟 > 价格异常
    def _bad(v):
        return v is not None and (not math.isfinite(v) or v <= 0)

    if status in STATUS_REASONS:
        valid, reason = 0, status
    elif status:
        raise ValueError(f"unknown status {status!r}")
    elif auction is None:
        valid, reason = 0, "missing_auction"
    elif first is None:
        valid, reason = 0, "missing_first_min"
    elif _bad(auction) or _bad(first) or _bad(signal) or _bad(close):
        valid, reason = 0, "anomaly_price"
    else:
        valid, reason = 1, "none"

    def _fmt(v):
        return "" if v is None or not math.isfinite(v) else repr(v)

    dev_auction = (auction / signal - 1) if (
        auction is not None and signal not in (None, 0)
        and math.isfinite(auction) and math.isfinite(signal)) else None
    dev_close = (close / first - 1) if (
        close is not None and first not in (None, 0)
        and math.isfinite(close) and math.isfinite(first)) else None
    if valid and signal is None:
        notes.append("signal_price missing: dev_auction_signal_pct blank")
    if valid and close is None:
        notes.append("close_price missing: dev_close_first_pct blank")

    slippage = None
    if valid:
        if side == "buy":
            slippage = (first - auction) / auction * 100
        else:
            slippage = (auction - first) / auction * 100

    row = {
        "trade_id": inp.get("trade_id", ""),
        "leg_id": inp.get("leg_id", ""),
        "strategy_id": inp.get("strategy_id", "W4"),
        "signal_date": inp.get("signal_date", ""),
        "leg_date": inp.get("leg_date", ""),
        "side": side,
        "code": code,
        "signal_price": _fmt(signal),
        "auction_price": _fmt(auction),
        "auction_source": inp.get("auction_source", ""),
        "first_min_price": _fmt(first),
        "first_min_source": first_src,
        "close_price": _fmt(close),
        "price_source": inp.get("price_source", ""),
        "dev_auction_signal_pct": _fmt(dev_auction),
        "dev_close_first_pct": _fmt(dev_close),
        "slippage_pct": _fmt(slippage),
        "valid_flag": valid,
        "missing_reason": reason,
        "notes": "; ".join(notes),
    }
    assert list(row.keys()) == FIELDS
    return row


def _quantile(sorted_vals, q):
    """线性插值分位数（1665固定算法，numpy默认法等价）。"""
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return sorted_vals[int(pos)]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def summarize(rows):
    """1665汇总全报（只记录不判定；W4无自身判死线，未核实，不借62线）。"""
    valid = [r for r in rows if int(r["valid_flag"]) == 1]
    slips = sorted(float(r["slippage_pct"]) for r in valid)
    buy = sorted(float(r["slippage_pct"]) for r in valid if r["side"] == "buy")
    sell = sorted(float(r["slippage_pct"]) for r in valid if r["side"] == "sell")
    n = len(rows)
    out = {
        "n_legs": n,
        "n_valid": len(valid),
        "n_buy_valid": len(buy),
        "n_sell_valid": len(sell),
        "n_missing": n - len(valid),
        "missing_rate": (n - len(valid)) / n if n else None,
        "slippage_median": _quantile(slips, 0.5),
        "slippage_p75": _quantile(slips, 0.75),
        "slippage_p90": _quantile(slips, 0.9),
        "slippage_mean": sum(slips) / len(slips) if slips else None,
        "share_gt_0.10pct": (sum(1 for s in slips if s > 0.10) / len(slips)
                             if slips else None),
        "share_gt_0.20pct": (sum(1 for s in slips if s > 0.20) / len(slips)
                             if slips else None),
        "buy_median": _quantile(buy, 0.5),
        "sell_median": _quantile(sell, 0.5),
        "abs_median": _quantile(sorted(abs(s) for s in slips), 0.5),
        "verdict": "record_only_no_w4_kill_line_in_1665_unverified",
    }
    return out


def write_csv(rows, path, append=True):
    """写/追加20字段CSV；追加时校验已有表头一致、leg_id不重复。"""
    existing_ids = set()
    write_header = True
    if append and os.path.exists(path) and os.path.getsize(path) > 0:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != FIELDS:
                raise ValueError(
                    f"existing header mismatch: {reader.fieldnames}")
            existing_ids = {r["leg_id"] for r in reader}
        write_header = False
    dup = [r["leg_id"] for r in rows if r["leg_id"] in existing_ids]
    if dup:
        raise ValueError(f"duplicate leg_id refused: {dup}")
    with open(path, "a" if append else "w", newline="",
              encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if write_header:
            writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", required=True, help="本地快照JSON")
    ap.add_argument("--output", required=True, help="20字段CSV（追加）")
    args = ap.parse_args(argv)
    with open(args.input, encoding="utf-8") as f:
        data = json.load(f)
    legs = data["legs"] if isinstance(data, dict) else data
    try:
        rows = [build_leg(x) for x in legs]  # 全建后才写，硬闸拒绝零落盘
    except ValueError as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    n = write_csv(rows, args.output)
    print(f"wrote {n} legs -> {args.output}")
    print(json.dumps(summarize(rows), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
