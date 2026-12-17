#!/usr/bin/env python3
"""5725 腾讯fetch适配层最小设计副本干跑 (mock only, socket封禁, 不联网不真抓不全量不回填).

承接5720两blocker: (1)真抓fetch适配层不存在 (2)非403/429失败处置未定.
本副本只定接口+处置+留痕, transport由注入的mock实现; 无真实端点/URL/解析器.
真实腾讯返回形态/字段/编码/限流阈值全部未核实, mock payload形状仅为fixture假设.

核心契约 (与5715 run_merged 零改动兼容):
  fetch(run_id, symbol) 只可能三种出口:
    (200, payload)   payload已校验: 日期==expected_dates, amount/turnover数值或None
    (403|429, None)  交5715写circuit_open全局熔断
    raise FetchHalt  其余一切 (404/3xx/5xx/超时/断连/空/畸形/schema漂移/超大/坏symbol)
                     -> 先留痕再抛, 整跑停, 本run内不重试不跳过, 故障只不入success,
                        锁由run_merged finally释放, 人工复核后新run续跑重试该只.
  故5715的 assert status==200 永不被非200触发 (处置在适配层闭合, 不靠崩溃).
留痕: 每次尝试恰一条fetch_trace经注入sink落盘(生产须append+fsync, 本副本mock sink);
      sink失败则不返回payload (无留痕不成功). trace不含body/headers/URL/令牌.
"""
import hashlib, importlib.util, json, math, re, socket, tempfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
G5715 = HERE.parent / "5715_task"
WALL0 = 1_800_000_000.0
EXPECTED_DATES = [f"2026-12-{d:02d}" for d in (9, 10, 11, 14, 15, 16)]  # mock缺口6日假设, 未核实
MAX_BODY = 1_000_000
SYMBOL_RE = re.compile(r"^(sh|sz)\d{6}$")  # 主板sh/sz; bj不在本批宇宙, 严格拒绝
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")

