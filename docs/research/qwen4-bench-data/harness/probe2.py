exec(open('phase2.py').read().split("\nCTX=")[0])
for n in [34,36,38,40,42]:
    write(re.sub(r'(?m)^(u?batch-size|b|ub) = 2048$',r'\1 = 1024',inib),1048576,n,''); p,s,gtt=start()
    free=mem('vram_total')-mem('vram_used')
    print(f'B 1M kv=GPU ub=1024 ncmoe={n}: {s} vram_free={free}MiB gtt_added={gtt}MiB',flush=True)
    ok=s=='loaded' and free>=700 and gtt<500
    if ok:
        try: measure('plain')
        except Exception as e: print('  ERROR',str(e)[:200])
    else: print('  ',sh("grep -iE 'error|failed|unable' step.log | head -3"))
    stop(p)
    if ok: break
