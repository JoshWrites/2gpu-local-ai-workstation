import os,subprocess,time,json
H=os.path.expanduser('~'); S=H+'/strata-test'
env=dict(os.environ,OPENCODE_CONFIG_DIR=S+'/oc',OPENCODE_DB=S+'/e2e.db',OPENCODE_DISABLE_AUTOUPDATE='1')
def run(args):
    t=time.time()
    try:
        o=subprocess.run([H+'/.local/opt/opencode-2.6.3/opencode','run','--standalone']+args,cwd=S+'/e2e',env=env,capture_output=True,text=True,timeout=600,stdin=subprocess.DEVNULL); out=o.stdout+o.stderr
    except subprocess.TimeoutExpired: out='TIMEOUT'
    return out,round(time.time()-t)
def tail(o): return ' '.join(o.split())[-250:]
ok=0; secs=[]
for i in range(8):
    o,s=run(['Without using tools, name each shape in the attached image, its colour and side.','--file','shapes.png']); secs.append(s)
    good='red' in o.lower() and 'blue' in o.lower(); ok+=good
    if not good: print('  image fail:',tail(o),flush=True)
print(f'images={ok}/8 median={sorted(secs)[4]}s',flush=True)
for i in range(3):
    o,s=run(['--auto','Use the library_read_file tool to read note.txt, then tell me the secret word.'])
    print(f"library run {i+1}: correct={'pineapple' in o.lower()} used_tool={'library_read_file' in o} {s}s :: {tail(o)}",flush=True)
for i in range(3):
    if os.path.exists(S+'/e2e/hello.py'): os.remove(S+'/e2e/hello.py')
    o,s=run(['--auto','Create hello.py that prints hello, run it with python3, and tell me its output.'])
    print(f"edit+shell {i+1}: file={os.path.exists(S+'/e2e/hello.py')} said={'hello' in o.lower()} {s}s",flush=True)
print('DONE')
