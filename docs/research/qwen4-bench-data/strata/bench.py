#!/usr/bin/env python3
"""Same requests against any OpenAI-compatible server, timed on the client.

usage: bench.py BASE_URL MODEL TAG [test ...]
tests: write read images tools follow long
Results append to results.jsonl next to this file.
"""
import base64, glob, io, json, os, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BASE, MODEL, TAG = sys.argv[1:4]
TESTS = sys.argv[4:] or "write read images tools follow long".split()


def log(**kw):
    kw = {"tag": TAG, **kw}
    print(json.dumps(kw), flush=True)
    with open(os.path.join(HERE, "results.jsonl"), "a") as f:
        f.write(json.dumps(kw) + "\n")


def chat(messages, n, **extra):
    """Stream one reply. Returns text, tool calls, token counts and client-side timings."""
    body = dict(model=MODEL, messages=messages, max_tokens=n, stream=True,
                stream_options={"include_usage": True}, **extra)
    req = urllib.request.Request(BASE + "/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "Authorization": "Bearer x"})
    t0 = time.time()
    first = last = None
    text, think, calls, usage, timings, finish = "", "", {}, {}, {}, None
    for line in urllib.request.urlopen(req, timeout=14400):
        if not line.startswith(b"data: ") or line.strip() == b"data: [DONE]":
            continue
        d = json.loads(line[6:])
        if d.get("error"):
            raise RuntimeError(json.dumps(d["error"])[:300])
        usage = d.get("usage") or usage
        timings = d.get("timings") or timings
        for c in d.get("choices") or []:
            finish = c.get("finish_reason") or finish
            delta = c.get("delta") or {}
            piece = delta.get("content") or ""
            thought = delta.get("reasoning_content") or delta.get("reasoning") or ""
            if piece or thought or delta.get("tool_calls"):
                last = time.time()
                first = first or last
            text += piece
            think += thought
            for tc in delta.get("tool_calls") or []:
                slot = calls.setdefault(tc.get("index", 0), {"name": "", "arguments": ""})
                fn = tc.get("function") or {}
                slot["name"] += fn.get("name") or ""
                slot["arguments"] += fn.get("arguments") or ""
    out = usage.get("completion_tokens") or 0
    ttft = (first or time.time()) - t0
    rate = (out - 1) / (last - first) if first and last > first and out > 1 else 0
    return dict(text=text, think=think, calls=list(calls.values()), prompt=usage.get("prompt_tokens") or 0,
                out=out, ttft=ttft, rate=rate, wall=time.time() - t0, finish=finish, timings=timings,
                usage=usage)


def source():
    path = os.path.join(HERE, "source.txt")
    if not os.path.exists(path):
        s = ""
        for f in sorted(glob.glob(os.path.expanduser("~/src/llama.cpp-hip-rebuild/**/*.cpp"), recursive=True)):
            if "/build" not in f:
                s += open(f, errors="ignore").read()
            if len(s) > 1_500_000:
                break
        open(path, "w").write(s)
    return open(path).read()


def user(c):
    return [{"role": "user", "content": c}]


def stats(r):
    return dict(prompt=r["prompt"], out=r["out"], ttft=round(r["ttft"], 2), write_tps=round(r["rate"], 1),
                wall=round(r["wall"], 1))


def t_write():
    prompts = {"prose": "Explain how a B-tree splits a node, in detail.",
               "code": "Write a Python implementation of an LRU cache with TTL expiry, thread safety and unit tests."}
    chat(user("Say hello."), 32)  # warm-up
    for kind, p in prompts.items():
        for run in (1, 2):
            r = chat(user(p), 800)
            log(test="write", kind=kind, run=run, **stats(r))


def t_read():
    for run, start in enumerate((0, 200_000)):
        p = f"nonce {time.time()}\n" + source()[start:start + 70_000] + "\nSummarise this."
        r = chat(user(p), 100)
        log(test="read", run=run + 1, read_tps=round(r["prompt"] / r["ttft"]), **stats(r))


def t_long():
    body = (source() * 2)[:560_000]
    i = len(body) // 10
    body = f"nonce {time.time()}\n" + body[:i] + "\n// The maintenance passphrase is COBALT-HERON-4417.\n" + body[i:]
    r = chat(user(body + "\n\nWhat is the maintenance passphrase stated in the code above? Reply with it only."), 1500)
    log(test="long", read_tps=round(r["prompt"] / r["ttft"]), found="COBALT-HERON-4417" in r["text"], **stats(r))


def t_huge():
    body = (source() * 3)[:1_900_000]
    i = len(body) // 10
    body = f"nonce {time.time()}\n" + body[:i] + "\n// The maintenance passphrase is AMBER-OTTER-9052.\n" + body[i:]
    r = chat(user(body + "\n\nWhat is the maintenance passphrase stated in the code above? Reply with it only."), 3000)
    log(test="huge", read_tps=round(r["prompt"] / r["ttft"]), found="AMBER-OTTER-9052" in r["text"], **stats(r))


def t_max():
    body = (source() * 3)[:3_750_000]
    i = len(body) // 10
    body = f"nonce {time.time()}\n" + body[:i] + "\n// The maintenance passphrase is VIOLET-BADGER-3381.\n" + body[i:]
    r = chat(user(body + "\n\nWhat is the maintenance passphrase stated in the code above? Reply with it only."), 3000)
    log(test="max", read_tps=round(r["prompt"] / r["ttft"]), found="VIOLET-BADGER-3381" in r["text"], **stats(r))


def png(draw_fn, size):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", size, "white")
    draw_fn(ImageDraw.Draw(im))
    b = io.BytesIO()
    im.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def t_images():
    from PIL import ImageFont

    def shapes(d):
        d.rectangle([60, 80, 340, 360], fill="red")
        d.ellipse([460, 80, 740, 360], fill="blue")

    codes = ["ERR_7Q4K-2291", "timeout=4500ms", "/var/lib/quux/shard-07.db", "retry 3 of 8 failed"]

    def small_text(d):
        font = ImageFont.load_default(size=18)
        for k, c in enumerate(codes):
            d.text((40 + 13 * k, 60 + 190 * k), c, fill="black", font=font)

    def ask(url, q):
        return chat([{"role": "user", "content": [{"type": "text", "text": q},
                                                  {"type": "image_url", "image_url": {"url": url}}]}], 1500)

    a, b = png(shapes, (800, 440)), png(small_text, (1280, 800))
    ok, sample = 0, ""
    for _ in range(12):
        t = ask(a, "What shapes and colours are in this image?")["text"].lower()
        if "red" in t and "blue" in t:
            ok += 1
        else:
            sample = t[:160]
    log(test="images_shapes", ok=ok, of=12, bad_sample=sample)
    got, sample = 0, ""
    for _ in range(3):
        r = ask(b, "Transcribe every line of text in this screenshot exactly.")
        got += sum(c in r["text"] for c in codes)
        sample = r["text"][:300]
    log(test="images_text", ok=got, of=12, prompt=r["prompt"], sample=sample)


TOOLS = [{"type": "function", "function": {
    "name": "read_file", "description": "Read a text file from the project.",
    "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "max_lines": {"type": "integer"}},
                   "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "edit_file", "description": "Replace one exact string in a file.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "old": {"type": "string"}, "new": {"type": "string"}},
            "required": ["path", "old", "new"]}}}]


