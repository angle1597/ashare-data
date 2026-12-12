#!/usr/bin/env python3
"""1389 HF扩批决策核算: 首批10只实测外推929只. 只读本地1385/1349, 不下载."""
import csv, re, statistics
from pathlib import Path
BASE = Path.home()/"workspace/goals/goal-4/hidden_files"
TICK = BASE/"helper-0657-1213/1385_hf-stream-execute/ticket_register.csv"
OUT1385 = BASE/"helper-0657-1213/1385_hf-stream-execute/output.txt"
MANI = BASE/"helper-0557-1213/1349_hf-minute-manifest/manifest_stocks_with_hf_size.csv"

tick = list(csv.DictReader(open(TICK)))
mani = list(csv.DictReader(open(MANI)))
done_codes = {r["code"] for r in tick}
# 首批实测
n1 = len(tick)
bytes1 = sum(int(r["got_bytes"]) for r in tick)
dl1 = sum(float(r["download_sec"]) for r in tick)
dec1 = sum(float(r["decode_sec"]) for r in tick)
ret1 = sum(int(r["retained_bytes"]) for r in tick)
rows1 = sum(int(r["kept_rows"]) for r in tick)
sd1 = sum(int(r["found_dates"]) for r in tick)
src_rows = sum(int(x) for x in re.findall(r"src_rows=(\d+)", OUT1385.read_text()))
assert (n1, bytes1, sd1, rows1, ret1) == (10, 82622374, 116, 27956, 470788), (n1, bytes1, sd1, rows1, ret1)
assert abs(dl1-42.55) < 1e-9 and abs(dec1-49.83) < 1e-9, (dl1, dec1)
# 全量清单 (1349)
N = len(mani); BYTES = sum(int(r["hf_file_bytes"]) for r in mani)
SD = sum(int(r["n_stockdays"]) for r in mani)
max_file = max(int(r["hf_file_bytes"]) for r in mani)
max_sd = max(int(r["n_stockdays"]) for r in mani)
assert (N, BYTES, SD) == (929, 7092854380, 11077), (N, BYTES, SD)
rem = [r for r in mani if r["code"] not in done_codes]
rem_bytes = sum(int(r["hf_file_bytes"]) for r in rem); rem_sd = sum(int(r["n_stockdays"]) for r in rem)
print(f"INPUT first n={n1} bytes={bytes1} dl_s={dl1:.2f} dec_s={dec1:.2f} tot_s={dl1+dec1:.2f} ret_B={ret1} rows={rows1} stockdays={sd1} bars_per_day={rows1/sd1:.0f} src_rows={src_rows}")
print(f"INPUT full929 n={N} bytes={BYTES} GB={BYTES/1e9:.6f} stockdays={SD} mean_file_MB={BYTES/N/1e6:.4f} median_file_MB={statistics.median(int(r['hf_file_bytes']) for r in mani)/1e6:.4f} max_file_B={max_file} max_stockdays={max_sd} sd_per_stock={SD/N:.2f}")
print(f"INPUT remain n={len(rem)} bytes={rem_bytes} GB={rem_bytes/1e9:.6f} stockdays={rem_sd} (929-10 done)")
# 速率
dl_rate = bytes1/dl1; dec_rate = bytes1/dec1
print(f"RATE dl_Bps={dl_rate:.0f} dl_MB_s={dl_rate/1e6:.4f} dec_srcMB_s={dec_rate/1e6:.4f} dec_srcrows_s={src_rows/dec1:.0f} per_stock_dl_s={dl1/n1:.3f} dec_s={dec1/n1:.3f} tot_s={(dl1+dec1)/n1:.3f} first_mean_file_MB={bytes1/n1/1e6:.4f} vs_full_mean_MB={BYTES/N/1e6:.4f} ratio={(bytes1/n1)/(BYTES/N):.4f}")
print(f"RETAIN B_per_row={ret1/rows1:.4f} B_per_stockday={ret1/sd1:.1f} ret_ratio={ret1/bytes1:.6f} ({ret1/bytes1*100:.3f}%) amplification={bytes1/ret1:.1f}x")
def extrap(label, n, b):
    dl_b, dec_b = b/dl_rate, b/dec_rate
    dl_c, dec_c = dl1/n1*n, dec1/n1*n
    print(f"EXTRAP {label} n={n} bytes={b} | byte-method dl_s={dl_b:.1f}({dl_b/60:.1f}min) dec_s={dec_b:.1f}({dec_b/60:.1f}min) tot_s={dl_b+dec_b:.1f}({(dl_b+dec_b)/60:.1f}min,{(dl_b+dec_b)/3600:.2f}h) | count-method dl_s={dl_c:.1f}({dl_c/60:.1f}min) dec_s={dec_c:.1f}({dec_c/60:.1f}min) tot_s={dl_c+dec_c:.1f}({(dl_c+dec_c)/60:.1f}min,{(dl_c+dec_c)/3600:.2f}h) | interval_tot_min=[{(dl_b+dec_b)/60:.1f},{(dl_c+dec_c)/60:.1f}]")
    return dl_b+dec_b, dl_c+dec_c
