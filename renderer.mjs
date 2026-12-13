// CPU and GPU paths share Oil's 256-colour ramp. A staging pixel with
// alpha below 255 carries a packed material sample. Other pixels, including
// the blended silhouette, pass through. See material_hd_sample in Oil.
function shading(wgsl) {
  const wave = wgsl ? "fn wave(angle: u32) -> u32" : "uint wave(uint angle)"
  const light = wgsl ? "fn light(angle: u32) -> u32" : "uint light(uint angle)"
  const index = wgsl ? "fn shade(uv: vec4u, params: vec3u) -> u32" : "uint shade(uvec4 uv, uvec3 params)"
  const decl = wgsl ? "let" : "uint"
  const variable = wgsl ? "var" : "uint"
  const gap = wgsl ? "fn gap(a:u32,b:u32) -> u32" : "uint gap(uint a,uint b)"
  return `
  ${gap} { return max(a,b)-min(a,b); }
  ${wave} {
    ${decl} q = gap(angle % 16384u,8192u);
    ${decl} v = min(q,8192u-q);
    ${decl} curve = v*v/8192u;
    if (q < 4096u) { return curve; }
    return 4096u-curve;
  }
  ${light} { return min(255u,wave(angle)/16u); }
  ${index} {
    // Low 10 bits hold the bevel, next 12 the U coordinate, then the row.
    ${decl} edge = ((uv.g%4u)*256u+uv.b)*4u;
    ${decl} x = (uv.r%64u)*64u+uv.g/4u;
    ${decl} y = ((uv.a-1u)*4u+uv.r/64u)*8u+4u;
    ${decl} phase = params.x*16u;
    ${decl} a = wave(x*5u+y*3u+phase);
    ${decl} b = wave(y*6u+a*2u+16384u-phase);
    ${decl} field = y*3u+x*2u+(a+b*2u)*params.y/20u+edge;
    if (params.z == 2u) {
      ${decl} specular = (4000u-min(4000u,gap(y,304u)*20u))/2u;
      return min(255u,(2416u-min(1920u,edge)+specular+b/9u)/16u);
    }
    if (params.z == 3u) { return light(field); }
    if (params.z == 4u) {
      ${decl} u = gap(x%160u,80u);
      ${decl} v = gap(y%160u,80u);
      ${decl} d = (u*u+v*v)*9u/8u;
      return 20u+min(215u,(max(1728u+wave(field)*2u,d)-d)/16u);
    }
    if (params.z == 5u) { return light(field+x%208u*21u); }
    if (params.z == 6u) {
      ${decl} seed = (((x/8u)*131u) ^ ((y/8u)*233u)) % 251u;
      return min(255u,light(field)*3u/4u+(seed*seed)%79u);
    }
    if (params.z == 7u) {
      ${decl} threshold = ((x/8u%4u) ^ (y/8u%4u))*64u + (y/8u%4u)*16u;
      if (threshold < light(field)) { return 233u; }
      return 18u;
    }
    if (params.z == 9u) {
      ${decl} swell = wave(x*7u+phase);
      ${decl} stripe = (y*7u+swell/2u+phase)%3072u;
      if (stripe < 192u) { return 250u; }
      return stripe*5u/96u;
    }
    if (params.z == 10u) {
      ${decl} dx = gap(x,1952u);
      ${decl} dy = gap(y,1264u);
      ${decl} twist = phase+(dx*dx+dy*dy)/160u;
      ${decl} across = x*wave(twist)+y*wave(twist+4096u);
      return light(across/576u+phase);
    }
    if (params.z == 8u || params.z == 11u) {
      ${variable} sum = 0u;
      ${variable} nearest = 65535u;
      for (${variable} i = 0u; i < 4u; i++) {
        ${decl} t = phase+i*4368u;
        ${decl} u = wave(t);
        ${decl} v = wave(t+2880u+i*1808u);
        if (params.z == 11u) {
          ${decl} dx = gap(x,u);
          ${decl} dy = gap(y,192u+v/2u);
          sum += 46080000u / (dx*dx+dy*dy+25600u);
        } else {
          ${decl} du = gap(x%1536u,768u*(i%2u)+192u+u/10u);
          ${decl} dv = gap(y%1536u,768u*(i/2u)+192u+v/10u);
          ${decl} dx = min(du,1536u-du);
          ${decl} dy = min(dv,1536u-dv);
          nearest = min(nearest,(dx*dx+dy*dy)/1280u);
        }
      }
      if (params.z == 11u) { return min(255u,max(sum,65u)-65u); }
      return min(255u,nearest);
    }
    return light(field*2u+5600u);
  }`
}

function webgl(canvas, lost, material) {
  const gl = canvas.getContext("webgl2", {alpha: false, antialias: false})
  if (!gl) throw Error("WebGL 2 unavailable")
  try {
    return glView(gl, canvas, lost, material)
  } catch (error) {
    gl.getExtension("WEBGL_lose_context")?.loseContext()
    throw error
  }
}

