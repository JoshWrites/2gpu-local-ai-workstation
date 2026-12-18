"""Coding tasks: name -> (spec, reference source, generator(rng)->args tuple, buggy source or None)."""
import random, textwrap

T = {}
def task(name, spec, ref, gen, bug=None):
    ref = textwrap.dedent(ref).strip() + '\n'
    buggy = None
    if bug:
        buggy = ref
        for old, new in bug:
            assert old in buggy, (name, old)
            buggy = buggy.replace(old, new, 1)
    T[name] = (spec, ref, gen, buggy)

# ---------- write from a specification ----------
def g_expr(r):
    def e(d):
        if d > 3 or r.random() < .3:
            return str(r.randint(0, 9))
        k = r.random()
        if k < .15: return '-' + e(d + 1)
        if k < .25: return '(' + e(d + 1) + ')'
        if k < .33: return str(r.randint(1, 4)) + '**' + r.choice(['', '-']) + str(r.randint(0, 2))
        if k < .38: return '-' + str(r.randint(1, 4)) + '**2'
        return e(d + 1) + r.choice(['+', '-', '*', '/', '//', '%', ' + ', ' * ']) + e(d + 1)
    return (e(0),)
task('evaluate', "`evaluate(expr: str)` evaluates an arithmetic expression of non-negative integers with + - * / // % **, unary minus, parentheses and spaces, with exactly Python's precedence, associativity and result values. Return None if a division or modulo by zero occurs (including 0 raised to a negative power). Do not use eval, exec, compile or the ast module.",
'''
def evaluate(expr):
    try:
        return eval(expr, {"__builtins__": {}})
    except ZeroDivisionError:
        return None
''', g_expr)

def g_semver(r):
    def v():
        s = f'{r.randint(0,2)}.{r.choice([0,1,2,10])}.{r.choice([0,2,11])}'
        if r.random() < .7:
            s += '-' + '.'.join(r.choice(['alpha', 'beta', 'rc', '1', '2', '11', 'x-y', 'Alpha']) for _ in range(r.randint(1, 3)))
        if r.random() < .3: s += '+build.' + str(r.randint(0, 9))
        return s
    a = v(); b = v()
    if r.random() < .5: b = a.split('+')[0].split('-')[0] + ('-' + b.split('-', 1)[1] if '-' in b else '')
    return (a, b)
task('compare_semver', "`compare_semver(a: str, b: str) -> int` returns -1, 0 or 1 according to Semantic Versioning 2.0.0 precedence, including pre-release identifiers and build metadata rules.",
'''
def compare_semver(a, b):
    def key(v):
        v = v.split('+')[0]
        core, _, pre = v.partition('-')
        k = [tuple(int(x) for x in core.split('.'))]
        if not pre:
            k.append((1,))
        else:
            k.append((0, [(0, int(p), '') if p.isdigit() else (1, 0, p) for p in pre.split('.')]))
        return k
    x, y = key(a), key(b)
    return (x > y) - (x < y)
''', g_semver)

def g_iv(r):
    def l(n):
        out = []
        for _ in range(r.randint(0, n)):
            a = r.randint(0, 30); out.append([a, a + r.randint(0, 8)])
        return out
    return (l(7), l(5))
task('subtract_intervals', "`subtract_intervals(add, remove) -> list` takes two lists of half-open integer intervals [start, end) (unsorted, may overlap, may be empty where start == end). Return the union of `add` minus the union of `remove` as a sorted list of [start, end] lists, merged so that no two touch or overlap and none is empty.",
'''
def subtract_intervals(add, remove):
    s = set()
    for a, b in add: s.update(range(a, b))
    for a, b in remove: s.difference_update(range(a, b))
    out = []
    for x in sorted(s):
        if out and out[-1][1] == x: out[-1][1] = x + 1
        else: out.append([x, x + 1])
    return out
''', g_iv)

def g_cache(r):
    t = 0; ops = []
    for _ in range(r.randint(5, 30)):
        t += r.choice([0, 1, 1, 2, 5]); k = r.choice('abcde')
        if r.random() < .5: ops.append(['set', k, r.randint(0, 99), r.randint(1, 8), t])
        else: ops.append(['get', k, t])
    return (r.randint(1, 3), ops)
