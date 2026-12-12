// CPU and GPU paths share Oil's 256-colour ramp. Only material pixels
// carry a coverage flag of 1. Every other pixel passes through unchanged.
// Keep the unsigned arithmetic in sync with src/material.oil.
function shading(wgsl) {
  const wave = wgsl ? "fn wave(angle: u32) -> u32" : "uint wave(uint angle)"
  const index = wgsl ? "fn shade(uv: vec3u, params: vec3u) -> u32" : "uint shade(uvec3 uv, uvec3 params)"
  const decl = wgsl ? "let" : "uint"
  const variable = wgsl ? "var" : "uint"
  const gap = wgsl ? "fn gap(a:u32,b:u32) -> u32" : "uint gap(uint a,uint b)"
  return `
  ${gap} { return max(a,b)-min(a,b); }
  ${wave} {
    ${decl} c = angle % 1024u;
    ${decl} q = max(c,512u) - min(c,512u);
    ${decl} v = min(q,512u-q);
    ${decl} curve = v*v/512u;
    if (q < 256u) { return curve; }
    return 255u-min(curve,127u);
  }
  ${index} {
    ${decl} x = uv.x;
    ${decl} y = uv.y;
    ${decl} a = wave(x*5u+y*3u+params.x);
    ${decl} b = wave(y*6u+a*2u+1024u-params.x);
    ${decl} field = y*3u+x*2u+(a+b*2u)*params.y/20u+uv.z;
    if (params.z == 2u) {
      ${decl} light = (250u-min(250u,gap(y,19u)*20u))/2u;
      return min(255u,151u-min(120u,uv.z)+light+b/9u);
    }
    if (params.z == 3u) { return wave(field); }
    if (params.z == 4u) {
      ${decl} u = max(x%10u,5u)-min(x%10u,5u);
      ${decl} v = max(y%10u,5u)-min(y%10u,5u);
      if ((u*u+v*v)*9u < wave(field)) { return 235u; }
      return 20u;
    }
    if (params.z == 5u) { return wave(field+x%13u*21u); }
    if (params.z == 6u) {
      ${decl} seed = ((x*131u) ^ (y*233u)) % 251u;
      return min(255u,wave(field)*3u/4u+(seed*seed)%79u);
    }
    if (params.z == 7u) {
      ${decl} threshold = ((x%4u) ^ (y%4u))*64u + (y%4u)*16u;
      if (threshold < wave(field)) { return 233u; }
      return 18u;
    }
    if (params.z == 9u) {
      ${decl} swell = wave(x*7u+params.x);
      ${decl} stripe = (y*7u+swell/2u+params.x)%192u;
      if (stripe < 12u) { return 250u; }
      return stripe*5u/6u;
    }
    if (params.z == 10u) {
      ${decl} dx = gap(x,122u);
      ${decl} dy = gap(y,79u);
      ${decl} twist = params.x+(dx*dx+dy*dy)/10u;
      ${decl} across = x*wave(twist)+y*wave(twist+256u);
      return wave(across/36u+params.x);
    }
    if (params.z == 8u || params.z == 11u) {
      ${variable} sum = 0u;
      ${variable} nearest = 65535u;
      for (${variable} i = 0u; i < 4u; i++) {
        ${decl} t = params.x+i*273u;
        ${decl} u = wave(t);
        ${decl} v = wave(t+180u+i*113u);
        if (params.z == 11u) {
          ${decl} dx = gap(x,u);
          ${decl} dy = gap(y,12u+v/2u);
          sum += 180000u / (dx*dx+dy*dy+100u);
        } else {
          ${decl} du = gap(x%96u,48u*(i%2u)+12u+u/10u);
          ${decl} dv = gap(y%96u,48u*(i/2u)+12u+v/10u);
          ${decl} dx = min(du,96u-du);
          ${decl} dy = min(dv,96u-dv);
          nearest = min(nearest,dx*dx+dy*dy);
        }
      }
      if (params.z == 11u) { return min(255u,max(sum,65u)-65u); }
      return min(255u,nearest/5u);
    }
    return wave(field*2u+350u);
  }`
}

