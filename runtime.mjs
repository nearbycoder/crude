// Oil --runtime exports one persistent workspace and a synchronous writer.
const encoder = new TextEncoder()
const decoder = new TextDecoder("utf-8", {fatal: true})
export const fixed = n => 1e12 + Math.round(n * 1e6)

export function steps(tokens) {
  const result = []
  for (let i = 0; i < tokens.length;) {
    const n = {tap: 3, at: 2}[tokens[i]] || 1
    result.push(tokens.slice(i, i + n))
    i += n
  }
  return result
}

export function scene(module, info) {
  const output = []
  const {exports: api} = new WebAssembly.Instance(module, {oil: {emit_byte: b => output.push(b)}})
  const cells = new BigUint64Array(api.memory.buffer, 131072, 4194304)
  const {width, height} = info
  const pixels = new Uint32Array(api.memory.buffer, 131072 + 65536 * 8, width * height * 2)
  const material = info.name === "material"
  const rgba = new Uint8ClampedArray(width * (height + 1) * 4)
  const image = rgba.subarray(0, width * height * 4)
  function call(op, x = 0, y = 0, text = "", a = 0, b = 0, c = 0) {
    const bytes = encoder.encode(text)
    if (bytes.length > 128 || bytes.includes(0)) return 2
    cells[60] = BigInt(op)
    cells[61] = BigInt(x)
    cells[62] = BigInt(y)
    cells[63] = BigInt(bytes.length)
    cells[64] = BigInt(a)
    cells[65] = BigInt(b)
    cells[66] = BigInt(c)
    for (let i = 0; i < bytes.length; i++) cells[38000 + i] = BigInt(bytes[i])
    api.main()
    return Number(cells[69])
  }
  call(0)
  if (Number(cells[0]) !== width || Number(cells[1]) !== height) throw Error("Unexpected Oil surface size")
  return {
    call,
    parameters() {
      return material ? [Number(cells[41004]) >> 3, Number(cells[41001]), Number(cells[41000])] : [0, 0, 0]
    },
    paint(gpu = false) {
      call(1, 0, 0, "", +gpu)
      for (let i = 0, j = 0; i < pixels.length; i += 2) {
        const pixel = pixels[i]
        rgba[j++] = pixel >>> 16 & 255
        rgba[j++] = pixel >>> 8 & 255
        rgba[j++] = pixel & 255
        rgba[j++] = pixel >>> 24 ? 1 : 255
      }
      if (material && gpu) {
        // One extra texture row contains the native light ramp.
        for (let i = 0, j = image.length; i < 256; i++) {
          const rgb = Number(cells[41100 + i])
          rgba[j++] = rgb >>> 16
          rgba[j++] = rgb >>> 8 & 255
          rgba[j++] = rgb & 255
          rgba[j++] = 255
        }
      }
      return gpu ? rgba : image
    },
    tree() {
      output.length = 0
      call(2)
      return JSON.parse(decoder.decode(Uint8Array.from(output)))
    },
    step([key, x, y]) {
      if (key === "at") return call(5, x)
      if (key === "tap") return call(4, x, y)
      return call(3, 0, 0, key)
    }
  }
}
