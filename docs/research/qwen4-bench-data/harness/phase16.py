exec(open('phase15.py').read().split("for ctx in (393216,786432):")[0])
orig=write
def w(base,c,n,e):
    orig(base,c,n,e); s=open('step.ini').read().replace('threads = 16\n','threads = 12\n'); open('step.ini','w').write(s)
write=w
big=re.sub(r'(?m)^(u?batch-size) = \d+$',r'\1 = 4096',qm)
run('FINAL 400K ub=4096 t=12',big,393216,'plain',T2)
run('FINAL 400K ub=4096 t=12 +mtp2',big,393216,'plain',T2+MTP2)
run('FINAL 768K ub=1024 t=12',qm,786432,'plain',T2)
qm=big
turns(393216,T2,'FINAL 400K')
print('DONE final',flush=True)
