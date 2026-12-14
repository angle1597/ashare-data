#!/usr/bin/env python3
"""2710 baostock single login retest per run: one attempt, 20s hard alarm, no retry.
Note: first run 2026-12-14 hung >40s, killed by external timeout, output lost to buffering;
this version flushes and self-limits. Total login attempts today=2, both failed/hung, no storm."""
import socket, sys, time, datetime, signal
sys.path.insert(0, "/tmp/bs_pkg")
socket.setdefaulttimeout(15)
def handler(sig, frm): raise TimeoutError("login_hard_timeout_20s")
signal.signal(signal.SIGALRM, handler)
p=lambda *a: print(*a, flush=True)
p(f"retest_time={datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
p("attempts_planned_this_run=1 hard_timeout_s=20 socket_timeout_s=15 retry=0")
p("prior_2687=login_reset error_code=10002007 attempts=3 tcp_10030_connectable")
p("prior_today_first_run=hung_gt40s_killed_exit124_output_lost_buffering")
p("blocked_2705=#1_amount_turnover_history #3_isST_semantics #7_cross_check")
t0=time.time(); signal.alarm(20)
try:
    import baostock as bs
    p("baostock_import=ok path=/tmp/bs_pkg")
    lg=bs.login(); signal.alarm(0)
    p(f"login_elapsed_s={time.time()-t0:.2f}"); p(f"login_error_code={lg.error_code}")
    p(f"login_error_msg={lg.error_msg}"); p(f"login_ok={str(lg.error_code)=='0'}")
    if str(lg.error_code)=="0": bs.logout(); p("logout_done=1")
    else: p("action=stop_no_retry")
except Exception as e:
    signal.alarm(0)
    p(f"login_elapsed_s={time.time()-t0:.2f}"); p(f"login_exception={type(e).__name__}: {e}")
    p("login_ok=False"); p("action=stop_no_retry")
p("trials=1 network_calls=1 formal_pass=0")
