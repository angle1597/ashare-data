import json,sys
r=json.load(open('panic_pick.json'))
def f(x): return '  nan' if x is None else f'{x*100:+.2f}'
for th in (30,50,80):
  for entry in ('open','close'):
    for h in (3,5,10,20):
      print(f'\n### 阈值{th} {entry} 持{h}日')
      for k,v in r.items():
        if v['th']==th and v['entry']==entry and v['h']==h:
          print(f"{v['g'][:22]:24s} 天{v['days']:3d} 只{v['avgn']:6.0f} 日均{f(v['daymean'])} 中{f(v['daymed'])} 日胜{v['daywin']*100:3.0f}% 个股中{f(v['stkmed'])} 超额{f(v['exmean'])} 超胜{v['exwin']*100:3.0f}% 首日{f(v['epmean'])} 21-23 {f(v['h1'])} 24-26 {f(v['h2'])} 年:"+' '.join(f"{y[2:]}{x*100:+.1f}" for y,x in v['yr'].items()))