extrap("full929", N, BYTES); extrap("remain919", len(rem), rem_bytes)
for f in (1.0, 0.5, 0.25):
    t = rem_bytes/dl_rate/f + rem_bytes/dec_rate  # 只下载限速, 解码不变
    t2 = (rem_bytes/dl_rate + rem_bytes/dec_rate)/f  # 两者同降(保守)
    print(f"SENS remain dl_rate_x{f}: dl_only_slow_tot_min={t/60:.1f} both_slow_tot_min={t2/60:.1f}")
# 留存总量: 按股日*241行*B/行 (主口径) 与按下载字节比 (对照, 因股日/文件大小相关性弱仅参考)
rows_full = SD*241; ret_full = rows_full*ret1/rows1
rows_rem = rem_sd*241; ret_rem = rows_rem*ret1/rows1
print(f"RETAIN_FULL rows={rows_full} ret_B={ret_full:.0f} ret_MB={ret_full/1e6:.2f} | remain rows={rows_rem} ret_B={ret_rem:.0f} ret_MB={ret_rem/1e6:.2f} | byte-ratio对照 full_MB={BYTES*ret1/bytes1/1e6:.2f} (不可靠:留存由股日决定非文件大小)")
print(f"RETAIN per_stock_avg_MB={ret_full/N/1e6:.4f} max_stock_est_B={max_sd*241*ret1/rows1:.0f} ({max_sd}股日) cap1385_MB=1.8987/116股日 cap_B_per_stockday~{1.8987e6/116:.0f} = {1.8987e6/116/(ret1/sd1):.2f}x实测")
# 磁盘峰值
peak = ret_full + max_file + max_sd*241*ret1/rows1
print(f"DISK serial_delete_source peak_B~{peak:.0f} peak_MB~{peak/1e6:.2f} (=留存累计{ret_full/1e6:.2f}+最大源文件{max_file/1e6:.2f}+最大单票留存暂存{max_sd*241*ret1/rows1/1e6:.2f}) | 若整批100只源不删~{rem_bytes/len(rem)*100/1e6:.0f}MB/批 | 若929源全留={BYTES/1e9:.3f}GB")
# 40MB上限
print(f"CAP40 retained_full_MB={ret_full/1e6:.2f} shards40MB_merged={-(-int(ret_full)//40000000)} stocks_per_40MB~{40000000/(ret_full/N):.0f} max_source_MB={max_file/1e6:.2f}<40 max_stock_retained_MB={max_sd*241*ret1/rows1/1e6:.2f}<<40 batch100_retained_MB~{ret_rem/len(rem)*100/1e6:.2f} batch100_source_MB~{rem_bytes/len(rem)*100/1e6:.0f}>>40(源绝不打包推送)")
# 批次划分: 余919按清单序每批100
print("BATCHES remain919 manifest-order chunk100 byte-method-est:")
cum_b = cum_t = 0
for i in range(0, len(rem), 100):
    ch = rem[i:i+100]; b = sum(int(r["hf_file_bytes"]) for r in ch); sd = sum(int(r["n_stockdays"]) for r in ch)
    t = b/dl_rate + b/dec_rate; cum_b += b; cum_t += t
    print(f" B{i//100+1:02d} n={len(ch)} codes={ch[0]['code']}..{ch[-1]['code']} bytes={b} MB={b/1e6:.1f} stockdays={sd} est_dl_min={b/dl_rate/60:.1f} est_dec_min={b/dec_rate/60:.1f} est_tot_min={t/60:.1f} est_retained_MB={sd*241*ret1/rows1/1e6:.2f} cum_bytes_MB={cum_b/1e6:.1f} cum_tot_min={cum_t/60:.1f}")
# 熔断线 (由实测速率派生)
print(f"CIRCUIT dl_rate_full_MB_s={dl_rate/1e6:.3f} warn50pct={dl_rate/2/1e6:.3f} stop25pct={dl_rate/4/1e6:.3f} single_ticket_timeout_example_maxfile_s={max_file/dl_rate:.1f} x3={3*max_file/dl_rate:.1f}")
print("CIRCUIT rules: 403/429/非200=整批立即停+余票not_attempted+不重试(承1385); 滚动10票dl速率<0.97MB/s(实测50%)暂停核查,<0.49MB/s(25%)停批; 单票实收字节!=清单字节=该票FAIL+整批停核(首批10/10逐字节等); 单票下载>3x(字节/1.94MB/s)超时停; 留存B/行>33.7(2x实测16.84)WARN核查, >~67(4x,约1385硬上限比)停批; 股日缺失>0或根数∉[200,241]停批; 磁盘可用<1GB停(峰值仅~60MB,留足批源误删余量)")
print("NOTE 线性外推未核实: 首批仅10只/82.6MB, HF限速阈值未知(10票全200未触发), 长时速率衰减/并发收益均未核实; 串行并发=1承1385")
print("DONE1389 trials=1 no_download no_push")
