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

The [scene](../examples/navigation.oil) uses reduced motion. The
navigation tree exposes the stack as metadata and only the active
controls as children. During confirmation the two dialog buttons own
focus. BrowserBack is available as a replay key. The gallery's X11 host
does not map a dedicated hardware Back key.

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
application data. Give controls stable tokens and update the active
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
advances once per push, replace or nonempty drain. `navigation_direction`
reports 0 initially, 1 for push, 2 for pop and 3 for replace.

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
The scene has no drag binding or animated page layers.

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
It omits custom swipe settings, release velocity overrides, dynamic
gesture width, RTL layout and Rune's runtime focus and announcement services.