def load5715():
    spec = importlib.util.spec_from_file_location("g5715", G5715 / "run.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

# ---------------- 适配层接口 (副本设计) ----------------
@dataclass
class RawResponse:
    """transport唯一返回形态. 生产transport未实现/未核实, 本副本只有mock."""
    status: int
    body: bytes = b""
    headers: dict = field(default_factory=dict)
    elapsed_s: float = 0.0

class FetchHalt(Exception):
    """非403/429处置: 整跑停, 不重试不跳过. kind见处置表."""
    def __init__(self, kind, symbol, status=None):
        super().__init__(f"fetch halt kind={kind} symbol={symbol} status={status}")
        self.kind, self.symbol, self.status = kind, symbol, status
        self.disposition = "halt_no_retry_in_run"

class TencentFetchAdapter:
    VERSION = "5725-copy-1"
    def __init__(self, transport, expected_dates, trace_sink, wall_fn,
                 timeout_s, endpoint_id="tencent-unverified"):
        # 无transport/无期望日期/无留痕sink/无显式超时 -> 构造即拒绝 (fail-closed, 0请求)
        if transport is None: raise ValueError("transport required (no default real fetch)")
        if not expected_dates or list(expected_dates) != sorted(set(expected_dates)) \
           or any(not DATE_RE.match(d) for d in expected_dates):
            raise ValueError("expected_dates must be non-empty sorted unique YYYY-MM-DD")
        if trace_sink is None: raise ValueError("trace_sink required (no trace, no fetch)")
        if not (0 < timeout_s <= 60): raise ValueError("timeout_s must be explicit in (0,60]")
        self.transport, self.expected_dates = transport, list(expected_dates)
        self.trace_sink, self.wall_fn = trace_sink, wall_fn
        self.timeout_s, self.endpoint_id = timeout_s, endpoint_id
        self.attempts = Counter()

    def _trace(self, rec):
        try:
            self.trace_sink(rec)
        except Exception as e:  # 留痕失败: 不返回payload/不放行熔断, 整跑停
            raise FetchHalt("trace_sink", rec["symbol"], rec.get("http_status")) from e

    def _emit(self, run_id, symbol, outcome, disposition, status=None, elapsed=None,
              body=None, rows=None, amount_ne=None, turnover_ne=None,
              retry_after=None, error_kind=None, error_detail=None):
        self._trace({
            "event": "fetch_trace", "adapter_version": self.VERSION,
            "endpoint_id": self.endpoint_id, "run": run_id, "symbol": symbol,
            "attempt": self.attempts[symbol], "wall": self.wall_fn(),
            "timeout_s": self.timeout_s, "outcome": outcome, "disposition": disposition,
            "http_status": status, "elapsed_s": elapsed,
            "body_bytes": len(body) if body is not None else None,
            "body_sha256": hashlib.sha256(body).hexdigest() if body is not None else None,
            "rows": rows, "amount_nonempty": amount_ne, "turnover_nonempty": turnover_ne,
            "retry_after_s": retry_after, "error_kind": error_kind,
            "error_detail": (error_detail or "")[:80] or None,
            "expected_dates_sha256": hashlib.sha256(
                "\n".join(self.expected_dates).encode()).hexdigest(),
        })  # 刻意无 body/headers/url/token 字段

    def _halt(self, run_id, symbol, kind, status=None, elapsed=None, body=None, detail=None):
        self._emit(run_id, symbol, "halt", "halt_no_retry_in_run", status, elapsed,
                   body, error_kind=kind, error_detail=detail or kind)
        raise FetchHalt(kind, symbol, status)

    @staticmethod
    def _retry_after(headers):
        v = (headers or {}).get("Retry-After")
        try:
            n = int(v); return n if 0 <= n <= 86400 else None
        except (TypeError, ValueError):
            return None  # HTTP-date形态未核实, 不解析不缩短冷却

    def _validate(self, run_id, symbol, raw):
        """200 body -> payload行; 任一不合 -> FetchHalt(schema/empty/oversize).
        mock形状: JSON list[{date,amount,turnover}]; 真实形态未核实, 不做单位换算."""
        body = raw.body or b""
        if len(body) > MAX_BODY:
            self._halt(run_id, symbol, "oversize", raw.status, raw.elapsed_s, body)
        if not body.strip():
            self._halt(run_id, symbol, "empty_body", raw.status, raw.elapsed_s, body)
        try:
            data = json.loads(body.decode("utf-8"))
        except Exception as e:
            self._halt(run_id, symbol, "malformed", raw.status, raw.elapsed_s, body,
                       type(e).__name__)
        if not isinstance(data, list) or [r.get("date") if isinstance(r, dict) else None
                                         for r in data] != self.expected_dates:
            self._halt(run_id, symbol, "schema_dates", raw.status, raw.elapsed_s, body)
        for r in data:
            if set(r) != {"date", "amount", "turnover"}:
                self._halt(run_id, symbol, "schema_fields", raw.status, raw.elapsed_s, body)
            for k in ("amount", "turnover"):
                v = r[k]
                if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float))
                                      or not math.isfinite(v) or v < 0):
                    self._halt(run_id, symbol, "schema_value", raw.status, raw.elapsed_s, body)
        amount_ne = sum(1 for r in data if r["amount"] is not None)
        turnover_ne = sum(1 for r in data if r["turnover"] is not None)
        if amount_ne == 0 or turnover_ne == 0:  # 全空=字段映射错位嫌疑, 不入success
            self._halt(run_id, symbol, "schema_all_empty", raw.status, raw.elapsed_s, body)
        return data, amount_ne, turnover_ne

    def fetch(self, run_id, symbol):
        self.attempts[symbol] += 1
        if not SYMBOL_RE.match(symbol or ""):  # 坏symbol: 0请求先留痕再停
            self._halt(run_id, symbol, "bad_symbol")
        try:
            raw = self.transport(symbol, self.timeout_s)  # 恰一次, 无重试循环
        except TimeoutError as e:
            self._halt(run_id, symbol, "timeout", detail=type(e).__name__)
        except (ConnectionError, OSError) as e:
            self._halt(run_id, symbol, "transport", detail=type(e).__name__)
        except Exception as e:  # 详情只记类名, 防异常消息带URL/令牌入trace
            self._halt(run_id, symbol, "transport_unexpected", detail=type(e).__name__)
        if raw.status in (403, 429):  # 交5715 circuit_open; Retry-After只留痕不缩短120s冷却
            self._emit(run_id, symbol, "circuit", "circuit_open_global_stop", raw.status,
                       raw.elapsed_s, raw.body, retry_after=self._retry_after(raw.headers),
                       error_kind=f"http_{raw.status}")
            return raw.status, None
        if raw.status != 200:  # 404/3xx/408/5xx/其余4xx: 一律停跑人工复核, 不跳过不重试
            self._halt(run_id, symbol, f"http_{raw.status}", raw.status,
                       raw.elapsed_s, raw.body)
        payload, amount_ne, turnover_ne = self._validate(run_id, symbol, raw)
        self._emit(run_id, symbol, "success", "return_payload", 200, raw.elapsed_s,
                   raw.body, rows=len(payload), amount_ne=amount_ne, turnover_ne=turnover_ne)
        return 200, payload

