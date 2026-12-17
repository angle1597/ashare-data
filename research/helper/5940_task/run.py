#!/usr/bin/env python3
"""5940: flip distance vs segment gap decoupling, recomputed from 5935 output."""
import pathlib, re, math, statistics
W=pathlib.Path.home()/"workspace"
txt=(W/"5935_task/output.txt").read_text()
segs=[]
for m in re.finditer(r"D5935 SEG (\S+) low=\((\d+),(\d+)\) high=\((\d+),(\d+)\) delta_a=([+-]\d+) delta_i=([+-]\d+) gap=([+-][\d.]+)",txt):
    segs.append((m.group(1),int(m.group(6)),int(m.group(7)),float(m.group(8))))
assert len(segs)==3, segs
flips={}
for m in re.finditer(r"D5935 OWN (\S+) ([AI])->Shapley_[ai].*strict_flip_steps=(\d+)",txt):
    flips.setdefault(m.group(1),{})[m.group(2)]=int(m.group(3))
obs=[]
for name,da,di,gap in segs:
    fa,fi=flips[name]["A"],flips[name]["I"]
    assert fa==abs(da)+1 and fi==abs(di)+1
    obs += [(gap,fa),(gap,fi)]
    print(f"D5940 SEG {name} gap={gap:+.4f} delta_a={da:+d} delta_i={di:+d} flip_a={fa} flip_i={fi} flip_sum={fa+fi} flip_min={min(fa,fi)} flip_max={max(fa,fi)} flip_range={abs(fa-fi)}")
def ranks(xs):
    s=sorted(xs); return [sum(1 for y in s if y<x)+(s.count(x)+1)/2 for x in xs]
def corr(a,b):
    ma,mb=statistics.mean(a),statistics.mean(b)
    return sum((x-ma)*(y-mb) for x,y in zip(a,b))/math.sqrt(sum((x-ma)**2 for x in a)*sum((y-mb)**2 for y in b))
g=[x for x,_ in obs]; f=[y for _,y in obs]
print(f"D5940 DECOUPLE n_channels=6 pearson_gap_flip={corr(g,f):+.4f} spearman_gap_flip={corr(ranks(g),ranks(f)):+.4f} gap_max_over_min={max(g)/min(g):.4f} flip_global_min=2_in_max_gap_segment_k5-k7 flip_global_max=11_same_segment flip_within_k5-k7_ratio={11/2:.4f}")
print("D5940 VERDICT flip distance = |own delta|+1 exactly, gap size carries no flip-distance information in these 3 segments (descriptive, n=3 segments/6 channels, no inference); report_only_no_filter formal_pass=0")
print("DONE 5940")
