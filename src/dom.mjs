// Reusable bridge for src/dom_host.oil. The model also runs under Node.
// The first five actions follow semantics_action_name in src/semantics.oil.
const actions = ["click", "focus", "increment", "decrement", "set-value", "edit", "blur"]
const encoder = new TextEncoder()
const decoder = new TextDecoder("utf-8", {fatal: true})

export function controls(module) {
  let length = 0, output = new Uint8Array(4096)
  function emit_byte(byte) {
    if (length === output.length) {
      const more = new Uint8Array(length * 2)
      more.set(output)
      output = more
    }
    output[length++] = byte
  }
  const {exports: api} = new WebAssembly.Instance(module, {oil: {emit_byte}})
  const cells = new BigUint64Array(api.memory.buffer, 131072, 4194304)
  const input = new Uint8Array(4096)
  function call(op, generation = 0, id = 0, value = 0, allowed = true) {
    if (![generation, id, value].every(v => Number.isSafeInteger(v) && v >= 0)) return 4
    cells.set([BigInt(op), BigInt(generation), BigInt(id), BigInt(value), BigInt(allowed)], 60)
    api.main()
    return Number(cells[69])
  }
  call(0)
  return {
    tree() {
      length = 0
      call(1)
      return JSON.parse(decoder.decode(output.subarray(0, length)))
    },
    send(generation, id, action, value = 0, allowed = true) {
      const index = actions.indexOf(action)
      if (index < 0) return 3
      if (action === "edit") {
        if (typeof value !== "string") return 4
        const {read, written} = encoder.encodeInto(value, input)
        if (read !== value.length) return 4
        for (let i = 0; i < written; i++) cells[2048 + i] = BigInt(input[i])
        value = written
      }
      return call(index + 2, generation, id, value, allowed)
    }
  }
}

let serial = 0
function element(tag, parent, text = "") {
  const child = document.createElement(tag)
  child.textContent = text
  parent.append(child)
  return child
}

// Register one view per form. Stable DOM nodes preserve selection, scroll,
// keyboard focus, browser undo and the platform clipboard across updates.
export function mountControls(form, model, {optionLabel = "Options", onChange = () => {}} = {}) {
  const prefix = "crude-" + ++serial + "-"
  const fields = new Map()
  const listeners = new AbortController()
  const listen = (el, event, fn) => el.addEventListener(event, fn, {signal: listeners.signal})
  const status = document.createElement("div")
  status.setAttribute("role", "status")
  status.className = "crude-status"
  form.classList.add("crude-controls")
  form.replaceChildren()
  listen(form, "submit", event => event.preventDefault())
  let current = model.tree()

  function send(id, action, value) {
    const code = model.send(current.generation, id, action, value)
    current = model.tree()
    if (action === "focus" || action === "blur") return
    render()
    const child = current.children.find(c => c.id === id)
    status.textContent = code === 4 && action === "edit"
      ? child.name + " accepts up to " + child.maxBytes + " UTF-8 bytes. The edit was undone."
      : code ? "Change declined. The original value was restored." : ""
    if (!code) onChange(current, {action, key: child.key})
    return code
  }

  let options, buttons
  for (const field of current.children) {
    const {id, role} = field
    if (role !== "button") buttons = null
    if (role === "label") {
      fields.set(id, {name: element("p", form)})
      continue
    }
    let input, name, readout
    if (role === "button") {
      if (!buttons) {
        buttons = element("div", form)
        buttons.className = "crude-buttons"
      }
      input = name = element("button", buttons)
      input.type = "button"
      listen(input, "click", () => send(id, "click"))
    } else {
      const radio = role === "list-box-option"
      if (radio && !options) {
        options = element("fieldset", form)
        element("legend", options, optionLabel)
      }
      const row = element("label", radio ? options : form)
      row.className = "crude-" + role
      name = element("span", row)
      input = element(field.multiline ? "textarea" : "input", row)
      if (role === "textbox") {
        if (field.multiline) input.rows = 3
        let selection
        listen(input, "beforeinput", event => {
          if (!event.isComposing)
            selection = [input.selectionStart, input.selectionEnd, input.selectionDirection]
        })
        const edit = () => {
          if (input.value !== current.children.find(c => c.id === id).value) {
            const rejected = send(id, "edit", input.value)
            if (rejected && selection) input.setSelectionRange(...selection)
          }
          selection = undefined
        }
        listen(input, "input", event => { if (!event.isComposing) edit() })
        listen(input, "compositionend", edit)
      } else if (role === "slider") {
        input.type = "range"
        readout = element("span", row)
        readout.setAttribute("aria-hidden", "true")
        listen(input, "input", () => send(id, "set-value", input.valueAsNumber))
      } else {
        input.type = radio ? "radio" : "checkbox"
        if (radio) input.name = prefix + "options"
        if (role === "switch") input.setAttribute("role", "switch")
        listen(input, "change", () => send(id, "click"))
      }
    }
    input.dataset.key = field.key
    listen(input, "focus", () => send(id, "focus"))
    listen(input, "blur", () => send(id, "blur"))
    fields.set(id, {input, name, readout})
  }
  form.append(status)

  function render() {
    for (const field of current.children) {
      const {input, name, readout} = fields.get(field.id)
      if (name.textContent !== field.name) name.textContent = field.name
      if (!input) continue
      const states = field.states || []
      input.disabled = states.includes("disabled")
      if (field.role === "textbox") {
        if (input.value !== field.value) input.value = field.value
      } else if (field.role === "slider") {
        const [value, min, max, step] = field.range
        Object.assign(input, {min, max, step, value: value ?? min})
        readout.textContent = field.value ?? value ?? "Mixed"
        if (field.value !== undefined || value === null)
          input.setAttribute("aria-valuetext", readout.textContent)
        else input.removeAttribute("aria-valuetext")
      } else if (field.role !== "button") {
        input.indeterminate = states.includes("mixed")
        input.checked = states.includes("checked") || states.includes("selected")
      }
    }
  }
  render()
  onChange(current, {action: "mount"})
  return {
    announce(message) { status.textContent = message },
    destroy() {
      listeners.abort()
      form.replaceChildren()
      form.classList.remove("crude-controls")
    }
  }
}
