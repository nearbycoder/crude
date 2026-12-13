import assert from "node:assert/strict"
import {readFile} from "node:fs/promises"
import path from "node:path"
import {pathToFileURL} from "node:url"

const root = process.argv[2]
const {documentLimit, documentModel} = await import(pathToFileURL(path.join(root, "dom_document.mjs")))
const module = await WebAssembly.compile(await readFile(path.join(root, "daybook.wasm")))
assert.deepEqual(WebAssembly.Module.imports(module), [{module: "oil", name: "emit_byte", kind: "function"}])
const fresh = () => documentModel(module, () => new Date(2024, 2, 1))
const model = fresh()
const view = model.tree
const book = () => JSON.parse(model.write())
const original = book()
const empty = {format: "crude.daybook.v1", entries: []}
const controls = () => view().editor ?? view().controls
const find = key => controls().children.find(c => c.key === key)
function send(key, value = 0) {
  const action = typeof value === "string" ? "edit" : "click"
  return model.send(controls().generation, find(key).id, action, value)
}
function apply(key, value) {
  assert.equal(send(key, value), 0, key)
}
function reject(code, run) {
  const before = [view(), book()]
  const error = run()
  if (code) assert.equal(error, code)
  else assert.notEqual(error, 0)
  assert.deepEqual([view(), book()], before)
}

assert.equal(original.entries[2].updated, "2024-02-29")
assert.deepEqual(view().views.map(v => v.count), [8, 2, 2, 1])
assert.deepEqual(view().projects.map(v => v.name), ["Coastlines", "Personal", "Studio"])
assert.equal(view().detail.lines.filter(([kind]) => kind === "bullet").length, 3)
const native = JSON.parse(await readFile(process.argv[3], "utf8"))
const replay = [
  ["fresh"], ["keep"], ["search", "JUNE"], ["open", 5], ["clear"], ["sort"], ["project", 1],
  ["new"], ["title", 'Field "A" 雪 🌲'], ["body", "## Café\n\n- é\n- 雪\\pine\nA\tB"],
  ["Task"], ["done"], ["save"], ["complete"], ["edit"], ["folder", "Ridge"], ["save"],
  ["pin"], ["move"], ["undo"], ["undo"], ["archive"], ["open", 1], ["delete"], ["undo"],
  ["read"], ["replace"], ["undo"]
]
assert.equal(native.length, replay.length + 1)
assert.deepEqual([view(), book()], native[0])
for (const [i, [key, value]] of replay.entries()) {
  if (key === "read") assert.equal(model.read(JSON.stringify(empty)), 0)
  else apply(key, value)
  assert.deepEqual([view(), book()], native[i + 1], key)
}
console.log("Matched", native.length, "Daybook views and documents against native Oil")

// Disabled and stale actions, a row hidden by the query and a stale
// import must leave the current notebook and every draft unchanged.
const stale = controls().generation
apply("all")
reject(5, () => model.send(stale, find("move").id, "click"))
reject(1, () => model.send(controls().generation, find("move").id, "click", 0, false))
reject(1, () => send("delete"))
reject(2, () => send("open", 0))
reject(4, () => send("search", "🌲".repeat(25)))
apply("search", "no such item")
assert.equal(view().detail, null)
reject(2, () => send("open", 1))
apply("clear")
apply("new")
reject(1, () => send("save"))
apply("title", " \u00a0\u3000")
reject(1, () => send("save"))
reject(4, () => send("title", "🌲".repeat(37)))
reject(4, () => send("title", "bad\nvalue"))
reject(4, () => send("body", "z".repeat(4097)))
reject(4, () => send("body", "bad\0value"))
reject(1, () => model.read(JSON.stringify(original)))
apply("title", "A new note")
apply("Task")
apply("done")
apply("Decision")
apply("save")
assert.equal(book().entries[0].type, "Decision")
assert.equal(book().entries[0].done, false)
apply("edit")
apply("title", "Discard me")
apply("cancel")
assert.equal(book().entries[0].title, "A new note")
assert.equal(view().editor, undefined)
assert(!model.write().includes("Discard me"))

