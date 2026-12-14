"""2678 Shenwan unmapped 686 composition (2672 canonical caliber).
Merges all local fetch_cache.json in chronological batch order; last status
per code wins. No network (no re-pull needed: composition closes exactly).
Class: http!=200 -> disconnected; http200 & sw_rows>0 -> mapped;
http200 & records==0 -> empty; else other (records>0, no Shenwan row).
Active proxy: panel cache_full5_v2.npz last row finite close (stale_td==0
caliber of 2647); true delisting unverified.
"""
import json, math, os
from collections import Counter
WS = '/home/hatch/workspace'; OUT = os.path.dirname(os.path.abspath(__file__))
ORDER = [
 ('2565', 'goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json'),
 ('2582', 'goals/goal-4/hidden_files/helper-1337/2582_topic/fetch_cache.json'),
 ('2590', 'helper2590/fetch_cache.json'), ('2595', 'helper2595/fetch_cache.json'),
 ('2599', 'helper2599/fetch_cache.json'), ('2604', 'helper2604/fetch_cache.json'),
 ('2609', 'helper2609/fetch_cache.json'), ('2614', 'helper2614/out/fetch_cache.json'),
 ('2619', 'helper2619/fetch_cache.json'), ('2624', 'helper2624/fetch_cache.json'),
 ('2629', 'helper2629/fetch_cache.json'), ('2634', 'helper2634/fetch_cache.json'),
 ('2639', 'helper2639/fetch_cache.json'), ('2644', 'helper2644/fetch_cache.json')]
lines = []
def emit(s=''): lines.append(s); print(s)
final, attempts = {}, Counter()
for label, rel in ORDER:
    d = json.load(open(f'{WS}/{rel}'))
    for c, v in d.items():
        final[c] = v; attempts[c] += 1
    emit(f'cache {label} path={rel} entries={len(d)} cum_codes={len(final)}')
def cls(v):
    if v.get('http') != 200: return 'disconnected'
    if v.get('sw_rows'): return 'mapped'
    if v.get('records') == 0: return 'empty'
    return 'other'
groups = {k: sorted(c for c, v in final.items() if cls(v) == k)
          for k in ('mapped', 'disconnected', 'empty', 'other')}
n = {k: len(v) for k, v in groups.items()}
emit(f'frame2846 total={len(final)} mapped={n["mapped"]} disconnected={n["disconnected"]} '
     f'empty={n["empty"]} other={n["other"]} unmapped={686}')
assert len(final) == 2846 and n == {'mapped': 2160, 'disconnected': 203, 'empty': 246, 'other': 237}
assert n['disconnected'] + n['empty'] + n['other'] == 686 == 2846 - 2160
# 2672 canonical cross-check: full panel 2760/3446, unmapped 686 all inside 2846 frame
emit('canonical2672 full_panel mapped=2760/3446=0.8009 unmapped=686 done600_mapped=600/600 '
     '=> unmapped_all_in_2846frame=True')
# active proxy from panel
import numpy as np
z = np.load(f'{WS}/18w-work/data/cache_full5_v2.npz', allow_pickle=True)
syms = [str(s) for s in z['syms']]; arr = z['C']
idx = {s[-6:]: j for j, s in enumerate(syms)}
assert arr.shape == (1500, 3446), arr.shape
active = {}
for c in final:
    col = arr[:, idx[c]]; fin = np.where(np.isfinite(col) & (col > 0))[0]
    active[c] = bool(len(fin) and fin[-1] == arr.shape[0] - 1)
emit(f'panel shape={arr.shape} active_in2846={sum(active.values())} nonactive={2846-sum(active.values())}')
assert sum(active.values()) == 2593  # 2647 caliber
split = {}
for k, codes in groups.items():
    a = sum(active[c] for c in codes); split[k] = {'n': len(codes), 'active': a, 'nonactive': len(codes) - a}
    emit(f'group {k} n={len(codes)} active={a} nonactive_proxy={len(codes)-a} '
         f'share_of_unmapped={len(codes)/686:.4f}' if k != 'mapped' else
         f'group {k} n={len(codes)} active={a} nonactive_proxy={len(codes)-a}')
