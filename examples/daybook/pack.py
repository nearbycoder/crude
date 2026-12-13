"""Embed the static assets and compiled module for direct file:// use."""
from base64 import b64encode
from pathlib import Path
import sys

app = Path(__file__).parent
src = app.parent.parent / "src"
module = b64encode(Path(sys.argv[1]).read_bytes()).decode("ascii")


def read(path):
    return path.read_text(encoding="utf-8")


# The modules are concatenated in dependency order into a single ES module.
# Keep the separate imports for Node and browser hosts using the JS files.
scripts = "\n".join(read(path) for path in
                    (src / "dom.mjs", src / "dom_document.mjs", app / "daybook.mjs"))
for line in ('import {controls} from "./dom.mjs"',
             'import {mountControls} from "./dom.mjs"',
             'import {documentLimit, documentModel} from "./dom_document.mjs"'):
    if scripts.count(line) != 1:
        raise ValueError(f"Update the inline module imports for {line}")
    scripts = scripts.replace(line, "")
scripts += '''
try {
  const wasm = Uint8Array.from(atob("''' + module + '''"), c => c.charCodeAt(0))
  mountDaybook(await WebAssembly.compile(wasm))
} catch (error) {
  document.querySelector("#loading").textContent =
    "Daybook could not open. Use a browser with WebAssembly enabled."
  throw error
}
'''
styles = read(src / "dom.css") + "\n" + read(app / "daybook.css")
html = read(app / "index.html").replace("/* DAYBOOK_STYLES */", styles)
html = html.replace("<!-- DAYBOOK_ART -->", read(app / "coast.svg"))
html = html.replace("/* DAYBOOK_SCRIPTS */", scripts)
with Path(sys.argv[2]).open("x", encoding="utf-8") as output:
    output.write(html)
