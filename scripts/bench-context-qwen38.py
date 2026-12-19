#!/usr/bin/env python3
"""Long-context + KV-cache-quant bench for Qwen3.8-27B on the 7900 XTX.

Runs standalone (no sudo, no systemd units). For every KV variant and context
size it starts its own llama-server on a private port, fills the context with
real repo text hiding needle facts at known depths, and records:

  * load ok/fail, load time, VRAM after load and peak VRAM
  * prompt-processing and generation tok/s at several fill levels
  * needle recall by depth (single-fact, decoy-discrimination, two-hop)

Ladder: sizes ascend until one fails to load/run, then a short bisection
(final-fill only) narrows the limit to --refine-step tokens.

Results land in OUT/results.jsonl (raw, one record per request/event),
OUT/summary.md (tables), OUT/server-*.log, and OUT/DONE when finished.

  scripts/bench-context-qwen38.py --smoke           # ~3 min harness check
  systemd-run --user --unit=ctxbench --collect scripts/bench-context-qwen38.py
  journalctl --user -u ctxbench -f                   # or tail OUT/run.log

Stop the llama services first (llama-shutdown); the bench refuses to start if
any llama-server is running. The desktop's own GPU use (baseline) is recorded.
"""
import argparse, atexit, glob, hashlib, json, os, random, signal, subprocess
import sys, threading, time, urllib.error, urllib.request

BIN = "/usr/local/lib/llama.cpp-hip/llama-server"
MODEL_DIR = "/var/lib/ai-models/llm/qwen3.8-27b"
MODEL = f"{MODEL_DIR}/Qwen3.8-27B-UD-Q4_K_XL.gguf"
MMPROJ = f"{MODEL_DIR}/mmproj-BF16.gguf"
REPOS = os.path.expanduser("~/Documents/Repos")

p = argparse.ArgumentParser()
p.add_argument("--variants", default="q8_0:q8_0,q8_0:q4_0,q4_0:q4_0",
               help="comma list of K:V cache types")
p.add_argument("--sizes", default="32768,65536,98304,131072,163840,196608,262144")
p.add_argument("--fills", default="0.25,0.5,0.75,0.9", help="fractions of ctx to fill")
p.add_argument("--refine-step", type=int, default=16384)
p.add_argument("--no-refine", action="store_true")
p.add_argument("--no-mmproj", action="store_true")
p.add_argument("--thinking", action="store_true", help="enable thinking (slower)")
p.add_argument("--port", type=int, default=18434)
p.add_argument("--out", default=None)
p.add_argument("--smoke", action="store_true")
p.add_argument("--max-hours", type=float, default=0, help="0 = no limit")
args = p.parse_args()

if args.smoke:
    args.variants, args.sizes, args.fills, args.no_refine = "q8_0:q8_0", "8192", "0.5,0.9", True

OUT = args.out or os.path.expanduser(
    f"~/bench-results/qwen38-ctx/{time.strftime('%Y%m%d-%H%M%S')}{'-smoke' if args.smoke else ''}")
os.makedirs(OUT, exist_ok=True)
T0 = time.time()
LOG = open(f"{OUT}/run.log", "a", buffering=1)
RES = open(f"{OUT}/results.jsonl", "a", buffering=1)
BASE = f"http://127.0.0.1:{args.port}"
MAX_TOK = 3000 if args.thinking else 160
RESERVE = 1000 + MAX_TOK          # tokens kept free for question + answer
FINAL_FILL = 0.90


def log(*a):
    s = f"[{time.time()-T0:7.0f}s] " + " ".join(str(x) for x in a)
    print(s, flush=True); LOG.write(s + "\n")


def rec(**kw):
    kw["t"] = round(time.time() - T0, 1)
    RES.write(json.dumps(kw) + "\n")


# ── GPU memory (big card = the one with >20 GB) ──────────────────────────────
def find_card():
    for d in sorted(glob.glob("/sys/class/drm/card[0-9]/device")):
        try:
            if int(open(d + "/mem_info_vram_total").read()) > 20e9:
                return d
        except OSError:
            pass
    sys.exit("big GPU not found in sysfs")


CARD = find_card()


