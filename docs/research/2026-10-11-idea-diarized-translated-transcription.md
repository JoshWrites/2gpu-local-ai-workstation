# Idea: on-demand diarized, translated transcription (Hebrew + English)

Status: **idea only. Nothing here has been built or tested.** Captured
2026-10-11 so we can return to it. Claims below are marked as either
*checked* (looked up or measured this session) or *unverified*.

## Goal

Turn an audio file into text we can work with: who said what, when, in
the original language (Hebrew or English), plus a translation in the other
direction. On demand, locally, without displacing the coding model.

Output shape (proposed): Markdown or JSON, one entry per speaker turn:
speaker label, start/end time, original text, translation.

## Proposed pipeline

```
audio
  -> whisper.cpp (Vulkan, 5700 XT)     transcript + word/segment timestamps
  -> pyannote diarization (CPU)        speaker segments
  -> merge by timestamp                speaker-labelled transcript
  -> gemma-4-12b via router (7900 XTX) translate each speaker turn
  -> .md / .json
```

## Components and sizes

| Piece | Model | Size on disk | Runs on |
|---|---|---|---|
| Transcription | `ivrit-ai/whisper-large-v3-turbo-ggml` | 1.62 GB | 5700 XT, whisper.cpp + Vulkan |
| Diarization | `ivrit-ai/pyannote-speaker-diarization-3.1` (+ `pyannote-segmentation-3.0`) | ~20 MB weights | CPU |
| Diarization runtime | PyTorch CPU env | ~1-2 GB (*unverified estimate*) | CPU |
| Translation | `gemma-4-12b` (already in the router pool) | 7.1 GB, already on disk | 7900 XTX via router |

Sizes for the first two and the Gemma file were read from the Hugging Face
API (*checked*). New downloads come to roughly 3-4 GB. whisper.cpp is
**not installed** today and would need a small Vulkan build.

## Why this split (reasoning, partly unverified)

- **Whisper on the 5700 XT.** whisper.cpp runs on Vulkan, which works on
  that card. The Hebrew model is published as GGML, the format whisper.cpp
  needs. 1.6 GB of weights plus working memory should fit in 8 GB
  (*unverified*).
- **pyannote on CPU.** It needs PyTorch, and ROCm's PyTorch does not
  support the 5700 XT (gfx1010); this is the same family of problem that
  crashed AssetFurnace's trellis-cli on 2026-10-11. CPU speed on real audio
  is *unmeasured*.
- **Translation on the primary card.** Gemma 4 12B at Q4_K_M (7.1 GB)
  does not fit on the 8 GB secondary alongside anything else. Running it
  through the router costs a model swap (coding model unloads briefly;
  Gemma's pool entry lists ~8 s load). A smaller Gemma quant on the
  secondary would hurt Hebrew quality (*unverified*).
- **Hebrew is the constraint.** Qwen3-ASR (otherwise attractive, GGUF
  available) does **not** list Hebrew among its 30 languages, so it is out
  for Hebrew. Qwen3.8-LiveTranslate is API-only (no open weights found) and
  its Hebrew support is unconfirmed.

## Known catches

1. **Sidecar VRAM.** Per project notes, the three pinned sidecar servers
   normally hold ~7 GB of the 5700 XT. On 2026-10-11 they were not running
   (52 MiB used). With them up, whisper would have ~1 GB, so the script
   must pause one sidecar (likely the coder) or fall back to CPU.
2. **whisper.cpp has no real diarization.** Its built-in option is
   English-only, so pyannote plus a timestamp merge is required. Misaligned
   word/speaker boundaries are the likely source of errors.
3. **ivrit.ai pyannote is a fork, not Hebrew-trained.** The model page
   describes it as a fork of the upstream 3.1 pipeline. Diarization is
   mostly language-agnostic, but this is *unverified* for Hebrew.
4. **pyannote needs a Hugging Face token** and acceptance of model terms.
5. **Whisper hallucinates on silence and long files.** Plan for VAD or
   chunking.
6. **Translation of speech by Whisper itself** (task=translate) goes to
   English only, and whether the ivrit.ai fine-tunes keep it is
   *unverified*. Translating the transcript with Gemma covers both
   directions.

## Alternatives considered

- **Qwen3-ASR (1.7B / 0.6B):** Apache 2.0, GGUF at `ggml-org/Qwen3-ASR-1.7B-GGUF`
  (`llama-server -hf ...`). No Hebrew. Streaming needs vLLM.
- **NVIDIA Canary (`canary-1b-v2`, `canary-qwen-2.5b`):** does speech
  translation, English-centred; Hebrew support not checked and unlikely.
- **NVIDIA Sortformer** (`nvidia/diar_sortformer_4spk-v1` and streaming
  variants): alternative diarizer, up to 4 speakers. Not evaluated.
- **WhisperX:** a ready-made wrapper that combines Whisper and pyannote.
  CTranslate2 (faster-whisper) has no ROCm support, so it would not use the
  AMD GPUs; whisper.cpp is the better fit here (*unverified*).

## First steps when we return

1. Build whisper.cpp with Vulkan; download the ivrit.ai turbo GGML model.
2. Test on a short Hebrew clip and a short English clip; check VRAM on the
   5700 XT with and without sidecars running.
3. Set up pyannote on CPU, run on a two-speaker clip, time it.
4. Write the merge step and the Gemma translation call; test on code-switched
   audio.
5. Wrap as a script/launcher; decide how it pauses a sidecar.
6. Measure WER and speaker-attribution errors on audio we care about before
   trusting it.

## Sources

- ivrit.ai models: <https://huggingface.co/ivrit-ai/whisper-large-v3-turbo-ggml>,
  <https://huggingface.co/ivrit-ai/pyannote-speaker-diarization-3.1>
- Hebrew AI model catalog: <https://github.com/danielrosehill/Hebrew-AI-Models>
- Interspeech 2025 Hebrew ASR paper:
  <https://www.isca-archive.org/interspeech_2025/marmor25_interspeech.pdf>
- Pyannote vs Sortformer comparison:
  <https://vast.ai/article/whisper-pyannote-sortformer-diarization-vast>
- Qwen3-ASR: <https://huggingface.co/Qwen/Qwen3-ASR-1.7B>,
  <https://huggingface.co/ggml-org/Qwen3-ASR-1.7B-GGUF>
- Qwen3.8-LiveTranslate (API-only):
  <https://qwen.ai/blog?id=qwen3.8-livetranslate>
