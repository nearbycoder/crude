import {scene, steps, fixed} from "./runtime.mjs?v=8bad02e3e251"
import {renderer} from "./renderer.mjs?v=17343bca08d8"

const $ = id => document.getElementById(id)
const dialog = document.querySelector("dialog")
const surface = $("surface")
const repo = "https://github.com/nearbycoder/crude/blob/main/"
const modes = {software: "Oil software", webgl: "WebGL 2", webgpu: "WebGPU"}
const categories = ["All", "Showcases", "Controls", "Layout", "Data", "Text", "Graphics", "Motion"]
const initialCategory = new URLSearchParams(location.search).get("category")
let category = initialCategory === "HiDPI" ? "Showcases" :
  categories.includes(initialCategory) ? initialCategory : "All"
let entries = [], visible = [], current = null, generation = 0
const modules = new Map()
const byHash = new Map()
let copyTimer

// Share an in-flight compilation when navigation returns to the same demo.
// Compiled code can be reused, but each viewer gets its own Oil workspace.
async function compile(info) {
  const response = await fetch(`modules/${info.name}.wasm?v=${info.revision}`)
  if (!response.ok) throw Error("Unavailable module " + info.name)
  if (WebAssembly.compileStreaming && response.headers.get("Content-Type")?.split(";")[0] === "application/wasm")
    return WebAssembly.compileStreaming(response)
  return WebAssembly.compile(await response.arrayBuffer())
}

function loadModule(info) {
  let pending = modules.get(info.name)
  if (pending) modules.delete(info.name)
  else {
    pending = compile(info)
    pending.catch(() => {
      if (modules.get(info.name) === pending) modules.delete(info.name)
    })
  }
  modules.set(info.name, pending)
  if (modules.size > 8) modules.delete(modules.keys().next().value)
  return pending
}

const prefersReduced = matchMedia("(prefers-reduced-motion: reduce)")

function remember(name, value) {
  try {
    if (value === undefined) return localStorage.getItem("crude-" + name)
    localStorage.setItem("crude-" + name, value)
  } catch { /* Storage is optional in private windows. */ }
}
document.documentElement.classList.toggle("light", remember("mode") === "light")
$("appearance").onclick = () => remember("mode", document.documentElement.classList.toggle("light") ? "light" : "dark")
$("backend").value = Object.hasOwn(modes, remember("renderer")) ? remember("renderer") : "auto"

function setupCopy(id, source, message) {
  const button = $(id)
  const label = button.querySelector("span")
  const caption = label.textContent
  let timer
  button.hidden = false
  button.onclick = async () => {
    clearTimeout(timer)
    label.textContent = caption
    $("copy-status").textContent = ""
    $("manual-copy").hidden = true
    const text = typeof source === "function" ? source() : source
    try {
      await navigator.clipboard.writeText(text)
      label.textContent = "Copied"
      $("copy-status").textContent = message
      timer = setTimeout(() => { label.textContent = caption }, 2000)
    } catch {
      const field = $("copy-text")
      field.value = text
      $("manual-copy").hidden = false
      field.focus()
      field.select()
      $("close-copy").onclick = () => {
        $("manual-copy").hidden = true
        button.focus()
      }
    }
  }
}
for (const id of ["copy-agent", "copy-guide"])
  setupCopy(id, $("agent-context").content.textContent, "Crude and Oil setup copied. Paste it into your coding agent.")