# ---------------- mock transport ----------------
def ok_body(partial=False):
    rows = [{"date": d, "amount": 1000 + i, "turnover": 0.5 + i / 10}
            for i, d in enumerate(EXPECTED_DATES)]
    if partial: rows[0]["amount"] = None  # 停牌日假设: 部分空可接受, 计数留痕
    return json.dumps(rows).encode()

class MockTransport:
    """script: symbol -> [RawResponse|Exception, ...] 逐次弹出; 耗尽即断言失败."""
    def __init__(self, script): self.script = {k: list(v) for k, v in script.items()}; self.calls = Counter()
    def __call__(self, symbol, timeout_s):
        self.calls[symbol] += 1
        item = self.script[symbol].pop(0)
        if isinstance(item, Exception): raise item
        return item

def make_adapter(transport, traces, **kw):
    return TencentFetchAdapter(transport, EXPECTED_DATES, traces.append,
                               lambda: WALL0, timeout_s=10.0, **kw)

def expect_halt(name, transport, kind, symbol="sh600000"):
    traces = []; ad = make_adapter(transport, traces)
    try:
        ad.fetch(1, symbol); check(name, False, "no halt")
    except FetchHalt as e:
        check(name, e.kind == kind and len(traces) == 1
              and traces[0]["outcome"] == "halt" and traces[0]["error_kind"] == kind
              and traces[0]["disposition"] == "halt_no_retry_in_run",
              f"kind={e.kind} calls={sum(transport.calls.values())}")

