import json,os,re,threading,time,urllib.request,urllib.error,uuid
from datetime import datetime,timezone
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import redis
from rq import Worker,Queue
from prometheus_client import CollectorRegistry,generate_latest,CONTENT_TYPE_LATEST
from prometheus_client.core import GaugeMetricFamily,CounterMetricFamily
from app.database import get_connection
from app.jobs import log_event
r=redis.Redis.from_url(os.environ['REDIS_URL'],socket_connect_timeout=2,socket_timeout=2)
state={'success':0,'config':0,'updated':0,'maintenance':0,'duration':0}
EDGE=os.environ.get('SYNTHETIC_BASE_URL','http://edge:8080')
def http(method,path,data=None,token=None,key=None):
 headers={'Content-Type':'application/json','User-Agent':'edxso-local-synthetic'}
 if token:headers['Authorization']='Bearer '+token
 if key:headers['Idempotency-Key']=key
 req=urllib.request.Request(EDGE+path,data=json.dumps(data).encode() if data is not None else None,headers=headers,method=method)
 try:
  with urllib.request.urlopen(req,timeout=10) as response:
   raw=response.read().decode();return response.status,json.loads(raw) if 'json' in response.headers.get('Content-Type','') else raw
 except urllib.error.HTTPError as response:
  return response.code,{}
def probe():
 password=Path('/run/secrets/synthetic_password').read_text().strip()
 username='synthetic_monitor'
 while True:
  start=time.monotonic()
  try:
   if r.exists('edxso:probe:paused'):
    state['maintenance']=1;time.sleep(5);continue
   state['maintenance']=0
   code,config=http('GET','/config.js')
   match=re.search(r'window\.DEMO_API_BASE\s*=\s*(.+);',config) if isinstance(config,str) else None
   valid=code==200 and match is not None and json.loads(match.group(1))==''
   state['config']=int(valid)
   if not valid:raise RuntimeError('Frontend API base is not the required same-origin relative configuration')
   credentials={'username':username,'password':password}
   code,session=http('POST','/api/auth/login',credentials)
   if code==401:
    http('POST','/api/auth/register',credentials)
    code,session=http('POST','/api/auth/login',credentials)
   if code!=200:raise RuntimeError('Synthetic login failed')
   token=session['access_token']
   code,user=http('GET','/api/auth/me',token=token)
   if code!=200 or user['username']!=username:raise RuntimeError('Synthetic identity check failed')
   # Fictional credits only; refill only the identity just authenticated above.
   with get_connection() as connection:
    connection.execute('UPDATE wallets SET balance=1000000 WHERE user_id=%s AND balance<1000',(user['user_id'],))
   code,job=http('POST','/api/generate',{'simulate_failure':False},token,str(uuid.uuid4()))
   if code!=202:raise RuntimeError('Synthetic submit failed')
   limit=time.monotonic()+85
   while time.monotonic()<limit:
    code,result=http('GET','/api/jobs/'+job['job_id'],token=token)
    if code!=200:raise RuntimeError('Synthetic status failed')
    if result['status']=='finished':break
    if result['status']=='failed':raise RuntimeError('Synthetic generation failed')
    time.sleep(3)
   else:raise RuntimeError('Synthetic job exceeded probe deadline')
   http('POST','/api/auth/logout',token=token)
   state['success']=1;state['duration']=time.monotonic()-start
  except Exception as error:
   state['success']=0
   log_event('synthetic_probe_failed',None,error_type=type(error).__name__)
  state['updated']=time.time()
  time.sleep(max(5,60-(time.monotonic()-start)))
