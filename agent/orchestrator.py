import json
from agent.registry import select_tools
from agent.executor import execute

def turn(messages,client,provider,confirm=input):
    tools=select_tools(' '.join(m.get('content','') or '' for m in messages if m['role']=='user')[-4000:]); allowed={t['function']['name'] for t in tools}; attempted=set()
    for _ in range(12):
        m=provider.complete(client,messages,tools); calls=m.get('tool_calls') or []
        messages.append({'role':'assistant','content':m.get('content'),**({'tool_calls':calls} if calls else {})})
        if not calls: return m.get('content') or 'No response.'
        for call in calls:
            try:
                name=call['function']['name']; args=json.loads(call['function']['arguments']); signature=(name,json.dumps(args,sort_keys=True))
                from agent.registry import ROUTES
                if name not in allowed: result={'error':'Tool not authorized for this turn'}
                elif ROUTES[name][1] not in ('GET','HEAD') and signature in attempted: result={'error':'Repeated mutation blocked'}
                else:
                    attempted.add(signature); result=execute(name,args,client,confirm)
            except (ValueError,KeyError,TypeError) as e: result={'error':str(e)}
            messages.append({'role':'tool','tool_call_id':call['id'],'content':json.dumps(result)})
    return 'Step limit reached. Review completed actions before continuing.'
