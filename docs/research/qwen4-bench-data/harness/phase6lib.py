exec(open('phase4lib.py').read())
HIP='/usr/local/lib/llama.cpp-hip/llama-server'
def writec(base,ctx,method):
    write(base,ctx,0,'')
    s=open('step.ini').read(); head,sec=s[:s.index('['+M+']')],s[s.index('['+M+']'):]
    sec=re.sub(r'(?m)^(n-cpu-moe|load-mode|fit|device) = .*\n','',sec).rstrip()+'\nmoe-cache-fit = true\n'
    if method=='mtp': sec+='spec-type = draft-mtp\nspec-draft-n-max = 1\n'
    if method=='2gpu': sec+=f'device = ROCm0,Vulkan1\nsplit-mode = layer\ntensor-split = 1,0\nfit = off\noverride-tensor = {layers(0,14)}=Vulkan1,{layers(14,64)}=CPU\n'
    open('step.ini','w').write(head+sec)
def startc(method):
    global BIN
    BIN='/home/levine/src/llama.cpp-hip-rebuild/build-b13441-hipvk/bin/llama-server' if method=='2gpu' else HIP
    return start4()
def picks(): return sh("grep -iE 'moe.cache|moe_cache|load-mode|ubatch|graph' step.log | cut -c1-220 | head -14")
