import json
import httpx
from agent.registry import BASE, ROUTES, DISCOVERED
from urllib.parse import quote
def validate(value,schema):
    t=schema.get('type'); types={'object':dict,'array':list,'string':str,'integer':int,'number':(int,float),'boolean':bool}
    if not isinstance(value,types[t]) or (t in ('integer','number') and isinstance(value,bool)): raise ValueError('Invalid '+t)
    if 'enum' in schema and value not in schema['enum']: raise ValueError('Invalid choice')
    if 'minimum' in schema and value<schema['minimum'] or 'maximum' in schema and value>schema['maximum']: raise ValueError('Value out of range')
    if t=='array':
        if len(value)<schema.get('minItems',0): raise ValueError('Empty items')
        for item in value: validate(item,schema['items'])
    if t=='object':
        if set(schema.get('required',[]))-value.keys() or value.keys()-schema['properties'].keys(): raise ValueError('Missing or unknown arguments')
        for k,v in value.items(): validate(v,schema['properties'][k])

def request(client,svc,method,path,**kwargs):
    r=client.request(method,BASE[svc]+path,**kwargs); r.raise_for_status(); return r.json() if r.content else None

def execute(name,args,client,confirm=input):
    try:
        svc,method,path,props,required=ROUTES[name]
        validate(args,{'type':'object','properties':props,'required':required})
        args=dict(args)
        if name in DISCOVERED:
            path_fields,query_fields=DISCOVERED[name]
            for key in path_fields: path=path.replace('{'+key+'}',quote(str(args.pop(key)),safe=''))
            query={k:args.pop(k) for k in query_fields if k in args}
            body=args.get('body')
            if method not in ('GET','HEAD') and confirm(f'Approve {name} {path} {json.dumps(args)}? [y/N] ').strip().lower()!='y': return {'error':'User declined action'}
            return {'result':request(client,svc,method,path,params=query,**({'json':body} if body is not None else {}))}
        if '{id}' in path: path=path.format(id=args.pop('id'))
        if name=='create_order':
            customer=request(client,'customer','GET',f"/customers/{args['customer_id']}")
            if not customer['is_active']: raise ValueError('Customer inactive')
            quantities={}
            for item in args['items']: quantities[item['product_id']]=quantities.get(item['product_id'],0)+item['quantity']
            items=[]
            for pid,qty in quantities.items():
                p=request(client,'product','GET',f'/products/{pid}')
                if not p['is_available'] or p['stock_quantity']<qty: raise ValueError(f'Insufficient stock for product {pid}')
                items.append({'product_id':pid,'product_name':p['name'],'quantity':qty,'unit_price':p['price']})
            args['items']=items
            if 'shipping_address' not in args and customer.get('address'): args['shipping_address']=customer['address']
        if method in ('POST','PATCH','DELETE'):
            if confirm(f'Approve {name} {path} {json.dumps(args)}? [y/N] ').strip().lower()!='y': return {'error':'User declined action'}
        return {'result':request(client,svc,method,path,**({'params':args} if method=='GET' else {'json':args} if method!='DELETE' else {}))}
    except httpx.HTTPStatusError as e: return {'error':f'HTTP {e.response.status_code}', 'detail':e.response.text[:1000]}
    except httpx.RequestError as e: return {'error':f'Network failure; mutation outcome may be unknown: {e}'}
    except (ValueError,KeyError,TypeError) as e: return {'error':str(e)}