setupCopy("copy-commands", $("setup-commands").textContent, "Bash commands copied.")
function setupAppGuide(id, platform, menu, panel) {
  const field = part => $(id + "-" + part)
  const brief = field("brief")
  function writeBrief() {
    const idea = field("idea").value.trim()
    const views = ["a resizable window"]
    if (field("menu").checked) views.push(menu)
    if (field("panel").checked) views.push(panel)
    const requested = new Intl.ListFormat("en").format(views)
    const prompt = (idea ? "App idea\n" + idea + "\n\n" : "") + "Include " + requested + "."
    brief.value = prompt + "\n\n" + brief.defaultValue
    brief.scrollTop = 0
  }
  setupCopy("copy-" + id + "-commands", field("commands").textContent, platform + " build commands copied.")
  setupCopy("copy-" + id, () => brief.value, platform + " brief copied. Paste it into your coding agent.")
  field("options").hidden = false
  field("options").addEventListener("input", writeBrief)
  writeBrief()
}
setupAppGuide("mac", "Mac", "a menu bar popover", "a floating mini panel")
setupAppGuide("win", "Windows", "a notification area menu", "an always-on-top mini window")

const preview = info => `frames/${info.name}.png?v=${info.revision}`

function card(info, i) {
  const link = document.createElement("a")
  link.className = "card"
  link.href = "#" + info.name
  link.innerHTML = `<img alt="" decoding="async" width="${info.width}" height="${info.height}" loading="${i < 6 ? "eager" : "lazy"}" src="${preview(info)}">
    <div class="caption"><strong>${info.title}</strong><small>${info.category}</small><svg><use href="#arrow"/></svg></div>`
  const tags = info.hidpi ? "hidpi high resolution retina 2x" : ""
  info.search = [info.name, info.category, info.title, info.hint, tags, ...info.tours.map(t => t.title)].join(" ").toLowerCase()
  info.card = link
  byHash.set(link.hash, info)
  return link
}

function selectCategory(label) {
  category = label
  const url = new URL(location.href)
  if (label === "All") url.searchParams.delete("category")
  else url.searchParams.set("category", label)
  history.replaceState(null, "", url)
  filter()
}

function filter() {
  const query = $("search").value.toLowerCase().trim().split(/\s+/)
  visible = []
  for (const e of entries) {
    const matches = category === "Showcases" ? e.pixelRatio === 1 : category === "All" || category === e.category
    const show = matches && query.every(term => e.search.includes(term))
    if (show) visible.push(e)
    if (e.card.hidden === show) e.card.hidden = !show
  }
  for (const el of $("filters").children) {
    const pressed = String(el.dataset.category === category)
    if (el.getAttribute("aria-pressed") !== pressed) el.setAttribute("aria-pressed", pressed)
  }
  $("empty").hidden = visible.length > 0
  $("status").textContent = visible.length + (visible.length === 1 ? " demo" : " demos")
}

function fail(message, e) {
  console.error(e)
  $("error").textContent = message
  $("error").hidden = false
}

function stop() {
  if (!current) return
  clearInterval(current.timer)
  cancelAnimationFrame(current.frame)
  current.abort.abort()
  current.view?.close()
  // Sequence button callbacks otherwise retain the closed Wasm instance.
  $("sequence").replaceChildren()
  surface.replaceChildren()
  $("tree").textContent = ""
  clearTimeout(copyTimer)
  $("share").textContent = "Copy link"
  current = null
}

function coordinates(event, info) {
  const rect = surface.getBoundingClientRect()
  return [Math.max(0, Math.floor((event.clientX - rect.left) * info.width / info.pixelRatio / rect.width)),
          Math.max(0, Math.floor((event.clientY - rect.top) * info.height / info.pixelRatio / rect.height))]
}

function chord(event, info) {
  const ctrl = event.metaKey || event.ctrlKey
  const shift = event.shiftKey
  const name = info.name
  const raw = event.key
  const enter = ["picker","sidebar","richtext","markdown","list"].includes(name)
  const space = info.hooks.includes("t") || ["combo","datetime","board","checkbox"].includes(name)
  const special = {Enter: enter ? "enter" : "press", " ": space || ctrl ? "space" : "press",
    Tab: shift ? "back" : "tab", ContextMenu: "shift+f10"}
  let base = special[raw] || raw.replace(/^Arrow/, "").toLowerCase()
  if (!ctrl && !event.altKey && [...raw].length === 1 && raw !== " ") return raw
  if (["Shift", "Alt", "Control", "Meta", "Dead", "Unidentified", "Process"].includes(raw)) return ""
  if (ctrl && raw === "Enter") base = "enter"
  const select = ctrl || event.altKey || info.hooks.includes("t") ||
    ["checkbox","paragraph","spreadsheet","nodegraph","timeline","diffview","filetree"].includes(name)
  const modified = shift && raw !== "Tab" && (select || raw === "F3" || raw === "F10")
  return (ctrl ? "ctrl+" : "") + (event.altKey ? "alt+" : "") + (modified ? "shift+" : "") + base
}

