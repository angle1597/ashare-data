import json,urllib.request,time
E=json.load(open('cache/etf/names.json')); E.pop('sh159766',None)
H={'User-Agent':'Mozilla/5.0','Referer':'https://finance.sina.com.cn'}
for s in E:
    for t in range(3):
        try:
            u=f"https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData?symbol={s}&scale=240&ma=no&datalen=2000"
            d=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=20).read()) or []
            break
        except Exception: d=[]; time.sleep(2)
    json.dump([{"d":x["day"],"o":float(x["open"]),"c":float(x["close"]),"v":float(x["volume"])} for x in d],open(f"cache/etf/{s}.json","w"))
    print(s,E[s],len(d),d[0]['day'] if d else None); time.sleep(0.4)
json.dump(E,open('cache/etf/names.json','w'),ensure_ascii=False)
