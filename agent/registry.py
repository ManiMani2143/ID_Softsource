import os
import json
BASE = {s: os.getenv(s.upper() + '_URL', f'http://localhost:{p}') for s,p in [('customer',8001),('product',8002),('order',8003)]}
TOOLS = []
ROUTES = {}

def field(t, **kw): return {'type':t, **kw}
S=field('string'); I=field('integer', minimum=1); N=field('number', minimum=0); B=field('boolean')

def register(name, description, service, method, path, props, required=()):
    TOOLS.append({'type':'function','function':{'name':name,'description':description,'parameters':{'type':'object','properties':props,'required':list(required),'additionalProperties':False}}})
    ROUTES[name]=(service,method,path,props,set(required))

customer={'name':S,'email':S,'phone':S,'address':S,'is_active':B}
product={'name':S,'sku':S,'price':N,'stock_quantity':field('integer',minimum=0),'description':S,'category':S,'is_available':B}
order={'status':field('string',enum=['pending','confirmed','shipped','delivered','cancelled']),'shipping_address':S,'notes':S}
for svc, plural, fields, required in [('customer','customers',customer,['name','email']),('product','products',product,['name','sku','price']),('order','orders',order,[])]:
    path='/'+plural+'/'
    register('list_'+plural,'List '+plural+' with pagination.',svc,'GET',path,{'skip':field('integer',minimum=0),'limit':field('integer',minimum=1,maximum=100)})
    register('get_'+svc,'Get '+svc+' by ID.',svc,'GET',path+'{id}',{'id':I},['id'])
    register('update_'+svc,'Update selected '+svc+' fields.',svc,'PATCH',path+'{id}',{'id':I,**fields},['id'])
    register('delete_'+svc,'Delete '+svc+' after explicit user confirmation.',svc,'DELETE',path+'{id}',{'id':I},['id'])
    if svc!='order': register('create_'+svc,'Create '+svc+'.',svc,'POST',path,fields,required)
register('customer_orders','List orders for a customer.','order','GET','/orders/customer/{id}',{'id':I,'skip':field('integer',minimum=0),'limit':field('integer',minimum=1,maximum=100)},['id'])
register('create_order','Create order using verified customer and product IDs; prices are fetched from product service.','order','POST','/orders/',{'customer_id':I,'shipping_address':S,'notes':S,'items':field('array',minItems=1,items={'type':'object','properties':{'product_id':I,'quantity':I},'required':['product_id','quantity'],'additionalProperties':False})},['customer_id','items'])


# Additional services are explicitly allowlisted; existing domain tools retain their validation.
def discover(client, config_path=None):
    from pathlib import Path
    config_path = config_path or Path(__file__).resolve().parents[1]/'config/services.json'
    config = json.loads(Path(config_path).read_text())
    for service, spec in config.items():
        BASE[service] = os.getenv(service.upper()+'_URL', spec['url']).rstrip('/')
        if not spec.get('operations'): continue
        response = client.get(BASE[service]+'/openapi.json'); response.raise_for_status()
        doc = response.json()
        def resolve(schema):
            if '$ref' in schema:
                ref=schema['$ref']
                if not ref.startswith('#/components/schemas/'): raise ValueError('Unsupported reference')
                return resolve(doc['components']['schemas'][ref.split('/')[-1]])
            return {k: ({n:resolve(v) for n,v in val.items()} if k=='properties' else resolve(val) if k=='items' else val) for k,val in schema.items() if k in ('type','properties','required','items','enum','minimum','maximum','description','minItems')}
        for op in spec['operations']:
            method,path=op['method'].upper(),op['path']; item=doc['paths'][path][method.lower()]
            props={}; required=[]; path_fields=[]; query_fields=[]
            for p in item.get('parameters',[]):
                if p['in'] not in ('path','query'): raise ValueError('Unsupported parameter location')
                props[p['name']]=resolve(p['schema']); (path_fields if p['in']=='path' else query_fields).append(p['name'])
                if p.get('required'): required.append(p['name'])
            if 'requestBody' in item:
                body=resolve(item['requestBody']['content']['application/json']['schema']); props['body']=body
                if item['requestBody'].get('required'): required.append('body')
            name=service+'_'+op['name']
            if name in ROUTES: continue
            register(name,item.get('summary',name),service,method,path,props,required)
            DISCOVERED[name]=(path_fields,query_fields)
DISCOVERED={}

def select_tools(prompt, limit=40):
    # Rank service groups; keep core dependencies together for order workflows.
    words=set(prompt.lower().replace('_',' ').split())
    def score(t):
        f=t['function']; name=f['name']; service=ROUTES[name][0]
        return 10*int(service in words or service+'s' in words)+len(words & set((name.replace('_',' ')+' '+f['description'].lower()).split()))
    return sorted(TOOLS,key=score,reverse=True)[:limit]