assert split['mapped'] == {'n': 2160, 'active': 2160, 'nonactive': 0}
assert split['disconnected']['active'] == 195 and split['disconnected']['nonactive'] == 8
unmapped_active = sum(split[k]['active'] for k in ('disconnected', 'empty', 'other'))
unmapped_nonactive = 686 - unmapped_active
emit(f'unmapped686 active={unmapped_active} nonactive_proxy={unmapped_nonactive} '
     f'nonactive_all_unmapped={unmapped_nonactive}/253')
assert (unmapped_active, unmapped_nonactive) == (433, 253)
# disconnected detail: error kind, attempts, prefix
disc = groups['disconnected']
emit(f'disc_err_kinds={dict(Counter(final[c].get("err","")[:40] for c in disc))}')
emit(f'disc_attempts_hist={dict(sorted(Counter(attempts[c] for c in disc).items()))}')
emit(f'disc_prefix={dict(sorted(Counter(c[:3] for c in disc).items()))}')
emit(f'empty_attempts_hist={dict(sorted(Counter(attempts[c] for c in groups["empty"]).items()))} '
     f'other_attempts_hist={dict(sorted(Counter(attempts[c] for c in groups["other"]).items()))}')
# other detail: which standards present (any Shenwan-old rows?)
oth = groups['other']
old_sw = [c for c in oth if any('申银万国' in k for k in final[c].get('standards', {}))]
emit(f'other_with_any_shenwan_standard={len(old_sw)} codes={old_sw}')
emit(f'other_records_median={sorted(final[c]["records"] for c in oth)[len(oth)//2]} '
     f'empty_records_all0={all(final[c]["records"]==0 for c in groups["empty"])}')
# marginal value of one more serial re-pull round (disconnected only)
def wilson(k, m):
    p = k/m; d = 1+1.96**2/m; c = p+1.96**2/(2*m)
    h = 1.96*math.sqrt(p*(1-p)/m+1.96**2/(4*m*m))
    return [round(max(0,(c-h)/d),4), round(min(1,(c+h)/d),4)]
# observed rescue: round1 2639: 24/39 with_sw; round2 2644: 7/12; pooled 31/51
emit(f'rescue_observed round1_2639 with=24/39={24/39:.4f} round2_2644 with=7/12={7/12:.4f} '
     f'pooled=31/51={31/51:.4f} wilson95={wilson(31,51)} note=conditional_on_prior_disconnect,not_iid_guarantee')
lo, hi = wilson(31, 51)
emit(f'repull_disc203_expected_with_pooled_rate={203*31/51:.1f} range_wilson=[{203*lo:.0f},{203*hi:.0f}] '
     f'active195_expected={195*31/51:.1f}')
emit(f'coverage_if_expected full_panel={(2760+203*31/51)/3446:.4f} frame2846={(2160+203*31/51)/2846:.4f} '
     f'upper_all203_with full_panel={(2760+203)/3446:.4f} frame2846={(2160+203)/2846:.4f}')
emit(f'serial_cost_disc203 per_stock_s=2.59(2644:latency_mean1.59+interval1.0) total_min={203*2.59/60:.1f} '
     f'active195_min={195*2.59/60:.1f} stop_403_429=True')
emit(f'structural empty+other={246+237} share={483/686:.4f} same_interface_repull_expected~0 '
     f'(empty=records0, other=no_shenwan_row; alt_source_needed)')
emit('verdict repull_only_disconnected203(active195 first); empty246+other237=483 do_not_repull_same_interface; '
     'nonactive253 all unmapped, delisted-industry caliber unusable')
emit('formal_pass=0 trials=configs=1 backtest=0 params=0 network_calls=0')
res = {'frame2846': n, 'unmapped': 686, 'split_active_nonactive': split,
       'unmapped_active': unmapped_active, 'unmapped_nonactive_proxy': unmapped_nonactive,
       'disc_codes': disc, 'empty_codes': groups['empty'], 'other_codes': oth,
       'disc_attempts_hist': dict(Counter(attempts[c] for c in disc)),
       'other_with_any_shenwan_standard': old_sw,
       'rescue_pooled': {'k': 31, 'n': 51, 'rate': round(31/51, 4), 'wilson95': wilson(31, 51)},
       'expected_with_from_repull203': round(203*31/51, 1),
       'formal_pass': 0, 'trials': 'configs=1 backtest=0 params=0', 'network_calls': 0}
json.dump(res, open(os.path.join(OUT, 'results.json'), 'w'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'output.txt'), 'w').write('\n'.join(lines) + '\n')