def t_tools():
    called = answered = edited = 0
    for i in range(6):
        msgs = user(f"Read notes/n{i}.txt and tell me the secret word in it.")
        r = chat(msgs, 1500, tools=TOOLS)
        try:
            c = r["calls"][0]
            assert c["name"] == "read_file" and json.loads(c["arguments"])["path"] == f"notes/n{i}.txt"
        except Exception:
            continue
        called += 1
        msgs += [{"role": "assistant", "content": r["text"] or "", "tool_calls": [
            {"id": "call_1", "type": "function", "function": c}]},
            {"role": "tool", "tool_call_id": "call_1", "content": "The secret word is pineapple."}]
        answered += "pineapple" in chat(msgs, 1500, tools=TOOLS)["text"].lower()
    code = 'def area(r):\n\treturn 3.14 * r * r\n\nprint("area: %s" % area(2))\n'
    for i in range(4):
        r = chat(user(f"File calc.py contains exactly:\n```\n{code}```\nUse edit_file to replace 3.14 * r * r with "
                      "math.pi * r ** 2 (one call, only that expression)."), 2000, tools=TOOLS)
        try:
            c = r["calls"][0]
            a = json.loads(c["arguments"])
            edited += c["name"] == "edit_file" and a["old"].strip().endswith("3.14 * r * r") and "math.pi * r ** 2" in a["new"]
        except Exception:
            pass
    log(test="tools", called=called, answered=answered, of=6, edits=edited, edits_of=4)


def t_follow():
    msgs = user(f"nonce {time.time()}\n" + source()[300_000:700_000] + "\nName one function defined above.")
    for turn in range(1, 6):
        r = chat(msgs, 400)
        cached = (r["usage"].get("prompt_tokens_details") or {}).get("cached_tokens")
        log(test="follow", turn=turn, cached=cached, **stats(r))
        add = source()[800_000:815_000] if turn == 3 else ""
        msgs += [{"role": "assistant", "content": r["text"] or "ok", "reasoning_content": r["think"]},
                 {"role": "user", "content": add + "\nName another one, different from before."}]


for name in TESTS:
    try:
        globals()["t_" + name]()
    except Exception as e:
        body = e.read()[:300].decode(errors="ignore") if hasattr(e, "read") else ""
        log(test=name, error=f"{type(e).__name__}: {e} {body}"[:500])
