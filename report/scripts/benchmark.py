"""Measure a small sequence of local requests without persisting credentials."""
from pathlib import Path
import statistics,datetime,json,time,urllib.request
origin='http://127.0.0.1:5174'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def read(route,headers=None,method='GET'):
    req=urllib.request.Request(origin+route,headers=headers or {},method=method)
    with opener.open(req,timeout=10) as response:
        assert response.status==200
        return json.load(response)
session=read('/demo/session',{'X-Atlas-Demo':'1','Origin':origin},'POST')
assert session['session']['sellerName']=='Atlas · Simulation'
today=datetime.datetime.now(datetime.UTC).date()
day=today-datetime.timedelta(days=1)
headers={'Authorization':'Bearer '+session['token']}
data={}
for key,route in [('Readiness','/health/ready'),('Campaign list','/api/v1/campaigns'),('Daily summary',f'/api/v1/analytics/campaigns/11111111-0000-4000-8000-000000000004?date_start={day}&date_end={today}')]:
    def run():
        start=time.perf_counter_ns()
        result=read(route,headers if key!='Readiness' else {})
        assert result
        return round((time.perf_counter_ns()-start)/1e6,3)
    run()
    ms=[run() for _ in range(20)]
    data[key]=dict(samples_ms=ms,median_ms=statistics.median(ms),p95_ms=sorted(ms)[18],max_ms=max(ms))
    print(key,statistics.median(ms),sorted(ms)[18],max(ms))
(Path(__file__).resolve().parents[1]/'evidence/benchmark-results.json').write_text(json.dumps(data,indent=2))
