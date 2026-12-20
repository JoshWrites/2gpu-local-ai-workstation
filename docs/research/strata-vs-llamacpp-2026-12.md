# Strata vs llama.cpp for Qwen4-35B-A3B (2026-12-20)

**Outcome:** Strata with UD-IQ4_XS was adopted the same day (1M default, 400K to save RAM).
The first part below records the earlier Q4_K_M comparison; the XS results follow it.
See "Current setup" in the README.

Strata 0.2.35 (engine 0.1.85, HIP rx7900) against the live `qwen4-fast` / `qwen4-long` presets
(llama.cpp b13441, HIP). Same Unsloth UD-Q4_K_M files, same client-side timing
(`qwen4-bench-data/strata/bench.py`). RX 7900 XTX only, no MTP, Strata at default settings.

| | llama 400K | Strata 400K | llama 768K | Strata 768K |
|---|---|---|---|---|
| Write, short chat (t/s) | 58-62 | 81-84 | 46-49 | 86-88 |
| Read 18K prompt (t/s) | 1845 | 1855 first, 4035 second | 723 | 3840-3930 |
| Read 143K prompt (t/s) | 1341 | 3700 | 617 | 3778 |
| Read 488K prompt (t/s) | - | - | 423 (19 min) | 2933 (2.8 min) |
| Image shapes / small text (direct API) | 12/12, 12/12 | 12/12, 12/12 | 12/12, 12/12 | 12/12, 12/12 |
| Tool calls + edits (direct API) | 6/6, 4/4 | 6/6, 4/4 | 6/6, 4/4 | 6/6, 4/4 |

Passphrase found in every long prompt. Follow-up turns at 105K reused the cache on both.

opencode 2.6.3 against Strata 400K: library tool 3/3, create-and-run 3/3. Images without the
system line: 3/8, then 15/16, then 12/12 after a restart (the 3/8 is unexplained). With the
line: 16/16. Replay of one captured request: 22/24 without, 24/24 with.

## Caveats
- At test time the router plugin (image line, model loading) acted only on `llama-primary`; it now covers `strata` too.
- Strata cannot sit behind the llama.cpp router: it needs its own service and port.
- 5 GiB of the 24 GiB card stayed free: a 17 GiB allocation failed and the expert cache shrank.
- Host RAM: swap filled (7 of 7 GiB) during the 768K run. Strata keeps a ~9 GiB conversation cache.
- Strata warns that positions past 262144 are beyond the trained context and suggests YaRN scaling. The
  model card (native 1,048,576) and the GGUF header (context_length 1048576, no rope scaling) say otherwise,
  so leave scaling off. Recall past 262144 was tested, answer quality was not.
- Answer quality, long agent sessions, and stability over days were not tested.
- Open upstream: XTX page fault restoring parked conversations (issue 10402).
- MTP (2.7 GB extra download) and expert cache tuning not tried.
- The earlier note calling Strata a JetBrains, NVIDIA-only engine does not match
  github.com/Niko1221/Strata, which supports AMD.

## Where it lives
`strata` in `~/.local/bin`, engine in `~/.local/share/strata`, prepared files (23 GB), venv and
configs in `~/strata-test`. Start: `~/strata-test/strata.sh <config.json>` (port 8089); 400K
config is `strata-qwen4-35b-a3b-ud-q4_k_m.json` in `~/.local/share/strata/terminal/current`,
768K is `~/strata-test/strata-768k.json`.

## UD-IQ4_XS on both engines, 400K / 768K / 1M (2026-12-20, later run)

Same harness (`bench.py`, results in `qwen4-bench-data/strata/results.jsonl`, tags `*-xs-*`), no drafter.
llama.cpp used the preset settings (experts cached) at 400K and 768K; at 1M the cache does
not fit, so `n-cpu-moe = 40`.

| | llama 400K | Strata 400K | llama 768K | Strata 768K | llama 1M | Strata 1M |
|---|---|---|---|---|---|---|
| Write, short chat t/s | 64-69 | 103-108 | 58-61 | 109-115 | 32 | 111-115 |
| Read 18K t/s | 1968-2048 | 1785-1981 | 826-832 | 2074-2077 | 691-723 | 2062-2068 |
| First read of 105K, s | 67 | 49 | 144 | 49 | not recorded here | 49 |
| Read 143K t/s | 1440 | 2093 | 685 | 2113 | 611 | 2113 |
| Read 488K | - | - | 432 t/s (19 min) | 1813 t/s (4.5 min) | - | - |
| Read 966K | - | - | - | - | stopped, not measured | 1519 t/s (10.6 min) |

- Passphrase found in every long prompt that ran. Direct-API images 12/12 shapes and 12/12
  text lines on all six.
- Tool calls on Strata XS: one miss at 400K (5/6) and one edit miss at 1M (3/4); five
  repeats at 400K gave 30/30 calls and 20/20 edits.
- opencode 2.6.3 on Strata XS 400K: library tool 3/3, edit+shell 3/3. Images without the
  system line 7/8 then 12/12; with it 24/24.
- llama.cpp 768K: writing fell to 2.1 t/s for the reply after the 488K read. Not explained.
- Against Q4_K_M on Strata, XS writes about 30% faster and reads long prompts more slowly
  (143K 68 s vs about 39 s; 488K 4.5 min vs 2.8 min).
- RAM in use at the end of Strata runs: 31 GB (400K), 36 GB (768K), 39 GB (1M) of 62.
- Quality of XS on Strata is not measured. The earlier game build test (llama.cpp) favoured
  XS over Q4_K_XL, not over Q4_K_M.
