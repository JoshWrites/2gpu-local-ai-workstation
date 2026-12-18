// Decisions Journal capture for opencode 2.x: calls the shared checkpoint
// script at commit, push, pre-compaction and idle. It never writes entries.
import { execFile } from "node:child_process"
import { promisify } from "node:util"

const run = promisify(execFile)
const CHECKPOINT = `${process.env.HOME}/.decisions-journal/checkpoint.sh`

export default {
  id: "decisions-journal",
  async setup(ctx) {
    const cwd = ctx.location.directory
    const checkpoint = (trigger) => run("bash", [CHECKPOINT, trigger, cwd]).catch(() => {})

    await ctx.session.hook("compaction", async () => {
      await checkpoint("precompact")
    })
    await ctx.tool.hook("execute.after", async (event) => {
      if (event.tool !== "shell" || event.status !== "completed") return
      const found = String(event.input?.command ?? "").match(/\bgit\b[^|;&]*?\s(commit|push)\b/)
      if (found) await checkpoint(found[1])
    })
    await ctx.session.hook("experimental.idle", async () => {
      const out = await run("git", ["-C", cwd, "status", "--porcelain"]).catch(() => ({ stdout: "" }))
      if (out.stdout.trim()) await checkpoint("idle")
    })
  },
}
