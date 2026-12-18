import json,http.server,urllib.request
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def go(s):
        body=s.rfile.read(int(s.headers.get('Content-Length') or 0)) or None
        if body and 'chat/completions' in s.path:
            d=json.loads(body)
            if d.get('tools'): print('REQ system_chars=%d tools=%d'%(sum(len(str(m['content'])) for m in d['messages'] if m['role']=='system'),len(d['tools'])),flush=True)
        s.n=None
        if body and 'chat/completions' in s.path:
            import os,time
            os.makedirs('cap',exist_ok=True); s.n='cap/%d'%time.time_ns()
            open(s.n+'.req','wb').write(body)
        r=urllib.request.Request('http://127.0.0.1:18099'+s.path,body,{'Content-Type':'application/json'},method=s.command)
        try: res=urllib.request.urlopen(r,timeout=600)
        except urllib.error.HTTPError as e: res=e
        s.send_response(res.status); s.send_header('Content-Type',res.headers.get('Content-Type','application/json')); s.end_headers()
        while True:
            b=res.read1(4096)
            if not b: break
            s.wfile.write(b); s.wfile.flush()
            if s.n: open(s.n+'.res','ab').write(b)
    do_GET=go; do_POST=go
http.server.ThreadingHTTPServer(('127.0.0.1',11434),H).serve_forever()
