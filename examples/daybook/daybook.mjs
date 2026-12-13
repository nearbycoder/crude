// Native browser IO and DOM bindings. Oil supplies the ordered entries,
// editor fields, action availability, focus targets and document codec.
import {mountControls} from "./dom.mjs"
import {documentLimit, documentModel} from "./dom_document.mjs"

export function mountDaybook(module) {
  const model = documentModel(module)
  const $ = selector => document.querySelector(selector)
  const app = $("#app"), form = $("#editor form"), editor = $("#editor")
  const query = $("#query"), drawer = $("#drawer"), confirmation = $("#confirmation")
  const items = $("#items"), library = $("#library"), file = $("#file")
  const buttons = [...document.querySelectorAll("[data-action]")]
  const field = key => form.querySelector('[data-key="' + key + '"]')
  const button = key => buttons.find(b => b.dataset.action === key)
  const storageKey = "crude.daybook.v1"
  let saved = null, blocked = false, state, fields, formView, toast

  function announce(text) {
    clearTimeout(toast)
    $("#status").textContent = text
    toast = setTimeout(() => { $("#status").textContent = "" }, 3500)
  }
  function warn(text) {
    $("#storage").textContent = "Session only"
    $("#storage").dataset.warning = ""
    $("#warning").hidden = false
    $("#warning").textContent = text
  }
  function conflict() {
    blocked = true
    warn("This notebook changed in another tab. Export your changes before reloading.")
  }
  function persist(replacing) {
    if (blocked && !replacing) return
    try {
      if (localStorage.getItem(storageKey) !== saved) return conflict()
      const next = model.write()
      localStorage.setItem(storageKey, next)
      saved = next
      blocked = false
      $("#warning").hidden = true
      $("#storage").textContent = "Saved locally"
      delete $("#storage").dataset.warning
    } catch {
      warn("Local saving is unavailable. Export your notebook before leaving this page.")
    }
  }
  try {
    saved = localStorage.getItem(storageKey)
    if (saved !== null && model.read(saved, {restore: true})) {
      blocked = true
      warn("The saved notebook could not be read. It has been left untouched. Import a backup to replace it.")
    }
  } catch {
    warn("Local storage is unavailable. Export your notebook before leaving this page.")
  }
  window.addEventListener("storage", event => {
    if ((event.key === storageKey || event.key === null) && event.newValue !== saved) conflict()
  })
  window.addEventListener("beforeunload", event => {
    if (state?.dirty || (!$("#warning").hidden && state?.revision)) {
      event.preventDefault()
      event.returnValue = true
    }
  })

  function download() {
    const link = document.createElement("a")
    const blob = new Blob([model.write() + "\n"], {type: "application/json"})
    link.href = URL.createObjectURL(blob)
    link.download = "daybook.json"
    link.click()
    setTimeout(() => URL.revokeObjectURL(link.href), 1000)
  }
  file.addEventListener("change", async () => {
    const selected = file.files[0]
    file.value = ""
    if (!selected) return
    if (selected.size > documentLimit) return announce("File too large. Choose a Daybook file up to 1.15 MB.")
    try {
      const text = new TextDecoder("utf-8", {fatal: true}).decode(await selected.arrayBuffer())
      if (model.read(text)) return announce("Invalid Daybook file. Your notebook is unchanged.")
      render(model.tree())
    } catch {
      announce("Could not read that file. Choose a UTF-8 Daybook backup.")
    }
  })

  function span(text, className) {
    const node = document.createElement("span")
    node.className = className
    node.textContent = text
    return node
  }
  function icon(key) {
    const ns = "http://www.w3.org/2000/svg"
    const svg = document.createElementNS(ns, "svg")
    svg.setAttribute("class", "icon")
    svg.setAttribute("aria-hidden", "true")
    const use = document.createElementNS(ns, "use")
    use.setAttribute("href", "#i-" + key)
    svg.append(use)
    return svg
  }
  function current(node, active) {
    if (active) node.setAttribute("aria-current", "true")
    else node.removeAttribute("aria-current")
  }
  for (const node of document.querySelectorAll("[data-icon]")) node.append(icon(node.dataset.icon))
  for (const node of buttons) node.append(span("", "label"))

  function action(key, value = 0) {
    const target = fields[key]
    const code = model.send(state.controls.generation, target.id, key === "search" ? "edit" : "click", value)
    if (code) {
      if (key === "search") {
        query.value = target.value
        announce("Search accepts up to " + target.maxBytes + " UTF-8 bytes.")
      }
      return
    }
    if (drawer.open) drawer.close()
    render(model.tree())
    if (key === "export") download()
    if (key === "import") file.click()
  }

  function project(name, color) {
    const node = span(name, "project")
    node.dataset.color = color
    node.dir = "auto"
    return node
  }
  function row(key, number) {
    const node = document.createElement("button")
    node.type = "button"
    node.dataset.action = key
    node.dataset.number = number
    return node
  }
  function renderList() {
    $("#list-title").textContent = state.heading
    if (query.value !== fields.search.value) query.value = fields.search.value
    $("#matches").textContent = state.items.length + (state.items.length === 1 ? " entry" : " entries")
    $("#empty").hidden = !!state.items.length
    $("#empty").textContent = state.empty
    for (const {id, count} of state.views) {
      const control = state.controls.children.find(c => c.id === id)
      const node = button(control.key)
      current(node, id === state.scope)
      node.querySelector(".count")?.remove()
      node.append(span(count, "count"))
    }
    $("#project-group").hidden = !state.projects.length
    $("#projects").replaceChildren(...state.projects.map(folder => {
      const node = row("project", folder.number)
      current(node, folder.active)
      node.append(project(folder.name, folder.color), span(folder.count, "count"))
      return node
    }))
    $("#suggestions").replaceChildren(...state.projects.map(folder => new Option(folder.name, folder.name)))
    items.replaceChildren(...state.items.map(item => {
      const li = document.createElement("li")
      const node = row("open", item.number)
      const meta = span("", "entry-meta")
      const title = span(item.title, "entry-name")
      title.dir = "auto"
      const preview = span(item.body, "preview")
      preview.dir = "auto"
      meta.id = "meta-" + item.number
      node.setAttribute("aria-describedby", meta.id)
      if (item.done) title.classList.add("done")
      current(node, item.number === state.detail?.number)
      meta.append(icon(item.type.toLowerCase()), span(item.type, item.project ? "sr-only" : "unfiled"))
      if (item.project) meta.append(project(item.project, item.color))
      if (item.pinned) meta.append(icon("pin"), span("Pinned", "sr-only"))
      if (item.done) meta.append(span("Completed", "sr-only"))
      meta.append(span(item.date, "date"))
      node.append(title)
      li.append(meta, node, preview)
      return li
    }))
  }

  function renderReader() {
    const item = state.detail
    $("#reading").hidden = !item
    $("#no-selection").hidden = !!item
    if (!item) return
    const folder = project(item.project, item.color)
    folder.id = "current-project"
    folder.hidden = !item.project
    $("#current-project").replaceWith(folder)
    $("#entry-title").textContent = item.title
    $("#kind").replaceChildren(icon(item.type.toLowerCase()), item.done ? "Completed task" : item.type)
    $("#updated").textContent = "Updated " + item.date
    const body = $("#body")
    body.replaceChildren()
    let list
    for (const [kind, text] of item.lines) {
      const line = document.createElement(kind === "heading" ? "h3" : kind === "bullet" ? "li" : "p")
      line.textContent = text
      if (kind === "bullet") {
        if (!list) {
          list = document.createElement("ul")
          body.append(list)
        }
        list.append(line)
      } else {
        list = null
        body.append(line)
      }
    }
    $("#words").textContent = item.length
    button("pin").setAttribute("aria-pressed", String(item.pinned))
    button("move").querySelector("use").setAttribute("href", item.archived ? "#i-restore" : "#i-archive")
  }

  function renderEditor() {
    if (!editor.open) {
      $("#editor-title").textContent = state.editing
      // A successful close retires the form. Finish dispatch against
      // its last tree before the onChange callback unmounts the nodes.
      let active = state.editor
      formView = mountControls(form, {
        tree() {
          active = model.tree().editor ?? active
          return active
        },
        send: model.send
      }, {optionLabel: "Entry type", onChange(tree, event) {
        if (event.action !== "mount") render(model.tree())
      }})
      field("title").required = true
      field("title").placeholder = "Give this entry a title"
      field("title").autofocus = true
      field("folder").setAttribute("list", "suggestions")
      field("folder").placeholder = "Choose or type a project"
      field("body").rows = 6
      field("body").placeholder = "Start a heading with ## or a list item with -"
      field("save").setAttribute("aria-keyshortcuts", "Control+Enter Meta+Enter")
      for (const key of ["title", "folder", "body"]) field(key).dir = "auto"
      const remaining = span("", "remaining")
      remaining.id = "space-left"
      remaining.setAttribute("aria-hidden", "true")
      field("body").setAttribute("aria-describedby", remaining.id)
      field("body").before(remaining)
      editor.showModal()
      field("title").focus()
    }
    field("done").closest("label").hidden = field("done").disabled
    form.querySelector(".remaining").textContent = state.remaining + " bytes left"
  }

  function render(next) {
    const old = state
    state = next
    fields = Object.fromEntries(state.controls.children.map(item => [item.key, item]))
    if (old && old.revision !== state.revision) persist(old.confirm?.fromFile)
    if (state.editing) return renderEditor()
    if (editor.open) {
      formView.destroy()
      editor.close()
    }
    if (confirmation.open && !state.confirm) confirmation.close()
    for (const node of buttons) {
      const control = fields[node.dataset.action]
      node.disabled = !!control.states?.includes("disabled")
      if (node.hasAttribute("data-hide")) node.hidden = node.disabled
      node.querySelector(".label").textContent = control.name
      node.title = control.name
    }
    button("sort").setAttribute("aria-label", "Sort entries, " + fields.sort.name)
    button("sort").title = state.sortHint
    button("undo").classList.toggle("redo", state.redo)
    $("#capacity").hidden = state.total < state.capacity
    if (button("new").disabled) {
      const limit = "Notebook full (" + state.capacity + " entries). Delete an archived entry to make room."
      $("#capacity").textContent = limit
      button("new").title = limit
    }
    if (state.confirm) {
      $("#confirm-title").textContent = state.confirm.title
      $("#confirm-text").textContent = state.confirm.body
      confirmation.showModal()
      button("keep").focus()
      return
    }
    renderList()
    if (old?.heading !== state.heading || old?.controls.children[0].value !== fields.search.value) items.scrollTop = 0
    renderReader()
    if (state.message) announce(state.message)
    if (state.focus === "list" || !state.detail) app.dataset.pane = "list"
    if (state.focus === "detail") app.dataset.pane = "detail"
    if (state.focus === "list") {
      const selected = items.querySelector("[aria-current]")
      ;(selected || $("#list-title")).focus()
    } else if (state.focus === "detail") {
      $("#reader").scrollTop = 0
      $("#entry-title").focus({preventScroll: true})
      items.querySelector("[aria-current]")?.scrollIntoView({block: "nearest"})
    } else if (state.focus === "control") {
      const target = state.controls.children.find(c => c.id === state.target)
      const node = target.key === "search" ? query : button(target.key)
      if (node?.offsetWidth && !node.disabled) node.focus()
      else $("#browse").focus()
    }
  }

  const narrow = matchMedia("(max-width: 64rem)")
  const compact = matchMedia("(max-width: 42rem)")
  function layout() {
    if (drawer.open) drawer.close()
    const active = document.activeElement
    ;(narrow.matches ? drawer : $("#rail")).append(library)
    if (compact.matches) $("#mobile-tools").append($("#file-tools"))
    else button("new").before($("#file-tools"))
    if (active !== document.body && !active.offsetWidth) {
      ;(app.dataset.pane === "detail" ? $("#entry-title") : $("#list-title")).focus()
    }
  }
  narrow.addEventListener("change", layout)
  compact.addEventListener("change", layout)
  matchMedia("(max-width: 48rem)").addEventListener("change", layout)
  $("#browse").addEventListener("click", () => drawer.showModal())
  $("#close-drawer").addEventListener("click", () => drawer.close())
  app.addEventListener("click", event => {
    const node = event.target.closest("button[data-action]")
    if (node) action(node.dataset.action, Number(node.dataset.number || 0))
  })
  query.addEventListener("input", event => { if (!event.isComposing) action("search", query.value) })
  query.addEventListener("compositionend", () => action("search", query.value))
  query.addEventListener("keydown", event => {
    if (event.isComposing) return
    if (event.key === "ArrowDown") items.querySelector("button")?.focus()
    if (event.key === "Enter") items.querySelector("button")?.click()
  })
  items.addEventListener("keydown", event => {
    const li = event.target.closest("li")
    if (!li) return
    const target = {ArrowDown: li.nextElementSibling, ArrowUp: li.previousElementSibling,
      Home: items.firstElementChild, End: items.lastElementChild}[event.key]
    if (target) {
      event.preventDefault()
      target.querySelector("button").focus()
    }
  })
  editor.addEventListener("cancel", event => {
    event.preventDefault()
    field("cancel").click()
  })
  confirmation.addEventListener("cancel", event => {
    event.preventDefault()
    action("keep")
  })
  document.addEventListener("keydown", event => {
    if (event.isComposing || event.defaultPrevented) return
    const mod = event.ctrlKey || event.metaKey
    if (editor.open && mod && event.key === "Enter") {
      event.preventDefault()
      field("save").click()
    }
    if (document.querySelector("dialog[open]") || event.target.matches("input, textarea")) return
    if (event.key === "/" || (mod && event.key.toLowerCase() === "k")) {
      event.preventDefault()
      app.dataset.pane = "list"
      query.focus()
      query.select()
    }
    if (event.key === "Escape" && app.dataset.pane === "detail") action("back")
    if (mod && event.key.toLowerCase() === "z" && !button("undo").disabled &&
        event.shiftKey === state.redo) {
      event.preventDefault()
      action("undo")
    }
  })

  layout()
  render(model.tree())
  $("#loading").remove()
  app.hidden = false
}