function attach(session) {
  const {info, module} = session
  let sequence = session.sequence
  let model, cursor, time, last, held, start, paused, highlighted
  let dirty = false
  function listen(name, handler) {
    surface.addEventListener(name, handler, {signal: session.abort.signal})
  }
  function updateTree() {
    const tree = $("tree")
    if (tree.hidden) return
    const text = JSON.stringify(model.tree(), null, 2)
    if (tree.textContent !== text) tree.textContent = text
  }
  function draw() {
    dirty = false
    session.view.draw(model)
    updateTree()
  }
  function playLabel(playing) {
    $("replay").querySelector("span").textContent = playing ? "Stop" : "Replay"
    $("replay").querySelector("svg").style.display = playing ? "none" : ""
  }
  function pause() {
    clearInterval(session.timer)
    session.timer = 0
    playLabel(false)
    paused = true
  }
  function refresh() {
    $("position").textContent = cursor + " / " + sequence.length
    highlighted?.removeAttribute("aria-current")
    highlighted = $("sequence").children[cursor - 1]
    highlighted?.setAttribute("aria-current", "step")
    draw()
  }
  function startOver() {
    held = null
    model = scene(module, info)
    cursor = time = 0
    last = performance.now()
  }
  function jump(to) {
    if (held !== null) cancel()
    // An untouched replay prefix is already the right starting state.
    // Live input, a backwards seek or a fresh sequence requires a reset.
    const reset = !paused || !to || to < cursor
    pause()
    if (reset) startOver()
    while (cursor < to) advance()
    refresh()
  }
  function advance() {
    const action = sequence[cursor++]
    if (action[0] === "at") time = Number(action[1])
    model.step(action)
  }
  function step() {
    // Always start from the recorded state, even after live input or ticks.
    jump(cursor === sequence.length ? 1 : cursor + 1)
  }
  function replay() {
    if (session.timer) return pause()
    jump(0)
    playLabel(true)
    session.timer = setInterval(() => {
      advance()
      refresh()
      if (cursor === sequence.length) pause()
    }, prefersReduced.matches ? 900 : 550)
  }
  function interact(...args) {
    if (session.timer) pause()
    if (paused) {
      model.endCapture()
      last = performance.now()
    }
    paused = false
    const status = model.call(...args)
    // Apply every input synchronously. A burst of moves, wheel deltas
    // or typed characters needs only one paint at the next display frame.
    if (status === 1) dirty = true
    schedule()
    return status === 1
  }
  function schedule() {
    if (session.frame == null && !document.hidden && (dirty || (!paused && info.animated)))
      session.frame = requestAnimationFrame(tick)
  }
  function tick(now) {
    session.frame = null
    if (document.hidden) return
    if (!paused && info.animated && now - last >= 32) {
      time += Math.min(Math.round(now - last), 100)
      last = now
      if (model.call(5, time) === 1) dirty = true
    }
    if (dirty) draw()
    schedule()
  }
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      cancelAnimationFrame(session.frame)
      session.frame = null
    } else {
      last = performance.now()
      schedule()
    }
  }, {signal: session.abort.signal})
  function cancel() {
    if (held === null) return
    const id = held
    held = null
    if (surface.hasPointerCapture(id)) surface.releasePointerCapture(id)
    interact(6, 0, 0, "cancel")
  }
  listen("keydown", event => {
    if (event.isComposing || event.key === "Escape" && held === null) return
    if (event.key === "F1") {
      event.preventDefault()
      $("replay").focus()
      return
    }
    if (event.key === "Escape") {
      cancel()
      event.preventDefault()
      return
    }
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "v") return
    const key = chord(event, info)
    if (!key || held !== null) return
    // Ctrl+Tab remains browser-owned. Escape always offers a way out.
    if (event.key === "Tab" && (event.ctrlKey || event.metaKey)) return
    if (interact(3, 0, 0, key)) event.preventDefault()
  })
  listen("paste", event => {
    if (held !== null || !info.hooks.includes("t")) return
    event.preventDefault()
    if (!interact(8, 0, 0, event.clipboardData.getData("text/plain"))) {
      $("active").textContent = "Paste rejected. Try a shorter selection."
    }
  })
  listen("pointerdown", event => {
    if (held !== null || event.button !== 0 || !event.isPrimary) return
    surface.focus({preventScroll: true})
    const [x,y] = coordinates(event, info)
    if (info.hooks.includes("p") && interact(6,x,y,"down")) {
      held = event.pointerId
      start = [x,y]
      surface.setPointerCapture(held)
    } else interact(4,x,y)
  })
  listen("pointermove", event => {
    if (held === event.pointerId) interact(6, ...coordinates(event, info), "move")
    else if (held === null && info.hooks.includes("h") && !session.timer)
      interact(7, ...coordinates(event, info), "", 1)
  })
  listen("pointerleave", () => {
    if (held === null && info.hooks.includes("h") && !session.timer) interact(7,0,0)
  })
  listen("pointerup", event => {
    if (held !== event.pointerId) return
    held = null
    const [x,y] = coordinates(event, info)
    interact(6,x,y,"up")
    if (info.name === "split" && x === start[0] && y === start[1]) interact(4,x,y)
  })
  listen("lostpointercapture", e => { if (held === e.pointerId) cancel() })
  listen("pointercancel", cancel)
  listen("blur", cancel)
  if (info.name === "menu") listen("contextmenu", event => {
    event.preventDefault()
    interact(7,...coordinates(event,info),"",1)
    interact(3,0,0,"shift+f10")
  })
  if (info.hooks.includes("w")) listen("wheel", event => {
    const factor = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? info.height / info.pixelRatio : 1
    const delta = d => fixed(Math.max(-9999, Math.min(9999, -d * factor)))
    const [x,y] = coordinates(event, info)
    const mods = (event.ctrlKey || event.metaKey ? 4 : 0) | (event.altKey ? 8 : 0) | +event.shiftKey
    const swap = event.shiftKey && !event.deltaX
    if (held === null && interact(9,x,y,"",delta(swap ? event.deltaY : event.deltaX),delta(swap ? 0 : event.deltaY),mods))
      event.preventDefault()
  })
  startOver()
  paused = prefersReduced.matches
  refresh()
  schedule()
  function send(key) {
    if (held === null) interact(3, 0, 0, key)
  }
  function choose(index) {
    sequence = steps(index ? info.tours[index - 1].tokens : info.replay)
    showSteps(session, sequence)
    jump(0)
  }
  function save() {
    const frame = document.createElement("canvas")
    frame.width = info.width
    frame.height = info.height
    frame.getContext("2d").putImageData(new ImageData(model.paint(), info.width, info.height), 0, 0)
    frame.toBlob(blob => {
      if (!blob) return
      const link = document.createElement("a")
      link.href = URL.createObjectURL(blob)
      link.download = "crude-" + info.name + ".png"
      link.click()
      setTimeout(() => URL.revokeObjectURL(link.href), 10000)
    })
  }
  Object.assign(session, {draw, updateTree, jump, step, replay, send, choose, save})
}

