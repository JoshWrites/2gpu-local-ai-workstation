# Agent rules

Per-model behavior now lives in dedicated system-prompt files that swap
with the loaded model:

- **Per-model system prompts:** `configs/opencode/prompts/<model-id>.md`
  define each model's identity, reasoning discipline, strengths, and when
  it should suggest switching to a better-suited model. These are wired as
  the active agent's `prompt` and re-pointed by `scripts/model-swap.sh` on
  every model load, so the prompt always matches the loaded model.

- **Shared environment knowledge:** `configs/opencode/prompts/shared-environment.md`
  holds the universal tool-routing, Library escalation, context-discipline,
  and loop-detection rules that apply to every model. It is loaded
  additively via the `instructions` field in `opencode.json`, so it layers
  in alongside whichever per-model prompt is active.

This file (AGENTS.md) is still auto-discovered globally by opencode and
carries the self-replicating Decisions Journal directive below. Keep
operational agent rules in the prompt files above, not here, to avoid
duplicating content that `instructions` already loads.

## Decisions Journal

Josh's Decisions Journal is now maintained through the **`decision-journal` MCP server** — the single front door for it. The journal lives in the private repo `josh-decision-journal` (synced to its own remote), **not** in `~/Documents/DECISIONS_JOURNAL.md` (that hand-maintained file is retired/superseded).

Do not hand-edit any journal file. Instead, drive the MCP:
- On **commit**, if Josh's judgment shaped the outcome, call `log_decision` (read `get_latest_entry` first; tag with `list_tags`). "Nothing to log" is a valid, common outcome — never write filler.
- On **push**, call `sync_journal`.
- The MCP carries the full rules, the controlled tag vocabulary, the privacy guard, and the Work/Personal classification. It hard-blocks customer data at the write boundary.

This is purely additive — it does not override any other rule in this file.
