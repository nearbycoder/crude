// Exercise the standalone download and an intercepted static origin.
// No external page, application server or account is used.
import assert from "node:assert/strict"
import {readFile} from "node:fs/promises"
import path from "node:path"
import {pathToFileURL} from "node:url"

const {chromium} = await import(process.env.PLAYWRIGHT_MODULE || "playwright")
const browser = await chromium.launch({executablePath: process.env.CHROMIUM || undefined})
const html = path.resolve(process.argv[2], "index.html")
const origin = "https://example.test/crude/daybook/"
const key = "crude.daybook.v1"
const errors = []
const role = (page, role, name) => page.getByRole(role, {name, exact: true})
const button = (page, name) => role(page, "button", name)
const heading = (page, name) => role(page, "heading", name)
const activate = (page, name) => button(page, name).click()
const title = page => role(page, "textbox", "Title")
const search = page => role(page, "searchbox", "Search entries")
const text = page => role(page, "textbox", "Notes")
const saved = page => page.evaluate(key => localStorage.getItem(key), key)
const status = page => page.locator("#status")
let audits = 0

async function ready(page, url = origin) {
  page.on("pageerror", error => errors.push(error.message))
  await page.goto(url)
  await heading(page, "Daybook").waitFor()
}
async function open({phone = false, setup, offline = false} = {}) {
  const context = await browser.newContext({
    viewport: phone ? {width: 320, height: 650} : {width: 1320, height: 820},
    hasTouch: phone, isMobile: phone, acceptDownloads: true
  })
  context.setDefaultTimeout(5000)
  const url = offline ? pathToFileURL(html).href : origin
  await context.route("**/*", route => {
    if (route.request().url() === url) return offline ? route.continue() : route.fulfill({path: html})
    errors.push("Unexpected request: " + route.request().url())
    return route.abort()
  })
  if (setup) await context.addInitScript(setup, key)
  const page = await context.newPage()
  await ready(page, url)
  return page
}
async function focused(locator) {
  assert(await locator.evaluate(el => el === document.activeElement), "expected focus on " + locator)
}
async function audit(page) {
  if (!process.env.AXE_CORE) return
  if (!await page.evaluate(() => !!window.axe)) await page.addScriptTag({path: process.env.AXE_CORE})
  const issues = await page.evaluate(async () => (await axe.run()).violations.map(v =>
    [v.id, ...v.nodes.map(n => [n.target, n.failureSummary])]))
  assert.deepEqual(issues, [])
  audits++
}
async function fits(page) {
  assert.deepEqual(await page.evaluate(() => {
    const nodes = [document.documentElement, ...document.querySelectorAll(
      "#app, #entries, #items, #reader, #library, dialog[open], .masthead, .reader-tools, .crude-controls")]
    return nodes.filter(el => el.clientWidth && el.scrollWidth > el.clientWidth + 1)
      .map(el => [el.id, el.scrollWidth, el.clientWidth])
  }), [])
}
async function importFile(page, contents) {
  const [chooser] = await Promise.all([page.waitForEvent("filechooser"), activate(page, "Import")])
  await chooser.setFiles({name: "book.json", mimeType: "application/json", buffer: Buffer.from(contents)})
}
async function exportFile(page) {
  const [download] = await Promise.all([page.waitForEvent("download"), activate(page, "Export")])
  assert.equal(download.suggestedFilename(), "daybook.json")
  return JSON.parse(await readFile(await download.path(), "utf8"))
}

