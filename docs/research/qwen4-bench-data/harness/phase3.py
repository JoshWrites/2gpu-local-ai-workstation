import re,sys
exec(open('phase2.py').read().split("\nCTX=")[0])
out=open(sys.argv[1]).read()
found={(a,int(c)):int(n) for a,c,n in re.findall(r'^([AB]) ctx=(\d+) ncmoe=(\d+)',out,re.M)}
found.setdefault(('A',131072),12); found.setdefault(('B',131072),2)
def mtpgen():
    t=chat('Explain how a B-tree splits a node, in detail.',600)['timings']
    c=chat('Write a Python class implementing an LRU cache with type hints and unit tests.',600)['timings']
    print(f"  mtp gen prose={t['predicted_per_second']:.0f}t/s ({t.get('draft_n_accepted')}/{t.get('draft_n')}) code={c['predicted_per_second']:.0f}t/s ({c.get('draft_n_accepted')}/{c.get('draft_n')})",flush=True)
MTPX='spec-type = draft-mtp\nspec-draft-n-max = 1\n'
for name,base in (('A',ini),('B',inib)):
    for ctx in [131072,262144,524288,786432,1048576]:
        b=re.sub(r'(?m)^(u?batch-size) = 2048$',r'\1 = 1024',base) if (name,ctx)==('B',1048576) else base
        if (name,ctx) not in found: print(f'{name}+MTP ctx={ctx}: skipped, did not load without MTP',flush=True); continue
        n0=found[name,ctx]; n=n0; ok=False
        for _ in range(5):
            write(b,ctx,n,MTPX); p,s,gtt=start()
            if s=='loaded' and mem('vram_total')-mem('vram_used')>=700 and gtt<500: ok=True; break
            stop(p); n=min(n+2,48)
        if not ok: print(f'{name}+MTP ctx={ctx}: DOES NOT LOAD up to ncmoe={n}',sh("grep -iE 'error|failed' step.log | head -3"),flush=True); continue
        print(f"{name}+MTP ctx={ctx} ncmoe={n} (no-MTP run used {n0}) vram_free={mem('vram_total')-mem('vram_used')}MiB gtt_added={gtt}MiB",flush=True)
        for step in (mtpgen,images,tool):
            try: step()
            except Exception as e: print('  ERROR',type(e).__name__,str(e)[:200],flush=True)
        try:
            t0=time.time(); d=depth(min(ctx,262144)); t=d['timings']; c=d['choices'][0]['message'].get('content') or ''
            print(f"  depth: prompt={d['usage']['prompt_tokens']} read={t['prompt_per_second']:.0f}t/s gen={t['predicted_per_second']:.0f}t/s drafted={t.get('draft_n')} accepted={t.get('draft_n_accepted')} found={'COBALT-HERON-4417' in c} wall={time.time()-t0:.0f}s",flush=True)
        except Exception as e: print('  depth ERROR',type(e).__name__,str(e)[:200],'| server alive:',p.poll() is None,flush=True)
        stop(p)
print('DONE mtp',flush=True)