def vram_mib():
    return int(open(CARD + "/mem_info_vram_used").read()) // 2**20


class Peak(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True); self.peak = 0; self.stop = False
    def run(self):
        while not self.stop:
            try: self.peak = max(self.peak, vram_mib())
            except OSError: pass
            time.sleep(1.5)


# ── Server management ───────────────────────────────────────────────────────
SRV = None


def stop_server():
    global SRV
    if SRV and SRV.poll() is None:
        SRV.terminate()
        try: SRV.wait(30)
        except subprocess.TimeoutExpired: SRV.kill(); SRV.wait()
    SRV = None


atexit.register(stop_server)
signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))


def start_server(ctx, k, v):
    global SRV
    cmd = [BIN, "-m", MODEL, "-c", str(ctx), "-ngl", "99", "-fa", "on",
           "--cache-type-k", k, "--cache-type-v", v, "--fit", "off", "-np", "1",
           "--jinja", "--reasoning-format", "deepseek", "--host", "127.0.0.1",
           "--port", str(args.port), "--no-webui"]
    if not args.no_mmproj:
        cmd += ["--mmproj", MMPROJ]
    env = dict(os.environ, HIP_VISIBLE_DEVICES="1")
    logf = open(f"{OUT}/server-{k}-{v}-{ctx}.log", "w")
    SRV = subprocess.Popen(cmd, stdout=logf, stderr=subprocess.STDOUT, env=env)
    t = time.time()
    while time.time() - t < 900:
        if SRV.poll() is not None:
            return False, time.time() - t, f"exited rc={SRV.returncode}"
        try:
            if urllib.request.urlopen(BASE + "/health", timeout=3).status == 200:
                return True, time.time() - t, ""
        except Exception:
            pass
        time.sleep(2)
    return False, time.time() - t, "timeout waiting for /health"


def log_tail(k, v, ctx):
    try:
        lines = open(f"{OUT}/server-{k}-{v}-{ctx}.log").read().splitlines()
        hits = [l for l in lines if any(s in l.lower() for s in
                ("out of memory", "failed to allocate", "error", "cudamalloc", "hipmalloc"))]
        return " | ".join((hits or lines)[-3:])[:400]
    except OSError:
        return ""


