// Router mode runs with --no-models-autoload and --models-max 1, so load the
// selected primary model (evicting the current one) before each request, and
// add that model's prompt file if there is one.
import { readFile } from "node:fs/promises"
import path from "node:path"

const ROUTER = "http://127.0.0.1:11434"
const PROVIDER = "llama-primary"
const PROMPTS = path.join(process.env.HOME, ".config/opencode/prompts")
// Qwen4 sometimes answers "no image is attached" when one is. This line fixed it
// in replay tests (48/48 against about 92% without).
const IMAGE_NOTE =
  "Images the user attaches are included in their message and you can see them directly."

const status = async (id) => {
  const res = await fetch(`${ROUTER}/models`)
  return (await res.json()).data.find((m) => m.id === id)?.status?.value
}

let queue = Promise.resolve()
const ensureLoaded = (id) => {
  const run = queue.then(async () => {
    const now = await status(id)
    if (now === "loaded") return
    if (now === undefined) throw new Error(`router has no preset for ${id}`)
    if (now !== "loading") {
      const res = await fetch(`${ROUTER}/models/load`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ model: id }),
      })
      if (!res.ok) throw new Error(`router load ${id} failed: ${res.status}`)
    }
    for (let i = 0; i < 300; i++) {
      await new Promise((r) => setTimeout(r, 1000))
      const s = await status(id)
      if (s === "loaded") return
      if (s === "failed") break
    }
    throw new Error(`router could not load ${id}`)
  })
  queue = run.catch(() => {})
  return run
}

export default {
  id: "2gpu-router",
  async setup(ctx) {
    await ctx.session.hook("model.request", async (event) => {
      if (event.model.providerID === PROVIDER) await ensureLoaded(event.model.id)
    })
    await ctx.session.hook("context", async (event) => {
      if (event.model.providerID !== PROVIDER) return
      const text = await readFile(path.join(PROMPTS, `${event.model.id}.md`), "utf8").catch(() => "")
      if (text) event.system.push({ type: "text", text })
      if (event.model.id.startsWith("qwen4-")) event.system.push({ type: "text", text: IMAGE_NOTE })
    })
  },
}
