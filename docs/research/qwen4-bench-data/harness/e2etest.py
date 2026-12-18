import os,subprocess,time,re,glob
H=os.path.expanduser('~'); S=os.getcwd()
env=dict(os.environ,OPENCODE_CONFIG_DIR=H+'/.config/opencode2',OPENCODE_DB=S+'/e2e.db',OPENCODE_DISABLE_AUTOUPDATE='1')
oc=H+'/.local/opt/opencode-2.6.3/opencode'
def run(args,t=900):
    t0=time.time()
    try: o=subprocess.run([oc,'run','--standalone']+args,cwd=S+'/e2e',env=env,capture_output=True,text=True,timeout=t,stdin=subprocess.DEVNULL); out=o.stdout+o.stderr
    except subprocess.TimeoutExpired: out='TIMEOUT'
    return out,round(time.time()-t0)
def since(): return time.strftime('%Y-%m-%d %H:%M:%S')
def titles(t): return subprocess.run(f"journalctl -u llama-secondary --since '{t}' --no-pager | grep -c 'print_timing'",shell=True,capture_output=True,text=True).stdout.strip()
for model,nimg in (('qwen4-fast',24),('qwen4-long',12)):
    m=['--model','llama-primary/'+model]; t=since(); ok=0; secs=[]; bad=[]
    for i in range(nimg):
        out,s=run(m+['Without using tools, name each shape in the attached image, its colour and side.','--file','shapes.png']); secs.append(s)
        if 'red' in out.lower() and 'blue' in out.lower(): ok+=1
        else: bad.append(' '.join(out.split())[-200:])
    print(model,f'images={ok}/{nimg} median={sorted(secs)[len(secs)//2]}s secondary_timings={titles(t)}',flush=True)
    for b in bad[:3]: print('   fail:',b,flush=True)
    r=0
    for i in range(3):
        out,s=run(m+['--auto','Use the library_read_file tool to read note.txt, then tell me the secret word.']); r+='pineapple' in out.lower()
        last=(out,s)
    print(model,f"library={r}/3 used_tool={'library_read_file' in last[0]} {last[1]}s",flush=True)
    out,s=run(m+['--auto','Create hello.py that prints hello, run it with python3, and tell me its output.'])
    print(model,f"edit_and_shell={'ok' if os.path.exists('e2e/hello.py') and 'hello' in out.lower() else 'FAIL'} {s}s",' '.join(out.split())[-150:],flush=True)
    if os.path.exists('e2e/hello.py'): os.remove('e2e/hello.py')
print('DONE e2e',flush=True)
