exec(open('phase8.py').read().split("for ctx in (262144,524288):")[0])
hipstart=startc
def vkstart(method):
    global BIN
    BIN='/home/levine/src/llama.cpp-hip-rebuild/build-b13441-hipvk/bin/llama-server'
    return start4()
qi=inib
DF='spec-type = draft-dflash2\nspec-draft-n-max = 7\nmodel-draft = /var/lib/llama-models/qwen4-35b-a3b-dflash/dflash-Qwen4-35B-A3B-Q4_K_M.gguf\n'
FILES=(('IQ4_XS',qi),('Q4_K_M',qm))
DRAFT=(('none',''),('mtp2',MTP2),('dflash2',DF))
def base_for(b,ctx): return re.sub(r'(?m)^(u?batch-size) = 2048$',r'\1 = 1024',b) if ctx>=1048576 else b
def nocache(ctx,n,extra='',tag=''):
    global writec, startc
    keep=writec
    while True:
        writec=lambda b,c,m,n=n: write(b,c,n,'')
        b=base_for(qi,ctx)
        write(b,ctx,n,extra); p,s,gtt=startc('plain'); ok=fits(s,gtt); stop(p)
        if ok or n>=48: break
        n+=2
    if ok: run(f'{tag}IQ4_XS no-cache ncmoe={n} ctx={ctx}',b,ctx,'plain',extra)
    else: print(f'{tag}IQ4_XS no-cache ctx={ctx}: DOES NOT FIT up to ncmoe={n}',flush=True)
    writec=keep
    return n
results={}
for label,ctx,n0 in (('SPEED',393216,12),('HIGH',786432,34),('HIGH',1048576,38)):
    nocache(ctx,n0)
    for fname,b in FILES:
        for dname,d in DRAFT:
            run(f'{fname}+cache draft={dname} ctx={ctx}',base_for(b,ctx),ctx,'plain',T2+d)
            if dname!='none': print('  ',sh("grep -iE 'dflash|speculative|draft' step.log | grep -iE 'error|fail|not init' | head -3"),flush=True)
print('DONE brackets',flush=True)
startc=vkstart; VK='device = Vulkan0\n'
for ctx,n0 in ((393216,12),(786432,34)):
    for fname,b in FILES:
        run(f'VULKAN {fname}+cache ctx={ctx}',b,ctx,'plain',T2+VK)
    nocache(ctx,n0,VK,'VULKAN ')
print('DONE vulkan',flush=True)
