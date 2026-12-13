// Compare warm Oil software frames in Node, including Wasm-to-RGBA conversion.
// Keep compilation, model setup and byte comparisons outside the timing.
import assert from "node:assert/strict"
import {readFileSync} from "node:fs"
import {resolve} from "node:path"
import {pathToFileURL} from "node:url"

if (process.argv.length !== 4) throw Error("Usage: node tools/benchmark.mjs OLD_PUBLIC NEW_PUBLIC")
const builds = await Promise.all(process.argv.slice(2).map(async dir => {
  const {scene} = await import(pathToFileURL(resolve(dir, "runtime.mjs")))
  const catalog = JSON.parse(readFileSync(resolve(dir, "catalog.json")))
  return name => {
    const module = new WebAssembly.Module(readFileSync(resolve(dir, "modules", name + ".wasm")))
    return scene(module, catalog.find(info => info.name === name))
  }
}))

function median(values) {
  values.sort((a,b) => a-b)
  const mid = values.length / 2
  return (values[mid-1] + values[mid]) / 2
}

console.log("Demo             Old ms    New ms   Speedup")
for (const name of ["button", "spreadsheet", "material", "inbox", "richtext", "console"]) {
  const pair = builds.map(load => load(name))
  for (let i = 0; i < 10; i++) for (const model of pair) model.paint()
  const times = [[], []]
  for (let round = 0; round < 40; round++) {
    const frames = []
    for (const i of round % 2 ? [1,0] : [0,1]) {
      const start = performance.now()
      frames[i] = pair[i].paint()
      times[i].push(performance.now() - start)
    }
    assert.deepEqual(frames[0], frames[1], name + " changed pixels")
  }
  const [a,b] = times.map(median)
  console.log(name.padEnd(13), a.toFixed(2).padStart(9), b.toFixed(2).padStart(9),
    (a/b).toFixed(2).padStart(8) + "x")
}
