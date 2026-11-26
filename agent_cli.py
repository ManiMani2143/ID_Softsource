import httpx
from agent.executor import execute
from agent.registry import discover
from agent.prompts import SYSTEM
from agent.orchestrator import turn
from providers.factory import create_provider

def main():
    try: provider=create_provider()
    except (KeyError,ValueError) as e: raise SystemExit(f'Provider configuration error: {e}')
    messages=[{'role':'system','content':SYSTEM}]
    with httpx.Client(timeout=15) as client:
        discover(client)
        print('IDSS Assistant ready. Type exit or reset.')
        while True:
            try:
                q=input('You: ').strip()
                if q.lower() in ('exit','quit'): break
                if q.lower()=='reset': messages=messages[:1]; continue
                if not q: continue
                messages.append({'role':'user','content':q}); print('Assistant:',turn(messages,client,provider))
            except (EOFError,KeyboardInterrupt): break
            except (httpx.HTTPError,ValueError,KeyError) as e:
                print('Request failed:',e,'Review completed actions before retrying.'); messages=messages[:1]
if __name__=='__main__': main()
