// Run the same inputs through native Oil and the actual browser modules.
import {readFileSync as read} from "node:fs"
import {createHash} from "node:crypto"
import assert from "node:assert/strict"
import {pathToFileURL} from "node:url"
const [, , dir, reference] = process.argv
const {scene, steps} = await import(pathToFileURL(dir + "/runtime.mjs"))
const expected = JSON.parse(read(reference))
const entries = JSON.parse(read(dir + "/catalog.json"))
let pixels = 0
for (const info of entries) {
  const {name, replay} = info
  const bytes = read(dir + "/modules/" + name + ".wasm")
  const model = scene(new WebAssembly.Module(bytes), info)
  for (const [i, [hash, tree]] of expected[name].entries()) {
    if (i) for (const step of steps(replay)) {
      assert.notEqual(model.step(step), 2, name + " rejected " + step)
    }
    const rgba = model.paint()
    const rgb = Buffer.alloc(rgba.length / 4 * 3)
    for (let a = 0, b = 0; a < rgba.length; a++) if (a % 4 !== 3) rgb[b++] = rgba[a]
    assert.equal(createHash("sha256").update(rgb).digest("hex"), hash, name + " pixels, state " + i)
    assert.deepEqual(model.tree(), tree, name + " tree, state " + i)
    pixels += rgb.length / 3
  }
}
console.log("Verified", entries.length, "live Wasm demos,", pixels, "native pixels and both trees per demo")