try {
  const local = await open({offline: true})
  await activate(local, "New entry")
  await title(local).fill("Offline")
  await activate(local, "Create entry")
  await heading(local, "Offline").waitFor()
  assert.equal((await exportFile(local)).entries[0].title, "Offline")
  if (!await local.getByRole("alert").count()) {
    await local.reload()
    await heading(local, "Offline").waitFor()
  }
  await local.context().close()

  const page = await open()
  const press = key => page.keyboard.press(key)
  const list = page.getByRole("list", {name: "Entries"})
  const row = name => button(list, name)
  assert.equal(await list.getByRole("button").count(), 8)
  assert.equal(await page.locator("#body li").count(), 3)
  await heading(page, "For the next visit").waitFor()
  await audit(page)
  await fits(page)
  await press("/")
  await focused(search(page))
  await search(page).fill("jUnE")
  assert.equal(await list.getByRole("button").count(), 2)
  await press("ArrowDown")
  await focused(row("A morning at South Pier"))
  await press("ArrowDown")
  await focused(row("Transcribe June’s interview"))
  await press("Enter")
  await focused(heading(page, "Transcribe June’s interview"))
  await press("Shift+Tab")
  await focused(button(page, "Edit"))
  await press("Enter")
  await focused(title(page))
  await title(page).fill("Edited 🌲")
  await press("Control+Enter")
  await focused(heading(page, "Edited 🌲"))
  await press("Control+z")
  await focused(button(page, "Redo"))
  await heading(page, "Transcribe June’s interview").waitFor()
  await press("Control+Shift+z")
  await heading(page, "Edited 🌲").waitFor()
  await activate(page, "Sort entries, Recent")
  await button(page, "Sort entries, Title").waitFor()
  assert.equal(await list.getByRole("button").first().textContent(), "A morning at South Pier")
  await activate(page, "New entry")
  const form = role(page, "form", "New entry")
  const create = button(page, "Create entry")
  await focused(title(page))
  assert(await create.isDisabled())
  await title(page).fill("x".repeat(145))
  assert.equal(await title(page).inputValue(), "")
  assert.match(await form.getByRole("status").textContent(), /144 UTF-8 bytes/)
  await title(page).evaluate(el => {
    el.dispatchEvent(new CompositionEvent("compositionstart"))
    el.value = "雪"
    el.dispatchEvent(new InputEvent("input", {isComposing: true}))
  })
  assert(await create.isDisabled())
  await title(page).evaluate(el => el.dispatchEvent(new CompositionEvent("compositionend")))
  assert(await create.isEnabled())
  await title(page).fill("雪 · Test the print")
  await press("Tab")
  const folder = role(form, "combobox", "Project")
  await focused(folder)
  await folder.fill("Proofs")
  await press("Tab")
  await focused(role(form, "radio", "Note"))
  await press("ArrowRight")
  await focused(role(form, "radio", "Task"))
  await press("Tab")
  await focused(role(form, "checkbox", "Completed"))
  await press("Space")
  await press("Tab")
  await focused(text(page))
  const body = "## Café\n\n- Try a new stock\n- Read <b>sample</b> literally\n\nOil\t+\tCrude"
  await text(page).fill(body)
  await audit(page)
  await press("Control+Enter")
  await heading(page, "雪 · Test the print").waitFor()
  await heading(page, "Café").waitFor()
  assert.equal(await page.locator("#body b").count(), 0)
  assert.equal(await page.locator("#body li").last().textContent(), "Read <b>sample</b> literally")
  await activate(page, "Reopen task")
  await activate(page, "Open tasks 3")
  await activate(page, "Mark complete")
  assert.equal(await list.getByRole("button").count(), 2)
  await activate(page, "Undo")
  await activate(page, "Proofs 1")
  await activate(page, "Pin entry")
  await activate(page, "Pinned 3")
  await row("雪 · Test the print").click()
  await activate(page, "Archive entry")
  await activate(page, "Archive 2")
  await row("雪 · Test the print").click()
  assert.equal(await button(page, "Edit").count(), 0)
  await activate(page, "Delete entry")
  assert.equal(await row("雪 · Test the print").count(), 0)
  await activate(page, "Undo")
  await activate(page, "Restore entry")
  await page.reload()
  await heading(page, "雪 · Test the print").waitFor()
  assert(await button(page, "Undo").isDisabled())
  const backup = await exportFile(page)
  assert.deepEqual(backup, JSON.parse(await saved(page)))
  assert.equal(backup.entries[0].body, body)
  const empty = JSON.stringify({format: backup.format, entries: []})
  await importFile(page, '{"entries":')
  await status(page).filter({hasText: "Invalid Daybook file"}).waitFor()
  assert.deepEqual(backup, JSON.parse(await saved(page)))
  await importFile(page, empty)
  await heading(page, "Replace your notebook?").waitFor()
  await focused(button(page, "Cancel"))
  await audit(page)
  await press("Escape")
  await focused(button(page, "Import"))
  assert.deepEqual(backup, JSON.parse(await saved(page)))
  await importFile(page, empty)
  await activate(page, "Replace notebook")
  assert.equal(await saved(page), empty)
  await activate(page, "Undo")
  assert.deepEqual(backup, JSON.parse(await saved(page)))
  await page.emulateMedia({colorScheme: "dark"})
  await audit(page)
  await page.emulateMedia({forcedColors: "active"})
  await fits(page)

  // A tab opened before a later commit must not overwrite it silently.
  const peer = await page.context().newPage()
  await ready(peer)
  await activate(page, "Unpin entry")
  await peer.getByRole("alert").filter({hasText: "another tab"}).waitFor()
  const stored = await saved(page)
  await activate(peer, "Archive entry")
  assert.equal(await saved(peer), stored)
  assert.equal((await exportFile(peer)).entries[0].archived, true)
  await page.context().close()

  const phone = await open({phone: true})
  const tap = name => button(phone, name).tap()
  await fits(phone)
  await audit(phone)
  assert(await phone.locator("button:visible").evaluateAll(nodes =>
    nodes.every(el => el.offsetHeight >= 44 && el.offsetWidth >= 44)))
  await tap("Browse notebook")
  await audit(phone)
  await fits(phone)
  await button(phone, "Import").waitFor()
  await tap("Clear examples")
  await heading(phone, "Clear example entries?").waitFor()
  await tap("Clear examples")
  assert.equal(await saved(phone), empty)
  await tap("New entry")
  await title(phone).fill("W".repeat(144))
  await role(phone, "combobox", "Project").fill("P".repeat(48))
  await role(phone, "radio", "Task").tap()
  await text(phone).fill("雪".repeat(1365))
  await fits(phone)
  await audit(phone)
  await tap("Create entry")
  await fits(phone)
  await tap("Back to entries")
  await fits(phone)
  await tap("Browse notebook")
  await fits(phone)
  await tap("Open tasks 1")
  await tap("W".repeat(144))
  await tap("Edit")
  await title(phone).fill("Discard me")
  await tap("Cancel")
  await heading(phone, "W".repeat(144)).waitFor()
  for (const width of [390, 660, 720, 800, 1025, 1400, 320]) {
    await phone.setViewportSize({width, height: 700})
    await phone.evaluate(() => new Promise(resolve => requestAnimationFrame(() => resolve())))
    await fits(phone)
    await heading(phone, "W".repeat(144)).waitFor()
  }
  await phone.context().close()

  const denied = await open({setup: () => {
    Object.defineProperty(window, "localStorage", {get() { throw new DOMException("Unavailable") }})
  }})
  await denied.getByRole("alert").filter({hasText: "unavailable"}).waitFor()
  await activate(denied, "Archive entry")
  assert.equal((await exportFile(denied)).entries[0].archived, true)
  await denied.context().close()

  const broken = await open({setup: key => localStorage.setItem(key, "incomplete")})
  await broken.getByRole("alert").filter({hasText: "untouched"}).waitFor()
  await activate(broken, "Clear examples")
  await activate(broken.getByRole("dialog"), "Clear examples")
  assert.equal(await saved(broken), "incomplete")
  await activate(broken, "Undo")
  await activate(broken, "Archive entry")
  assert.equal(await saved(broken), "incomplete")
  await importFile(broken, empty)
  await activate(broken, "Replace notebook")
  assert.equal(await saved(broken), empty)
  assert.deepEqual(errors, [])
  console.log("Verified standalone and hosted Daybook, keyboard, touch, focus, reflow, persistence and file exchange")
  if (audits) console.log("Passed", audits, "axe-core audits")
} finally {
  await browser.close()
}
