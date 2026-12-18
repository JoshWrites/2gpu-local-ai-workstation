import base64, io, random, shutil
exec(open('phase2.py').read().split("\nCTX=")[0])
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, S + '/qt')
from tasks import T
OUT = H + '/qwen4-quality-test'; os.makedirs(OUT + '/solutions', exist_ok=True)

def record(**row):
    open(OUT + '/results.jsonl', 'a').write(json.dumps(row) + '\n')
    print(row['setup'], row['kind'], row['task'], row['rep'], row['result'][:90], f"{row['seconds']}s", flush=True)

# ---- coding ----
def box(args, **k):
    base = ['bwrap', '--unshare-all', '--die-with-parent', '--ro-bind', '/usr', '/usr', '--symlink', 'usr/lib', '/lib',
            '--symlink', 'usr/lib64', '/lib64', '--symlink', 'usr/bin', '/bin', '--proc', '/proc', '--dev', '/dev', '--tmpfs', '/tmp']
    return subprocess.run(base + args, capture_output=True, text=True, **k)

def coding(setup, rep):
    for name, (spec, ref, gen, bug) in T.items():
        if bug:
            q = f'{spec}\n\nThis implementation has a bug. Fix it and reply with the complete corrected code in one ```python block.\n\n```python\n{bug}```'
        else:
            q = f'Write Python 3 code (standard library only).\n\n{spec}\n\nReply with the complete code in one ```python block.'
        t0 = time.time(); toks = 0
        try:
            d = chat(q, 32000); c = d['choices'][0]['message'].get('content') or ''
            toks = d['usage']['completion_tokens']
            m = re.findall(r'```(?:python|py)?\s*\n(.*?)```', c, re.S)
            path = f'{OUT}/solutions/{setup}-{name}-{rep}.py'
            open(path, 'w').write(max(m, key=len) if m else c)
            try:
                o = box(['--ro-bind', S + '/qt', '/qt', '--ro-bind', path, '/sol.py', '/usr/bin/python3', '-I', '/qt/check.py', name, '/sol.py', '/qt'], timeout=90)
                res = (o.stdout.strip().splitlines() or ['FAIL no output ' + o.stderr[-100:]])[-1]
            except subprocess.TimeoutExpired:
                res = 'FAIL timeout'
        except Exception as e:
            res = f'FAIL request {type(e).__name__}'
        record(setup=setup, kind='code', task=name, rep=rep, result=res, seconds=round(time.time() - t0), tokens=toks)

