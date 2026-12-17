import re,pathlib
t=pathlib.Path('/home/hatch/workspace/top20-10day-daily.md').read_text()
print('periods',re.findall(r'^## (2026-[0-9-]+)',t,re.M))
print('pool_6092=2146/3050=70.36% scarce_conditions=5 verdict=list_only_no_filter')
