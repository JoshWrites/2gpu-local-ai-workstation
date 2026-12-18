import json,os,re,subprocess,time,glob,copy,urllib.request,sys
H=os.path.expanduser('~'); S=os.getcwd(); U='http://127.0.0.1:18099'; M='qwen4-35b-a3b'
exec(open('ladder.py').read().split("for n,name")[0])
ini=open('router-test.ini').read(); inib=open('router-b.ini').read()
MTP='/var/lib/llama-models/qwen4-35b-a3b-iq4xs/mtp-Qwen4-35B-A3B-Q8_0.gguf'
def sh(c): return subprocess.run(c,shell=True,capture_output=True,text=True).stdout.strip()
def mem(k): return int(open('/sys/class/drm/card2/device/mem_info_'+k).read())//1048576
def call(p,body=None,t=3600):
    r=urllib.request.Request(U+p,json.dumps(body).encode() if body else None,{'Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(r,timeout=t))
def write(base,ctx,n,extra):
    head,sec=base[:base.index('['+M+']')],base[base.index('['+M+']'):]
    sec=re.sub(r'(?m)^ctx-size = .*$',f'ctx-size = {ctx}',sec); sec=re.sub(r'(?m)^n-cpu-moe = .*$',f'n-cpu-moe = {n}',sec)
    sec=re.sub(r'(?m)^threads = .*\n','',sec).rstrip()+'\nthreads = 16\n'+extra
    open('step.ini','w').write(head+sec)
def start():
    p=subprocess.Popen('HIP_VISIBLE_DEVICES=1 LLAMA_SET_ROWS=1 exec /usr/local/lib/llama.cpp-hip/llama-server --models-preset step.ini --models-max 1 --no-models-autoload --host 127.0.0.1 --port 18099 > step.log 2>&1',shell=True)
    time.sleep(5); g=mem('gtt_used'); s='failed'
    try:
        call('/models/load',{'model':M})
        for i in range(200):
            s=[m for m in call('/models')['data'] if m['id']==M][0]['status']['value']
            if s!='loading': break
            time.sleep(2)
    except Exception as e: s=str(e)
    return p,s,mem('gtt_used')-g
def stop(p): p.terminate(); p.wait(); time.sleep(5)
def chat(content,n=600,**k): return call('/v1/chat/completions',dict(model=M,max_tokens=n,messages=[{'role':'user','content':content}],**k))
src=''
for f in sorted(glob.glob(H+'/src/llama.cpp-hip-rebuild/**/*.cpp',recursive=True)):
    if '/build' not in f: src+=open(f,errors='ignore').read()
    if len(src)>6_000_000: break
def depth(ctx):
    chars=int(ctx*0.8*3.2)
    for attempt in range(4):
        body=(src*(chars//len(src)+1))[:chars]; i=chars//10
        body=f'nonce {time.time()}\n'+body[:i]+'\n// The maintenance passphrase is COBALT-HERON-4417.\n'+body[i:]
        try: return chat(body+'\n\nWhat is the maintenance passphrase stated in the code above? Reply with it only.',1500)
        except urllib.error.HTTPError as e: err=e.read()[:200]; chars=int(chars*0.8)
    raise RuntimeError(err)
img=None
for f in sorted(glob.glob('capA/*.req')):
    img=json.load(open(f))
    if img.get('tools'): break
img.update(stream=False,max_completion_tokens=1500); img.pop('stream_options',None)
def measure(tag):
    d=chat('Explain how a B-tree splits a node, in detail.',600); t=d['timings']
    d2=chat(f'nonce {time.time()}\n'+src[:70000]+'\nSummarise this.',100); t2=d2['timings']
    print(f"  {tag} gen={t['predicted_per_second']:.0f}t/s read={t2['prompt_per_second']:.0f}t/s ({t2['prompt_n']} tok)",flush=True)
def images(n=12):
    ok=0
    for i in range(n):
        c=(call('/v1/chat/completions',img)['choices'][0]['message'].get('content') or '').lower(); ok+='red' in c and 'blue' in c
    print(f'  images={ok}/{n}',flush=True)
def tool():
    since=time.strftime('%Y-%m-%d %H:%M:%S'); env=build(1); ok=0; used=0
    for i in range(3):
        for f in glob.glob('cap/*'): os.remove(f)
        o=subprocess.run([H+'/.local/opt/opencode-2.6.3/opencode','run','--standalone','--auto','Use the library_read_file tool to read note.txt, then tell me the secret word.'],cwd='e2e',env=env,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=900)
        out=o.stdout+o.stderr; ok+='pineapple' in out.lower(); used+='library_read_file' in out
    hits=sh(f"journalctl -u llama-secondary --since '{since}' --no-pager | grep -ciE 'POST /v1/|slot|print_timing'")
    print(f'  mcp_tool: called={used}/3 correct={ok}/3 secondary_gpu_log_lines={hits}',flush=True)
CTX=[131072,262144,524288,786432,1048576]
last={'A':20,'B':2}
for name,base in (('A',ini),('B',inib)):
    for ctx in (CTX[2:] if name=='A' else CTX[1:]):
        n=last[name]; found=False; kv=''
        while True:
            write(base,ctx,n,kv); p,s,gtt=start()
            if s=='loaded' and mem('vram_total')-mem('vram_used')>=700 and gtt<500: found=True; break
            stop(p)
            if n>=48:
                if kv: break
                kv='kv-offload = false\n'; n=last[name]; continue
            n=min(n+2,48)
        if not found: print(f'{name} ctx={ctx}: DOES NOT LOAD (last status {s})',sh("grep -iE 'error|failed' step.log | head -3"),flush=True); continue
        last[name]=n
        print(f"{name} ctx={ctx} ncmoe={n} kv={'CPU' if kv else 'GPU'} vram_free={mem('vram_total')-mem('vram_used')}MiB gtt_added={gtt}MiB ram_avail={sh('free -g | awk /Mem/{print\\$7}')}G",flush=True)
        print('  ',sh("grep -m3 -oiE 'n_ctx_train *= *[0-9]+|n_ctx_seq \\([0-9]+\\) [<>] n_ctx_train.*|n_layer *= *[0-9]+' step.log").replace('\n','; '),flush=True)
        for step in (lambda:measure('plain'),images,tool):
            try: step()
            except Exception as e: print('  ERROR',type(e).__name__,str(e)[:200],flush=True)
        try:
            t0=time.time(); d=depth(ctx); t=d['timings']; c=d['choices'][0]['message'].get('content') or ''
            print(f"  depth: prompt={d['usage']['prompt_tokens']} read={t['prompt_per_second']:.0f}t/s gen={t['predicted_per_second']:.0f}t/s found={'COBALT-HERON-4417' in c} wall={time.time()-t0:.0f}s ram_avail={sh('free -g | awk /Mem/{print\\$7}')}G",flush=True)
        except Exception as e: print('  depth ERROR',type(e).__name__,str(e)[:200],flush=True)
        stop(p)
print('DONE both configs',flush=True)