task('run_cache', "`run_cache(capacity: int, ops: list) -> list` simulates an LRU cache with expiry. Each op is ['set', key, value, ttl, now] or ['get', key, now]; `now` never decreases. An entry set at time now expires at now+ttl and counts as absent from that instant on. Expired entries are discarded before every operation, so they never occupy capacity. 'set' inserts or overwrites (new ttl) and makes the key most recently used; if the cache then holds more than capacity entries, evict the least recently used. A successful 'get' makes the key most recently used. Return the results of the 'get' ops in order, using -1 for a miss.",
'''
def run_cache(capacity, ops):
    d = {}; out = []
    for op in ops:
        now = op[-1]
        for k in [k for k, v in d.items() if v[1] <= now]: del d[k]
        if op[0] == 'set':
            _, k, v, ttl, _ = op
            d.pop(k, None); d[k] = (v, now + ttl)
            if len(d) > capacity: del d[next(iter(d))]
        else:
            k = op[1]
            if k in d:
                d[k] = d.pop(k); out.append(d[k][0])
            else:
                out.append(-1)
    return out
''', g_cache)

def g_wrap(r):
    def word(): return ''.join(r.choice('abcdefg') for _ in range(r.choice([1, 2, 3, 3, 4, 6, 9, 14])))
    paras = []
    for _ in range(r.randint(1, 3)):
        s = ''
        for i in range(r.randint(1, 12)):
            s += (r.choice([' ', ' ', '  ', '\n']) if i else '') + word()
        paras.append(s)
    return ('\n\n'.join(paras), r.randint(3, 12))
task('wrap', "`wrap(text: str, width: int) -> str` (width >= 3). Paragraphs are separated by exactly one blank line ('\\n\\n'); within a paragraph any run of whitespace is one word break. Fill lines greedily to at most `width` characters with single spaces. A word longer than `width` is split: it always starts on a new line, is cut into pieces of width-1 characters each followed by '-', and the final piece (length <= width) has no hyphen; later words may follow that final piece on the same line. Join lines with '\\n' and paragraphs with '\\n\\n'. No trailing spaces.",
'''
def wrap(text, width):
    res = []
    for para in text.split('\\n\\n'):
        lines = []; cur = ''
        for w in para.split():
            if len(w) > width:
                if cur: lines.append(cur)
                while len(w) > width:
                    lines.append(w[:width-1] + '-'); w = w[width-1:]
                cur = w
            elif not cur: cur = w
            elif len(cur) + 1 + len(w) <= width: cur += ' ' + w
            else:
                lines.append(cur); cur = w
        if cur: lines.append(cur)
        res.append('\\n'.join(lines))
    return '\\n\\n'.join(res)
''', g_wrap)

