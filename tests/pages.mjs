// Run the same inputs through native Oil and the actual browser modules.
import {readFileSync as read} from "node:fs"
import {execFileSync} from "node:child_process"
import {createHash} from "node:crypto"
import assert from "node:assert/strict"
import {pathToFileURL} from "node:url"
const [, , dir, reference] = process.argv
const html = read(dir + "/index.html", "utf8")
assert.ok(html.includes('href="./daybook/"'))
assert.ok(read(dir + "/daybook/index.html", "utf8").includes("Daybook"))
const guide = read(dir + "/llms.txt", "utf8")
const commands = guide.match(/^```bash\n([\s\S]+?)^```$/m)[1]
execFileSync("bash", ["-n"], {input: commands})
assert(commands.includes("tools/rebuild-oil.sh out/toolchain out/oil"))
for (const seed of ["oil-linux-x64", "oil-linux-arm64", "oil-macos-arm64"]) assert(guide.includes(seed))
assert(html.includes("macOS on Apple silicon"))
const escaped = text => text.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
assert.ok(html.includes('<template id="agent-context">' + escaped(guide) + '</template>'))
assert.ok(html.includes('<code id="setup-commands">' + escaped(commands) + '</code>'))
assert.ok(html.includes('href="./llms.txt"'))
assert.ok(html.includes('href="#quickstart"'))
const brief = guide.split("## Propose a Mac app\n\n")[1].split("\n## ")[0].trim()
const mac = brief.match(/^```sh\n([\s\S]+?)^```$/m)[1]
assert(html.includes('href="#macos"'))
assert(html.includes('spellcheck="false">' + escaped(brief) + '</textarea>'))
assert(html.includes('<code id="mac-commands">' + escaped(mac) + '</code>'))
assert(mac.includes("tools/build-macos.sh out/Cadence.app\n  open out/Cadence.app"))
assert(brief.includes("tests/macos.sh"))
assert(brief.includes("tools/build-workspace.sh out/Shoal.app"))
assert(html.includes("docs/workspace.md"))
assert(brief.includes("omac new Focus --template mac-app --menu-bar --crude"))
assert(brief.includes("omac dev Focus --checked"))
execFileSync("bash", ["-n"], {input: mac})
const winBrief = guide.split("## Propose a Windows app\n\n")[1].split("\n## ")[0].trim()
const powershell = winBrief.match(/^```powershell\n([\s\S]+?)^```$/m)[1]
assert(html.includes('href="#windows"'))
assert(html.includes('spellcheck="false">' + escaped(winBrief) + '</textarea>'))
assert(html.includes('<code id="win-commands">' + escaped(powershell) + '</code>'))
assert(powershell.includes("./tools/build-windows.ps1 out/Cadence.exe\n./out/Cadence.exe"))
assert(winBrief.includes("tests/windows.ps1"))
assert(winBrief.includes("./tools/build-windows.ps1 -Workspace out/Shoal.exe"))
assert(guide.includes("tools/build-tui.sh --portable out/terminal"))
const {scene, steps} = await import(pathToFileURL(dir + "/runtime.mjs"))
const expected = JSON.parse(read(reference))
const entries = JSON.parse(read(dir + "/catalog.json"))

