exec(open('phase4lib.py').read())
for n,k in ((40,14),(44,14),(40,8)):
    write4(ini,1048576,n,k); p,s,gtt=start4()
    log=open('step.log',errors='ignore').read()
    print(f'A 1M offloaded={n} k={k}: {s} free7900={mem("vram_total")-mem("vram_used")} free5700={mem1("vram_total")-mem1("vram_used")} gtt={gtt}')
    print(sh("grep -iE 'failed to alloc|allocating|out of memory|ErrorOutOf' step.log | head -4"),flush=True)
    stop(p)
