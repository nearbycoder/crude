import {controls, mountControls} from "./dom.mjs"

const form = document.querySelector("form")
const title = document.querySelector("h2")
const facts = document.querySelector(".facts")
const message = document.querySelector(".message")

function update(tree, event) {
  const fields = Object.fromEntries(tree.children.map(child => [child.key, child]))
  const activity = tree.children.find(child => child.states?.includes("selected")).name
  const route = fields.return.states.includes("checked") ? "Out and back" : "Loop"
  title.textContent = fields.trail.value.trim() || "Untitled trail"
  facts.textContent = [activity, fields.distance.range[0] + " km", route].join(" · ")
  message.textContent = fields.notes.states.includes("checked") ? fields.message.value : ""
  message.hidden = !message.textContent
  if (event.action === "click" && event.key === "copy") copySummary()
}

async function copySummary() {
  const text = [title, facts, message].map(el => el.textContent).filter(Boolean).join("\n")
  try {
    await navigator.clipboard.writeText(text)
    view.announce("Summary copied.")
  } catch {
    window.getSelection().selectAllChildren(document.querySelector("article"))
    view.announce("Clipboard unavailable. Copy the highlighted preview using your device’s copy command.")
  }
}

let view
try {
  const response = await fetch("./controls.wasm")
  if (!response.ok) throw Error("Could not load controls.wasm")
  const model = controls(await WebAssembly.compile(await response.arrayBuffer()))
  view = mountControls(form, model, {optionLabel: "Activity", onChange: update})
} catch (error) {
  form.textContent = "Trailbook could not load. Serve the complete build directory over HTTP and reload."
  throw error
}
