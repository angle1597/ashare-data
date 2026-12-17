#!/usr/bin/env python3
"""5690 腾讯两批20只合并限流证据汇总：5680+5685 只读合并，不真抓。

读 5680_task/5685_task 的 manifest.jsonl/results.jsonl/checkpoint_latest.json/output.txt，
合并单只耗时分布/分位、逐 host HTTP 耗时、403/429 零命中统计边界、全量串行估时，
并按证据定版全量分批参数（批大小/并发/熔断）。只定版：不全量、不回填、不解冻、
不入账、不下单。真实限流阈值未核实（两批均未触发 403/429）。
formal_pass=0。
"""
import hashlib
import json
import math
import re
import statistics
from pathlib import Path

BASE = Path.home() / "workspace/goals/goal-4/hidden_files/helper-0727-1217"
TASKS = ["5680_task", "5685_task"]
UNIVERSE = 3192          # 2026-12-08 主板宇宙（5680/5685 报告口径）
SLEEP_S = 1.2            # 两批实跑的只间间隔（elapsed_s 不含此间隔）
# ---- 定版参数（运营守卫值，非已核实的源站限流阈值）----
BATCH = 50               # 只/批：约20分钟一批，批间人工/自动复核点
CONCURRENCY = 1          # 串行定版；>1 未核实，须另立并发阶梯门实测后才可改
TOKEN_RATE, TOKEN_CAP = 0.2, 1   # 全局令牌桶：符号启动 1次/5s、容量1（沿5675/5680/5685）
BATCH_COOLDOWN_S = 120   # 批间冷却（定版运营值，未核实为源站要求）
CONSEC_STOP = 3          # 连续同类 timeout/empty/error 停批（沿守卫）
LATENCY_PAUSE_MULT = 1.5  # 批均值 > 合并均值×1.5 暂停复核（劣化哨兵，运营值）


def q(sorted_xs, p):
    """线性插值分位（p in [0,1]）。"""
    if len(sorted_xs) == 1:
        return sorted_xs[0]
    h = (len(sorted_xs) - 1) * p
    lo = math.floor(h)
    return sorted_xs[lo] + (sorted_xs[min(lo + 1, len(sorted_xs) - 1)] - sorted_xs[lo]) * (h - lo)


def stats(xs):
    s = sorted(xs)
    m = statistics.mean(s)
    sd = statistics.stdev(s) if len(s) > 1 else 0.0
    return dict(n=len(s), mean=m, median=statistics.median(s), stdev=sd,
                cv=sd / m if m else 0.0, min=s[0], max=s[-1], range=s[-1] - s[0],
                p10=q(s, .10), p25=q(s, .25), p75=q(s, .75),
                p90=q(s, .90), p95=q(s, .95), sum=sum(s))


def fmt(tag, st):
    print(f"{tag} n={st['n']} mean={st['mean']:.2f} median={st['median']:.2f} "
          f"stdev={st['stdev']:.2f} cv={st['cv']:.4f} min={st['min']:.2f} "
          f"p10={st['p10']:.2f} p25={st['p25']:.2f} p75={st['p75']:.2f} "
          f"p90={st['p90']:.2f} p95={st['p95']:.2f} max={st['max']:.2f} "
          f"range={st['range']:.2f} sum={st['sum']:.2f}")


