exec(open('phase2.py').read().split("\nCTX=")[0])
BIN='/home/levine/src/llama.cpp-hip-rebuild/build-b13441-hipvk/bin/llama-server'
def mem1(k): return int(open('/sys/class/drm/card1/device/mem_info_'+k).read())//1048576
def layers(a,b): return 'blk\\.('+'|'.join(map(str,range(a,b)))+')\\.ffn_.*_exps'
def write4(base,ctx,n,k):
    write(base,ctx,n,'')
    s=open('step.ini').read(); head,sec=s[:s.index('['+M+']')],s[s.index('['+M+']'):]
    sec=re.sub(r'(?m)^(n-cpu-moe|fit|device) = .*\n','',sec).rstrip()+'\n'
    ot=[]
    if min(n,k): ot.append(layers(0,min(n,k))+'=Vulkan1')
    if n>k: ot.append(layers(k,n)+'=CPU')
    sec+='device = ROCm0,Vulkan1\nsplit-mode = layer\ntensor-split = 1,0\nfit = off\n'+(f"override-tensor = {','.join(ot)}\n" if ot else '')
    open('step.ini','w').write(head+sec)
def start4():
    g1=mem1('gtt_used')
    src_=open('phase2.py').read()
    p=subprocess.Popen(f'HIP_VISIBLE_DEVICES=1 LLAMA_SET_ROWS=1 exec {BIN} --models-preset step.ini --models-max 1 --no-models-autoload --host 127.0.0.1 --port 18099 > step.log 2>&1',shell=True)
    time.sleep(5); g=mem('gtt_used'); s='failed'
    try:
        call('/models/load',{'model':M})
        for i in range(300):
            s=[m for m in call('/models')['data'] if m['id']==M][0]['status']['value']
            if s!='loading': break
            time.sleep(2)
    except Exception as e: s=str(e)
    return p,s,mem('gtt_used')-g
def fits(s,gtt):
    return s=='loaded' and mem('vram_total')-mem('vram_used')>=700 and gtt<500 and mem1('vram_total')-mem1('vram_used')>=250 and 'cudaMalloc failed' not in open('step.log',errors='ignore').read()