function glView(gl, canvas, lost, material) {
  const rows = canvas.height + Number(material)
  const program = gl.createProgram()
  function attach(type, code) {
    const shader = gl.createShader(type)
    gl.shaderSource(shader, "#version 300 es\n" + code)
    gl.compileShader(shader)
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader))
    gl.attachShader(program, shader)
    gl.deleteShader(shader)
  }
  attach(gl.VERTEX_SHADER, `
    void main() {
      vec2 corner = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
      gl_Position = vec4(corner * 2.0 - 1.0, 0., 1.);
    }`)
  attach(gl.FRAGMENT_SHADER, `
    precision highp float;
    precision highp int;
    uniform highp usampler2D src;
    out vec4 color;
    ${material ? "uniform uvec3 params;" + shading(false) : ""}
    void main() {
      int h = textureSize(src, 0).y - ${Number(material)};
      ivec2 p = ivec2(gl_FragCoord.xy);
      uvec4 pixel = texelFetch(src, ivec2(p.x, h - p.y - 1), 0);
      ${material ? "if (pixel.a != 255u) pixel = texelFetch(src, ivec2(int(shade(pixel,params)), h), 0);" : ""}
      color = vec4(pixel) / 255.;
    }`)
  gl.linkProgram(program)
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program))
  gl.useProgram(program)
  gl.disable(gl.DITHER)
  const params = material && gl.getUniformLocation(program, "params")
  const texture = gl.createTexture()
  gl.bindTexture(gl.TEXTURE_2D, texture)
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST)
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST)
  gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8UI, canvas.width, rows)
  canvas.addEventListener("webglcontextlost", lost)
  return {
    draw(model) {
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, canvas.width, rows,
        gl.RGBA_INTEGER, gl.UNSIGNED_BYTE, model.paint(true))
      if (material) gl.uniform3uiv(params, model.parameters(), 0, 3)
      gl.drawArrays(gl.TRIANGLES, 0, 3)
    },
    close() {
      canvas.removeEventListener("webglcontextlost", lost)
      gl.deleteTexture(texture)
      gl.deleteProgram(program)
      gl.getExtension("WEBGL_lose_context")?.loseContext()
    }
  }
}

async function webgpu(canvas, lost, material) {
  const adapter = await navigator.gpu?.requestAdapter()
  if (!adapter) throw Error("WebGPU unavailable")
  const device = await adapter.requestDevice()
  const ctx = canvas.getContext("webgpu")
  let closed = false
  device.lost.then(() => { if (!closed) lost() })
  try {
    const format = navigator.gpu.getPreferredCanvasFormat()
    ctx.configure({device, format, alphaMode: "opaque"})
    const size = [canvas.width, canvas.height + Number(material)]
    const tex = device.createTexture({size, format: "rgba8uint",
      usage: GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_DST})
    const uniform = material && device.createBuffer({size: 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST})
    const module = device.createShaderModule({code: `
      @group(0) @binding(0) var src: texture_2d<u32>;
      ${material ? "@group(0) @binding(1) var<uniform> params: vec4u;" + shading(true) : ""}
      @vertex fn vertex(@builtin(vertex_index) id: u32) -> @builtin(position) vec4f {
        let corner = vec2f(f32((id << 1u) & 2u), f32(id & 2u));
        return vec4f(corner * 2.0 - 1.0, 0., 1.);
      }
      @fragment fn fragment(@builtin(position) p: vec4f) -> @location(0) vec4f {
        var pixel = textureLoad(src, vec2u(p.xy), 0);
        ${material ? `if (pixel.a != 255u) {
          let slot = shade(pixel, params.xyz);
          pixel = textureLoad(src, vec2u(slot, textureDimensions(src).y - 1u), 0);
        }` : ""}
        return vec4f(pixel) / 255.;
      }`})
    const pipeline = await device.createRenderPipelineAsync({layout: "auto",
      vertex: {module, entryPoint: "vertex"}, fragment: {module, entryPoint: "fragment", targets: [{format}]}})
    const entries = [{binding: 0, resource: tex.createView()}]
    if (material) entries.push({binding: 1, resource: {buffer: uniform}})
    const bindings = device.createBindGroup({layout: pipeline.getBindGroupLayout(0), entries})
    return {
      draw(model) {
        device.queue.writeTexture({texture: tex}, model.paint(true), {bytesPerRow: canvas.width * 4}, size)
        if (material) device.queue.writeBuffer(uniform, 0, model.parameters())
        const encoder = device.createCommandEncoder()
        const pass = encoder.beginRenderPass({colorAttachments: [{view: ctx.getCurrentTexture().createView(),
          loadOp: "clear", storeOp: "store", clearValue: [0, 0, 0, 1]}]})
        pass.setPipeline(pipeline)
        pass.setBindGroup(0, bindings)
        pass.draw(3)
        pass.end()
        device.queue.submit([encoder.finish()])
      },
      close() { closed = true; ctx.unconfigure(); device.destroy() }
    }
  } catch (error) {
    closed = true
    ctx?.unconfigure()
    device.destroy()
    throw error
  }
}

function software(canvas) {
  const ctx = canvas.getContext("2d", {alpha: false})
  let frame
  return {
    draw(model) {
      const pixels = model.paint()
      // Replays replace the Wasm instance and its backing image.
      if (frame?.data !== pixels) frame = new ImageData(pixels, canvas.width, canvas.height)
      ctx.putImageData(frame, 0, 0)
    },
    close() { frame = null }
  }
}

export async function renderer(preference, info, lost) {
  const choices = {webgpu, webgl, software}
  const list = preference === "auto" ? Object.keys(choices) : [...new Set([preference, "software"])]
  for (const name of list) {
    const canvas = document.createElement("canvas")
    canvas.width = info.width
    canvas.height = info.height
    canvas.setAttribute("aria-label", info.title)
    try {
      return {canvas, name, ...await choices[name](canvas, lost, info.name === "material")}
    } catch (err) {
      if (name === "software") throw err
      if (preference !== "auto") console.warn(err)
    }
  }
}
