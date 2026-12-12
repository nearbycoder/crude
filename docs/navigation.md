# City lines

Open a line, choose a stop, and toggle **Favorite station**. Try Escape
before saving. Keep editing returns to the station. Discard changes
continues to the destination you originally requested. Save and return
marks the stop as a favorite and restores focus to its row.

```sh
out/gallery tree navigation down enter tap 170 202 space escape
out/gallery png navigation down enter tap 170 202 space escape enter down enter > stops.png
```

The second command runs the [replay](../tests/navigation.replay). It
selects Orchard line and saves Rose Market. Home returns directly to
the line list with Orchard focused. Favorites last until a fresh visit.

| Input | Effect |
|---|---|
| Down / Tab, Up / Shift+Tab (`back`) | Cycle through visible actions |
| Enter, Space, Right, `press`, tap | Activate a row or the Back button |
| Escape, Left, `browserback` | Pop one page or cancel the discard prompt |
| Home, All lines | Return to the root from a page |
| 1–9, or paste `/station/1` through `/station/9` | Open a station with its line and stop focused in the parent lists |
| F, `browserforward` | Revisit the next frame with its previous focus |
| N on a station | Replace it with the next stop on that line, wrapping at the end |
| S in the dialog | Save and continue to the original destination |
| S elsewhere | Cycle standard swipe, longer distance without flicks, and off |
| Drag right from the left edge | Reveal the previous page. Escape during capture rolls back |
| M | Toggle reduced motion for swipe settling |

The [scene](../examples/navigation.oil) numbers stations in line order,
starting at North Quay. Links rebuild the path from the root. Next stop
keeps the original opener. Back, Home, a committing swipe, replacement
and links all respect unsaved changes. Tab reaches all three dialog actions.
Escape keeps the draft. Only the current page or dialog owns accessible
controls, including during a drag. The tree reports the active path,
history count, swipe settings, phase, pixel offset and settle deadline.
Use Left for Back in the web gallery where Escape can close the viewer.

Try each line from a fresh scene. The fourth command releases at 43%
and samples the return slide. The fifth interrupts that slide with a
replacement. The expired timer leaves the new station in place.

```sh
out/gallery tree navigation paste /station/5 left
out/gallery tree navigation 5 down home f browserforward
out/gallery tree navigation 5 space paste /station/9 s
out/gallery tree navigation enter s grab 8 120 at 1000 move 220 120 release 220 120 at 1050
out/gallery tree navigation 5 s grab 8 120 at 1000 release 220 120 at 1050 n at 1300
```

## Using the stack

The [model](../src/navigation.oil) needs only
[surface.oil](../src/surface.oil). Give each stack a distinct key and a
private span of `navigation_slots(routes, frames)` cells in 41000–48999.
The function returns zero outside 1–64 routes or 1–256 frames. Both
capacities include the root. Initialization checks the span and resets
it. Use the base address as the handle and `navigation_is(base, key)`
to check its name. The caller owns uniqueness across stacks.

```oil
let b = 41000;
navigation_init(b, 2, 8, "library", "shelves", 0, 10);
let books = navigation_register(b, "book", 20);
let opener = navigation_set_focus(b, 12, true);
let opened = navigation_push(b, "book", 42, 1000, true);
let returned = navigation_pop(b, 1500, true);
ensure(navigation_focus(b, navigation_top(b)) == 12, "shelf focus")
```

The last two initialization arguments are the root payload and initial
focus token. Route registration takes the key and initial focus token
and returns its zero-based ID. The root is ID 0. Keys are case-sensitive,
1–63 visible ASCII bytes excluding quote and backslash.
`navigation_find(b, key)` returns the ID or 512. Payloads and focus
tokens are caller-defined unsigned 64-bit values. A payload can index
application data. `navigation_parameter(path, key)` matches `/key/number`
and returns an unsigned 32-bit value from 1–10 decimal digits or error 2.
Validate the application range before changing the stack.

Give controls stable tokens and update the active
token when focus moves. Every push starts at the registered initial
token. Each covered frame retains its own focus, even for repeated
visits to the same destination. The caller resolves missing or disabled
controls when rebuilding a page.

`navigation_depth(b)` is always positive. Entries run from 0 through
`navigation_top(b)` inclusive. Read each with `navigation_id`,
`navigation_payload`, `navigation_focus` and `navigation_guarded`, passing
the base and index. `navigation_dump(b)` writes one JSON object without
a newline. It reads key cells directly without allocating strings.

