// Only the isolated test page uses the clipboard. All assets are local.
import assert from "node:assert/strict"
import path from "node:path"
const {chromium} = await import(process.env.PLAYWRIGHT_MODULE || "playwright")
const browser = await chromium.launch({executablePath: process.env.CHROMIUM || undefined})
const origin = "https://example.test/crude/"
const root = path.resolve(process.argv[2])
const errors = []

async function open(width, hasTouch) {
  const page = await browser.newPage({viewport: {width, height: 800}, hasTouch,
    permissions: ["clipboard-read", "clipboard-write"]})
  page.setDefaultTimeout(5000)
  page.on("pageerror", error => errors.push(error.message))
  await page.route("**/*", async route => {
    const url = route.request().url()
    if (!url.startsWith(origin)) return route.abort()
    const file = url.slice(origin.length) || "index.html"
    assert(!file.includes(".."))
    return route.fulfill({path: path.join(root, file),
      contentType: file.endsWith(".mjs") ? "text/javascript" : undefined})
  })
  await page.goto(origin)
  await page.getByRole("form", {name: "Edit trail card"}).getByRole("button").first().waitFor()
  return page
}

try {
  const page = await open(1280, false)
  const press = key => page.keyboard.press(key)
  const focused = async (role, name) => {
    assert(await page.getByRole(role, {name, exact: true}).evaluate(el => el === document.activeElement), name)
  }
  const title = page.getByRole("textbox", {name: "Trail name"})
  const notes = page.getByRole("textbox", {name: "Field notes"})
  const facts = page.locator(".facts")
  const status = page.getByRole("status")
  const clipboard = () => page.evaluate(() => navigator.clipboard.readText())

  await press("Tab")
  await focused("textbox", "Trail name")
  await press("Control+a")
  await page.keyboard.insertText("Café 雪 🌲")
  await press("Control+a")
  await press("Control+c")
  assert.equal(await clipboard(), "Café 雪 🌲")
  await press("Control+x")
  assert.equal(await title.inputValue(), "")
  await press("Control+v")
  assert.equal(await title.inputValue(), "Café 雪 🌲")
  await press("Home")
  await page.keyboard.insertText("West ")
  assert.equal(await title.evaluate(el => el.selectionStart), 5)
  assert.equal(await page.locator("h2").textContent(), "West Café 雪 🌲")
  await page.keyboard.insertText("é".repeat(51))
  assert.match(await status.textContent(), /100 UTF-8 bytes/)
  assert.equal(await title.inputValue(), "West Café 雪 🌲")

  assert.equal(await title.evaluate(el => el.selectionStart), 5)
  await press("Tab")
  await focused("radio", "Hike")
  await press("ArrowRight")
  await focused("radio", "Ride")
  await press("Tab")
  await focused("slider", "Distance (km)")
  await press("End")
  await press("Tab")
  await focused("checkbox", "Out and back")
  await press("Space")
  assert.equal(await facts.textContent(), "Ride · 40 km · Out and back")
  await press("Tab")
  await focused("switch", "Include field notes")
  await press("Space")
  assert(await notes.isDisabled())
  await press("Tab")
  await focused("button", "Reset")
  await press("Shift+Tab")
  await press("Space")
  await press("Tab")
  await focused("textbox", "Field notes")
  await notes.fill("Line 1\nLine 2")
  await press("Tab")
  await press("Tab")
  await focused("button", "Copy summary")
  await press("Enter")
  await page.getByText("Summary copied.").waitFor()
  assert.equal(await clipboard(), "West Café 雪 🌲\nRide · 40 km · Out and back\nLine 1\nLine 2")
  await press("Shift+Tab")
  await press("Enter")
  await focused("button", "Reset")
  assert.equal(await title.inputValue(), "Twin Pines Loop")
  assert.equal(await facts.textContent(), "Hike · 8 km · Loop")

  // Simulate the two composition phases without depending on an installed IME.
  await title.evaluate(el => {
    el.dispatchEvent(new CompositionEvent("compositionstart"))
    el.value = "山"
    el.dispatchEvent(new InputEvent("input", {isComposing: true}))
  })
  assert.equal(await page.locator("h2").textContent(), "Twin Pines Loop")
  await title.evaluate(el => el.dispatchEvent(new CompositionEvent("compositionend")))
  assert.equal(await page.locator("h2").textContent(), "山")
  // A declined clipboard write should leave a manually copyable selection.
  await page.evaluate(() => Object.defineProperty(navigator, "clipboard", {value: undefined}))
  await page.getByRole("button", {name: "Copy summary"}).click()
  assert.match(await status.textContent(), /Clipboard unavailable/)
  assert.match(await page.evaluate(() => getSelection().toString()), /山/)

  const phone = await open(320, true)
  assert(await phone.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
  assert(await phone.locator("label, button").evaluateAll(els =>
    els.every(el => el.offsetHeight >= 44 && el.offsetWidth >= 44)))
  assert.equal(await phone.getByRole("radio").evaluateAll(radios =>
    new Set(radios.map(el => el.getBoundingClientRect().y)).size), 1)
  await phone.getByText("Walk", {exact: true}).tap()
  await phone.getByText("Out and back", {exact: true}).tap()
  assert.equal(await phone.locator(".facts").textContent(), "Walk · 8 km · Out and back")
  await phone.getByRole("switch").tap()
  assert(await phone.getByRole("textbox", {name: "Field notes"}).isDisabled())
  await phone.getByRole("textbox", {name: "Trail name"}).fill("W".repeat(100))
  await phone.setViewportSize({width: 1000, height: 700})
  assert(await phone.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
  assert.equal(await phone.locator("h2").textContent(), "W".repeat(100))
  assert.deepEqual(errors, [])
  console.log("Verified named controls, keyboard and touch navigation, clipboard and responsive layout")
} finally {
  await browser.close()
}
