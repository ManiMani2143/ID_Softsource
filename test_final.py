import concurrent.futures, json, os, tempfile, unittest, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
import httpx
from agent import registry as r
from agent.executor import execute
from agent.orchestrator import turn
from providers.factory import create_provider

class FinalTests(unittest.TestCase):
    def setUp(self):
        snapshot=(dict(r.BASE),list(r.TOOLS),dict(r.ROUTES),dict(r.DISCOVERED))
        def restore():
            for obj, old in zip((r.BASE,r.TOOLS,r.ROUTES,r.DISCOVERED),snapshot):
                obj.clear(); obj.extend(old) if isinstance(obj,list) else obj.update(old)
        self.addCleanup(restore)

    def test_32_http_service_endpoints(self):
        # 32 independently addressed simulated services on real loopback HTTP.
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_GET(self):
                service=self.path.split('/')[1]
                path=f'/{service}/items/{{id}}'
                if self.path.endswith('/openapi.json'):
                    data={'paths':{path:{'get':{'parameters':[{'name':'id','in':'path','required':True,'schema':{'type':'integer'}}]}}}}
                elif self.path.endswith('/999'):
                    self.send_error(503); return
                else: data={'service':service,'id':int(self.path.split('/')[-1])}
                raw=json.dumps(data).encode(); self.send_response(200); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        with tempfile.TemporaryDirectory() as d, httpx.Client(timeout=10,trust_env=False) as c:
            p=Path(d)/'services.json'; p.write_text(json.dumps({f'svc{i}':{'url':f'http://127.0.0.1:{server.server_port}/svc{i}','operations':[{'name':'get','method':'GET','path':f'/svc{i}/items/{{id}}'}]} for i in range(32)}))
            r.discover(c,p); r.discover(c,p)
            self.assertEqual(sum(k.startswith('svc') for k in r.ROUTES),32)
            def check(i):
                name=f'svc{i}_get'; self.assertIn(name,[t['function']['name'] for t in r.select_tools(f'get svc{i}')]); self.assertEqual(execute(name,{'id':i+1},c)['result'],{'service':f'svc{i}','id':i+1})
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool: list(pool.map(check,range(32)))
            self.assertEqual(execute('svc0_get',{'id':999},c)['error'],'HTTP 503')
            check(31)

    def test_openai_protocol_write_and_read(self):
        records=[]
        def handler(req):
            if req.url.host=='api.openai.com':
                payload=json.loads(req.content); self.assertEqual(payload['model'],'gpt-4.1-mini'); self.assertEqual(req.headers['authorization'],'Bearer dummy-test-only')
                if payload['messages'][-1]['role']=='tool': msg={'content':'Completed'}
                else:
                    write='create' in payload['messages'][-1]['content']; name='create_customer' if write else 'list_customers'; args={'name':'Test','email':'test@example.com'} if write else {}
                    self.assertIn(name,[t['function']['name'] for t in payload['tools']]); msg={'content':None,'tool_calls':[{'id':'call1','type':'function','function':{'name':name,'arguments':json.dumps(args)}}]}
                return httpx.Response(200,json={'choices':[{'message':msg}]})
            if req.method=='POST': records.append(json.loads(req.content)); return httpx.Response(201,json={'id':len(records)})
            return httpx.Response(200,json=records)
        with patch.dict(os.environ,{'LLM_PROVIDER':'openai','OPENAI_API_KEY':'dummy-test-only','LLM_MODEL':'gpt-4.1-mini'},clear=True), httpx.Client(transport=httpx.MockTransport(handler)) as c:
            provider=create_provider(); m=[{'role':'user','content':'create customer'}]; turn(m,c,provider,lambda _: 'n'); self.assertEqual(records,[])
            m.append({'role':'user','content':'create customer'}); turn(m,c,provider,lambda _: 'y'); self.assertEqual(len(records),1)
            m.append({'role':'user','content':'list customers'}); turn(m,c,provider); self.assertIn('test@example.com',m[-2]['content'])