// A failure in the last record must not publish a valid earlier record.
// Include schema mistakes, invalid dates, unpaired surrogates and repeated keys.
const note = original.entries[0]
for (const changes of [
  {updated: "1900-02-29"}, {updated: "2024-02-30"}, {updated: "2000-01-2"},
  {title: ""}, {title: " "}, {title: "x".repeat(145)}, {title: null}, {title: "\uD800"},
  {project: "雪".repeat(17)}, {project: "x\n"}, {type: "Other"}, {pinned: 1},
  {done: true}, {body: "x".repeat(4097)}, {archived: undefined}, {extra: []}
]) reject(0, () => model.read(JSON.stringify({...empty, entries: [note, {...note, ...changes}]})))
for (const malformed of [
  "", "[", "{}","null", JSON.stringify({...empty, version: 2}), JSON.stringify({...empty, entries: {}}),
  JSON.stringify({...empty, format: "crude.daybook.v2"}), JSON.stringify(empty) + "]",
  '{"format":"crude.daybook.v1","entries":[],"entr\\u0069es":[]}',
  JSON.stringify({...empty, entries: Array(129).fill(note)})
]) reject(0, () => model.read(malformed))
reject(4, () => model.read(JSON.stringify(original).replace("Pier", "\uD800")))
reject(4, () => model.read(" ".repeat(documentLimit + 1)))
reject(4, () => model.read("雪".repeat(Math.floor(documentLimit / 3) + 1)))

const base = {...note, title: "Snow 雪", body: "", updated: "2000-02-29"}
const prefix = JSON.stringify({...empty, entries: [base]}).indexOf('"body":"') + 8
const long = {...empty, entries: [{...base, body: "n".repeat(1023 - prefix) + "🎻\t\\\nすし"}]}
assert.equal(JSON.stringify(long).indexOf("🎻"), 1023)
const prior = model.write()
assert.equal(model.read(JSON.stringify(long)), 0)
assert(view().confirm)
assert.equal(model.write(), prior)
reject(1, () => send("new"))
reject(1, () => model.read(JSON.stringify(empty)))
apply("keep")
assert.equal(model.write(), prior)
assert.equal(model.read(JSON.stringify(long)), 0)
apply("replace")
assert.deepEqual(book(), long)
apply("search", "🎻")
assert.equal(view().items.length, 1)
apply("undo")
assert.equal(model.write(), prior)
apply("undo")
assert.deepEqual(book(), long)
const restored = fresh()
assert.equal(restored.read(model.write(), {restore: true}), 0)
assert.equal(restored.write(), model.write())

// Even the largest escaped document the app writes must fit the channel.
const full = {...empty, entries: Array.from({length: 128}, (_, i) => ({
  ...note, title: '"'.repeat(144), project: String(i).padStart(48, "\\"), body: "\t".repeat(4096)
}))}
assert(Buffer.byteLength(JSON.stringify(full)) < documentLimit)
assert.equal(model.read(JSON.stringify(full)), 0)
apply("replace")
assert.equal(view().projects.length, 128)
assert.equal(view().items.length, 128)
reject(1, () => send("new"))
assert.deepEqual(book(), full)
assert.equal(restored.read(model.write(), {restore: true}), 0)
assert.equal(restored.write(), model.write())
apply("move")
apply("archive")
apply("delete")
apply("new")
apply("title", "Last entry")
apply("save")
assert.equal(book().entries.length, 128)
assert.equal(view().detail.title, "Last entry")
apply("search", "last entry")
assert.equal(view().items.length, 1)
apply("search", "aaaaaaaab")
assert.equal(view().items.length, 0)
console.log("Verified atomic imports, UTF-8 boundaries, capacity, filtering, stale actions and undo/redo")
