// Reuse the DOM bridge for models with an application document. ID 0 is
// the IO channel. See dom_document.oil for the corresponding callbacks.
import {controls} from "./dom.mjs"

export const documentLimit = 1150000

export function documentModel(module, now = () => new Date()) {
  const model = controls(module)
  const command = op => model.send(0, 0, "set-value", op)
  function clock() {
    const date = now()
    model.send(0, 0, "click", date.getFullYear() * 10000 + (date.getMonth() + 1) * 100 + date.getDate())
  }
  clock()
  return {
    tree: model.tree,
    send(generation, id, action, value, allowed) {
      if (!id) return 2
      if (action === "click") clock()
      return model.send(generation, id, action, value, allowed)
    },
    read(text, {restore = false} = {}) {
      command(0)
      if (typeof text !== "string" || text.length > documentLimit || /[\uD800-\uDFFF]/u.test(text)) return 4
      // Any 1024 UTF-16 code units fit in the edit buffer. Keep surrogate
      // pairs together even when a long string spans several requests.
      for (let at = 0; at < text.length;) {
        let end = Math.min(text.length, at + 1024)
        if (end < text.length && /[\uD800-\uDBFF]/.test(text[end - 1])) end--
        const error = model.send(0, 0, "edit", text.slice(at, end))
        if (error) return error
        at = end
      }
      return command(restore ? 1 : 2)
    },
    write() {
      command(3)
      return JSON.stringify(model.tree())
    }
  }
}