function inspect(enabled) {
  $("settings").hidden = enabled
  $("tree").hidden = !enabled
  $("inspect").setAttribute("aria-pressed", enabled)
  $("controls").setAttribute("aria-pressed", !enabled)
  if (enabled) current?.updateTree?.()
}

async function render(session, choice) {
  const version = ++generation
  const view = await renderer(choice, session.info, () => {
    if (current === session && generation === version) render(session, "software")
  })
  if (current !== session || version !== generation) return view.close()
  session.view?.close()
  session.view = view
  surface.replaceChildren(view.canvas)
  surface.setAttribute("aria-busy", "false")
  const fallback = choice !== "auto" && view.name !== choice
  const kind = view.name === "software" ? "CPU rendering" :
    session.info.name === "material" ? "GPU material shading" : "GPU presentation"
  $("active").textContent = (fallback ? "Unavailable. Using " : "") + modes[view.name] + " · " + kind
  if (session.draw) session.draw()
  else attach(session)
  for (const el of dialog.querySelectorAll(".player button, #sequence button, #save, select")) el.disabled = false
}

function showSteps(session, sequence) {
  $("sequence").replaceChildren(...sequence.map((step, i) => {
    const button = document.createElement("button")
    button.type = "button"
    button.textContent = step.join(" ")
    button.title = "Run through step " + (i + 1)
    button.onclick = () => session.jump(i + 1)
    return button
  }))
}

