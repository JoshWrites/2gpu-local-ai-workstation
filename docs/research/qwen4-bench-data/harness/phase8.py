exec(open('phase6lib.py').read())
q=re.sub(r'(?m)^(model = ).*$',r'\1/var/lib/llama-models/qwen4-35b-a3b-q4km/Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf',ini[ini.index('['+M+']'):])
qm=ini[:ini.index('['+M+']')]+q
assert 'q4km' in qm
def run(tag,base,ctx,method,extra=''):
    writec(base,ctx,method); open('step.ini','a').write(extra)
    p,s,gtt=startc(method)
    if s!='loaded': print(f'{tag}: DOES NOT LOAD',sh("grep -iE 'error|failed' step.log | head -3"),flush=True); stop(p); return
    got=sh("grep -oE 'moe-cache-mib +[:=]? *[0-9]+' step.log | grep -oE '[0-9]+$' | head -1")
    print(f"{tag} cache={got}MiB free7900={mem('vram_total')-mem('vram_used')}MiB gtt_added={gtt}MiB",flush=True)
    def speed():
        measure('cold'); measure('warm')
        c=chat('Write a Python class implementing an LRU cache with type hints and unit tests.',600)['timings']
        print(f"  code gen={c['predicted_per_second']:.0f}t/s drafted={c.get('draft_n')} accepted={c.get('draft_n_accepted')}",flush=True)
    for step in (speed,images):
        try: step()
        except Exception as e: print('  ERROR',type(e).__name__,str(e)[:200],'| alive:',p.poll() is None,flush=True)
    try:
        t0=time.time(); d=depth(262144); t=d['timings']; c=d['choices'][0]['message'].get('content') or ''
        print(f"  depth: prompt={d['usage']['prompt_tokens']} read={t['prompt_per_second']:.0f}t/s gen={t['predicted_per_second']:.0f}t/s found={'COBALT-HERON-4417' in c} wall={time.time()-t0:.0f}s",flush=True)
    except Exception as e: print('  depth ERROR',type(e).__name__,str(e)[:200],'| alive:',p.poll() is None,flush=True)
    stop(p)
T2='fit-target = 2048\n'
MTP2='spec-type = draft-mtp\nspec-draft-n-max = 2\n'
for ctx in (262144,524288):
    run(f'Q4KM+cache ctx={ctx}',qm,ctx,'plain',T2)
    run(f'Q4KM+cache+mtp2 ctx={ctx}',qm,ctx,'plain',T2+MTP2)
run('A+cache+2gpu(smaller) ctx=524288',ini,524288,'2gpu','moe-cache-mib = 9400\n')
run('B+cache+2gpu(smaller) ctx=524288',inib,524288,'2gpu','moe-cache-mib = 8800\n')
run('A+cache ctx=262144',ini,262144,'plain',T2)
run('B+cache ctx=262144',inib,262144,'plain',T2)
print('DONE round8',flush=True)
