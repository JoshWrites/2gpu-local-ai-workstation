exec(open('phase8.py').read().split("for ctx in (262144,524288):")[0])
DF='spec-type = draft-dflash2\nspec-draft-n-max = 7\nmodel-draft = /var/lib/llama-models/qwen4-35b-a3b-dflash/dflash-Qwen4-35B-A3B-Q4_K_M.gguf\n'
manual=lambda mib: (lambda b,c,m: (write(b,c,999,''), open('step.ini','a').write(f'moe-cache-mib = {mib}\n')))
def cmoe(b,c,mib,extra):
    global writec
    keep=writec
    def w(base,ctx,method):
        keep(base,ctx,method)
        s=open('step.ini').read().replace('moe-cache-fit = true\n',f'cpu-moe = true\nmoe-cache-mib = {mib}\n')
        open('step.ini','w').write(s)
    writec=w
    return keep
for name,b,mib in (('IQ4_XS',inib,7000),('Q4_K_M',qm,8000)):
    keep=cmoe(b,393216,mib,DF)
    run(f'{name}+cache(manual {mib}) draft=dflash2 ctx=393216',b,393216,'plain',DF)
    print('  ',sh("grep -iE 'dflash' step.log | grep -iE 'error|requires|fail' | head -2"),flush=True)
    writec=keep
small=re.sub(r'(?m)^(u?batch-size) = 2048$',r'\1 = 1024',inib)
run('IQ4_XS+cache draft=mtp2 ub=1024 ctx=786432',small,786432,'plain',T2+MTP2)
print('DONE retries',flush=True)