def post(path, body, timeout=3600):
    req = urllib.request.Request(BASE + path, json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def ntok(text):
    return len(post("/tokenize", {"content": text, "add_special": False}, 600)["tokens"])


# ── Corpus and needles ──────────────────────────────────────────────────────
def load_pool():
    seen, files = set(), []
    for root, dirs, names in os.walk(REPOS):
        dirs[:] = [d for d in dirs if d not in ("node_modules", ".venv", ".git", "test-corpora", "venv")
                   and root.count(os.sep) - REPOS.count(os.sep) < 4]
        for n in names:
            if n.endswith(".md"):
                fp = os.path.join(root, n)
                try:
                    if os.path.getsize(fp) < 2048: continue
                    txt = open(fp, errors="ignore").read()
                except OSError: continue
                h = hashlib.sha1(txt.encode()).hexdigest()
                if h not in seen:
                    seen.add(h); files.append((h, fp, txt))
    files.sort()
    paras = []
    for _, fp, txt in files:
        paras.append(f"## File: {os.path.relpath(fp, REPOS)}")
        paras += [x for x in txt.split("\n\n") if x.strip()]
    return paras


WORDS = ["HERON", "ORCHID", "SABLE", "TUNDRA", "FALCON", "MARROW", "QUARTZ", "LANTERN",
         "VELVET", "CINDER", "AMBER", "BRACKEN", "COBALT", "DAHLIA", "EMBER", "FJORD"]
NAMES = ["Quillon", "Brannock", "Tessaly", "Orrin", "Valdane", "Merrow", "Kestrel", "Ilvane",
         "Dunmere", "Harlow", "Pellam", "Sorrel", "Wystan", "Yarrow", "Corvane", "Ashgrove"]


def make_needles(seed=7):
    r = random.Random(seed)
    names = NAMES[:]; r.shuffle(names)
    def code(): return f"{r.choice('ABCDEFGHJKLMNPQRSTVWXZ')}{r.choice('ABCDEFGHJKLMNPQRSTVWXZ')}-{r.randint(1000,9999)}-{r.choice(WORDS)}"
    singles = []
    for depth in (0.10, 0.30, 0.50, 0.70, 0.85):
        n, c = names.pop(), code()
        dn, dc = names.pop(), code()
        singles.append(dict(kind="single", depth=depth, expect=c, decoy=dc,
            text=f"[Maintenance note] The calibration code for Pump Station {n} is {c}.",
            decoy_text=f"[Maintenance note] The calibration code for Pump Station {dn} is {dc}.",
            q=f"What is the calibration code for Pump Station {n}? Answer with the code only."))
    person, depot, c = names.pop(), names.pop(), code()
    hop = dict(kind="twohop", depth=0.20, depth2=0.80, expect=c,
        text=f"[Staffing note] Operator {person} is assigned to Harbor Depot {depot}.",
        text2=f"[Facilities note] The door code at Harbor Depot {depot} is {c}.",
        q=f"What is the door code at the Harbor Depot where Operator {person} is assigned? Answer with the code only.")
    return singles, hop


def build_doc(pool, ctx):
    """Return (paras, needle_index) with total tokens ~= FINAL_FILL*ctx - RESERVE."""
    target = int(FINAL_FILL * ctx) - RESERVE
    sample = "\n\n".join(pool[:400])[:120000]
    cpt = len(sample) / max(1, ntok(sample))
    L = int(target * cpt)
    singles, hop = make_needles()
    marks = []   # (char_depth, text, key)
    for i, s in enumerate(singles):
        marks.append((s["depth"], s["text"], ("s", i)))
        marks.append((min(0.98, s["depth"] + 0.03), s["decoy_text"], ("d", i)))
    marks.append((hop["depth"], hop["text"], ("h", 0)))
    marks.append((hop["depth2"], hop["text2"], ("h", 1)))
    marks.sort()
    paras, idx, chars, mi, pi = [], {}, 0, 0, 0
    while chars < L:
        while mi < len(marks) and chars >= marks[mi][0] * L:
            paras.append(marks[mi][1]); idx[marks[mi][2]] = len(paras) - 1; chars += len(marks[mi][1]); mi += 1
        paras.append(pool[pi % len(pool)]); chars += len(paras[-1]); pi += 1
    return paras, idx, singles, hop, cpt


def prefix_for(paras, frac_of_final, cpt, ctx):
    """Paragraph prefix whose token count is just under frac*ctx - RESERVE."""
    target = int(frac_of_final * ctx) - RESERVE
    n = len(paras)
    for _ in range(5):
        text = "\n\n".join(paras[:n])
        t = ntok(text)
        if t <= target and t >= target * 0.97:
            return n, text, t
        # rescale paragraph count by token ratio
        n = max(1, min(len(paras), int(n * target / max(t, 1) * 0.995)))
    text = "\n\n".join(paras[:n])
    return n, text, ntok(text)


# ── One stage ────────────────────────────────────────────────────────────────
def ask(prefix, question, expect=None, decoy=None, kind="", maxtok=None):
    body = {"model": "x", "temperature": 0, "max_tokens": maxtok or MAX_TOK, "cache_prompt": True,
            "chat_template_kwargs": {"enable_thinking": bool(args.thinking)},
            "messages": [{"role": "user", "content": f"{prefix}\n\n---\n{question}"}]}
    t = time.time()
    try:
        r = post("/v1/chat/completions", body)
    except urllib.error.HTTPError as e:
        return dict(kind=kind, error=f"HTTP {e.code}: {e.read()[:300]!r}")
    except Exception as e:
        return dict(kind=kind, error=repr(e)[:300])
    m = r["choices"][0]["message"]; c = (m.get("content") or "").strip(); tm = r.get("timings", {})
    out = dict(kind=kind, answer=c[:300], finish=r["choices"][0].get("finish_reason"),
               prompt_tokens=r["usage"]["prompt_tokens"], wall_s=round(time.time() - t, 1),
               cache_n=tm.get("cache_n"), prompt_n=tm.get("prompt_n"), prompt_ms=tm.get("prompt_ms"),
               pp_tps=round(tm["prompt_n"] / tm["prompt_ms"] * 1000, 1) if tm.get("prompt_ms") and tm.get("prompt_n", 0) > 50 else None,
               tg_tps=round(tm.get("predicted_per_second", 0), 1), predicted_n=tm.get("predicted_n"))
    if expect is not None:
        out["correct"] = expect.lower() in c.lower()
        out["decoy_hit"] = bool(decoy) and decoy.lower() in c.lower()
    return out


def run_ctx(pool, k, v, ctx, fills, refine=False):
    var = f"{k}:{v}"
    base = vram_mib()
    ok, secs, why = start_server(ctx, k, v)
    if not ok:
        tail = log_tail(k, v, ctx)
        rec(event="load", variant=var, ctx=ctx, ok=False, why=why, tail=tail, vram_base_mib=base)
        log(f"{var} ctx={ctx}: LOAD FAILED ({why}) {tail}")
        stop_server(); time.sleep(5)
        return False
    pk = Peak(); pk.start(); time.sleep(2)
    after_load = vram_mib()
    rec(event="load", variant=var, ctx=ctx, ok=True, load_s=round(secs, 1), vram_after_load_mib=after_load, vram_base_mib=base)
    log(f"{var} ctx={ctx}: loaded in {secs:.0f}s, VRAM {after_load} MiB (base {base})")
    paras, idx, singles, hop, cpt = build_doc(pool, ctx)
    survived = True
    for f in fills:
        if not survived: break
        n, text, toks = prefix_for(paras, f, cpt, ctx)
        have = lambda key: key in idx and idx[key] < n
        qs = [("single", i, s["q"], s["expect"], s["decoy"], s["depth"]) for i, s in enumerate(singles) if have(("s", i))]
        if have(("h", 0)) and have(("h", 1)):
            qs.append(("twohop", 0, hop["q"], hop["expect"], None, hop["depth2"]))
        if not qs:
            qs = [("speed", 0, "Count from 1 to 60 separated by single spaces and write nothing else.", None, None, None)]
        log(f"{var} ctx={ctx} fill={f}: prompt ~{toks} tok, {len(qs)} questions")
        first = True
        for kind, i, q, exp, decoy, depth in qs + [("speed", 0, "Count from 1 to 60 separated by single spaces and write nothing else.", None, None, None)]:
            res = ask(text, q, exp, decoy, kind, 200 if kind == "speed" else None)
            res.update(event="ask", variant=var, ctx=ctx, fill=f, depth=depth, first_at_fill=first,
                       doc_tokens=toks, vram_now_mib=vram_mib(), vram_peak_mib=pk.peak)
            rec(**res); first = False
            if "error" in res:
                log(f"  ERROR {res['error']}")
                survived = SRV is not None and SRV.poll() is None
                if not survived:
                    rec(event="crash", variant=var, ctx=ctx, fill=f, tail=log_tail(k, v, ctx))
                    log(f"  server died: {log_tail(k, v, ctx)}")
                break
            log(f"  {kind:6s} depth={depth} -> {res.get('answer','')[:40]!r} "
                f"{'OK' if res.get('correct') else ('--' if exp is None else 'MISS')} "
                f"pp={res.get('pp_tps')} tg={res.get('tg_tps')}")
    pk.stop = True
    rec(event="ctx_done", variant=var, ctx=ctx, survived=survived, vram_peak_mib=pk.peak)
    stop_server(); time.sleep(5)
    return survived


# ── Summary ──────────────────────────────────────────────────────────────────
def summarize():
    rows = [json.loads(l) for l in open(f"{OUT}/results.jsonl")]
    L = [f"# Qwen3.8-27B context bench — {time.strftime('%Y-%m-%d %H:%M')}", "",
         f"thinking={'on' if args.thinking else 'off'}, mmproj={'no' if args.no_mmproj else 'yes'}, "
         f"fit=off, np=1, fa=on, temp=0. Desktop VRAM baseline: see load rows.", "",
         "## Loads", "", "| variant | ctx | ok | load s | VRAM after load MiB | peak MiB | note |", "|---|---|---|---|---|---|---|"]
    peaks = {(r["variant"], r["ctx"]): r.get("vram_peak_mib") for r in rows if r.get("event") == "ctx_done"}
    for r in rows:
        if r.get("event") == "load":
            L.append(f"| {r['variant']} | {r['ctx']} | {'yes' if r['ok'] else 'NO'} | {r.get('load_s','')} | "
                     f"{r.get('vram_after_load_mib','')} | {peaks.get((r['variant'], r['ctx']),'')} | {r.get('why','')} {r.get('tail','')[:120]} |")
    L += ["", "## Speed by fill (first question at each fill = prompt processing; speed row = generation)", "",
          "| variant | ctx | fill | doc tok | pp tok/s | tg tok/s |", "|---|---|---|---|---|---|"]
    for r in rows:
        if r.get("event") == "ask" and r.get("kind") == "speed" and "error" not in r:
            pp = next((x.get("pp_tps") for x in rows if x.get("event") == "ask" and x.get("first_at_fill") and
                       (x["variant"], x["ctx"], x["fill"]) == (r["variant"], r["ctx"], r["fill"])), None)
            L.append(f"| {r['variant']} | {r['ctx']} | {r['fill']} | {r['doc_tokens']} | {pp} | {r['tg_tps']} |")
    L += ["", "## Needle recall (correct/asked) by depth; decoy hits in brackets", "",
          "| variant | ctx | fill | depth | kind | correct | answer |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        if r.get("event") == "ask" and r.get("kind") in ("single", "twohop"):
            L.append(f"| {r['variant']} | {r['ctx']} | {r['fill']} | {r['depth']} | {r['kind']} | "
                     f"{'yes' if r.get('correct') else 'NO'}{' [decoy]' if r.get('decoy_hit') else ''} | `{r.get('answer','')[:40]}` |")
    open(f"{OUT}/summary.md", "w").write("\n".join(L) + "\n")


# ── Main ─────────────────────────────────────────────────────────────────────
def main():
    r = subprocess.run(["pgrep", "-x", "llama-server"], capture_output=True)
    if r.stdout.strip():
        sys.exit("a llama-server is running; run llama-shutdown first")
    for f in (BIN, MODEL) + (() if args.no_mmproj else (MMPROJ,)):
        if not os.path.exists(f): sys.exit(f"missing {f}")
    ver = subprocess.run([BIN, "--version"], capture_output=True, text=True)
    rec(event="start", args=vars(args), version=(ver.stdout + ver.stderr).strip()[:200], vram_base_mib=vram_mib())
    log(f"out={OUT} baseline VRAM={vram_mib()} MiB; loading corpus")
    pool = load_pool()
    log(f"corpus: {len(pool)} paragraphs, {sum(map(len, pool))/1e6:.1f} MB")
    sizes = [int(x) for x in args.sizes.split(",")]
    fills = [float(x) for x in args.fills.split(",")]
    deadline = T0 + args.max_hours * 3600 if args.max_hours else None
    for var in args.variants.split(","):
        k, v = var.split(":")
        good = 0
        bad = None
        for ctx in sizes:
            if deadline and time.time() > deadline: log("time limit reached"); break
            if run_ctx(pool, k, v, ctx, fills): good = ctx
            else: bad = ctx; break
        if bad and good and not args.no_refine:
            lo, hi = good, bad
            while hi - lo > args.refine_step:
                mid = (lo + hi) // 2 // 4096 * 4096
                log(f"{var}: refining between {lo} and {hi}: trying {mid}")
                if run_ctx(pool, k, v, mid, [FINAL_FILL], refine=True): lo = mid
                else: hi = mid
            rec(event="limit", variant=var, max_ok=lo, first_fail=hi)
            log(f"{var}: LIMIT ~{lo} (fails at {hi})")
        elif bad is None and good:
            rec(event="limit", variant=var, max_ok=good, first_fail=None)
            log(f"{var}: all sizes ok up to {good}")
        summarize()
    summarize()
    open(f"{OUT}/DONE", "w").write(time.strftime("%F %T\n"))
    log("DONE")


main()
