exec(open('phase4lib.py').read())
write4(ini,1048576,40,14); p,s,gtt=start4()
print(s,'free7900',mem('vram_total')-mem('vram_used'),flush=True)
for step in (lambda:measure('2gpu'),images,tool):
    try: step()
    except Exception as e: print('  ERROR',type(e).__name__,str(e)[:200],flush=True)
try:
    d=depth(262144); t=d['timings']; c=d['choices'][0]['message'].get('content') or ''
    print(f"  depth: prompt={d['usage']['prompt_tokens']} read={t['prompt_per_second']:.0f} gen={t['predicted_per_second']:.0f} found={'COBALT-HERON-4417' in c}")
except Exception as e: print('  depth ERROR',str(e)[:200])
print('alive',p.poll() is None, 'free7900',mem('vram_total')-mem('vram_used'))
stop(p)