// Preview bots must be able to resolve a distinct card without running JS.
const site = "https://nearbycoder.github.io/crude/"
const cards = new Set()
function checkPreview(route, name) {
  const page = read(dir + "/" + route + "index.html", "utf8")
  const head = page.split(/<script|<style|<\/head>/, 1)[0]
  const fields = new Map()
  for (const [, key, value] of head.matchAll(/<meta (?:name|property)="([^"]+)" content="([^"]+)">/g)) {
    assert(!fields.has(key), name + " duplicate " + key)
    fields.set(key, value)
  }
  assert(head.includes(`<link rel="canonical" href="${site + route}">`))
  assert.equal(fields.get("og:url"), site + route)
  assert.equal(fields.get("og:type"), "website")
  assert.equal(fields.get("og:title"), head.match(/<title>([^<]+)<\/title>/)[1])
  assert.equal(fields.get("og:description"), fields.get("description"))
  assert.equal(fields.get("twitter:card"), "summary_large_image")
  for (const key of ["title", "description", "image", "image:alt"]) {
    assert(fields.get("og:" + key), name + " missing " + key)
    assert.equal(fields.get("twitter:" + key), fields.get("og:" + key))
  }
  const png = read(dir + "/social/" + name + ".png")
  const revision = createHash("sha256").update(png).digest("hex").slice(0, 12)
  assert.equal(fields.get("og:image"), site + "social/" + name + ".png?v=" + revision)
  assert.equal(fields.get("og:image:type"), "image/png")
  assert.equal(png.toString("hex", 0, 8), "89504e470d0a1a0a")
  assert.deepEqual([png.readUInt32BE(16), png.readUInt32BE(20)], [1200, 630])
  assert.deepEqual([fields.get("og:image:width"), fields.get("og:image:height")], ["1200", "630"])
  assert(!cards.has(revision), name + " reused a preview")
  cards.add(revision)
}
checkPreview("", "gallery")
checkPreview("daybook/", "daybook")
for (const entry of entries) checkPreview("demo/" + entry.name + "/", entry.name)
console.log("Verified", cards.size, "static social previews")

let pixels = 0, tours = 0
for (const info of entries) {
  const {name, replay} = info
  const size = {console: [1488, 960], list: [960, 768]}[name] || [992, 736]
  assert.deepEqual([info.width, info.height], size, name)
  assert(info.hidpi && [1, 2].includes(info.pixelRatio), name)
  const bytes = read(dir + "/modules/" + name + ".wasm")
  const module = new WebAssembly.Module(bytes)
  assert.equal(typeof info.animated, "boolean", name)
  const rgb = Buffer.alloc(info.width * info.height * 3)
  const sequences = [[], replay, ...info.tours.map(t => t.tokens)]
  tours += info.tours.length
  assert.equal(sequences.length, expected[name].length)
  for (const [i, [hash, tree]] of expected[name].entries()) {
    const model = scene(module, info)
    for (const step of steps(sequences[i])) {
      assert.notEqual(model.step(step), 2, name + " rejected " + step)
    }
    const rgba = model.paint()
    if (i === 0 && info.pixelRatio === 2) {
      // An enlarged low-resolution buffer would have identical 2x2 blocks.
      const words = new Uint32Array(rgba.buffer, rgba.byteOffset, rgba.byteLength / 4)
      let detailed = 0
      for (let y = 0; y < info.height; y += 2) for (let x = 0; x < info.width; x += 2) {
        const k = y * info.width + x
        if (words[k] !== words[k+1] || words[k] !== words[k+info.width] ||
            words[k] !== words[k+info.width+1]) detailed++
      }
      assert(detailed > 100, name + " lacks subpixel detail")
    }
    assert.equal(rgba.length, info.width * info.height * 4)
    for (let a = 0, b = 0; a < rgba.length; a += 4) {
      rgb[b++] = rgba[a]
      rgb[b++] = rgba[a+1]
      rgb[b++] = rgba[a+2]
      if (rgba[a+3] !== 255) assert.fail(name + " translucent output at byte " + a)
    }
    assert.equal(createHash("sha256").update(rgb).digest("hex"), hash, name + " pixels, state " + i)
    assert.deepEqual(model.tree(), tree, name + " tree, state " + i)
    pixels += rgb.length / 3
    if (i === 0) {
      assert.equal(model.paint(true).byteLength, rgba.length + (name === "material" ? info.width * 4 : 0))
      if (!info.animated) {
        assert.equal(model.call(5, 1000), 0, name + " needs a clock")
        assert.deepEqual(model.tree(), tree, name + " changed on an idle tick")
      }
      if (name === "grapheme") {
        for (const input of ["a\0b", "a".repeat(129), "é".repeat(65), "a".repeat(126) + "🦀"]) {
          assert.equal(model.step(["paste", input]), 2)
          assert.deepEqual(model.tree(), tree)
        }
        assert.equal(model.step(["ctrl+a"]), 1)
        assert.equal(model.step(["paste", "é".repeat(64)]), 1)
      }
    }
  }
}
console.log("Verified", entries.length, "live Wasm demos,", tours, "walkthroughs,", pixels, "native pixels and all trees")
