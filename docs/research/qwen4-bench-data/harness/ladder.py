import json,os,shutil,subprocess,sys,time,urllib.request
S=os.getcwd(); H=os.path.expanduser('~'); R=H+'/Documents/Repos/2gpu-local-ai-workstation/configs'
full=json.load(open(R+'/opencode2/opencode.json'))
STAGES=['bare','library-mcp','title-on-secondary','router-plugin','journal-plugin','permissions','instructions','superpowers-skills','claude-code-skills']
def build(n):
    c=S+'/cfg'; shutil.rmtree(c,ignore_errors=True); os.makedirs(c+'/plugins')
    llama=json.loads(json.dumps(full['providers']['llama-primary']))
    cfg={'model':full['model'],'update':'disable','share':'disabled','providers':{'llama-primary':llama}}
    if n>=1: cfg['mcp']=full['mcp']
    if n>=2: cfg['providers']['llama-secondary']=full['providers']['llama-secondary']; cfg['agents']=full['agents']
    if n>=3: shutil.copytree(R+'/opencode2/plugins/2gpu-router',c+'/plugins/2gpu-router')
    if n>=4: shutil.copytree(R+'/opencode2/plugins/decisions-journal',c+'/plugins/decisions-journal')
    if n>=5: cfg['permissions']=full['permissions']
    if n>=6: cfg['instructions']=full['instructions']; os.symlink(R+'/opencode/AGENTS.md',c+'/AGENTS.md')
    if n>=7: cfg['skills']=full['skills']
    json.dump(cfg,open(c+'/opencode.json','w'))
    env=dict(os.environ,OPENCODE_CONFIG_DIR=c,OPENCODE_DB=S+'/ladder.db',OPENCODE_DISABLE_AUTOUPDATE='1')
    if n<8: env.update(OPENCODE_DISABLE_CLAUDE_CODE='1',OPENCODE_DISABLE_CLAUDE_CODE_PROMPT='1',OPENCODE_DISABLE_CLAUDE_CODE_SKILLS='1')
    return env
for n,name in enumerate(STAGES):
    if n==1: subprocess.run(['systemctl','start','llama-secondary.service','llama-embed.service']); time.sleep(20)
    env=build(n); open('proxy.log','w').close(); ok=0; bad=[]
    for i in range(48):
        try: out=subprocess.run([H+'/.local/opt/opencode-2.6.3/opencode','run','--standalone','Without using tools, name each shape in the attached image, its colour and side.','--file','shapes.png'],cwd=S+'/e2e',env=env,capture_output=True,text=True,timeout=600,stdin=subprocess.DEVNULL).stdout
        except subprocess.TimeoutExpired: out='TIMEOUT'
        if 'red' in out.lower() and 'blue' in out.lower(): ok+=1
        else: bad.append(out[-250:])
    main=[l for l in open('proxy.log') if l.startswith('REQ')]
    print('STAGE',n,name,f'{ok}/48',max(main,key=len).strip() if main else 'no request seen',flush=True)
    for b in bad[:2]: print('   fail:',' '.join(b.split()),flush=True)
    if ok<48: print('BREAK at',name,flush=True); break
