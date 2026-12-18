exec(open('phase8.py').read().split("for ctx in (262144,524288):")[0])
def turns(ctx,extra,label):
    writec(qm,ctx,'plain'); open('step.ini','a').write(extra)
    p,s,gtt=startc('plain')
    if s!='loaded': print(label,'DOES NOT LOAD',flush=True); stop(p); return
    msgs=[{'role':'user','content':f'nonce {time.time()}\n'+(src*4)[:500000]+'\nReply with OK.'}]
    qs=['Reply with OK.','Name one function in that code.','Now write a short docstring for it.','Read this too:\n'+(src*4)[500000:520000]+'\nReply OK.','What was the first function you named?']
    try:
        for i,q in enumerate(qs):
            if i: msgs.append({'role':'user','content':q})
            t0=time.time(); d=call('/v1/chat/completions',{'model':M,'messages':msgs,'max_tokens':800}); t=d['timings']
            m=d['choices'][0]['message']; a={'role':'assistant','content':m.get('content') or ''}
            if m.get('reasoning_content'): a['reasoning_content']=m['reasoning_content']
            msgs.append(a)
            print(f"  {label} turn {i+1}: prompt={d['usage']['prompt_tokens']} reread={t.get('prompt_n')} reused={t.get('cache_n')} wall={time.time()-t0:.0f}s",flush=True)
    except Exception as e: print(' ',label,'ERROR',type(e).__name__,str(e)[:200],flush=True)
    print('  ',sh("grep -iE 'forcing full|checkpoint.*(restor|invalid|erase)|cache_reuse.*not|failed' step.log | cut -c1-160 | sort | uniq -c | head -5"),flush=True)
    stop(p)
for ctx in (393216,786432):
    turns(ctx,T2,f'ctx={ctx}')
print('DONE turns',flush=True)
