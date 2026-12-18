exec(open('phase6lib.py').read())
FULL={'A':9857,'B':8244}
for name,base in (('A',ini),('B',inib)):
    for label,method,mib in (('cache+2gpu','2gpu',None),('cache-1GB','plain',FULL[name]-1024),('cache-2GB','plain',FULL[name]-2048)):
        writec(base,524288,method)
        if mib: open('step.ini','a').write(f'moe-cache-mib = {mib}\n')
        p,s,gtt=startc(method); tag=f'{name} {label}'
        if s!='loaded': print(f'{tag}: DOES NOT LOAD',sh("grep -iE 'error|failed' step.log | head -3"),flush=True); stop(p); continue
        got=sh("grep -oE 'moe-cache-mib +[:=]? *[0-9]+' step.log | grep -oE '[0-9]+$' | head -1") or mib
        print(f"{tag} cache={got}MiB free7900={mem('vram_total')-mem('vram_used')}MiB free5700={mem1('vram_total')-mem1('vram_used')}MiB gtt_added={gtt}MiB",flush=True)
        for step in (lambda:measure('cold'),lambda:measure('warm')):
            try: step()
            except Exception as e: print('  ERROR',type(e).__name__,str(e)[:200],flush=True)
        try:
            t0=time.time(); d=depth(262144); t=d['timings']; c=d['choices'][0]['message'].get('content') or ''
            print(f"  depth: prompt={d['usage']['prompt_tokens']} read={t['prompt_per_second']:.0f}t/s gen={t['predicted_per_second']:.0f}t/s found={'COBALT-HERON-4417' in c} wall={time.time()-t0:.0f}s",flush=True)
        except Exception as e: print('  depth ERROR',type(e).__name__,str(e)[:200],flush=True)
        stop(p)
print('DONE decide',flush=True)
