import os
import json
from abc import ABC, abstractmethod
class Provider(ABC):
    @abstractmethod
    def complete(self, client, messages, tools): ...
class Compatible(Provider):
    def __init__(self,url,key,model,headers=None):
        self.url=url; self.model=model; self.headers=headers or {'Authorization':'Bearer '+key}
    def complete(self,client,messages,tools):
        r=client.post(self.url,headers=self.headers,json={'model':self.model,'messages':messages,'tools':tools,'tool_choice':'auto'},timeout=60); r.raise_for_status(); return r.json()['choices'][0]['message']
class Claude(Provider):
    def __init__(self,key,model): self.key=key; self.model=model
    def complete(self,client,messages,tools):
        converted=[]
        for m in messages:
            role=m['role']
            if role=='system': continue
            if role=='tool':
                block={'type':'tool_result','tool_use_id':m['tool_call_id'],'content':m['content']}
                if converted and converted[-1]['role']=='user' and isinstance(converted[-1]['content'],list): converted[-1]['content'].append(block)
                else: converted.append({'role':'user','content':[block]})
            elif role=='assistant':
                blocks=[{'type':'text','text':m['content']}] if m.get('content') else []
                blocks.extend({'type':'tool_use','id':c['id'],'name':c['function']['name'],'input':json.loads(c['function']['arguments'])} for c in m.get('tool_calls',[])); converted.append({'role':role,'content':blocks or ' '})
            else: converted.append({'role':role,'content':m['content']})
        r=client.post('https://api.anthropic.com/v1/messages',headers={'x-api-key':self.key,'anthropic-version':'2023-06-01'},json={'model':self.model,'max_tokens':2048,'system':'\n'.join(m['content'] for m in messages if m['role']=='system'),'messages':converted,'tools':[{'name':t['function']['name'],'description':t['function']['description'],'input_schema':t['function']['parameters']} for t in tools]},timeout=60); r.raise_for_status(); blocks=r.json()['content']; return {'content':'\n'.join(b['text'] for b in blocks if b['type']=='text') or None,'tool_calls':[{'id':b['id'],'type':'function','function':{'name':b['name'],'arguments':json.dumps(b['input'])}} for b in blocks if b['type']=='tool_use']}
def create_provider():
    p=os.getenv('LLM_PROVIDER','openai').lower(); model=os.getenv('LLM_MODEL')
    if p=='openai': return Compatible(os.getenv('OPENAI_BASE_URL','https://api.openai.com/v1').rstrip('/')+'/chat/completions',os.environ['OPENAI_API_KEY'],model or os.getenv('OPENAI_MODEL','gpt-4.1-mini'))
    if p=='groq': return Compatible('https://api.groq.com/openai/v1/chat/completions',os.environ['GROQ_API_KEY'],model or 'llama-3.3-70b-versatile')
    if p=='claude': return Claude(os.environ['ANTHROPIC_API_KEY'],model or os.environ['ANTHROPIC_MODEL'])
    if p=='azure': return Compatible(os.environ['AZURE_OPENAI_ENDPOINT'].rstrip('/')+'/openai/v1/chat/completions','',model or os.environ['AZURE_OPENAI_DEPLOYMENT'],{'api-key':os.environ['AZURE_OPENAI_API_KEY']})
    raise ValueError('Unknown provider: '+p)