def g_cron(r):
    def f(lo, hi, pstar):
        k = r.random()
        if k < pstar: return '*'
        if k < pstar + .15: return '*/' + str(r.randint(2, max(2, (hi - lo) // 2)))
        if k < pstar + .3:
            a = r.randint(lo, hi); b = r.randint(a, hi); return f'{a}-{b}'
        if k < pstar + .4:
            a = r.randint(lo, hi); b = r.randint(a, hi); return f'{a}-{b}/{r.randint(1,4)}'
        return ','.join(str(x) for x in sorted(r.sample(range(lo, hi + 1), r.randint(1, 3))))
    expr = ' '.join([f(0, 59, .2), f(0, 23, .4), f(1, 28, .5), f(1, 12, .7), f(0, 6, .5)])
    when = f'2027-{r.randint(1,12):02d}-{r.randint(1,28):02d} {r.randint(0,23):02d}:{r.randint(0,59):02d}'
    return (expr, when)
task('next_run', "`next_run(cron: str, after: str) -> str`. `cron` has five space-separated fields: minute hour day-of-month month day-of-week (0 = Sunday). Each field is '*', '*/n', or a comma list of values, ranges 'a-b' and stepped ranges 'a-b/n'. '*/n' steps from the field's minimum. As in Vixie cron, when both day-of-month and day-of-week are restricted (neither field starts with '*'), a day matches if EITHER matches; otherwise both must match. `after` and the result are 'YYYY-MM-DD HH:MM'. Return the first matching time strictly after `after`.",
'''
from datetime import datetime, timedelta
def next_run(cron, after):
    f = cron.split()
    def parse(s, lo, hi):
        out = set()
        for part in s.split(','):
            rng, _, step = part.partition('/')
            step = int(step or 1)
            if rng == '*': a, b = lo, hi
            elif '-' in rng: a, b = map(int, rng.split('-'))
            else: a = b = int(rng)
            out.update(range(a, b + 1, step))
        return out
    mi, ho, dom, mon, dow = [parse(s, lo, hi) for s, (lo, hi) in zip(f, [(0,59),(0,23),(1,31),(1,12),(0,6)])]
    either = not f[2].startswith('*') and not f[4].startswith('*')
    day = datetime.strptime(after, '%Y-%m-%d %H:%M')
    start = day
    d = day.replace(hour=0, minute=0)
    for _ in range(3000):
        a = d.day in dom; b = (d.isoweekday() % 7) in dow
        if d.month in mon and ((a or b) if either else (a and b)):
            for h in sorted(ho):
                for m in sorted(mi):
                    t = d.replace(hour=h, minute=m)
                    if t > start: return t.strftime('%Y-%m-%d %H:%M')
        d += timedelta(days=1)
    return None
''', g_cron)

def g_csv(r):
    import csv, io
    rows = []; n = r.randint(1, 4)
    for _ in range(r.randint(1, 4)):
        rows.append([''.join(r.choice(['a', 'b', ' ', ',', '"', '\n', 'x', '1']) for _ in range(r.randint(0, 5))) for _ in range(n)])
    if n == 1:
        rows = [[c or 'z'] for c, in rows]
    s = io.StringIO()
    csv.writer(s, lineterminator=r.choice(['\n', '\r\n'])).writerows(rows)
    out = s.getvalue()
    if r.random() < .5: out = out.rstrip('\r\n')
    return (out,)
task('parse_csv', "`parse_csv(text: str) -> list[list[str]]` parses RFC 4180 style CSV without using the csv module. Fields are comma separated; records end with '\\n' or '\\r\\n' and the final terminator is optional. A field may be quoted with double quotes, in which case it may contain commas, newlines and doubled quotes (\"\" meaning one quote). Empty input gives [].",
'''
import csv, io
def parse_csv(text):
    return list(csv.reader(io.StringIO(text, newline='')))
''', g_csv)

def g_maze(r):
    h, w = r.randint(3, 7), r.randint(3, 8)
    g = [[r.choice(['.'] * 8 + ['#'] * 3) for _ in range(w)] for _ in range(h)]
    cells = r.sample([(y, x) for y in range(h) for x in range(w)], min(h * w, 8))
    marks = ['S', 'E']
    for c in 'ab'[:r.randint(0, 2)]: marks += [c, c.upper()]
    for (y, x), m in zip(cells, marks): g[y][x] = m
    return ([''.join(row) for row in g],)
task('shortest_escape', "`shortest_escape(grid: list[str]) -> int`. '#' is a wall, '.' floor, 'S' start, 'E' exit, lowercase letters are keys and the matching uppercase letter (other than S and E) is a door that can only be entered while holding that key. Keys used are only 'a' and 'b'. Keys are picked up on entering their cell and never used up. Moves are 4-directional. Return the fewest moves from S to E, or -1.",
'''
from collections import deque
def shortest_escape(grid):
    h, w = len(grid), len(grid[0])
    s = next((y, x) for y in range(h) for x in range(w) if grid[y][x] == 'S')
    q = deque([(s, frozenset(), 0)]); seen = {(s, frozenset())}
    while q:
        (y, x), k, d = q.popleft()
        if grid[y][x] == 'E': return d
        for ny, nx in ((y+1,x),(y-1,x),(y,x+1),(y,x-1)):
            if not (0 <= ny < h and 0 <= nx < w): continue
            c = grid[ny][nx]
            if c == '#' or (c in 'AB' and c.lower() not in k): continue
            nk = k | {c} if c in 'ab' else k
            if ((ny, nx), nk) not in seen:
                seen.add(((ny, nx), nk)); q.append(((ny, nx), nk, d + 1))
    return -1
''', g_maze)

def g_topo(r):
    names = 'abcdefgh'[:r.randint(2, 8)]
    d = {}
    for n in r.sample(names, r.randint(1, len(names))):
        d[n] = [m for m in names if r.random() < (.18 if m < n else .03)]
    return (d,)
task('build_order', "`build_order(deps: dict[str, list[str]]) -> list | None`. deps[x] lists what must be built before x. Names that appear only inside a list are nodes too. Return the lexicographically smallest valid order of all nodes, or None if there is a cycle (a self-dependency is a cycle). Duplicate entries in a list are allowed.",
'''
def build_order(deps):
    nodes = set(deps) | {x for v in deps.values() for x in v}
    done = []; got = set()
    while len(done) < len(nodes):
        ready = sorted(n for n in nodes - got if all(x in got for x in deps.get(n, [])))
        if not ready: return None
        done.append(ready[0]); got.add(ready[0])
    return done
''', g_topo)

def g_db(r):
    ops = []
    for _ in range(r.randint(5, 30)):
        k = r.choice('abc'); v = r.randint(0, 2)
        ops.append(r.choice([['set', k, v], ['set', k, v], ['get', k], ['delete', k], ['count', v], ['begin'], ['rollback'], ['commit']]))
    return (ops,)
task('run_db', "`run_db(ops: list) -> list` runs an in-memory key/value store with nested transactions. Ops: ['set',k,v], ['get',k], ['delete',k], ['count',v] (number of keys whose current value is v), ['begin'], ['rollback'], ['commit']. rollback discards only the innermost open transaction; commit merges only the innermost transaction into its parent. Return one entry per 'get' (value or None), per 'count' (int), and per 'rollback' or 'commit' issued with no open transaction (the string 'NO TRANSACTION'); other ops add nothing.",
'''
def run_db(ops):
    stack = [{}]; out = []
    for op in ops:
        c = op[0]
        if c == 'set': stack[-1][op[1]] = op[2]
        elif c == 'delete': stack[-1].pop(op[1], None)
        elif c == 'get': out.append(stack[-1].get(op[1]))
        elif c == 'count': out.append(sum(v == op[1] for v in stack[-1].values()))
        elif c == 'begin': stack.append(dict(stack[-1]))
        elif len(stack) == 1: out.append('NO TRANSACTION')
        elif c == 'rollback': stack.pop()
        else:
            top = stack.pop(); stack[-1] = top
    return out
''', g_db)

def g_glob(r):
    seg = lambda: ''.join(r.choice('abc.') for _ in range(r.randint(1, 3)))
    path = '/'.join(seg() for _ in range(r.randint(1, 4)))
    parts = []
    for s in path.split('/'):
        k = r.random()
        if k < .2: parts.append('**')
        elif k < .35: parts.append('*')
        elif k < .5: parts.append(s[0] + '*')
        elif k < .6: parts.append('?' + s[1:])
        elif k < .68: parts.append('[a-b]' + s[1:])
        elif k < .76: parts.append('[!a]*')
        elif k < .9: parts.append(s)
        else: parts.append(seg())
    if r.random() < .3: parts.insert(r.randint(0, len(parts)), '**')
    if r.random() < .15 and len(parts) > 1: parts.pop()
    return ('/'.join(parts), path)
task('glob_match', "`glob_match(pattern: str, path: str) -> bool` matches a whole '/'-separated path. Within a segment '*' matches any run (possibly empty) of non-'/' characters, '?' exactly one, '[a-z]' a class and '[!a-z]' a negated class (never matching '/'). A segment that is exactly '**' matches zero or more whole segments. Leading dots are not special. Do not use fnmatch, glob or pathlib matching.",
'''
from fnmatch import fnmatchcase
def glob_match(pattern, path):
    p, s = pattern.split('/'), path.split('/')
    def m(i, j):
        if i == len(p): return j == len(s)
        if p[i] == '**': return any(m(i + 1, k) for k in range(j, len(s) + 1))
        return j < len(s) and fnmatchcase(s[j], p[i]) and m(i + 1, j + 1)
    return m(0, 0)
''', g_glob)

def g_cidr(r):
    out = []
    for _ in range(r.randint(1, 8)):
        p = r.randint(26, 32); a = r.randrange(0, 512) >> (32 - p) << (32 - p)
        out.append(f'10.0.{a // 256}.{a % 256}/{p}')
    return (out,)
task('collapse', "`collapse(cidrs: list[str]) -> list[str]` returns the smallest list of IPv4 CIDR blocks covering exactly the same addresses as the input blocks (inputs are network-aligned, may overlap or repeat), sorted by address, each written 'a.b.c.d/n'. Do not use the ipaddress module.",
'''
import ipaddress
def collapse(cidrs):
    return [str(n) for n in ipaddress.collapse_addresses(ipaddress.ip_network(c) for c in cidrs)]
''', g_cidr)

def g_sky(r):
    b = []
    for _ in range(r.randint(0, 7)):
        a = r.randint(0, 20); b.append([a, a + r.randint(1, 8), r.randint(1, 6)])
    return (b,)
task('skyline', "`skyline(buildings: list[list[int]]) -> list[list[int]]`. Each building is [left, right, height] occupying [left, right). Return the key points [x, h] where the outline height changes, in increasing x, starting from height 0 and ending with a point of height 0. No buildings gives [].",
'''
def skyline(b):
    out = []; prev = 0
    for x in sorted({v for a in b for v in a[:2]}):
        h = max([h for l, r, h in b if l <= x < r], default=0)
        if h != prev: out.append([x, h]); prev = h
    return out
''', g_sky)

def g_trade(r):
    return ([r.randint(1, 20) for _ in range(r.randint(0, 10))], r.randint(0, 4), r.randint(0, 3), r.randint(0, 2))
task('max_profit', "`max_profit(prices: list[int], k: int, fee: int, cooldown: int) -> int`. You may hold at most one share. Make at most k buy/sell pairs; each completed sale costs `fee`; after selling on day i you may not buy again before day i + cooldown + 1. A share cannot be bought and sold on the same day. Return the maximum total profit (never below 0; unsold shares are worth nothing).",
'''
from functools import lru_cache
def max_profit(prices, k, fee, cooldown):
    n = len(prices)
    @lru_cache(None)
    def f(i, left, buy):
        if i >= n: return 0
        if buy is None:
            best = f(i + 1, left, None)
            if left: best = max(best, f(i + 1, left, prices[i]))
            return best
        return max(f(i + 1, left, buy), prices[i] - buy - fee + f(i + cooldown + 1, left - 1, None))
    return f(0, k, None)
''', g_trade)

def g_torus(r):
    h, w = r.randint(1, 6), r.randint(1, 6)
    return ([[int(r.random() < .35) for _ in range(w)] for _ in range(h)],)
task('torus_islands', "`torus_islands(grid: list[list[int]]) -> list[int]`. Cells equal to 1 are land. The grid wraps both horizontally and vertically, and land connects in all 8 directions. Return the sizes of the islands, largest first.",
'''
def torus_islands(g):
    h, w = len(g), len(g[0])
    land = {(y, x) for y in range(h) for x in range(w) if g[y][x] == 1}
    out = []
    while land:
        st = [land.pop()]; n = 0
        while st:
            y, x = st.pop(); n += 1
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    c = ((y + dy) % h, (x + dx) % w)
                    if c in land: land.remove(c); st.append(c)
        out.append(n)
    return sorted(out, reverse=True)
''', g_torus)

def g_free(r):
    fmt = lambda m: f'{m // 60:02d}:{m % 60:02d}'
    people = []
    for _ in range(r.randint(1, 3)):
        p = []
        for _ in range(r.randint(0, 4)):
            a = r.randrange(420, 1140, 15); p.append([fmt(a), fmt(a + r.choice([0, 15, 30, 60, 120]))])
        people.append(p)
    return (people, ['09:00', '17:00'], r.choice([15, 30, 45, 60]))
task('free_slots', "`free_slots(calendars, hours, minutes) -> list`. calendars is a list (one per person) of busy [start, end] 'HH:MM' half-open intervals, unsorted, possibly overlapping, possibly outside working hours. hours is [start, end]. Return every maximal interval within hours when nobody is busy and whose length is at least `minutes`, as [start, end] 'HH:MM' pairs in order.",
'''
def free_slots(calendars, hours, minutes):
    m = lambda s: int(s[:2]) * 60 + int(s[3:])
    f = lambda v: f'{v // 60:02d}:{v % 60:02d}'
    lo, hi = m(hours[0]), m(hours[1])
    busy = set()
    for p in calendars:
        for a, b in p: busy.update(range(m(a), m(b)))
    out = []; start = None
    for t in range(lo, hi + 1):
        free = t < hi and t not in busy
        if free and start is None: start = t
        if not free and start is not None:
            if t - start >= minutes: out.append([f(start), f(t)])
            start = None
    return out
''', g_free)

# ---------- find and fix a planted bug ----------
def g_graph(r):
    n = r.randint(2, 8)
    return (n, [[r.randrange(n), r.randrange(n), r.randint(0, 9)] for _ in range(r.randint(0, 20))], 0)
task('dijkstra', "`dijkstra(n, edges, src) -> list` returns shortest distances over directed non-negative edges [u, v, w], -1 if unreachable.",
'''
import heapq
def dijkstra(n, edges, src):
    adj = [[] for _ in range(n)]
    for u, v, w in edges: adj[u].append((v, w))
    dist = [float('inf')] * n; dist[src] = 0
    q = [(0, src)]; done = set()
    while q:
        d, u = heapq.heappop(q)
        if u in done: continue
        done.add(u)
        for v, w in adj[u]:
            if d + w < dist[v]:
                dist[v] = d + w
                heapq.heappush(q, (d + w, v))
    return [-1 if x == float('inf') else x for x in dist]
''', g_graph, bug=[('if u in done: continue\n        done.add(u)', 'if u in done: continue'), ('for v, w in adj[u]:\n            if d + w < dist[v]:', 'for v, w in adj[u]:\n            if v not in done and d + w < dist[v]:\n                done.add(v)')])

def g_win(r):
    a = [r.randint(-5, 9) for _ in range(r.randint(1, 15))]
    return (a, r.randint(1, len(a)))
task('window_max', "`window_max(a, k) -> list` returns the maximum of each length-k window.",
'''
from collections import deque
def window_max(a, k):
    q = deque(); out = []
    for i, x in enumerate(a):
        while q and a[q[-1]] <= x: q.pop()
        q.append(i)
        if q[0] <= i - k: q.popleft()
        if i >= k - 1: out.append(a[q[0]])
    return out
''', g_win, bug=[('if q[0] <= i - k', 'if q[0] < i - k')])

def g_knap(r):
    n = r.randint(0, 7)
    return ([r.randint(1, 8) for _ in range(n)], [r.randint(1, 20) for _ in range(n)], r.randint(0, 20))
task('knapsack', "`knapsack(weights, values, cap) -> int` is the 0/1 knapsack maximum value.",
'''
def knapsack(weights, values, cap):
    best = [0] * (cap + 1)
    for w, v in zip(weights, values):
        for c in range(cap, w - 1, -1):
            best[c] = max(best[c], best[c - w] + v)
    return best[cap]
''', g_knap, bug=[('range(cap, w - 1, -1)', 'range(w, cap + 1)')])

def g_search(r):
    a = sorted(r.randint(0, 9) for _ in range(r.randint(0, 12)))
    return (a, r.randint(-1, 10))
task('find_range', "`find_range(a, x) -> [first, last]` gives the first and last index of x in sorted list a, or [-1, -1].",
'''
def find_range(a, x):
    def bound(strict):
        lo, hi = 0, len(a)
        while lo < hi:
            mid = (lo + hi) // 2
            if a[mid] < x or (strict and a[mid] == x): lo = mid + 1
            else: hi = mid
        return lo
    l, r = bound(False), bound(True)
    return [l, r - 1] if l < r else [-1, -1]
''', g_search, bug=[('lo, hi = 0, len(a)', 'lo, hi = 0, len(a) - 1')])

def g_meet(r):
    out = []
    for _ in range(r.randint(0, 9)):
        a = r.randint(0, 20); out.append([a, a + r.randint(1, 6)])
    return (out,)
task('max_meetings', "`max_meetings(intervals) -> int` is the largest number of non-overlapping half-open intervals that can be chosen.",
'''
def max_meetings(intervals):
    end = float('-inf'); n = 0
    for s, e in sorted(intervals, key=lambda p: p[1]):
        if s >= end: n += 1; end = e
    return n
''', g_meet, bug=[('key=lambda p: p[1]', 'key=lambda p: (p[0], p[1])')])

def g_rot(r):
    n = r.randint(1, 6)
    return ([[r.randint(0, 9) for _ in range(n)] for _ in range(n)],)
task('rotate', "`rotate(m) -> m` rotates a square matrix 90 degrees clockwise in place and returns it.",
'''
def rotate(m):
    n = len(m)
    m.reverse()
    for i in range(n):
        for j in range(i + 1, n):
            m[i][j], m[j][i] = m[j][i], m[i][j]
    return m
''', g_rot, bug=[('range(i + 1, n)', 'range(n)')])
