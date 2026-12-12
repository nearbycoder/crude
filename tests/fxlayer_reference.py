"""Compare Oil with the Gaussian kernel and rounded-box oracle at Rune d14c951."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

rune = Path(sys.argv[1]) / 'crates'


def function(file, name):
    source = (rune / file).read_text()
    start = source.index('fn ' + name + '(')
    return source[start:source.index('\n}', start) + 2]


# Same storage as the parts of Uniforms used in layer_blur::kernel. All
# radii below are circular, so the negative-radius branch is unreachable.
shadow = 'rune/src/render/cpu_boot/shade/shadow.rs'
rust = """
struct Uniforms { meta: [f32; 4], taps: [[f32; 4]; 128] }
impl Uniforms {
    fn zeroed() -> Self { Self { meta: [0.; 4], taps: [[0.; 4]; 128] } }
}
fn sd_continuous(_: [f32; 2], _: [f32; 2], _: f32) -> f32 { unreachable!() }
""" + function('rune-render/src/layer_blur.rs', 'kernel') + function(
    'rune/src/render/cpu_boot/shade.rs', 'sd_rounded'
) + function('rune/src/render/cpu_boot/shade_tests.rs', 'gaussian_blur_box') + """
// shader.wgsl constants used by rune-paint/build/consts.rs at d14c951.
mod shader_consts {
    pub const SHADOW_INSIDE: f32 = 0.99863125;
    pub const CONTINUOUS_PI: f32 = 3.14159265;
    pub const SHADOW_INSIDE_SIGMA: f32 = 6.;
    pub const SHADOW_WINDOW_SIGMA: f32 = 3.;
    pub const SHADOW_SAMPLES: usize = 4;
    pub const ERF_POLY: [f32; 3] = [0.278393, 0.230389, 0.078108];
}
use shader_consts::SHADOW_INSIDE;
""" + ''.join(function(shadow, fn) for fn in
              ['gaussian', 'erf', 'shadow_span', 'shadow_x', 'shadow']) + """
fn main() {
    for s in 1..=32 {
        let u = kernel(s as f32 * 0.5);
        println!("{}", u.taps[0][1]);
        for k in 1..u.meta[3] as usize {
            let [x, weight, _, _] = u.taps[k];
            let f = x - (2*k - 1) as f32;
            println!("{}", weight * (1.0-f));
            if 2*k <= (3*s+1)/2 { println!("{}", weight * f); }
        }
    }
    for y in 14..36 {
        for x in 14..42 {
            let p = [x as f32 + 0.5 - 60., y as f32 + 0.5 - 36.];
            println!("{}", shadow(p, [40.,16.], 2., [12.;4]));
            println!("{}", gaussian_blur_box(p, [40.,16.], [12.;4], 2.));
        }
    }
}
"""
oil = """
fn main() -> unit needs { native, stdout } {
    for i in range(32) {
        let r = fxlayer_kernel(plus(i, 1));
        for k in range(plus(r, 1)) { print(cell(plus(269400, k))) }
    };
    surface(120, 72, 0);
    ensure(fxlayer_init(41000, 20, 20, 80, 32, 12), "bounds");
    ensure(fxlayer_shadow(41000, 20, 20, 0, 4, 16777215, 255, false), "shadow");
    // Padded mask starts at (13,13), stride 94. Sample (14,14)..(41,35).
    for y in range(22) {
        for x in range(28) { print(cell(plus(270095, plus(times(94, y), x)))) }
    }
}
"""
with TemporaryDirectory() as directory:
    d = Path(directory)
    (d / 'samples.oil').write_text(oil)
    (d / 'samples.rs').write_text(rust)
    files = ['src/' + name + '.oil' for name in
             'surface text png ui widgets list slider fxlayer'.split()]
    subprocess.run([os.environ['OIL'], 'build', *files, d / 'samples.oil', '-o', d / 'oil'], check=True)
    subprocess.run(['rustc', '-O', d / 'samples.rs', '-o', d / 'rust'], check=True)
    actual = list(map(int, subprocess.check_output([d / 'oil']).split()))
    reference = list(map(float, subprocess.check_output([d / 'rust']).split()))

n = sum(1 + (3 * s + 1) // 2 for s in range(1, 33))
assert len(reference) == n + 2 * 22 * 28 and len(actual) == n + 22 * 28


def compare(name, values, expected, scale):
    drift = max(abs(a / scale - b) for a, b in zip(values, expected))
    print(f'{name} max absolute error over {len(values)} samples = {drift:.8f}')
    return drift


kernel_error = compare('kernel', actual[:n], reference[:n], 65536)
shadow_error = compare('CPU shadow', actual[n:], reference[n::2], 16384)
# The inclusive 4x grid measures a different numerical approximation.
compare('Oil vs 4x grid', actual[n:], reference[n+1::2], 16384)
compare('Rune CPU vs 4x grid', reference[n::2], reference[n+1::2], 1)
assert kernel_error < 0.00002 and shadow_error < 0.0001
