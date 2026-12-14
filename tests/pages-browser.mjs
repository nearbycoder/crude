// Optional test-only dependency. Serve the generated files through request
// interception so paths match Pages without needing a listening server.
import assert from "node:assert/strict"
import path from "node:path"
import {readFile} from "node:fs/promises"

const {chromium} = await import(process.env.PLAYWRIGHT_MODULE || "playwright")
const root = path.resolve(process.argv[2])
const entries = JSON.parse(await readFile(path.join(root, "catalog.json")))
const origin = "https://example.test/crude/"
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM || undefined,
  args: ["--enable-unsafe-webgpu", "--enable-unsafe-swiftshader", "--use-angle=swiftshader",
    "--enable-features=Vulkan", "--use-vulkan=swiftshader"]
})

async function checkBackends() {
  const {scene} = await import("./runtime.mjs")
  const {renderer} = await import("./renderer.mjs")
  const entries = await (await fetch("catalog.json")).json()
  let count = 0
  for (const info of entries) {
    const key = info.name
    const module = await WebAssembly.compile(await (await fetch("modules/" + key + ".wasm")).arrayBuffer())
    const capture = document.createElement("canvas")
    capture.width = info.width
    capture.height = info.height
    const ctx = capture.getContext("2d", {willReadFrequently: true})
    for (const backend of ["software", "webgl", "webgpu"]) {
      const model = scene(module, info)
      const view = await renderer(backend, info, () => { throw Error("Unexpected device loss") })
      if (view.name !== backend) throw Error(backend + " unavailable")
      for (let i = 0; i < (key === "material" ? 24 : 1); i++) {
        if (key === "material") {
          if (i && i % 6 === 0) model.call(3, 0, 0, "pagedown")
          if (i === 12) model.call(3, 0, 0, "s")
          model.call(4, 80 + (i % 6) * 152, 520)
          model.call(5, i * 333)
          model.call(4, 220 + i % 6 * 120, 628)
          const state = model.tree()
          if (!state.children[0].children[i % 6].checked || state.shape !== (i < 12 ? "bars" : "card"))
            throw Error("Incorrect finish or shape at " + i)
        }
        const expected = model.paint().slice()
        view.draw(model)
        ctx.drawImage(view.canvas, 0, 0)
        const actual = ctx.getImageData(0, 0, capture.width, capture.height).data
        const bad = expected.findIndex((v, k) => actual[k] !== v)
        if (bad >= 0) throw Error(backend + " " + key + " mismatch in frame " + i + " at byte " + bad)
        count++
      }
      view.close()
    }
  }
  return count
}