# ---- agent work in opencode ----
A = {
 'discount': ({'shop/price.py': 'def apply(total, pct):\n    return total - total * pct // 100\n',
               'shop/cart.py': 'from .price import apply\n\ndef checkout(items, coupons):\n    total = sum(i["price"] for i in items)\n    for c in coupons:\n        total = apply(total, c)\n    return total\n',
               'shop/__init__.py': '',
               'test_cart.py': 'import unittest\nfrom shop.cart import checkout\nclass T(unittest.TestCase):\n    def test_qty(self):\n        self.assertEqual(checkout([{"price":100,"qty":3}], []), 300)\nif __name__=="__main__": unittest.main()\n'},
              'from shop.cart import checkout\nassert checkout([{"price":100,"qty":3},{"price":50,"qty":2}],[10])==360\nassert checkout([{"price":7,"qty":0}],[])==0\n'),
 'default_arg': ({'tags.py': 'def add_tag(item, tag, tags=[]):\n    tags.append(tag)\n    return {"item": item, "tags": tags}\n',
                  'report.py': 'from tags import add_tag\n\ndef tag_all(items, tag):\n    return [add_tag(i, tag) for i in items]\n',
                  'test_report.py': 'import unittest\nfrom report import tag_all\nclass T(unittest.TestCase):\n    def test(self):\n        self.assertEqual([r["tags"] for r in tag_all(["a","b"],"x")], [["x"],["x"]])\nif __name__=="__main__": unittest.main()\n'},
                 'from tags import add_tag\nb=["k"]\nr=add_tag("i","t",b)\nassert r["tags"]==["k","t"]\nassert add_tag("z","q")["tags"]==["q"]\nassert add_tag("z","w")["tags"]==["w"]\n'),
 'config': ({'app/config.py': 'DEFAULTS = {"db": {"host": "localhost", "port": 5432}, "debug": False}\n\ndef load(user):\n    cfg = DEFAULTS.copy()\n    cfg.update(user)\n    return cfg\n',
             'app/__init__.py': '', 'app/main.py': 'from .config import load\n\ndef dsn(user):\n    c = load(user)\n    return f"{c[\'db\'][\'host\']}:{c[\'db\'][\'port\']}"\n',
             'test_main.py': 'import unittest\nfrom app.main import dsn\nclass T(unittest.TestCase):\n    def test(self):\n        self.assertEqual(dsn({"db":{"host":"prod"}}), "prod:5432")\nif __name__=="__main__": unittest.main()\n'},
            'from app.config import load, DEFAULTS\na=load({"db":{"port":1}})\nassert a["db"]=={"host":"localhost","port":1}\nassert DEFAULTS["db"]["port"]==5432\nassert load({})["db"]["port"]==5432\nassert load({"debug":True})["debug"]\n'),
 'paginate': ({'pages.py': 'def paginate(items, page, size):\n    """page is 1-based"""\n    start = page * size\n    return items[start:start + size]\n\ndef page_count(n, size):\n    return n // size\n',
               'test_pages.py': 'import unittest\nfrom pages import paginate\nclass T(unittest.TestCase):\n    def test_first(self):\n        self.assertEqual(paginate([1,2,3,4,5],1,2), [1,2])\nif __name__=="__main__": unittest.main()\n'},
              'from pages import paginate,page_count\nassert paginate([1,2,3,4,5],3,2)==[5]\nassert page_count(5,2)==3\nassert page_count(4,2)==2\nassert page_count(0,2)==0\n'),
 'log_stats': ({'stats.py': 'from parse import parse_line\n\ndef error_rate(lines):\n    rows = [parse_line(l) for l in lines]\n    errors = [r for r in rows if r["status"] > "500"]\n    return len(errors) / len(rows)\n',
                'parse.py': 'def parse_line(line):\n    method, path, status = line.split(" ")\n    return {"method": method, "path": path, "status": status}\n',
                'test_stats.py': 'import unittest\nfrom stats import error_rate\nclass T(unittest.TestCase):\n    def test(self):\n        self.assertEqual(error_rate(["GET /a 500","GET /b 200"]), 0.5)\nif __name__=="__main__": unittest.main()\n'},
               'from stats import error_rate\nassert error_rate([])==0\nassert error_rate(["GET /a 503\\n","GET /b 404\\n"])==0.5\nassert error_rate(["GET /a 500",""])==1.0\n'),
 'inventory': ({'inv.py': 'class Inventory:\n    def __init__(self):\n        self.stock = {}\n    def add(self, sku, n):\n        self.stock[sku] = n\n    def remove(self, sku, n):\n        self.stock[sku] -= n\n    def count(self, sku):\n        return self.stock[sku]\n',
                'test_inv.py': 'import unittest\nfrom inv import Inventory\nclass T(unittest.TestCase):\n    def test_add_twice(self):\n        i=Inventory(); i.add("a",2); i.add("a",3); self.assertEqual(i.count("a"),5)\n    def test_missing(self):\n        self.assertEqual(Inventory().count("zz"),0)\n    def test_over_remove(self):\n        i=Inventory(); i.add("a",1)\n        with self.assertRaises(ValueError): i.remove("a",2)\nif __name__=="__main__": unittest.main()\n'},
               'from inv import Inventory\ni=Inventory(); i.add("a",2); i.remove("a",2); assert i.count("a")==0\ntry: i.remove("nope",1); raise SystemExit(1)\nexcept ValueError: pass\n'),
}
PROMPT = 'The tests in this repository are failing, and there may be related bugs the tests do not cover (check how the code is meant to be used, including empty input). Find the causes and fix the source code. Do not edit the tests. Run the tests to confirm.'
# log_stats and others: hidden checks only assert behaviour a careful fix should have.

