import json
res=json.load(open('results.json'))
for en,d in res.items():
  print('\n=====',en)
  print(f"{'规则':24s}  n   均值  中位  胜率 持有  日均bp 年化%  超额均 21-23均 24-26均 21-23中 24-26中 正年")
  for rn,s in sorted(d.items(),key=lambda kv:-kv[1]['daily_bp']):
    print(f"{rn:24s}{s['n']:6d} {s['mean']:+5.2f} {s['med']:+5.2f} {s['win']:4.0f} {s['hold']:4.1f} {s['daily_bp']:+6.1f} {s['ann']:+6.0f} {s['exmean']:+5.2f} {s['p1']:+6.2f} {s['p2']:+6.2f} {s['m1']:+6.2f} {s['m2']:+6.2f} {s['pos_years']}/{len(s['years'])}")
