import random
exec(open('phase2.py').read().split("\nCTX=")[0])
OUT=H+'/maze-game-test'; spec=open(OUT+'/spec.md').read()
labels=list('ABCDEF'); random.shuffle(labels); it=iter(labels)
for name,base,n in (('standard',ini,14),('reddit',inib,8)):
    write(base,262144,n,''); p,s,gtt=start()
    if s!='loaded': print(name,'DID NOT LOAD',s,flush=True); stop(p); continue
    for i in range(3):
        L=next(it); t0=time.time()
        try:
            d=chat(spec,60000); c=d['choices'][0]['message'].get('content') or ''
            m=re.findall(r'```html\s*\n(.*?)```',c,re.S)
            html=max(m,key=len) if m else c
            open(f'{OUT}/game-{L}.html','w').write(html)
            js='\n'.join(re.findall(r'<script[^>]*>(.*?)</script>',html,re.S))
            open('g.js','w').write(js)
            syn=subprocess.run(['node','--check','g.js'],capture_output=True,text=True)
            info=dict(label=L,setup=name,seconds=round(time.time()-t0),tokens=d['usage']['completion_tokens'],gen_tps=round(d['timings']['predicted_per_second']),finish=d['choices'][0]['finish_reason'],lines=html.count('\n'),syntax_ok=syn.returncode==0 and bool(js))
            open('games-key.jsonl','a').write(json.dumps(info)+'\n')
            print(f"game-{L} done ({sum(1 for _ in open('games-key.jsonl'))}/6)",flush=True)
        except Exception as e: print(f'game-{L} ERROR',str(e)[:200],flush=True)
    stop(p)
print('DONE games',flush=True)
