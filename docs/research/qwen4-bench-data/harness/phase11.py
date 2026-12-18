exec(open('phase8.py').read().split("for ctx in (262144,524288):")[0])
def startc(method):
    global BIN
    BIN='/home/levine/src/llama.cpp-hip-rebuild/build-b13441-hipvk/bin/llama-server'
    return start4()
VK='device = Vulkan0\n'
cached=writec
for ctx in (262144,524288):
    writec=cached
    run(f'VULKAN Q4KM+cache ctx={ctx}',qm,ctx,'plain',T2+VK)
    print('  ',sh("grep -iE 'moe.cache|fail|not support' step.log | head -4"),flush=True)
for tag,base,ctx,n in (('A(Q4_K_XL)',ini,262144,14),('B(IQ4_XS)',inib,262144,8),('A(Q4_K_XL)',ini,524288,24),('B(IQ4_XS)',inib,524288,22)):
    writec=lambda b,c,m,n=n: write(b,c,n,'')
    run(f'VULKAN {tag} no-cache ncmoe={n} ctx={ctx}',base,ctx,'plain',VK)
print('DONE vulkan',flush=True)
