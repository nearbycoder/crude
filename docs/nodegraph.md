# Patch Bay

[Patch Bay](../examples/nodegraph.oil) is a 496 × 368 audio routing editor.
It edits a graph without synthesizing sound. Start with Pulse and Noise
feeding the Mixer, which sends its sum to Output.

```sh
out/gallery tree nodegraph
out/gallery png nodegraph grab 230 148 move 270 168 release 270 168 > moved.png
out/gallery tree nodegraph tap 162 164 delete grab 130 274 release 194 193
```

The last command removes the Pulse cable and connects Noise to both
mixer inputs. The [replay](../tests/nodegraph.replay) makes that connection
with two taps, then moves the mixer right and down.

- Drag a card to move it or drag the dotted canvas to pan. Both start at
  three pixels of travel. Tap the background to clear selection.
- Select a cable or card and press Delete or Backspace to remove it.
  Removing a card also removes its incident cables. Ctrl+A selects all.
- Drag between port circles in either direction. A drop snaps to the
  nearest other port within 22 pixels. Red indicates an invalid connection.
  You can also tap one port and then another. Tap the first port again
  to cancel. Hollow circles are unused ports.
- Brackets cycle cards. Tab and Shift+Tab (`back`) include ports. Press
  Enter or Space on a port to begin a connection, then focus a second
  port and activate it. A rejected second activation keeps the first port
  pending. Escape cancels a gesture or clears an idle selection.
- Arrows move selected cards 16 pixels, or 64 with Shift. Press R or
  tap Reset to restore the original patch.

The tree includes a Reset button and a graph group. The graph reports
signed pan, pointer phase (0 idle, 1 cards, 2 canvas, 3 cable), pending
port, snap target, feedback code and directed edges. Its child groups
report card selection, focus, screen bounds and port buttons. Each port
has an endpoint ID, numeric type, connection limit and current count.
A port key such as `graph:port:3:2` means node 3, port 2.

## Oil API

Build [the module](../src/nodegraph.oil) after the standard gallery base
through `src/slider.oil`. Reserve `nodegraph_slots()` consecutive cells
(2,308) in 41000..48999 for each independent instance. Pass the first
cell as `b`. The final 92 cells hold a cancellation snapshot. Initialization
clears the entire range. Painting needs no additional workspace.

```oil
nodegraph_init(b);
nodegraph_add_node(b, 1, "Source", 24, 60, 160, 80, amber());
nodegraph_add_node(b, 2, "Target", 300, 140, 160, 80, ivory());
let a = nodegraph_endpoint(1, 1);
let z = nodegraph_endpoint(2, 1);
nodegraph_add_port(b, a, true, 1, 65, "Out");
nodegraph_add_port(b, z, false, 1, 1, "In");
let link = nodegraph_connect(b, a, z, true);
```

- Assign node IDs 1..24 and local port IDs 1..4. An endpoint is five
  times the node ID plus its local port ID. Local zero represents the card.
  Reusing a node ID updates its card while preserving ports, insertion
  order and links. A port can only be added once. A graph has up to 64
  simultaneous edges with independent, increasing IDs starting at 1.
- Card arguments after the title are world x, y, width, height and RGB
  accent. Use two's complement for negative coordinates, e.g.
  `wrap_sub(0, 40)`. World origins and pan each clamp to ±32,768.
  Width must be at least 30 plus 12 per title character and at most
  2,048. Height must be 72..2,016. Allow space for captions on both
  sides and at least 18 pixels between adjacent port centers. Labels
  use 1..9 ASCII letters, digits, spaces or `+ - . / :`. Invalid
  construction faults.
- Port arguments after the endpoint are output flag, type, connection
  limit and label. Type 0 is a wildcard. Limit 0 blocks new wires and
  65 is effectively unlimited. `nodegraph_rules(b, cycles, parallel)`
  enables either exception independently. Both default to false.
- `nodegraph_validate(b, a, z)` returns zero if the pair is compatible.
  The check order is missing node (4), missing port (5), self-loop (6),
  same direction (7), type mismatch (8), duplicate (9), full port (10)
  and directed cycle (11). `nodegraph_connect(b, a, z, allowed)` normalizes
  to output → input, then returns the new edge ID or a rejection.
  Storage or 32-bit ID exhaustion returns 12. Disconnect by stable ID
  with `nodegraph_disconnect(b, id, allowed)`. Rejected edits consume no ID.
- Use `nodegraph_select(b, id, edge, additive)` to replace the selection or
  toggle membership. The boolean reports whether the target was accepted.
  `nodegraph_select_all(b, false)` clears it. Use `nodegraph_move(b, dx, dy)`
  and `nodegraph_delete_selection(b)` for selected items. Make direct model
  edits between gestures. Use `nodegraph_edges(b)`, `nodegraph_connection_count(b, ep)`
  and `nodegraph_has_cycle(b)` for queries.
- Supply local coordinates to `nodegraph_tap(b, x, y, allowed)` and
  `nodegraph_pointer(b, phase, x, y, allowed)` with phases `down`, `move`,
  `up` and `cancel`. Use `nodegraph_key(b, key, allowed)` for keyboard events.
  Denial (1) precedes dispatch. A miss returns 2 and invalid sequences
  return 3. An invalid drop completes capture and reports the validation
  code in the tree without adding an edge. Call `nodegraph_paint(b)`
  after clearing the active surface. The example overlays its own bars
  and routes presses outside the canvas back to tap handling.

## Reference and limits

[The tests](../tests/nodegraph.oil) adapt cases from
[Rune d14c951](https://github.com/anomalyco/rune/tree/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/node_graph).
A local Rust harness compiled the reference types, geometry and validation
modules with stand-ins for unrelated rendering and camera types. Three
rounded mixer anchors, 25 rounded samples on each of the three initial
cables and the reference 240 × 120 curve, and seven successive connection
outcomes matched Oil. This comparison covers those inputs only.

Oil uses integer coordinates, horizontal side ports in numeric order,
a 24-segment cubic with hundredth-pixel handles and an eight-pixel
raster hit tolerance. Near-boundary hits can differ from Rune's floating
point segment distances. The example samples the release coordinate,
supports tap-to-wire and restores selection on cancellation. The camera
has a fixed scale. Arbitrary string IDs, nested groups, marquee selection,
grid snapping, extra edge styles, custom validators and change-event
history are outside this implementation.
