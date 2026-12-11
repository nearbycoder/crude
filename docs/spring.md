# Damped springs

[The spring module](../src/spring.oil) follows the response and damping
ratio in [Rune Motion](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-motion/src/spring.rs).
Duration sets the natural period. Settling can take several periods.

```oil
spring_init(41000, 20, 500, 70);
spring_to(41000, 240);
let moved = spring_tick(41000, 100);
let x = spring_value(41000);
spring_to(41000, 80);
let returning = spring_tick(41000, 230);
```

Reserve seven consecutive, exclusive cells starting at a base in
41000–48993. Call `spring_init(base, value, durationMs, dampingPercent)`
once to start at rest at time zero. Initial values and targets are whole
units from 0 through 65535. Duration accepts 100–2000 ms and damping
accepts 20–200 percent of critical damping. Check bounds with
`spring_fits(base)` and `spring_valid(durationMs, dampingPercent)`.
Invalid construction, tuning or targets fault.

- `spring_tick(base, ms)` advances to an absolute timestamp and reports
  whether the rounded unsigned value or active state changed. Equal or
  earlier times have no effect. Call it before handling input.
- `spring_to(base, value)` and `spring_tune(base, durationMs, dampingPercent)`
  preserve current position and velocity. `spring_snap(base, value)`
  cancels motion and sets both position and target.
- `spring_active(base)` reports motion. `spring_target(base)` returns the goal.
  `spring_value(base)` rounds to whole units and clips negative overshoot
  to zero for pixel coordinates. For signed samples, pair `spring_negative`
  with `spring_magnitude` (thousandths of a unit) and `spring_backwards`
  with `spring_speed` (thousandths of a unit per second). Each takes the base.

The solver uses one-millisecond implicit midpoint steps with fixed-point
arithmetic. Rune uses an analytic solution, so small numerical differences
are expected. Position saturates at ±1,000,000 units and speed at 10,000,000
units/s. The solver snaps to rest within 0.001 units and 0.01 units/s,
or after 120 seconds without a new target or tuning change.

## Demo

[The example](../examples/spring.oil) starts in motion. Tap the rail to
aim at an x coordinate, clamped to 148–348. Left and right move the target
by 25 pixels, home and end pick the limits, and press reverses direction.
Up and down cycle the presets. Tapping a preset also changes damping.
Selecting a preset at rest launches a new run. The three graphs show
sampled 500 ms springs at 100%, 70% and 30% damping. The display limits
the mass center to x coordinates 80–440 so repeated reversals fit the panel.

[The replay](../tests/spring.replay) interrupts the first pass and changes
damping. [Tests](../tests/spring.oil) compare the numerical response to
closed-form samples and check frame independence, overshoot, settling,
denied actions and rendered geometry.