def main():
    orig_socket = socket.socket
    socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("network forbidden: 5725 mock only"))
    print("== 5725 腾讯fetch适配层最小设计副本 mock干跑 (只副本不真抓) ==")
    g = load5715()
    src_self = Path(__file__).read_text().split('"""', 2)[2]
    banned = ["url" + "lib", "req" + "uests", "http" + ".client", "url" + "open"]
    check("no real-fetch imports/calls in adapter copy",
          all(x not in src_self for x in banned))
    check("5715 params unchanged batch50/cooldown120/format2",
          (g.BATCH, g.COOLDOWN, g.FORMAT) == (50, 120.0, 2))

    print("-- 构造fail-closed (0请求) --")
    for name, kw in [("no transport rejected", dict(transport=None)),
                     ("empty expected_dates rejected", dict(expected_dates=[])),
                     ("dup expected_dates rejected", dict(expected_dates=EXPECTED_DATES + [EXPECTED_DATES[0]])),
                     ("no trace_sink rejected", dict(trace_sink=None)),
                     ("timeout 0 rejected", dict(timeout_s=0)),
                     ("timeout >60 rejected", dict(timeout_s=61))]:
        base = dict(transport=MockTransport({}), expected_dates=EXPECTED_DATES,
                    trace_sink=[].append, wall_fn=lambda: WALL0, timeout_s=10.0)
        base.update(kw)
        try: TencentFetchAdapter(**base); check(name, False)
        except ValueError: check(name, True)

    print("-- 正向: 200校验+留痕 --")
    traces = []; tr = MockTransport({"sh600000": [RawResponse(200, ok_body(), {"X-Secret": "tok123"}, 0.42)]})
    st, payload = make_adapter(tr, traces).fetch(1, "sh600000")
    t = traces[0]
    check("200 -> (200,payload 6行) trace success恰1条",
          st == 200 and len(payload) == 6 and len(traces) == 1 and t["outcome"] == "success"
          and (t["rows"], t["amount_nonempty"], t["turnover_nonempty"]) == (6, 6, 6)
          and t["http_status"] == 200 and t["elapsed_s"] == 0.42 and len(t["body_sha256"]) == 64)
    check("trace无body/headers/令牌字段与值",
          not ({"body", "headers", "url", "token"} & set(t))
          and "tok123" not in json.dumps(t) and "1000" not in json.dumps(t))
    traces = []; tr = MockTransport({"sh600000": [RawResponse(200, ok_body(partial=True))]})
    st, payload = make_adapter(tr, traces).fetch(1, "sh600000")
    check("部分空amount接受, 计数5/6留痕",
          st == 200 and traces[0]["amount_nonempty"] == 5 and traces[0]["turnover_nonempty"] == 6)

    print("-- 403/429透传熔断 (Retry-After只留痕) --")
    for status, hdrs, want_ra in [(403, {}, None), (429, {"Retry-After": "300"}, 300),
                                  (429, {"Retry-After": "Wed, 01 Jan 2027"}, None)]:
        traces = []; tr = MockTransport({"sh600000": [RawResponse(status, b"blocked", hdrs, 0.1)]})
        st, payload = make_adapter(tr, traces).fetch(1, "sh600000")
        check(f"{status} -> ({status},None) trace circuit retry_after={want_ra}",
              (st, payload) == (status, None) and traces[0]["outcome"] == "circuit"
              and traces[0]["retry_after_s"] == want_ra and sum(tr.calls.values()) == 1)

    print("-- 非403/429处置: 一律FetchHalt停跑, 恰1次请求不重试 --")
    for status in (301, 400, 404, 408, 500, 502):
        tr = MockTransport({"sh600000": [RawResponse(status, b"err")]})
        expect_halt(f"http {status} halt", tr, f"http_{status}")
        assert sum(tr.calls.values()) == 1
    expect_halt("timeout halt", MockTransport({"sh600000": [TimeoutError("t")]}), "timeout")
    expect_halt("connection halt", MockTransport({"sh600000": [ConnectionError("c")]}), "transport")
    expect_halt("unexpected exc halt (详情仅类名)",
                MockTransport({"sh600000": [RuntimeError("https://x/?token=tok123")]}),
                "transport_unexpected")
    tr = MockTransport({})
    expect_halt("bad symbol halt 0请求", tr, "bad_symbol", symbol="bj430047")
    check("bad symbol transport calls=0", sum(tr.calls.values()) == 0)

    print("-- 200畸形/schema漂移处置 --")
    def body_of(rows): return json.dumps(rows).encode()
    base_rows = json.loads(ok_body())
    cases = [("empty body", b"", "empty_body"),
             ("malformed json", b"<html>login</html>", "malformed"),
             ("oversize body", b"x" * (MAX_BODY + 1), "oversize"),
             ("date mismatch", body_of(base_rows[:-1]), "schema_dates"),
             ("extra field drift", body_of([{**r, "close": 1} for r in base_rows]), "schema_fields"),
             ("string amount", body_of([{**r, "amount": "1000"} for r in base_rows]), "schema_value"),
             ("bool turnover", body_of([{**r, "turnover": True} for r in base_rows]), "schema_value"),
             ("negative amount", body_of([{**r, "amount": -1} for r in base_rows]), "schema_value"),
             ("all-empty amount", body_of([{**r, "amount": None} for r in base_rows]), "schema_all_empty")]
    for name, body, kind in cases:
        expect_halt(name + " halt", MockTransport({"sh600000": [RawResponse(200, body)]}), kind)
    nan_body = ok_body().replace(b"1000", b"NaN", 1)
    expect_halt("NaN amount halt", MockTransport({"sh600000": [RawResponse(200, nan_body)]}), "schema_value")

    print("-- 留痕sink失败: 无留痕不成功 --")
    def bad_sink(rec): raise OSError("disk full")
    ad = TencentFetchAdapter(MockTransport({"sh600000": [RawResponse(200, ok_body())]}),
                             EXPECTED_DATES, bad_sink, lambda: WALL0, timeout_s=10.0)
    try: ad.fetch(1, "sh600000"); check("trace sink failure halts, payload withheld", False)
    except FetchHalt as e: check("trace sink failure halts, payload withheld", e.kind == "trace_sink")

    print("-- 集成5715 run_merged: 正向全过 --")
    symbols = [f"sh60000{i}" for i in range(5)]
    clock = g.VirtualClock(); wall_fn = lambda: WALL0 + clock.t
    traces = []; tr = MockTransport({s: [RawResponse(200, ok_body())] for s in symbols})
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        stats = g.run_merged(1, symbols, td, make_adapter(tr, traces), g.TokenBucket(clock), clock, wall_fn)
        done, events, _, circuit = g.Manifest(td / "manifest.jsonl").load()
        check("adapter+run_merged 5只全success, trace 5条success, 每只恰1请求",
              stats["requested"] == 5 and len(done) == 5 and circuit is None
              and [x["outcome"] for x in traces] == ["success"] * 5
              and all(tr.calls[s] == 1 for s in symbols)
              and all((done[s]["rows"], done[s]["amount_nonempty"]) == (6, 6) for s in symbols))

    print("-- 集成: 403熔断->冷却续跑恰成功1次 --")
    clock = g.VirtualClock(); wall_fn = lambda: WALL0 + clock.t; traces = []
    script = {s: [RawResponse(200, ok_body())] for s in symbols}
    script[symbols[2]] = [RawResponse(403, b"blocked"), RawResponse(200, ok_body())]
    tr = MockTransport(script)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        try:
            g.run_merged(1, symbols, td, make_adapter(tr, traces), g.TokenBucket(clock), clock, wall_fn)
            check("403 trips circuit via adapter", False)
        except g.CircuitOpen as e:
            done, _, _, circuit = g.Manifest(td / "manifest.jsonl").load()
            check("403 trips circuit via adapter: done=2 faulted未入done trace含circuit",
                  e.status == 403 and len(done) == 2 and symbols[2] not in done
                  and circuit is not None and traces[-1]["outcome"] == "circuit")
        clock.advance(g.COOLDOWN)
        stats = g.run_merged(2, symbols, td, make_adapter(tr, traces), g.TokenBucket(clock), clock, wall_fn)
        done, events, _, circuit = g.Manifest(td / "manifest.jsonl").load()
        check("冷却满续跑完成5只恰成功1次 circuit cleared",
              len(done) == 5 and circuit is None and stats["requested"] == 3
              and tr.calls[symbols[2]] == 2 and all(tr.calls[s] == 1 for s in symbols if s != symbols[2]))

    print("-- 集成: 500停跑 (非assert崩溃) -> 人工续跑 --")
    clock = g.VirtualClock(); wall_fn = lambda: WALL0 + clock.t; traces = []
    script = {s: [RawResponse(200, ok_body())] for s in symbols}
    script[symbols[1]] = [RawResponse(500, b"err"), RawResponse(200, ok_body())]
    tr = MockTransport(script)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        try:
            g.run_merged(1, symbols, td, make_adapter(tr, traces), g.TokenBucket(clock), clock, wall_fn)
            check("500 halts run via FetchHalt", False)
        except FetchHalt as e:
            done, events, _, circuit = g.Manifest(td / "manifest.jsonl").load()
            check("500 FetchHalt停跑: done=1 故障只未入done 无circuit 本run恰1请求不重试",
                  e.kind == "http_500" and len(done) == 1 and symbols[1] not in done
                  and circuit is None and tr.calls[symbols[1]] == 1
                  and traces[-1]["error_kind"] == "http_500")
        except AssertionError:
            check("500 FetchHalt停跑 (不得是5715 assert崩溃)", False)
        # 锁已释放: 新run人工续跑可入, 完成且每只success恰1
        stats = g.run_merged(2, symbols, td, make_adapter(tr, traces), g.TokenBucket(clock), clock, wall_fn)
        done, events, _, _ = g.Manifest(td / "manifest.jsonl").load()
        succ = [e for e in events if e["event"] == "success"]
        check("人工续跑完成5只 success恰1次/只 trace全程可数",
              len(done) == 5 and len(succ) == 5 and stats["requested"] == 4
              and [x["outcome"] for x in traces].count("halt") == 1
              and [x["outcome"] for x in traces].count("success") == 5)

    socket.socket = orig_socket
    n_pass = sum(1 for _, ok, _ in checks if ok)
    print(f"== checks {n_pass}/{len(checks)} PASS ==")
    print("结论: 适配层接口/非403-429处置/留痕字段副本mock干跑全过; 只副本不真抓不全量不回填; "
          "未核实: 真实端点/参数/编码/返回形态/字段映射/单位/限流阈值/Retry-After形态/超时取值; "
          "真抓仍NO-GO (真实transport+parser未验); formal_pass=0")
    assert n_pass == len(checks), [c for c in checks if not c[1]]

if __name__ == "__main__":
    main()
