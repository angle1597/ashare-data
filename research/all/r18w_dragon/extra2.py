import numpy as np
s=np.load('sentiment.npz',allow_pickle=True); days=s['days']; nDN=s['nDN']
import importlib.util
exec(open('extra.py').read().split("R5, ok5, mk5")[0])
mk5=FW[('open',5)][2]; mkc=FW[('close',5)][2]
dd=np.arange(T)>=start
for th in (30,50,80):
  m=dd&(nDN>=th)&np.isfinite(mk5)
  yrs=np.array([x[:4] for x in days[m]])
  # episodes: separate by >5 days
  idx=np.nonzero(m)[0]; ep=1+int((np.diff(idx)>5).sum()) if len(idx) else 0
  print(f'跌停≥{th}: 天数{m.sum()} 独立段{ep} 开盘买持5日均{mk5[m].mean():+.2%} 收盘买{np.nanmean(mkc[m]):+.2%}', {y:(int((yrs==y).sum()),round(float(mk5[m][yrs==y].mean())*100,2)) for y in sorted(set(yrs))})