function fullSize(enabled) {
  dialog.classList.toggle("full", enabled)
  $("size").setAttribute("aria-pressed", enabled)
  $("size").textContent = enabled ? "Fit view" : "Full size"
  surface.parentElement.scrollTo(0, 0)
}

$("size").onclick = () => fullSize(!dialog.classList.contains("full"))
$("save").onclick = () => current.save()
$("walkthrough").onchange = e => current.choose(e.target.selectedIndex)

async function openDemo(info) {
  stop()
  const session = current = {info, sequence: steps(info.replay), abort: new AbortController()}
  $("error").hidden = true
  surface.setAttribute("aria-busy", "true")
  $("keys").setAttribute("aria-expanded", "false")
  $("pad").hidden = true
  $("typing").value = ""
  $("demo-title").textContent = info.title
  $("hint").textContent = info.hint
  $("source").href = repo + "examples/" + info.name + ".oil"
  const anchors = {console:"input-services-and-views", list:"keyboard-list", slider:"sliders"}
  $("docs").href = repo + (anchors[info.name] ? "README.md#" + anchors[info.name] : "docs/" + info.name + ".md")
  const img = new Image()
  img.src = preview(info)
  img.alt = info.title
  surface.replaceChildren(img)
  surface.setAttribute("aria-label", info.title + " interactive demo")
  $("active").textContent = "Loading Oil module…"
  $("position").textContent = ""
  $("replay").querySelector("span").textContent = "Replay"
  $("replay").querySelector("svg").style.display = ""
  $("tree").textContent = ""
  $("dimensions").textContent = info.width + " × " + info.height
  dialog.classList.toggle("hd", info.hidpi)
  dialog.style.setProperty("--native-width", info.width + "px")
  fullSize(false)
  $("walkthroughs").hidden = !info.tours.length
  $("walkthrough").replaceChildren(new Option("Default replay"), ...info.tours.map(t => new Option(t.title)))
  showSteps(session, session.sequence)
  for (const el of dialog.querySelectorAll(".player button, #sequence button, #save, select")) el.disabled = true
  inspect(false)
  if (!dialog.open) dialog.showModal()
  dialog.scrollTop = 0
  surface.focus({preventScroll:true})
  document.title = info.title + " · Crude"
  try {
    const module = await loadModule(info)
    if (current !== session) return
    session.module = module
    await render(session, $("backend").value)
  } catch (error) {
    if (current === session) {
      surface.setAttribute("aria-busy", "false")
      $("active").textContent = "Preview only"
      fail("Could not start the live demo. Reload the page to try again.", error)
    }
  }
}

