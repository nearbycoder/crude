// Oil --runtime exports one persistent workspace and a synchronous writer.
const encoder = new TextEncoder()
const decoder = new TextDecoder("utf-8", {fatal: true})
export const fixed = n => 1e12 + Math.round(n * 1e6)

const lengths = new Map([["tap",3], ["at",2], ["paste",2], ["grab",3], ["move",3],
  ["release",3], ["wheel",5], ["ctrl+wheel",5], ["magnify",4]])
const phases = new Map([["down",1], ["move",2], ["up",3], ["cancel",4]])

export function steps(tokens) {
  const result = []
  for (let i = 0; i < tokens.length;) {
    const n = lengths.get(tokens[i]) || 1
    result.push(tokens.slice(i, i + n))
    i += n
  }
  return result
}

// Oil stores 0xRRGGBB. A little-endian RGBA view needs 0xAABBGGRR.
function swapRB(p) {
  return (p & 255) << 16 | (p & 0xff00) | (p >>> 16 & 255)
}

export function scene(module, info) {
  const input = new Uint8Array(128)
  let output = new Uint8Array(4096), used = 0
  function emit_byte(b) {
    if (used === output.length) {
      const next = new Uint8Array(used * 2)
      next.set(output)
      output = next
    }
    output[used++] = b
  }
  const {exports: api} = new WebAssembly.Instance(module, {oil: {emit_byte}})
  const cells = new BigUint64Array(api.memory.buffer, 131072, 4194304)
  const {width, height, pixelRatio} = info
  // Full-size designs use one u64 cell per pixel. The 2x surface uses
  // packed RGB words in Oil's separate pixel arena after the workspace.
  const stride = pixelRatio === 2 ? 1 : 2
  const offset = 131072 + (pixelRatio === 2 ? 4194304 : 65536) * 8
  const pixels = new Uint32Array(api.memory.buffer, offset, width * height * stride)
  const material = info.name === "material"
  const count = width * height
  const words = new Uint32Array(count + (material ? width : 0))
  const image = new Uint8ClampedArray(words.buffer, 0, count * 4)
  const texture = new Uint8Array(words.buffer)
  const params = new Uint32Array(4)
  function call(op, x = 0, y = 0, text = "", a = 0, b = 0, c = 0) {
    // Pointer traffic must not consume the immutable string arena.
    let length = 0
    if (op === 6 && phases.has(text)) {
      a = phases.get(text)
    } else if (text) {
      if (text.length > input.length || text.includes("\0")) return 2
      const {read, written} = encoder.encodeInto(text, input)
      if (read !== text.length) return 2
      length = written
      for (let i = 0; i < length; i++) cells[38000 + i] = BigInt(input[i])
    }
    cells[60] = BigInt(op)
    cells[61] = BigInt(x)
    cells[62] = BigInt(y)
    cells[63] = BigInt(length)
    cells[64] = BigInt(a)
    cells[65] = BigInt(b)
    cells[66] = BigInt(c)
    api.main()
    return Number(cells[69])
  }
  let grab
  function release(phase, x = 0, y = 0) {
    const start = grab
    grab = null
    const result = call(6, x, y, phase)
    if (result === 1 && phase === "up" && info.name === "split" && start?.[0] === x && start[1] === y)
      return call(4, x, y)
    return result
  }
  call(0)
  if (Number(cells[0]) * pixelRatio !== width || Number(cells[1]) * pixelRatio !== height ||
      (pixelRatio === 2 && Number(cells[126]) !== width)) throw Error("Unexpected Oil surface size")
  return {
    call,
    parameters() {
      if (material) {
        params[0] = Number(cells[41004]) >> 3
        params[1] = Number(cells[41001])
        params[2] = Number(cells[41000])
      }
      return params
    },
    paint(gpu = false) {
      const mask = material && gpu
      call(1, 0, 0, "", +mask)
      // Keep the normal frame loop free of per-pixel mask decisions.
      if (mask) {
        for (let i = 0, j = 0; i < pixels.length; i += stride) {
          const p = pixels[i]
          words[j++] = ((p & 0xff000000) || 0xff000000) | swapRB(p)
        }
        // One extra texture row contains the native light ramp.
        for (let i = 0; i < 256; i++) {
          words[count + i] = 0xff000000 | swapRB(Number(cells[41100 + i]))
        }
      } else {
        for (let i = 0, j = 0; i < pixels.length; i += stride) {
          words[j++] = 0xff000000 | swapRB(pixels[i])
        }
      }
      return gpu ? texture : image
    },
    tree() {
      used = 0
      call(2)
      return JSON.parse(decoder.decode(output.subarray(0, used)))
    },
    endCapture() {
      if (grab) release("cancel")
    },
    step([key, x, y, dx, dy]) {
      if (key === "grab") {
        const status = call(6, x, y, "down")
        if (status === 1) grab = [x,y]
        return status
      }
      if (key === "move") return grab ? call(6,x,y,"move") : call(7,x,y,"",1)
      if (key === "pointer-leave") return call(7)
      if (key === "release") return release("up", x, y)
      if (key === "escape" && grab) return release("cancel")
      if (key === "paste") return call(8,0,0,x)
      if (key === "wheel" || key === "ctrl+wheel")
        return call(9,x,y,"",fixed(dx),fixed(dy),key === "wheel" ? 0 : 4)
      if (key === "magnify") return call(10,x,y,"",fixed(dx))
      if (key === "at") return call(5, x)
      if (key === "tap") return call(4, x, y)
      return call(3, 0, 0, key)
    }
  }
}
