import json,sys,urllib.request
base,model,tag=sys.argv[1:4]; N=24
NOTE="Images the user attaches are included in their message and you can see them directly."
for note in (False,True):
    r=json.load(open('image.req')); r.update(model=model,stream=False); r.pop('stream_options',None)
    if note:
        i=next(i for i,m in enumerate(r['messages']) if m['role']=='user'); r['messages'].insert(i,{'role':'system','content':NOTE}) if r['messages'][0]['role']!='system' else r['messages'][0].update(content=r['messages'][0]['content']+'\n\n'+NOTE if isinstance(r['messages'][0]['content'],str) else r['messages'][0]['content']+[{'type':'text','text':NOTE}])
    ok=0
    for _ in range(N):
        d=json.load(urllib.request.urlopen(urllib.request.Request(base+'/v1/chat/completions',json.dumps(r).encode(),{'Content-Type':'application/json','Authorization':'Bearer x'}),timeout=600))
        c=(d['choices'][0]['message'].get('content') or '').lower(); ok+='red' in c and 'blue' in c
    print(tag,'note' if note else 'no-note',f'{ok}/{N}',flush=True)
