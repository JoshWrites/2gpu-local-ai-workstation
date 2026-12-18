exec(open('phase8.py').read().split("for ctx in (262144,524288):")[0])
def variant(ub=None,share=None,threads=None):
    b=qm
    if ub: b=re.sub(r'(?m)^(u?batch-size) = \d+$',rf'\1 = {ub}',b)
    extra=T2
    if share is not None: extra+=f'moe-cache-cpu-share = {share}\n'
    if threads: b=b  # threads is set by write(); override after
    return b,extra
orig=write
def go(tag,ctx,ub=None,share=None,threads=None):
    global write
    b,extra=variant(ub,share)
    if threads:
        def w(base,c,n,e):
            orig(base,c,n,e); s=open('step.ini').read().replace('threads = 16\n',f'threads = {threads}\n'); open('step.ini','w').write(s)
        write=w
    run(f'TUNE {tag} ctx={ctx}',b,ctx,'plain',extra)
    print('  ',sh("grep -E 'same as:' step.log | cut -c60-240 | head -1"),flush=True)
    write=orig
for ctx in (393216,786432):
    go('ub=2048',ctx,ub=2048)
    go('ub=4096',ctx,ub=4096)
    go('cpu-share=0.5',ctx,share=0.5,threads=14)
    go('threads=12',ctx,threads=12)
print('DONE tune',flush=True)