def agent(setup, rep):
    for name, (files, hidden) in A.items():
        root = f'{S}/agent/{setup}-{name}-{rep}'; shutil.rmtree(root, ignore_errors=True)
        work, home = root + '/work', root + '/home'
        for f, body in files.items():
            os.makedirs(os.path.dirname(f'{work}/{f}'), exist_ok=True); open(f'{work}/{f}', 'w').write(body)
        os.makedirs(home)
        subprocess.run('git init -q && git add -A && git -c user.name=t -c user.email=t@localhost commit -qm start', shell=True, cwd=work)
        env = build(0)
        env.update(HOME=home, OPENCODE_DB=home + '/oc.db', XDG_DATA_HOME=home + '/data', XDG_STATE_HOME=home + '/state', XDG_CACHE_HOME=home + '/cache', XDG_CONFIG_HOME=home + '/config')
        ocdir = H + '/.local/opt/opencode-2.6.3'
        cmd = ['bwrap', '--die-with-parent', '--ro-bind', '/', '/', '--dev', '/dev', '--proc', '/proc', '--tmpfs', H,
               '--ro-bind', ocdir, ocdir, '--bind', root, root, '--bind', S + '/cfg', S + '/cfg', '--chdir', work,
               ocdir + '/opencode', 'run', '--standalone', '--auto', PROMPT]
        t0 = time.time(); log = ''
        try:
            o = subprocess.run(cmd, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=1500); log = o.stdout + o.stderr
        except subprocess.TimeoutExpired:
            log = 'TIMEOUT'
        open(root + '/run.log', 'w').write(log)
        for f, body in files.items():
            if f.startswith('test_'): open(f'{work}/{f}', 'w').write(body)
        open(work + '/_hidden.py', 'w').write(hidden)
        res = 'PASS'
        for c in (['-m', 'unittest', '-q'], ['_hidden.py']):
            try:
                o = box(['--bind', work, '/w', '--chdir', '/w', '/usr/bin/python3', '-B'] + c, timeout=60)
                if o.returncode: res = f'FAIL {c[-1]} ' + (o.stderr.strip().splitlines() or [''])[-1][:80]; break
            except subprocess.TimeoutExpired:
                res = 'FAIL timeout'; break
        record(setup=setup, kind='agent', task=name, rep=rep, result=res, seconds=round(time.time() - t0))

# ---- images ----
MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
def shot(lines, size=15, w=900, extra=None):
    img = Image.new('RGB', (w, 40 + len(lines) * int(size * 1.6)), (24, 26, 32)); d = ImageDraw.Draw(img)
    f = ImageFont.truetype(MONO, size)
    for i, l in enumerate(lines): d.text((20, 20 + i * int(size * 1.6)), l, font=f, fill=(214, 220, 228))
    if extra: extra(d)
    b = io.BytesIO(); img.save(b, 'PNG'); return base64.b64encode(b.getvalue()).decode()

