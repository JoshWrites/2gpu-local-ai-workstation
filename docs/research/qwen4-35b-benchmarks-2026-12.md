# Qwen4-35B-A3B on the 2-GPU workstation: tests and findings (December 2026)

Written so these tests do not need to be rerun. Raw logs and the scripts that produced
them are in [qwen4-bench-data/](qwen4-bench-data/). Sections marked **PENDING** were
still running when this was written.

## 1. Bottom line so far

| Question | Answer |
|---|---|
| Best measured setup at 256K with reading speed counted | UD-IQ4_XS, experts 8 layers on CPU, no cache, no drafter (68 t/s write, 2265 t/s read) |
| Biggest single gain at 512K to 768K | llama.cpp MoE expert cache (`--moe-cache-fit`) |
| Put experts on the 5700 XT? | **No.** Loses to the expert cache, and costs the helper servers |
| Move the desktop off the 7900 for speed? | **No.** It holds about 390 MiB; 1 GiB is worth 0-2 t/s |
| MTP drafter | n-max 1: small gain, slower reads. n-max 2: +18% write at 256K, slower reads |
| 1M context | Only without the cache, with little to spare. Use 768K |
| Need ROCm? | No, but Vulkan is up to about 40% slower |
| Answer quality, Q4_K_XL vs IQ4_XS | Not properly measured. Game build test favours IQ4_XS (small sample) |

## Final presets (supersedes the table in section 1)

Both use UD-Q4_K_M, `moe-cache-fit`, `fit-target 2048`, `threads 12`, no drafter.
Exact settings: `configs/opencode2/qwen4-preset.ini`; install with
`sudo sh configs/opencode2/install-qwen4-presets.sh`.

| Preset | Context | batch/ubatch | Write | Read | Long read | First load of 127K | Images |
|---|---|---|---|---|---|---|---|
| `qwen4-fast` | 393216 | 4096 | 60 | 1811 | 1147 | 111 s | 12/12 |
| `qwen4-long` | 786432 | 1024 | 49 | 719 | 569 | not measured | 9/12 |

Image figures are without the system line that the opencode router plugin now adds.
MTP was rejected: with ubatch 4096 it left 767 MiB of cache and wrote at 31 t/s.

## 2. Machine and software

- RX 7900 XTX 24 GiB (PCI 0f:00.0, sysfs card2, boot VGA). `HIP_VISIBLE_DEVICES=1`.
- RX 5700 XT 8 GiB (PCI 06:00.0, card1). Runs the secondary (Qwen3-4B, :11435) and embed
  (e5, :11437) servers, about 5.5 GiB. Behind the chipset: one hop is PCIe 8 GT/s x4.
- Ryzen 9 5950X (16 cores), 62 GiB DDR4.
- Kubuntu 24.04.5, kernel 6.17.0-23, ROCm 7.2.1, Mesa 25.2.8, X11.
- llama.cpp tag b13441: `/usr/local/lib/llama.cpp-hip/llama-server` (HIP only) and
  `~/src/llama.cpp-hip-rebuild/build-b13441-hipvk` (HIP + Vulkan).
- opencode 2.6.3.

## 3. Models tested

| Name here | Files | Size |
|---|---|---|
| Standard (Q4_K_XL) | unsloth UD-Q4_K_XL, 2 shards | 36.2 GB |
| Reddit (IQ4_XS) | unsloth UD-IQ4_XS, 2 shards, settings from a Reddit post | 32.0 GB |
| Q4_K_M | unsloth UD-Q4_K_M, 2 shards | 35.2 GB |
| Vision | mmproj-BF16.gguf (shared) | 0.9 GB |
| DFlash2 drafter | dflash-Qwen4-35B-A3B-Q4_K_M.gguf (Apache 2.0) | 0.24 GB |

All under `/var/lib/ai-models/llm/qwen4-35b-a3b*/`, checksums verified.

Common server settings: `ctx-checkpoints`/`cache-reuse` as in the data folder's ini files,
`flash-attn on`, KV `q8_0`, `parallel 1`, `jinja`, `reasoning-format deepseek`,
`image-min-tokens 1536`, `threads 16`. Standard and Q4_K_M: batch/ubatch 1024.
Reddit: batch/ubatch 2048 (1024 at 1M, see 8). Temperature was never changed.

## 4. How things were measured

- **Write (t/s):** 600-token answer to "Explain how a B-tree splits a node". In cache
  rounds, "warm" is the second run; tables show warm.
