// The 7900 XTX holds one primary model at a time. Before each request, load the
// selected one and evict the other: llama.cpp models through the router
// (--no-models-autoload, --models-max 1), Strata models through their user unit
// (strata@1m or strata@400k). Also add that model's prompt file if there is one.
import { execFile } from "node:child_process"
import { readFile } from "node:fs/promises"
import path from "node:path"
import { promisify } from "node:util"

const ROUTER = "http://127.0.0.1:11434"
const PROVIDER = "llama-primary"
const STRATA = "strata"
const STRATA_URL = "http://127.0.0.1:8089"
// Model id -> unit instance and the context size /health must report.
const STRATA_MODELS = {
  "strata-1m": { instance: "1m", context: 1048576 },
  "strata-400k": { instance: "400k", context: 393216 },
}
const PROMPTS = path.join(process.env.HOME, ".config/opencode/prompts")
// Qwen4 sometimes answers "no image is attached" when one is. This line fixed it
// in replay tests (48/48 against about 92% without).
const IMAGE_NOTE =
  "Images the user attaches are included in their message and you can see them directly."

const status = async (id) => {
  const res = await fetch(`${ROUTER}/models`)
  return (await res.json()).data.find((m) => m.id === id)?.status?.value
}

const systemctl = (...args) => promisify(execFile)("systemctl", ["--user", ...args])
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

const strataHealth = () =>
  fetch(`${STRATA_URL}/health`, { signal: AbortSignal.timeout(2000) })
    .then((r) => r.json())
    .catch(() => undefined)

// The router may be stopped; then there is nothing to unload.
const unloadRouter = async () => {
  const res = await fetch(`${ROUTER}/models`).catch(() => undefined)
  if (!res?.ok) return
  const busy = (m) => ["loaded", "loading"].includes(m.status?.value)
  for (const m of (await res.json()).data.filter(busy)) {
    await fetch(`${ROUTER}/models/unload`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model: m.id }),
    })
    for (let i = 0; i < 60 && (await status(m.id)) !== "unloaded"; i++) await sleep(500)
  }
}

const loadStrata = async (id) => {
  const want = STRATA_MODELS[id]
  if (!want) throw new Error(`no Strata unit for ${id}`)
  const unit = `strata@${want.instance}.service`
  const ready = (h) => h?.max_context === want.context
  const active = await systemctl("is-active", "--quiet", unit).then(() => true, () => false)
  if (active && ready(await strataHealth())) return
  for (const other of Object.values(STRATA_MODELS)) {
    if (other !== want) await systemctl("stop", `strata@${other.instance}.service`)
  }
  await unloadRouter()
  await systemctl("start", unit)
  for (let i = 0; i < 600; i++) {
    await sleep(1000)
    if (ready(await strataHealth())) return
    const failed = await systemctl("is-failed", "--quiet", unit).then(() => true, () => false)
    if (failed) break
  }
  throw new Error(`could not start ${unit}; see journalctl --user -u ${unit}`)
}

let queue = Promise.resolve()
const enqueue = (work) => {
  const run = queue.then(work)
  queue = run.catch(() => {})
  return run
}

const ensureLoaded = (id) =>
  enqueue(async () => {
    await systemctl("stop", "strata@1m.service", "strata@400k.service")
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

export default {
  id: "2gpu-router",
  async setup(ctx) {
    await ctx.session.hook("model.request", async (event) => {
      if (event.model.providerID === PROVIDER) await ensureLoaded(event.model.id)
      if (event.model.providerID === STRATA) await enqueue(() => loadStrata(event.model.id))
    })
    await ctx.session.hook("context", async (event) => {
      if (![PROVIDER, STRATA].includes(event.model.providerID)) return
      const text = await readFile(path.join(PROMPTS, `${event.model.id}.md`), "utf8").catch(() => "")
      if (text) event.system.push({ type: "text", text })
      if (/^(qwen4|strata)-/.test(event.model.id)) event.system.push({ type: "text", text: IMAGE_NOTE })
    })
  },
}
