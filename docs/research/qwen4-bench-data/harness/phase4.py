exec(open('phase4lib.py').read())
KMAX=14
BASE={'A':{131072:12,262144:14,524288:24,786432:32,1048576:40},'B':{131072:2,262144:8,524288:22,786432:36,1048576:40}}
for name,base in (('A',ini),('B',inib)):
    for ctx,n0 in BASE[name].items():
        b=re.sub(r'(?m)^(u?batch-size) = 2048$',r'\1 = 1024',base) if (name,ctx)==('B',1048576) else base
        n=n0; k=KMAX; ok=False
        for _ in range(8):
            write4(b,ctx,n,k); p,s,gtt=start4()
            if fits(s,gtt): ok=True; break
            f1=mem1('vram_total')-mem1('vram_used'); stop(p)
            if s!='loaded' and 'Vulkan' in open('step.log',errors='ignore').read().split('failed')[-1] and k>8: k-=2
            else: n=min(n+2,48)
        if not ok: print(f'{name}+2GPU ctx={ctx}: DOES NOT LOAD ncmoe={n} k={k}',sh("grep -iE 'error|failed' step.log | head -3"),flush=True); continue
        print(f"{name}+2GPU ctx={ctx} offloaded={n} (5700XT {min(n,k)}, CPU {max(n-k,0)}; baseline CPU {n0}) free7900={mem('vram_total')-mem('vram_used')}MiB free5700={mem1('vram_total')-mem1('vram_used')}MiB gtt_added={gtt}MiB",flush=True)
        for step in (lambda:measure('2gpu'),images,tool):
            try: step()
            except Exception as e: print('  ERROR',type(e).__name__,str(e)[:200],flush=True)
        try:
            t0=time.time(); d=depth(min(ctx,262144)); t=d['timings']; c=d['choices'][0]['message'].get('content') or ''
            print(f"  depth: prompt={d['usage']['prompt_tokens']} read={t['prompt_per_second']:.0f}t/s gen={t['predicted_per_second']:.0f}t/s found={'COBALT-HERON-4417' in c} wall={time.time()-t0:.0f}s",flush=True)
        except Exception as e: print('  depth ERROR',type(e).__name__,str(e)[:200],'| server alive:',p.poll() is None,flush=True)
        stop(p)
print('DONE 2gpu',flush=True)
