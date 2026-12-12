// Run the same inputs through native Oil and the actual browser modules.
import {readFileSync as read} from "node:fs"
import {createHash} from "node:crypto"
import assert from "node:assert/strict"
import {pathToFileURL} from "node:url"
const [, , dir, reference] = process.argv
const {scene, steps} = await import(pathToFileURL(dir + "/runtime.mjs"))
const expected = JSON.parse(read(reference))
const entries = JSON.parse(read(dir + "/catalog.json"))
let pixels = 0, tours = 0
for (const info of entries) {
  const {name, replay} = info
  const size = {console: [1488, 960], list: [960, 768]}[name] || [992, 736]
  assert.deepEqual([info.width, info.height], size, name)
  assert(info.hidpi && [1, 2].includes(info.pixelRatio), name)
  const bytes = read(dir + "/modules/" + name + ".wasm")
  const module = new WebAssembly.Module(bytes)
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
    const rgb = Buffer.alloc(rgba.length / 4 * 3)
    for (let a = 0, b = 0; a < rgba.length; a++) if (a % 4 !== 3) rgb[b++] = rgba[a]
    assert.equal(createHash("sha256").update(rgb).digest("hex"), hash, name + " pixels, state " + i)
    assert.deepEqual(model.tree(), tree, name + " tree, state " + i)
    pixels += rgb.length / 3
  }
}
console.log("Verified", entries.length, "live Wasm demos,", tours, "walkthroughs,", pixels, "native pixels and all trees")