function webgl(canvas, lost) {
  const gl = canvas.getContext("webgl2", {alpha: false, antialias: false})
  if (!gl) throw Error("WebGL 2 unavailable")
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
    uniform uvec3 params;
    out vec4 color;
    ${shading(false)}
    void main() {
      int h = textureSize(src, 0).y - 1;
      ivec2 p = ivec2(gl_FragCoord.xy);
      uvec4 pixel = texelFetch(src, ivec2(p.x, h - p.y - 1), 0);
      if (pixel.a == 1u) pixel = texelFetch(src, ivec2(int(shade(pixel.rgb,params)), h), 0);
      color = vec4(pixel) / 255.;
    }`)
  gl.linkProgram(program)
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program))
  gl.useProgram(program)
  gl.disable(gl.DITHER)
  const params = gl.getUniformLocation(program, "params")
  const texture = gl.createTexture()
  gl.bindTexture(gl.TEXTURE_2D, texture)
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST)
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST)
  gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8UI, canvas.width, canvas.height + 1)
  canvas.addEventListener("webglcontextlost", lost)
  return {
    draw(model) {
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, canvas.width, canvas.height + 1,
        gl.RGBA_INTEGER, gl.UNSIGNED_BYTE, new Uint8Array(model.paint(true).buffer))
      gl.uniform3ui(params, ...model.parameters())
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

async function webgpu(canvas, lost) {
  const adapter = await navigator.gpu?.requestAdapter()
  if (!adapter) throw Error("WebGPU unavailable")
  const device = await adapter.requestDevice()
  const ctx = canvas.getContext("webgpu")
  let closed = false
  device.lost.then(() => { if (!closed) lost() })
  try {
    const format = navigator.gpu.getPreferredCanvasFormat()
    ctx.configure({device, format, alphaMode: "opaque"})
    const size = [canvas.width, canvas.height + 1]
    const tex = device.createTexture({size, format: "rgba8uint",
      usage: GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_DST})
    const uniform = device.createBuffer({size: 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST})
    const module = device.createShaderModule({code: `
      @group(0) @binding(0) var src: texture_2d<u32>;
      @group(0) @binding(1) var<uniform> params: vec4u;
      ${shading(true)}
      @vertex fn vertex(@builtin(vertex_index) id: u32) -> @builtin(position) vec4f {
        let corner = vec2f(f32((id << 1u) & 2u), f32(id & 2u));
        return vec4f(corner * 2.0 - 1.0, 0., 1.);
      }
      @fragment fn fragment(@builtin(position) p: vec4f) -> @location(0) vec4f {
        var pixel = textureLoad(src, vec2u(p.xy), 0);
        if (pixel.a == 1u) {
          let slot = shade(pixel.xyz, params.xyz);
          pixel = textureLoad(src, vec2u(slot, textureDimensions(src).y - 1u), 0);
        }
        return vec4f(pixel) / 255.;
      }`})
    const pipeline = await device.createRenderPipelineAsync({layout: "auto",
      vertex: {module, entryPoint: "vertex"}, fragment: {module, entryPoint: "fragment", targets: [{format}]}})
    const bindings = device.createBindGroup({layout: pipeline.getBindGroupLayout(0), entries: [
      {binding: 0, resource: tex.createView()}, {binding: 1, resource: {buffer: uniform}}
    ]})
    return {
      draw(model) {
        device.queue.writeTexture({texture: tex}, model.paint(true), {bytesPerRow: canvas.width * 4}, size)
        device.queue.writeBuffer(uniform, 0, new Uint32Array([...model.parameters(), 0]))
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
    device.destroy()
    throw error
  }
}

function software(canvas) {
  const ctx = canvas.getContext("2d", {alpha: false})
  return {
    draw(model) { ctx.putImageData(new ImageData(model.paint(), canvas.width, canvas.height), 0, 0) },
    close() {}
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
      return {canvas, name, ...await choices[name](canvas, lost)}
    } catch (err) {
      if (name === "software") throw err
      if (preference !== "auto") console.warn(err)
    }
  }
}