| Event after the `navigation_` prefix | Successful result |
|---|---|
| `push(b, key, payload, ms, allowed)` | 1 new visit |
| `forward(b, ms, allowed)` | 1 restored visit or 0 at the end of history |
| `replace(b, key, payload, allowed)` | 1 fresh visit at the same depth, immediately idle |
| `pop(b, ms, allowed)` | 1 removed or 0 at root |
| `pop_to(b, key, payload, ms, allowed)` | Count above the topmost exact match, 0 for absent or current |
| `pop_to_root(b, ms, allowed)` | Count above root |
| `set_focus(b, token, allowed)`, `set_guard(b, blocked, allowed)` | 512 for a local update |

Match results before applying application effects. Error 1 denies input
before any mutation. Error 2 means an unknown push or replacement route,
or a missed tap. Error 3 covers capacity, invalid registration, duplicate
keys and unsupported input. Error 4 protects a guarded visit. Pushing
above a guard is allowed. Replacement and pops check every visit they
would remove before changing the stack. To confirm, clear the top guard
and retry. If a deeper guard remains, return to that visit first.

After a successful pop, use `navigation_removed_count(b)`,
`navigation_removed_id(b, i)` and `navigation_removed_payload(b, i)` to
read the removed suffix in bottom-to-top order until the next stack
change. A no-op leaves the previous suffix intact. `navigation_generation`
advances once per push, forward, replace or nonempty drain. `navigation_direction`
reports 0 initially, 1 for push, 2 for pop and 3 for replace.

`navigation_forward_count(b)` includes all popped visits, even across
successive drains. Forward reactivates the nearest visit in place and
uses push direction. A successful push or replacement drops the remaining
future. History uses the same frame slots. Callers sizing storage with
`navigation_slots` should allow six more header cells than before.

## Time and gestures

Use nondecreasing integer milliseconds. `navigation_phase(b)` reports
idle (0), pushing (1), popping (2), swiping (3) or cancelling (4).
`navigation_underlay(b)` gives the revealed index, or 512 at rest.
Push and pop schedule 350 ms by default. Poll with `navigation_poll(b, ms)`
or capture `navigation_attempt(b)` and call `navigation_finish(b, attempt)`
at `navigation_due(b)`. A superseded token cannot finish a newer
transition. `navigation_settle(b)` cancels any active phase.
`navigation_reduced_motion(b, true)` settles timed transitions while
preserving a held swipe.

For a host that supplies drag samples, call `navigation_begin_swipe(b,
width, ms, allowed)` with a fixed width of 1–65535 points, then
`navigation_move_swipe(b, offset, ms, allowed)` with unsigned travel
toward dismissal. Read live travel with `navigation_offset(b)`.
`navigation_end_swipe(b, cancelled, ms, allowed)` returns 1 for a pop
or 0 for cancellation. A guard veto returns error 4 and starts a
snap-back without removing the page. The thresholds are 35% travel or
5% with a forward flick of at least 300 points/s. A reverse flick of
that speed cancels. Velocity expires after 120 ms without movement.
Use `navigation_configure_swipe(b, edge, slow, flick, speed, allowed)`
to set the leading band (0–65535 pixels), two whole percentages (0–100)
and speed (0–65535000 points/s). The host checks `navigation_edge(b)`
on press. Zero edge disables capture and zero speed disables both flick
shortcuts. Invalid values or configuration during capture return error 3.
The scene uses 24/35/5/300 by default and 16/60/10/0 for longer drags.

`navigation_slide(b, ms)` samples live travel and the quadratic settle
after release. The scene paints a 30% parallax reveal with up to 14%
shading. A guarded release opens the prompt immediately. Keyboard and
tap navigation settle immediately, including replacement during rollback.

## Reference and verification

The [Rune headless tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/navigation_stack_tests.rs)
supply the stack and swipe cases in [the Oil tests](../tests/navigation.oil).
[NavigationPage](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/shell/navigation_stack.rs)
motivates the initial and return focus behavior. Registration, numeric
focus tokens and explicit guards are Crude conventions.

With Python 3.10+, Rust 2024 and `OIL` pointing at the host compiler, run
`python3 tests/navigation-reference.py /path/to/rune` against revision
`d14c95174d9eaa414724c7c3fc16035a522790fd`. The optional
[comparison](../tests/navigation-reference.py) compiles Rune's two
state machine modules directly, with stub types for unused keyboard
imports. It compares 27 snapshots of entries, payloads, focus generation,
direction, phase and live offset. It does not compare visual output,
effect sequences, deadlines or focus resolution. Oil rounds settle
delays up to whole milliseconds and uses fixed-point velocity estimates.
Links, forward history and save confirmation are Crude features.
The scene uses fixed-width left-edge gestures and sampled velocity.
It omits release velocity overrides, RTL, Rune's spring rendering and
runtime focus and announcement services.
