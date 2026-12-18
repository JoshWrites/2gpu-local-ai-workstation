exec(open('phase8.py').read().split("for ctx in (262144,524288):")[0])
def mtp(n): return f'spec-type = draft-mtp\nspec-draft-n-max = {n}\n'
for ctx in (262144,524288):
    for head,n in ((3072,2),(4096,2),(3072,4)):
        run(f'Q4KM+cache+mtp{n} headroom={head}MiB ctx={ctx}',qm,ctx,'plain',f'fit-target = {head}\n'+mtp(n))
print('DONE mtp-alloc',flush=True)