def main():
    per_batch, all_elapsed, symbols = {}, [], []
    http_by_host, http_codes = {}, []
    gap_amount = gap_turnover = 0
    checks = []
    for t in TASKS:
        d = BASE / t
        man = [json.loads(x) for x in (d / "manifest.jsonl").read_text().splitlines() if x.strip()]
        res = [json.loads(x) for x in (d / "results.jsonl").read_text().splitlines() if x.strip()]
        ck = json.loads((d / "checkpoint_latest.json").read_text())
        out = (d / "output.txt").read_text(errors="ignore")
        el = [r["elapsed_s"] for r in man if r["status"] == "ok"]
        per_batch[t] = stats(el)
        all_elapsed += el
        symbols += [r["symbol"] for r in man]
        gap_amount += sum(r["gap_amount_nonnull"] for r in res)
        gap_turnover += sum(r["gap_turnover_nonnull"] for r in res)
        for r in man:
            http_codes += r["http_codes"]
        for host, code, es in re.findall(
                r"http#\d+ host=(\S+) status=(\d+) elapsed_s=([\d.]+)", out):
            http_by_host.setdefault(host, []).append(float(es))
            assert int(code) == 200, (t, host, code)
        man_sha = hashlib.sha256((d / "manifest.jsonl").read_bytes()).hexdigest()
        ok = (len(man) == 10 and len(res) == 10 and ck["status"] == "COMPLETE"
              and ck["manifest_rows"] == 10 and ck["ok_unique"] == 10
              and ck["result_rows"] == 10 and ck["manifest_sha256"] == man_sha
              and ck["chain_head"] == man[-1]["row_hash"]
              and {r["symbol"] for r in man} == {r["symbol"] for r in res})
        checks.append(ok)
        print(f"batch {t} manifest={len(man)} results={len(res)} ckpt={ck['status']} "
              f"manifest_sha_match={ck['manifest_sha256'] == man_sha} consistent={ok}")
        fmt(f"timing_{t}_s", per_batch[t])

    merged = stats(all_elapsed)
    fmt("timing_merged20_s", merged)
    print(f"symbols n={len(symbols)} unique={len(set(symbols))} overlap={len(symbols)-len(set(symbols))}")
    print(f"gap amount_nonnull={gap_amount}/120 turnover_nonnull={gap_turnover}/120")
    n403 = http_codes.count(403); n429 = http_codes.count(429)
    print(f"http_total n={len(http_codes)} status_200={http_codes.count(200)} "
          f"status_403={n403} status_429={n429} status_non200={len(http_codes)-http_codes.count(200)}")
    for host in sorted(http_by_host):
        st = stats(http_by_host[host])
        fmt(f"http_elapsed_{host}_s", st)
        print(f"http_share {host} mean_share_of_symbol={st['mean']/merged['mean']:.4f}")
    # 零命中统计边界：0 次事件的单侧95%上界 = 1-0.05^(1/n)（不证明阈值/安全速率）
    for label, n in [("per_http", len(http_codes)), ("per_symbol", len(symbols))]:
        print(f"zero_hit_upper95 {label} 0/{n} upper={1-0.05**(1/n):.4f} "
              f"(rule_of_three={3/n:.4f})")
    a, b = per_batch["5680_task"], per_batch["5685_task"]
    print(f"batch_diff mean_5685_minus_5680_s={b['mean']-a['mean']:.2f} "
          f"pct={(b['mean']/a['mean']-1)*100:.2f}%")

    cycle = merged["mean"] + SLEEP_S
    print(f"cycle_s mean_elapsed_plus_sleep={cycle:.2f} sleep_s={SLEEP_S}")
    for label, n in [("full_universe", UNIVERSE),
                     ("remaining_after_merged20", UNIVERSE - 20)]:
        pure = n * merged["mean"]
        with_sleep = n * merged["mean"] + SLEEP_S * max(n - 1, 0)
        n_batches = math.ceil(n / BATCH)
        with_cd = with_sleep + BATCH_COOLDOWN_S * max(n_batches - 1, 0)
        p90_est = n * merged["p90"] + SLEEP_S * max(n - 1, 0)
        print(f"estimate {label} n={n} http_requests={2*n} batches_of_{BATCH}={n_batches} "
              f"pure_h={pure/3600:.2f} serial_with_sleep_h={with_sleep/3600:.2f} "
              f"with_batch_cooldown_h={with_cd/3600:.2f} p90_per_symbol_serial_h={p90_est/3600:.2f}")
    print(f"final_params batch_size={BATCH} concurrency={CONCURRENCY} "
          f"token_rate={TOKEN_RATE}/s token_cap={TOKEN_CAP} sleep_s={SLEEP_S} "
          f"batch_cooldown_s={BATCH_COOLDOWN_S} consec_same_error_stop={CONSEC_STOP} "
          f"latency_pause_batch_mean_gt_s={merged['mean']*LATENCY_PAUSE_MULT:.2f} "
          f"circuit_403_429=global_stop_no_retry_manual_review")
    print(f"checks={sum(checks)}/{len(checks)}")
    assert all(checks) and len(set(symbols)) == 20 and n403 == 0 and n429 == 0
    assert gap_amount == 120 and gap_turnover == 120 and len(http_codes) == 40
    print("done: merge-only evidence summary + parameter finalization, "
          "no fetch/full-run/backfill/unfreeze/order; rate_limit_threshold=unverified; formal_pass=0")


if __name__ == "__main__":
    main()
