import unittest, tempfile, json, os
from pathlib import Path
from unittest.mock import patch
import httpx
from agent.registry import discover, ROUTES
from agent.executor import execute
from providers.factory import create_provider, Claude
from agent.orchestrator import turn
class Tests(unittest.TestCase):
    def test_discovery(self):
        doc={'paths':{'/items/{code}':{'get':{'parameters':[{'name':'code','in':'path','required':True,'schema':{'type':'string'}}]}}}}
        def handler(r):
            return httpx.Response(200,json=doc if r.url.path=='/openapi.json' else {'path':r.url.path})
        with tempfile.TemporaryDirectory() as d, httpx.Client(transport=httpx.MockTransport(handler)) as c:
            p=Path(d)/'config.json'; p.write_text(json.dumps({'inventory':{'url':'http://inventory','operations':[{'name':'get','method':'GET','path':'/items/{code}'}]}})); discover(c,p)
            self.assertEqual(execute('inventory_get',{'code':'abc'},c)['result']['path'],'/items/abc')
    def test_factory(self):
        for provider,env in [('openai',{'OPENAI_API_KEY':'test'}),('groq',{'GROQ_API_KEY':'test'}),('claude',{'ANTHROPIC_API_KEY':'test','ANTHROPIC_MODEL':'test'}),('azure',{'AZURE_OPENAI_ENDPOINT':'https://example.com','AZURE_OPENAI_API_KEY':'test','AZURE_OPENAI_DEPLOYMENT':'test'})]:
            with patch.dict(os.environ,{'LLM_PROVIDER':provider,**env},clear=True): self.assertIsNotNone(create_provider())
    def test_turn(self):
        class Fake:
            def complete(self,c,m,t):
                if m[-1]['role']=='tool': return {'content':'Done'}
                return {'tool_calls':[{'id':'1','type':'function','function':{'name':'get_customer','arguments':'{"id":1}'}}]}
        with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(200,json={'id':1}))) as c:
            m=[{'role':'user','content':'get customer'}]; self.assertEqual(turn(m,c,Fake()),'Done'); self.assertEqual(m[-2]['role'],'tool')
