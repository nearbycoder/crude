import assert from "node:assert/strict"
import {readFile} from "node:fs/promises"
import path from "node:path"
import {pathToFileURL} from "node:url"

const root = process.argv[2]
const {controls} = await import(pathToFileURL(path.join(root, "dom.mjs")))
const module = await WebAssembly.compile(await readFile(path.join(root, "controls.wasm")))
const model = controls(module)
const native = (await readFile(process.argv[3], "utf8")).trim().split("\n").map(JSON.parse)
const steps = [
  [1, "focus"], [1, "edit", 'Ridge "A" 🌲'], [1, "blur"],
  [4, "click"], [5, "set-value", 82], [6, "click"], [8, "edit", "é\n雪\\pine"],
  [7, "click"], [7, "click"], [8, "edit", ""], [9, "focus"], [9, "click"]
]
assert.equal(native.length, steps.length + 1)
assert.deepEqual(model.tree(), native[0])
function reject(code, ...args) {
  const before = model.tree()
  assert.equal(model.send(...args), code)
  assert.deepEqual(model.tree(), before)
}
reject(1, 1, 1, "edit", "Denied", false)
reject(2, 1, 99, "click")
reject(3, 1, 1, "click")
reject(4, 1, 1, "edit", "🌲".repeat(26))
reject(4, 1, 8, "edit", "a".repeat(4097))
reject(4, 1, 8, "edit", "\0")
reject(4, 1, 1, "edit", "\n")
reject(5, 0, 7, "click")
for (const [i, step] of steps.entries()) {
  assert.equal(model.send(1, ...step), 0)
  assert.deepEqual(model.tree(), native[i+1])
  if (i === 7) reject(1, 1, 8, "edit", "Disabled")
}
reject(5, 1, 9, "click")
assert.equal(model.tree().generation, 2)
assert.equal(model.send(2, 1, "edit", "🌲".repeat(25)), 0)
assert.equal(model.tree().children[0].value, "🌲".repeat(25))
const fresh = controls(module)
assert.deepEqual(fresh.tree(), native[0])
// A host must provide every action reported by the Oil inspection tree.
for (const field of fresh.tree().children) {
  for (const action of field.actions) {
    const value = action === "edit" ? "" : 0
    assert.equal(controls(module).send(1, field.id, action, value), 0, field.key + " " + action)
  }
}
console.log("Matched all", native.length, "native and Wasm trees, including Unicode drafts and reset")