try {
  const page = await browser.newPage({viewport: {width: 1366, height: 900}})
  const errors = []
  page.on("pageerror", error => errors.push(error.message))
  page.on("console", message => { if (message.type() === "error") errors.push(message.text()) })
  const serve = async route => {
    const url = route.request().url()
    if (!url.startsWith(origin)) return route.abort()
    const relative = url.slice(origin.length).split("?")[0]
    const file = !relative || relative.endsWith("/") ? relative + "index.html" : relative
    assert(!file.includes(".."))
    return route.fulfill({path: path.join(root, file), contentType: file.endsWith(".mjs") ? "text/javascript" : undefined})
  }
  await page.route("**/*", serve)
  await page.goto(origin)
  await page.waitForSelector(".card")
  assert.equal(await page.locator(".card").count(), entries.length)
  const lock = await readFile(path.join(root, "oil.lock"), "utf8").catch(error => {
    if (error.code !== "ENOENT") throw error
  })
  const build = page.locator("#oil-build")
  const guide = await readFile(path.join(root, "llms.txt"), "utf8")
  if (lock === undefined) {
    assert.equal(await build.count(), 0)
    assert(!guide.includes("This gallery used Oil"))
    assert.equal(await page.textContent("#setup-oil"), "Oil")
  } else {
    const revision = lock.trim()
    assert.match(revision, /^[a-f0-9]{40}$/)
    assert.equal(await build.innerText(), "Oil " + revision.slice(0, 8))
    assert.equal(await build.getAttribute("href"), "./oil.lock?v=" + revision)
    const label = await page.textContent("#setup-oil")
    assert(guide.includes("This gallery used " + label + " at " + revision))
    assert(guide.includes(await page.getAttribute("#seed-guide", "href")))
    assert(guide.includes("/oil/blob/" + revision + "/llms.txt"))
    const macGuide = "https://github.com/nearbycoder/oil/blob/" + revision + "/docs/mac-apps.md#first-window"
    assert.equal(await page.getAttribute("#omac-guide", "href"), macGuide)
    assert(guide.includes(macGuide))
  }
  // Keep the host clipboard untouched. Compare a real click's entire payload,
  // including shell redirects and line endings, against the static guide.
  await page.evaluate(() => Object.defineProperty(navigator, "clipboard", {
    configurable: true, value: {writeText: async text => { window.copied = text }}
  }))
  await page.click("#copy-agent")
  assert.equal(await page.evaluate(() => window.copied), guide)
  assert.equal(await page.innerText("#copy-agent"), "Copied")
  await page.click(".mac-link")
  const macBrief = page.locator("#mac-brief")
  const original = await macBrief.inputValue()
  assert(original.includes("a resizable window, a menu bar popover, and a floating mini panel"))
  assert(original.includes("tools/build-macos.sh out/Cadence.app"))
  if (lock) assert(original.includes(lock.trim()))
  const idea = "A break timer for <writers> & musicians / 25 min"
  await page.fill("#mac-idea", idea)
  await page.uncheck("#mac-panel")
  await page.click("#copy-mac")
  const customized = await macBrief.inputValue()
  assert(customized.includes(idea))
  assert(!customized.includes("floating mini panel"))
  assert.equal(await page.evaluate(() => window.copied), customized)
  await page.click("#copy-mac-commands")
  assert.equal(await page.evaluate(() => window.copied), await page.textContent("#mac-commands"))
  await page.click(".win-link")
  const winBrief = page.locator("#win-brief")
  assert((await winBrief.inputValue()).includes("a notification area menu"))
  if (lock) assert((await winBrief.inputValue()).includes(lock.trim()))
  await page.fill("#win-idea", idea)
  await page.uncheck("#win-menu")
  await page.click("#copy-win")
  assert.equal(await page.evaluate(() => window.copied), await winBrief.inputValue())
  assert((await winBrief.inputValue()).includes(idea))
  assert(!(await winBrief.inputValue()).includes("a notification area menu"))
  await page.click("#copy-win-commands")
  assert.equal(await page.evaluate(() => window.copied), await page.textContent("#win-commands"))
  await page.click('a[href="#quickstart"]')
  await page.waitForSelector("#quickstart")
  assert.equal(await page.getAttribute("#quickstart a[href='./llms.txt']", "href"), "./llms.txt")
  const commands = await page.textContent("#setup-commands")
  assert(guide.includes("```bash\n" + commands + "```"))
  await page.click("#copy-commands")
  assert.equal(await page.evaluate(() => window.copied), commands)
  await page.setViewportSize({width: 320, height: 720})
  assert(await page.evaluate(() => document.documentElement.scrollWidth === innerWidth))
  await page.evaluate(() => {
    navigator.clipboard.writeText = async () => { throw new DOMException("Denied", "NotAllowedError") }
  })
  await page.click("#copy-guide")
  const fallback = page.locator("#copy-text")
  await fallback.waitFor()
  assert.equal(await fallback.evaluate(el => el.value.slice(el.selectionStart, el.selectionEnd)), guide)
  await page.click("#close-copy")
  assert(await page.locator("#copy-guide").evaluate(el => el === document.activeElement))
  await page.click("#quickstart .close-start")
  assert(await page.locator("#quickstart").isHidden())
  await page.click(".mac-link")
  assert(await page.evaluate(() => document.documentElement.scrollWidth === innerWidth))
  await page.uncheck("#mac-menu")
  await page.click("#copy-mac")
  assert.equal(await fallback.inputValue(), await macBrief.inputValue())
  assert((await fallback.inputValue()).includes("Include a resizable window."))
  await page.click("#close-copy")
  await page.click("#macos .close-start")
  await page.click(".win-link")
  assert(await page.evaluate(() => document.documentElement.scrollWidth === innerWidth))
  await page.click("#windows .close-start")
  await page.evaluate(() => { delete navigator.clipboard })
  await page.setViewportSize({width: 1366, height: 900})
  const plain = await browser.newPage({javaScriptEnabled: false})
  await plain.route("**/*", serve)
  await plain.goto(origin + "#macos")
  assert(await plain.locator("#mac-brief").isVisible())
  assert(guide.includes(await plain.inputValue("#mac-brief")))
  assert(await plain.locator("#mac-options").isHidden())
  assert.equal(await plain.textContent("#mac-commands"), await page.textContent("#mac-commands"))
  await plain.goto(origin + "#windows")
  assert(guide.includes(await plain.inputValue("#win-brief")))
  assert(await plain.locator("#win-options").isHidden())
  assert.equal(await plain.textContent("#win-commands"), await page.textContent("#win-commands"))
  await plain.goto(origin + "#quickstart")
  assert(await plain.locator("#setup-commands").isVisible())
  assert.equal(await plain.textContent("#setup-commands"), commands)
  assert(await plain.locator("#copy-agent").isHidden())
  await plain.click("#quickstart a[href='./llms.txt']")
  assert.equal(await plain.textContent("body"), guide)
  await plain.goto(origin + "demo/store/")
  assert.equal(await plain.title(), "Forma lighting · Crude")
  assert.equal(await plain.getAttribute("a", "href"), "../../#store")
  assert.equal(await plain.locator("img").evaluate(img => img.naturalWidth), 1200)
  await plain.close()
  console.log("Verified the agent guide, Bash commands, manual clipboard fallback and script-free quick start")
  const frames = await page.evaluate(checkBackends)
  console.log("Matched", frames, "canvas, WebGL 2 and WebGPU frames against native-equivalent Oil")
  await page.keyboard.press("/")
  await page.keyboard.type("liquid")
  assert.equal(await page.locator(".card:visible").count(), 1)
  await page.locator(".card:visible").click()
  await page.waitForSelector("canvas")
  await page.keyboard.press("ArrowRight")
  await page.click("#inspect")
  const state = async () => JSON.parse(await page.innerText("#tree"))
  assert((await state()).children[0].children[1].checked)
  await page.click("#controls")
  await page.selectOption("#backend", "webgl")
  await page.waitForFunction(() => document.querySelector("#active").textContent.startsWith("WebGL 2"))
  const box = await page.locator("canvas").boundingBox()
  await page.mouse.move(box.x + box.width * 0.41, box.y + box.height * 0.85)
  await page.mouse.down()
  await page.mouse.move(box.x + box.width * 0.9, box.y + box.height * 0.85)
  await page.mouse.up()
  await page.click("#inspect")
  assert.equal((await state()).children[1].value, 30)
  await page.click("#controls")
  await page.selectOption("#backend", "software")
  await page.waitForFunction(() => document.querySelector("#active").textContent.startsWith("Oil"))
  await page.click("#replay")
  await page.waitForFunction(() => document.querySelector("#position").textContent === "4 / 4")
  await page.click("#inspect")
  assert.equal((await state()).phase, 50)
  await page.click("#exit")
  await page.fill("#search", "no such control here")
  await page.click("#clear")
  await page.getByRole("button", {name:"Showcases", exact:true}).click()
  assert.equal(new URL(page.url()).searchParams.get("category"), "Showcases")
  await page.reload()
  await page.waitForSelector(".card")
  const hd = entries.filter(info => info.pixelRatio === 1)
  assert(hd.some(info => info.name === "material"))
  assert.equal(await page.locator(".card:visible").count(), hd.length)
  for (const info of hd) {
    assert.deepEqual([info.width, info.height], [992, 736])
    assert.equal(info.tours.length, 5)
  }
  await page.click(".card[href='#store']")
  await page.waitForSelector("canvas")
  await page.evaluate(() => Object.defineProperty(navigator, "clipboard", {
    value: {writeText: async text => { window.copied = text }}
  }))
  await page.click("#share")
  const shared = await page.evaluate(() => window.copied)
  assert.equal(shared, origin + "demo/store/?category=Showcases")
  await page.goto(shared, {waitUntil: "commit"})
  await page.waitForURL(origin + "?category=Showcases#store")
  await page.waitForSelector("canvas")
  assert.equal(await page.innerText("#demo-title"), "Forma lighting")
  assert.equal(await page.locator(".card:visible").count(), hd.length)
  console.log("Verified script-free demo preview and copied link with a category")
  assert.equal(await page.innerText("#dimensions"), "992 × 736")
  const scaled = await page.locator("canvas").boundingBox()
  assert(scaled.width < 992)
  await page.mouse.click(scaled.x + scaled.width * 648/992, scaled.y + scaled.height * 376/736)
  await page.click("#inspect")
  assert.equal((await state()).finish, "Olive")
  await page.click("#controls")
  await page.click("#size")
  assert.equal((await page.locator("canvas").boundingBox()).width, 992)
  await page.click("#inspect")
  assert.equal((await state()).finish, "Olive")
  await page.click("#controls")
  await page.click("#size")
  await page.selectOption("#walkthrough", {label: "Add to bag"})
  await page.click("#sequence button:last-child")
  await page.click("#inspect")
  assert((await state()).bagCount > 0)
  await page.click("#controls")
  const [download] = await Promise.all([page.waitForEvent("download"), page.click("#save")])
  assert.equal(download.suggestedFilename(), "crude-store.png")
  const frame = await readFile(await download.path())
  assert.deepEqual([frame.readUInt32BE(16), frame.readUInt32BE(20)], [992, 736])
  await page.click("#exit")
  await page.getByRole("button", {name:"Graphics", exact:true}).click()
  assert.equal(await page.locator(".card:visible").count(), entries.filter(e => e.category === "Graphics").length)
  await page.getByRole("button", {name:"All demos"}).click()
  await page.setViewportSize({width: 375, height: 812})
  await page.click(".card[href='#material']")
  await page.waitForSelector("canvas")
  const phone = await page.locator("canvas").boundingBox()
  assert(phone.width <= 375)
  assert.deepEqual(await page.locator("canvas").evaluate(c => [c.width, c.height]), [992, 736])
  const tap = (x, y) => page.mouse.click(phone.x + x * phone.width / 992, phone.y + y * phone.height / 736)
  await tap(268, 544)
  await tap(680, 628)
  await tap(856, 58)
  await page.click("#inspect")
  const gold = await state()
  assert(gold.children[0].children[1].checked)
  assert.equal(gold.children[1].value, 23)
  assert.equal(gold.children.at(-1).label, "Play")
  await page.click("#exit")
  await page.click(".card[href='#board']")
  await page.waitForSelector("canvas")
  await page.click("#size")
  assert(await page.evaluate(() => {
    const pane = document.querySelector(".viewport")
    return pane.clientWidth < pane.scrollWidth && pane.scrollWidth === 992 &&
      document.querySelector("dialog").scrollWidth === document.querySelector("dialog").clientWidth
  }))
  await page.click("#size")
  await page.click("#exit")
  await page.click(".card[href='#button']")
  await page.waitForSelector("canvas")
  const tray = await page.locator("canvas").boundingBox()
  assert.deepEqual(await page.locator("canvas").evaluate(c => [c.width, c.height]), [992, 736])
  await page.mouse.click(tray.x + tray.width * 300/496, tray.y + tray.height * 280/368)
  await page.click("#inspect")
  assert.equal((await state()).dice.length, 4)
  await page.click("#controls")
  await page.click("#size")
  const full = await page.locator("canvas").boundingBox()
  assert.equal(full.width, 992)
  await page.mouse.click(full.x + 2 * 72, full.y + 2 * 280)
  await page.click("#inspect")
  assert((await state()).children[0].focused)
  await page.click("#exit")
  await page.click(".card[href='#list']")
  await page.waitForSelector("canvas")
  // A static demo must deliver a burst of input but paint only once.
  // Inspecting the tree and waiting another frame must not repaint it.
  assert.deepEqual(await page.evaluate(async () => {
    const surface = document.querySelector("#surface")
    const ctx = surface.querySelector("canvas").getContext("2d")
    const paint = ctx.putImageData
    const frame = window.requestAnimationFrame
    let draws = 0, requests = 0
    ctx.putImageData = function(...args) { draws++; return paint.apply(this, args) }
    window.requestAnimationFrame = callback => { requests++; return frame.call(window, callback) }
    try {
      for (const key of ["ArrowDown", "Enter", "ArrowUp"])
        surface.dispatchEvent(new KeyboardEvent("keydown", {key, cancelable: true}))
      document.querySelector("#inspect").click()
      await new Promise(resolve => frame(() => frame(resolve)))
      return [requests, draws]
    } finally {
      window.requestAnimationFrame = frame
      ctx.putImageData = paint
    }
  }), [1, 1])
  assert((await state()).children[1].selected && (await state()).children[0].focused)
  await page.click("#step")
  assert((await state()).children[0].selected)
  await page.click("#step")
  assert((await state()).children[1].selected)
  await page.click("#controls")
  await page.click("#sequence button:first-child")
  await page.click("#inspect")
  assert((await state()).children[0].selected)
  await page.click("#restart")
  await page.click("#controls")
  await page.click("#keys")
  await page.click("button[aria-label=ArrowDown]")
  await page.click("button[aria-label=Enter]")
  await page.click("#inspect")
  assert((await state()).children[1].selected)
  assert(await page.evaluate(() => document.documentElement.scrollWidth === innerWidth &&
    document.querySelector("dialog").scrollWidth === document.querySelector("dialog").clientWidth))
  await page.click("#exit")
  assert.equal(await page.locator("#surface canvas, #sequence button").count(), 0)
  assert.equal(await page.textContent("#tree"), "")
  // A direct URL must load and expose a usable canvas for every scene.
  for (const info of entries) {
    await page.evaluate(name => { location.hash = name }, info.name)
    await page.waitForFunction(title => document.querySelector("canvas")?.getAttribute("aria-label") === title, info.title)
    assert.equal(await page.locator("#error").isVisible(), false, info.name)
  }
  assert.deepEqual(errors, [])
  console.log("Verified live input, replay, filtering, mobile keys and all", entries.length, "deep links")
} finally {
  await browser.close()
}