def images_tasks():
    r = random.Random(7)
    units = ['nginx', 'postgres', 'redis', 'grafana', 'jellyfin', 'mosquitto', 'caddy', 'vaultwarden']
    rows = ['NAME          CPU%   MEM(MB)  RESTARTS  PORT']
    data = {u: (r.randint(1, 99), r.randint(100, 9000), r.randint(0, 30), r.randint(1000, 9999)) for u in units}
    rows += [f'{u:<13} {a:>4} {b:>9} {c:>9}  {p}' for u, (a, b, c, p) in data.items()]
    trace = ['$ python3 sync.py', 'Traceback (most recent call last):', '  File "/srv/app/sync.py", line 88, in <module>', '    main()',
             '  File "/srv/app/sync.py", line 61, in main', '    rows = fetch(conn, since=cursor)', '  File "/srv/app/db.py", line 143, in fetch',
             '    return conn.execute(q, (since,)).fetchall()', 'sqlite3.OperationalError: no such column: updatd_at']
    code = [' 1  def total(xs):', ' 2      s = 0', ' 3      for i in range(1, len(xs)):', ' 4          s += xs[i]', ' 5      return s']
    log = [f'10:{m:02d}:{r.randint(0,59):02d} worker-{r.randint(1,4)} INFO job {r.randint(1000,9999)} done' for m in range(10, 28)]
    log[11] = '10:21:07 worker-3 ERROR job 5821 failed: disk quota exceeded'
    def bars(d):
        for i, (lab, v) in enumerate([('mon', 40), ('tue', 75), ('wed', 55), ('thu', 90), ('fri', 30)]):
            x = 80 + i * 120; d.rectangle([x, 300 - v * 2.5, x + 60, 300], fill=(90, 160, 240))
            d.text((x + 15, 310), lab, font=ImageFont.truetype(MONO, 16), fill=(230, 230, 230))
    chart = shot(['requests per day'] + [''] * 13, 16, 720, bars)
    top = max(data, key=lambda u: data[u][1])
    return [
        ('restarts', shot(rows), 'How many restarts does redis show? Reply with the number only.', rf'\b{data["redis"][2]}\b'),
        ('top_mem', shot(rows), 'Which service uses the most memory, and on which port is it? ', rf'(?s)(?=.*{top})(?=.*{data[top][3]})'),
        ('trace', shot(trace), 'What is the file name, line number and misspelled word behind this error?', r'(?s)(?=.*db\.py)(?=.*143)(?=.*updatd_at)'),
        ('code_bug', shot(code, 18, 500), 'This function should sum all elements. Which line number is wrong?', r'(?i)\b(line\s*)?3\b'),
        ('log_job', shot(log), 'Which job failed and why?', r'(?is)(?=.*5821)(?=.*quota)'),
        ('chart_max', chart, 'Which day has the tallest bar? Reply with the day only.', r'(?i)thu'),
        ('chart_min', chart, 'Which day has the shortest bar? Reply with the day only.', r'(?i)fri'),
        ('small_text', shot(['ticket ref: QX7-4093-LM', 'build id: 9f3ac1e7d2', 'expires: 2027-03-19'], 11, 420), 'What are the build id and expiry date?', r'(?s)(?=.*9f3ac1e7d2)(?=.*2027-03-19)'),
    ]

def pictures(setup, rep):
    for name, b64, q, pat in images_tasks():
        t0 = time.time()
        try:
            d = chat([{'type': 'text', 'text': q}, {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + b64}}], 6000)
            c = (d['choices'][0]['message'].get('content') or '').strip()
            res = 'PASS' if re.search(pat, c) else 'FAIL ' + ' '.join(c.split())[:150]
        except Exception as e:
            res = f'FAIL request {type(e).__name__}'
        record(setup=setup, kind='image', task=name, rep=rep, result=res, seconds=round(time.time() - t0))

only = sys.argv[1:]
for setup, base, n in (('standard', ini, 14), ('reddit', inib, 8)):
    write(base, 262144, n, ''); p, s, gtt = start()
    if s != 'loaded': print(setup, 'DID NOT LOAD', s, flush=True); stop(p); continue
    if 'smoke' in only:
        T = {k: T[k] for k in ('knapsack',)}; A = {k: A[k] for k in ('paginate',)}
        coding(setup, 0); agent(setup, 0); stop(p); break
    for rep in (1, 2):
        coding(setup, rep); agent(setup, rep)
    for rep in (1, 2, 3):
        pictures(setup, rep)
    stop(p)
print('DONE quality', flush=True)