function route() {
  const info = byHash.get(location.hash)
  if (info) openDemo(info)
  else {
    stop()
    dialog.close()
    document.title = "Crude · Component gallery"
  }
}
function navigate(dir) {
  const list = visible.includes(current.info) ? visible : entries
  if (!list.length) return
  const index = (list.indexOf(current.info) + dir + list.length) % list.length
  history.replaceState(null, "", "#" + list[index].name)
  route()
}
function dismiss() {
  history.replaceState(null, "", location.pathname + location.search)
  route()
}
$("keys").onclick = () => {
  $("pad").hidden = !$("pad").hidden
  $("keys").setAttribute("aria-expanded", !$("pad").hidden)
}
for (const [key, caption] of Object.entries({ArrowLeft:"←", ArrowUp:"↑", ArrowDown:"↓", ArrowRight:"→", Tab:"Tab",
  Enter:"Enter", " ":"Space", Backspace:"⌫", Escape:"Esc"})) {
  const button = document.createElement("button")
  button.textContent = caption
  button.setAttribute("aria-label", key === " " ? "Space" : key)
  button.onclick = () => current?.send?.(chord({key}, current.info))
  $("key-buttons").append(button)
}
$("typing").oninput = e => {
  if (e.isComposing) return
  for (const key of e.target.value) current?.send?.(key === " " ? "space" : key)
  e.target.value = ""
}
$("typing").onkeydown = e => {
  if (e.key === "Backspace" || e.key === "Enter") {
    e.preventDefault()
    current?.send?.(chord(e, current.info))
  }
}
$("exit").onclick = dismiss
dialog.oncancel = event => { event.preventDefault(); dismiss() }
dialog.onclick = e => { if (e.target === dialog) dismiss() }
$("prev").onclick = () => navigate(-1)
$("next").onclick = () => navigate(1)
$("restart").onclick = () => { current.jump(0); surface.focus({preventScroll:true}) }
$("step").onclick = () => current.step()
$("replay").onclick = () => current.replay()
$("inspect").onclick = () => inspect(true)
$("controls").onclick = () => inspect(false)
$("backend").onchange = event => {
  remember("renderer", event.target.value)
  render(current, event.target.value).catch(e => fail("Renderer unavailable", e))
}
$("share").onclick = async () => {
  const session = current
  // Fragments stay in the browser. Give preview crawlers a page per demo.
  const link = new URL(`./demo/${session.info.name}/`, location.href)
  if (category !== "All") link.searchParams.set("category", category)
  const url = link.href
  try {
    await navigator.clipboard.writeText(url)
    if (session !== current) return
    $("share").textContent = "Copied"
    clearTimeout(copyTimer)
    copyTimer = setTimeout(() => { $("share").textContent = "Copy link" }, 1800)
  } catch { if (session === current) prompt("Link to this demo", url) }
}
$("search").oninput = filter
$("clear").onclick = () => { $("search").value = ""; selectCategory("All"); $("search").focus() }
window.addEventListener("keydown", event => {
  if (dialog.open || event.ctrlKey || event.metaKey || document.activeElement.matches("input, textarea")) return
  if (event.key === "/") { event.preventDefault(); $("search").focus() }
})
window.addEventListener("hashchange", route)
try {
  const response = await fetch("./catalog.json?v=2b62664dd9d5")
  if (!response.ok) throw Error("Catalog unavailable")
  entries = await response.json()
  for (const entry of entries) entry.tours ??= []
  $("count").textContent = entries.length
  for (const label of categories) {
    const button = document.createElement("button")
    button.dataset.category = label
    button.innerHTML = label === "All" ? '<svg><use href="#grid"/></svg>All demos' : label
    button.onclick = () => selectCategory(label)
    $("filters").append(button)
  }
  $("cards").replaceChildren(...entries.map(card))
  filter()
  route()
} catch (error) {
  $("status").classList.remove("sr")
  $("status").textContent = "Could not load the gallery. Please reload the page."
  console.error(error)
}
