import json,sys,urllib.request
base,model,tag=sys.argv[1:4]; N=24
r=json.load(open('image.req')); r.update(model=model)
ok=0; seq=''
for _ in range(N):
    text=''
    for l in urllib.request.urlopen(urllib.request.Request(base+'/v1/chat/completions',json.dumps(r).encode(),{'Content-Type':'application/json','Authorization':'Bearer x'}),timeout=600):
        if l.startswith(b'data: {'):
            for c in json.loads(l[6:]).get('choices') or []: text+=c.get('delta',{}).get('content') or ''
    g='red' in text.lower() and 'blue' in text.lower(); ok+=g; seq+='.' if g else 'x'
print(tag,'stream no-note',f'{ok}/{N}',seq,flush=True)