class Collector:
 def collect(self):
  if os.environ.get('BROWSER_PROBE_MODE') == 'true':
   try:
    raw=r.get('edxso:browser_probe:state')
    if raw:state.update(json.loads(raw))
    else:state.update(success=0,config=0,updated=0,maintenance=0)
   except Exception:state.update(success=0,updated=0,maintenance=0)
  db_up=GaugeMetricFamily('edxso_database_up','Exporter database connectivity')
  try:
   with get_connection() as connection:
    counts=connection.execute('SELECT status,count(*) AS n FROM generation_jobs GROUP BY status').fetchall()
    oldest=connection.execute("SELECT COALESCE(EXTRACT(EPOCH FROM now()-min(created_at)),0) AS age FROM generation_jobs WHERE status='queued'").fetchone()['age']
   db_up.add_metric([],1)
   jobs=GaugeMetricFamily('edxso_jobs','Durable jobs by state',labels=['state'])
   completed=CounterMetricFamily('edxso_jobs_completed_total','Durable terminal job count',labels=['outcome'])
   values={row['status']:row['n'] for row in counts}
   for status in ['queued','running','finished','failed']:jobs.add_metric([status],values.get(status,0))
   completed.add_metric(['success'],values.get('finished',0));completed.add_metric(['failure'],values.get('failed',0))
   age=GaugeMetricFamily('edxso_oldest_queued_seconds','Oldest durable queued job age');age.add_metric([],float(oldest))
   yield jobs;yield completed;yield age
  except Exception:db_up.add_metric([],0)
  yield db_up
  redis_up=GaugeMetricFamily('edxso_redis_up','Redis connectivity')
  try:
   r.ping()
   queue=GaugeMetricFamily('edxso_queue_length','RQ waiting delivery count');queue.add_metric([],Queue('generations',connection=r).count);yield queue
   now=datetime.now(timezone.utc);workers=Worker.all(connection=r)
   alive=sum(1 for w in workers if w.last_heartbeat and (now-w.last_heartbeat).total_seconds()<450)
   worker=GaugeMetricFamily('edxso_workers_up','Workers with recent heartbeat');worker.add_metric([],alive);yield worker
   heartbeat=r.get('edxso:dispatcher:heartbeat')
   dispatch=GaugeMetricFamily('edxso_dispatcher_up','Recent dispatcher heartbeat');dispatch.add_metric([],int(bool(heartbeat) and time.time()-float(heartbeat)<30));yield dispatch
   redis_up.add_metric([],1)
  except Exception:redis_up.add_metric([],0)
  yield redis_up
  for name,value in [('edxso_frontend_journey_success',state['success']),('edxso_frontend_config_valid',state['config']),('edxso_synthetic_maintenance',state['maintenance']),('edxso_frontend_probe_age_seconds',time.time()-state['updated'] if state['updated'] else 600),('edxso_frontend_journey_seconds',state['duration'])]:
   metric=GaugeMetricFamily(name,name.replace('_',' '));metric.add_metric([],value);yield metric
registry=CollectorRegistry();registry.register(Collector())
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  if self.path!='/metrics':self.send_error(404);return
  data=generate_latest(registry);self.send_response(200);self.send_header('Content-Type',CONTENT_TYPE_LATEST);self.end_headers();self.wfile.write(data)
 def do_POST(self):
  if self.path!='/alerts':self.send_error(404);return
  length=int(self.headers.get('Content-Length','0'))
  if length>65536:self.send_error(413);return
  payload=json.loads(self.rfile.read(length))
  for alert in payload.get('alerts',[]):
   record={'event':'alert_notification','status':alert.get('status'),'alert':alert.get('labels',{}).get('alertname'),'time':datetime.now(timezone.utc).isoformat()}
   print(json.dumps(record),flush=True)
   try:r.lpush('edxso:alert_notifications',json.dumps(record));r.ltrim('edxso:alert_notifications',0,99)
   except redis.RedisError:pass
  self.send_response(204);self.end_headers()
if __name__=='__main__':
 if os.environ.get('BROWSER_PROBE_MODE') != 'true':threading.Thread(target=probe,daemon=True).start()
 ThreadingHTTPServer(('0.0.0.0',9101),Handler).serve_forever()
