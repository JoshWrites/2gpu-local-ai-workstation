exec(open('phase6lib.py').read())
def svc(a): subprocess.run(['systemctl',a,'llama-secondary.service','llama-embed.service']); time.sleep(20)
for method in ('plain','mtp','2gpu'):
    svc('stop' if method=='2gpu' else 'start')
    for ctx in (524288,786432,1048576):
        for name,base in (('A',ini),('B',inib)):
            b=re.sub(r'(?m)^(u?batch-size) = 2048$',r'\1 = 1024',base) if (name,ctx)==('B',1048576) else base
            writec(b,ctx,method); p,s,gtt=startc(method)
            tag=f'{name}+cache+{method} ctx={ctx}'
            if s!='loaded': print(f'{tag}: DOES NOT LOAD',sh("grep -iE 'error|failed' step.log | head -3"),flush=True); stop(p); continue
            mib=sh("grep -oE 'moe-cache-mib +: [0-9]+' step.log | grep -oE '[0-9]+$' | head -1")
            f7=mem('vram_total')-mem('vram_used')
            print(f"{tag} cache={mib}MiB free7900={f7}MiB free5700={mem1('vram_total')-mem1('vram_used')}MiB gtt_added={gtt}MiB ram_avail={sh('free -g | awk /Mem/{print\\$7}')}G",flush=True)
            for step in (lambda:measure('cold'),lambda:measure('warm'),images,tool):
                try: step()
                except Exception as e: print('  ERROR',type(e).__name__,str(e)[:200],flush=True)
            try:
                t0=time.time(); d=depth(262144); t=d['timings']; c=d['choices'][0]['message'].get('content') or ''
                print(f"  depth: prompt={d['usage']['prompt_tokens']} read={t['prompt_per_second']:.0f}t/s gen={t['predicted_per_second']:.0f}t/s found={'COBALT-HERON-4417' in c} wall={time.time()-t0:.0f}s",flush=True)
            except Exception as e: print('  depth ERROR',type(e).__name__,str(e)[:200],'| server alive:',p.poll() is None,flush=True)
            oom=sh("grep -ciE 'cudaMalloc failed|out of memory' step.log")
            print(f"  after: free7900={mem('vram_total')-mem('vram_used')}MiB oom_lines={oom} alive={p.poll() is None}",flush=True)
            stop(p)
print('DONE cache',flush=True)