- **Read (t/s):** processing an 18K-token prompt.
- **Long read:** a source-code prompt with a planted passphrase. Phase 2 used 80% of the
  context; later rounds cap it at about 175K tokens. **Only compare equal prompt sizes.**
- **Images:** the same captured opencode request (red and blue shapes) sent 12 times.
  It has no system note. It proves the image arrived, not that the model reads well.
- **Tool calls:** `opencode run` reading a file through the library MCP, 3 times.
- **Fits:** loaded, at least 700 MiB free on the 7900 and under 500 MiB spill to GTT
  (cache rounds use llama.cpp's own fit margin instead).

## 5. Results without the expert cache

`n` = layers whose experts run on the CPU (`--n-cpu-moe`). Write / read in t/s.

| Context | Standard n | Standard | Reddit n | Reddit |
|---|---|---|---|---|
| 128K | 12 | 55 / 1362 | 2 | 75 / 2822 |
| 256K | 14 | 51 / 1299 | 8 | 68 / 2265 |
| 512K | 24 | 34 / 903 | 22 | 50 / 1566 |
| 768K | 32 | 31 / 696 | 36 | 35 / 1169 |
| 1M | 40 | 26 / 583 | 40 (ub 1024) | 31 / 678 |

Long reads (prompt tokens: read t/s):

| Context | Prompt | Standard | Reddit |
|---|---|---|---|
| 128K | 86K | 1153 | 1999 |
| 256K | 175K | 840 | 1261 |
| 512K | 346K | 308 | 714 |
| 768K | 525K | 241 | 490 |
| 1M | 715K | 298 | 346 (ub 2048, KV on CPU) |

At 715K tokens a single read-and-answer took about 40 minutes. Passphrase found every time.

## 6. MTP drafter, n-max 1, no cache

Write t/s without → with, and CPU layers needed.

| Context | Standard | Reddit |
|---|---|---|
| 128K | 55 → 62 (n 12) | 75 → 85 (n 4) |
| 256K | 51 → 59 (n 16) | 68 → 76 (n 10) |
| 512K | 34 → 46 (n 26) | 50 → 47 (n 26) |
| 768K | 31 → 34 (n 36) | 35 → 37 (n 40) |
| 1M | does not load | does not load |

Long read at 256K slowed: Standard 840 → 700, Reddit 1261 → 1056.
The model repo says the MTP layer updated on 7 December gains from draft tokens 2 and 3,
so n-max 1 understates it (see 9).

## 7. Experts on the 5700 XT (HIP + Vulkan build)

`device ROCm0,Vulkan1`, `split-mode layer`, `tensor-split 1,0`, `fit off`,
`override-tensor blk.(0..13).ffn_.*_exps=Vulkan1,blk.(rest).ffn_.*_exps=CPU`.
Up to 14 layers fit on the 8 GiB card. Secondary and embed servers must be off.

Without cache, write t/s (one GPU → two): Standard 55→56, 51→52, 34→41, 31→31, 26→26.
Reddit 75→77, 68→65, 50→48, 35→29, 31→28 (128K to 1M).

With the expert cache at 512K (the fair test):

| | Standard write / long read | Reddit write / long read |
|---|---|---|
| Cache only, 1 GiB under automatic | 60 / 633 | 66 / 902 |
| Cache + second GPU (cache 9400 / 8800 MiB) | 48 / 658 | 44 / 642 |

With the automatic cache size, cache + second GPU overfilled the 7900 (43-111 MiB free),
spilled to system RAM and fell to 5-6 t/s. **Verdict: experts on the 5700 XT are not worth it.**

## 8. MoE expert cache

`--moe-cache-fit` keeps all experts in RAM and caches the busiest in free VRAM.
It chose `--load-mode auto`, no CPU share. Batch sizes were kept as each setup had them.

| Context | Standard cache MiB | Standard write / read / long read | Reddit cache MiB | Reddit write / read / long read |
|---|---|---|---|---|
| 512K | 9857 | 61 / 872 / 265 | 8244 | 68 / 1567 / 912 |
| 768K | 5047 | 51 / 709 / 420 | 2535 | 63 / 1231 / 777 |
| 1M | 102 | 22 / 607 / 474 | 459 | 49 (21 cold) / 714 / 547 |

Cache size sweep at 512K (write / long read):

| Cache | Standard | Reddit |
|---|---|---|
| automatic | 61 / 265 | 68 / 912 |
| -1 GiB | 60 / 633 | 66 / 902 |
| -2 GiB | 56 / 603 | 67 / 915 |

**Leave about 1 GiB free** (`fit-target = 2048` or a smaller `moe-cache-mib`): it more than
doubled long-read speed on the standard setup and barely changed writing.

### Q4_K_M with the cache (fit-target 2048)

| Context | Drafter | Cache MiB | Write | Read | Long read | Images |
|---|---|---|---|---|---|---|
| 256K | none | 13548 | 65 | 1240 | 822 | 12/12 |
| 256K | MTP n-max 2 | 11827 | 77 (code 86) | 999 | 690 | 10/12 |
| 512K | none | 8735 | 60 | 887 | 671 | 10/12 |
| 512K | MTP n-max 2 | 5442 | 62 (code 68) | 721 | 553 | 11/12 |

n-max 2 did not crash in these runs (an open llama.cpp crash report, #33673, was why
n-max 1 was used earlier).

### Other files with the cache at 256K (fit-target 2048)

| File | Cache MiB | Write | Read | Long read | Images |
|---|---|---|---|---|---|
| Q4_K_XL | 13649 | 58 | 1161 | 796 | 12/12 |
| IQ4_XS | 12929 | 62 | 1975 | 1170 | 12/12 |

At 256K the cache does not beat plain IQ4_XS (68 / 2265 / 1261).

### Tuning Q4_K_M (cache, fit-target 2048; defaults ub 1024, 16 threads)

| Size | Change | Write | Read | Long read | Note |
|---|---|---|---|---|---|
| 400K | none | 53 | 1033 | 731 | |
| 400K | ub 2048 | 60 | 1446 | 935 | |
| 400K | ub 4096 | 59 | 1802 | 1139 | cache 7557 MiB |
| 400K | cpu-share 0.5 (14 threads) | 58 | 1039 | 745 | no gain |
| 400K | 12 threads | 64 | 1028 | 744 | |
| 768K | none | 47 | 719 | 564 | |
| 768K | ub 2048 | 46 | 911 | 735 | 110 MiB free, spills: rejected |
| 768K | ub 4096 | | | | does not load |
| 768K | cpu-share 0.5 | 45 | 713 | 566 | no gain |
| 768K | 12 threads | 50 | 714 | 571 | |

Batch size, not the quant, explained most of IQ4_XS's earlier reading lead.

## 9. DFlash2 drafter, drafter headroom, Vulkan

- DFlash2 with `--moe-cache-fit`: did not load at any size ("dflash requires ctx_other
  to be set"). It loads with `cpu-moe` and a manual `moe-cache-mib`. At 400K:

| File (cache MiB) | Write | Code write | Read | Long read | Drafts accepted |
|---|---|---|---|---|---|
| IQ4_XS (7000) | 73 (cache only 69) | 80 (69) | 1488 (1734) | 966 (1051) | 367 of 1601 |
| Q4_K_M (8000) | 54 (53) | 67 (53) | 872 (1033) | 651 (731) | 359 of 1659 |

  About 22% acceptance. **MTP n-max 2 is better** (81 / 89 and 77 / 82); skip DFlash2.
- MTP n-max 2 at 768K also failed with ub 1024: MTP is a 400K-only option.
- MTP with extra VRAM headroom and n-max 4: dropped to focus on the two brackets.

### Two brackets (cache with fit-target 2048, warm write / 18K read / 175K long read)

| Size | Setup | Write | Read | Long read | Images |
|---|---|---|---|---|---|
| 400K | IQ4_XS no cache (n 14) | 59 | 2000 | 1147 | 9/12 |
| 400K | IQ4_XS cache | 69 | 1734 | 1051 | 11/12 |
| 400K | IQ4_XS cache + MTP2 | 81 | 1336 | 853 | 12/12 |
| 400K | Q4_K_M cache | 53 | 1033 | 731 | 11/12 |
| 400K | Q4_K_M cache + MTP2 | 77 | 835 | 607 | 11/12 |
| 768K | IQ4_XS no cache (n 36) | 31 | 1206 | 830 | 11/12 |
| 768K | IQ4_XS cache | 61 | 1189 | 834 | 11/12 |
| 768K | Q4_K_M cache | 47 | 719 | 564 | 11/12 |
| 768K | either file + MTP2 (ub as above) | does not load | | | |
| 1M | IQ4_XS no cache (n 40) | 31 | 712 | 566 | 12/12 |
| 1M | either file with the cache and a 2 GiB fit-target | does not load | | | |

At 1M the cache only loads with the default 1 GiB margin, and then holds almost nothing
(section 8). **Use 768K for the high-context preset.**

### Vulkan versus ROCm on the 7900 XTX (same settings, write / read / long read)

| Size | Setup | ROCm | Vulkan |
|---|---|---|---|
| 400K | Q4_K_M cache | 53 / 1033 / 731 | 52 / 770 / 731 |
| 768K | Q4_K_M cache | 47 / 719 / 564 | 36 / 520 / 502 |
| 400K | IQ4_XS no cache | 59 / 2000 / 1147 (n 14) | 48 / 1573 / 1432 (n 12) |
| 768K | IQ4_XS cache | 61 / 1189 / 834 | 38 / 938 / 665 |

IQ4_XS with the cache at 400K failed to allocate on Vulkan, and IQ4_XS without the cache
did not fit at 768K. Vulkan runs spilled 0.25-0.9 GiB to system RAM.
**The stack works without ROCm, at roughly 0-40% lower speed.**

### Follow-up turns (Q4_K_M, cache, ub 1024)

127K-token conversation, five turns, same at 400K and 768K: turn 1 rereads everything
(about 215 s); later turns reread only the new tokens (about 20, or 5K when 5K was added),
2-21 s wall including the answer. The server disables `cache-reuse` for multimodal models,
so an edit earlier in the conversation (compaction, pruning) is expected to force a long
reread. Not tested.

## 10. Images

- About 1 reply in 12 says no image is attached, although it was. Over the full runs without
  a system note, about 93% passed.
- Replay tests (24-48 tries): default 20/24; `image-min-tokens 1024` 24/24 but real opencode
  runs 20/24 and 23/24; 1536 47/48 in real runs. Disabling thinking made it worse (15/24).
- Best fix found, **not yet implemented**: a system line, "Images the user attaches are
  included in their message and you can see them directly." 48/48 on both setups.
- Requirement: failures up to 5% are acceptable if they are not silent.

## 11. Quality

- **Game build** (same spec, 3 tries each, 256K, played blind): Standard 1 of 3 runnable
  (A good; B never moves, D calls a misspelled function). Reddit 3 of 3 runnable (C good and
  preferred; E and F run but have poor mazes). About 40-60K output tokens and 14-21 minutes
  per game. Too few to be conclusive.
- **Synthetic test** (22 hidden-test coding tasks, 6 opencode repo tasks, 8 image tasks):
  stopped after 6 coding tasks to run cache tests. Standard: evaluate, compare_semver,
  subtract_intervals passed; run_cache, wrap, next_run failed. Harness is in the data folder.

### What IQ4_XS gives up (web research and GGUF headers, 2026-12-18)

Unsloth's published figures, read through a summarising fetch and not re-checked
(https://unsloth.ai/docs/models/qwen4):

| | IQ4_XS | Q4_K_M | Q4_K_XL |
|---|---|---|---|
| Size | 32.0 GB | 35.2 GB | 36.2 GB |
| Mean KL divergence vs BF16 (lower is better) | 0.0532 | 0.0387 | 0.0375 |
| Top-1 token agreement | 91.8% | 93.2% | 93.2% |
| Accuracy average (BF16 95.3) | 95.2 | 94.4 | 95.0 |
| BFCL tool calling (Q8 0.870) | 0.868 | n/a | 0.863 |

From the local file headers, IQ4_XS compresses harder the expert up/gate tensors
(IQ4_XS in all layers), `attn_qkv_gate` (Q5_K, not Q8_0), `hc_*_up` and `output` (Q6_K).
The embedding table, routers and shared experts are identical in all three.

Anecdote only: in one thread a 100K-context SVG task finished 6/7 times on Q4_K_XL and
1/7 on IQ4_XS (https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/discussions/65).
Nothing found tests any of these at 400K to 1M, or IQ4_XS vision.

## 12. Not tested

- IQ4_XS with MTP n-max 2.
- Strata engine (KV streaming, embedding table from SSD). Correction 2026-12-20: this line
  called it JetBrains' and NVIDIA-only; it runs on AMD and was tested, see
  `strata-vs-llamacpp-2026-12.md`.
- UD-Q3_K_XL.
- `scripts/moe-cache-tune.py` (measures whether a CPU share for cache misses helps).
- Real opencode agent sessions on any setup.

## 13. Other findings

- llama.cpp b13441 with HIP + Vulkan: build with `gcc`/`g++` as C/C++ compilers. With
  `hipcc` the bundled shaderc fails to compile.
- The separate MTP GGUF is unnecessary; the head is inside the model's first shard.
- opencode sometimes sent title requests to the main model instead of the secondary.
- ROCm for Ubuntu 26.04 is at `stable.repo.amd.com/rocm/core/packages/ubuntu2604/`
  (index seen; not installed or built against). Splitting display and compute between the
  cards removes none of the upgrade blockers.
