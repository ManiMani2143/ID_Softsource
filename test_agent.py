import unittest
import httpx
from agent_cli import execute
class AgentTests(unittest.TestCase):
    def test_order(self):
        def handler(r):
            if r.url.path=='/customers/1': return httpx.Response(200,json={'is_active':True,'address':'A'})
            if r.url.path=='/products/2': return httpx.Response(200,json={'name':'Keyboard','price':10,'stock_quantity':3,'is_available':True})
            if r.url.path=='/orders/':
                import json
                data=json.loads(r.content); self.assertEqual(data['items'][0]['unit_price'],10); return httpx.Response(201,json={'id':9})
            return httpx.Response(404)
        with httpx.Client(transport=httpx.MockTransport(handler)) as c:
            args={'customer_id':1,'items':[{'product_id':2,'quantity':2}]}
            self.assertEqual(execute('create_order',args,c,lambda _: 'y')['result']['id'],9)
            self.assertIn('error',execute('create_order',args,c,lambda _: 'n'))
            args['items'][0]['quantity']=4
            self.assertIn('Insufficient stock',execute('create_order',args,c)['error'])
    def test_validation(self):
        with httpx.Client() as c: self.assertIn('error',execute('get_customer',{'id':-1},c))
if __name__=='__main__': unittest.main()
