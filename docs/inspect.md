# Inspect a running gallery

Keep one headless model alive while an agent reads its tree, sends input
and advances time. The inspector speaks newline-delimited JSON-RPC 2.0 on
stdin and stdout or a private Unix socket. Each request takes one line.
It implements a subset of [Rune’s inspector protocol](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/tooling/inspect_socket/protocol.rs)
with Crude's own tree and a virtual clock. It runs separately from X11.

## Try Studio

```sh
mkdir -p out
tools/build-gallery.sh out/gallery
out/gallery --inspect-socket stdin --scene semantics < examples/inspect.jsonl
```

[The example](../examples/inspect.jsonl) locates Volume, increments its
value from 25 to 30 and reads the new tree. A fresh session starts at
revision 1. Use the revision returned by a query for the next action.
Sending the same action again with revision 1 now returns error `-32007`.
Read the current tree before retrying. `hello` identifies the implementation
as `crude` and reports the supported methods and permissions.

Start with `--scene NAME` to inspect one example. Omit it to use the whole
browser. Its one window is called `main`. Input coordinates are relative
to the window. Child bounds inside the preview use the scene's coordinates
with origin (272, 88) in the browser. State persists until the process exits.

| Method | Parameters and result |
|---|---|
| `hello`, `windows` | Discover the transport, available methods or current window. |
| `tree` | `result.tree` is the same JSON object as the [gallery CLI](gallery.md). Every result includes the scene, window dimensions, revision and virtual `timeMs`. |
| `tree.diff` | Get a compact semantic snapshot or compare with a previous `sinceRevision`. Optionally allow specific keys as node names with `allowKeys`. |
| `find` | Supply one or more of `key`, `role`, `label` and `text`. Roles ignore ASCII case. Keys match strings exactly. Label and text use case-sensitive substrings, including accessible names and string values. |
| `action` | Studio accepts `revision`, a string `key` or numeric `nodeId`, and one of `focus`, `click`, `increment` and `decrement`. The target must support that action and be enabled. |
| `input` | Submit one event, `{"event":{...}}` or `{"events":[...]}`. A rejected event restores the whole batch's model and revision. |
| `clock` | Query with no parameters. Set `mode` to `virtual` or advance by `advance` seconds, from 0 to 60 in millisecond increments. The session clock runs for up to one day. |
| `window.resize` | Set integer `width` and `height` on a direct [adaptive](adaptive.md) scene, between 240 × 180 and 2048 × 2016. |
| `snap` | Save to a new PNG basename in the directory granted at launch. Optionally pass an integer `rect` of `[x,y,width,height]`. |
| `quit` | Send `{"confirm":true}` to close the server after its response. EOF ends a stdin session. |

Find returns the total, a list of candidates and a unique match or
`ambiguous: true`. `nth` selects a zero-based result even beyond the returned
candidate list. `limit` defaults to 20 and accepts 1 through 100. Entries
use local pixel rectangles where the scene supplies bounds. Only objects
with roles participate. The query follows tree order. There is no retained
element path, `within` or test ID lookup.

Immediate input supports `key`, `shortcut`, `type`, `paste`, `tap`, `click`,
`down`, `move`, `up`, `pointer-leave` and `cancel` with the [gallery event fields](gallery.md#input-and-output).
Use a separate clock request for each elapsed interval. The offline
`--script` mode supports timed drags and per-character intervals. For
example, these two requests leave the station log halfway open in
`--scene transition`.

```jsonl
{"jsonrpc":"2.0","id":1,"method":"input","params":{"type":"key","name":"Enter"}}
{"jsonrpc":"2.0","id":2,"method":"clock","params":{"advance":0.15}}
```

The frame and revision counters advance for each accepted input batch,
action, positive clock step or resize. These are logical updates. Rendering
is on demand. A missing request ID makes a notification and skips the
response. An explicit null ID still gets a reply.

## Compare two revisions

Run these lines in a fresh Studio session. The last response reports
the focus change on nodes 12 and 75, each with `changedFields: ["flags"]`.

```jsonl
{"jsonrpc":"2.0","id":1,"method":"tree.diff","params":{"allowKeys":["volume"]}}
{"jsonrpc":"2.0","id":2,"method":"input","params":{"type":"key","name":"Tab"}}
{"jsonrpc":"2.0","id":3,"method":"tree.diff","params":{"sinceRevision":1,"allowKeys":["volume"]}}
```

The first request returns `full: true`, the reason `no_base_requested` and
a flat `nodes` array. A retained base gives `full: false` and arrays of
`added` nodes, `updated` nodes with changed fields and `removed` IDs.
An unknown revision or different key list returns a full snapshot with
`base_evicted_or_unknown`. Only `tree.diff` observations enter the 32-slot
history. The 2 MiB ring holds up to 512 nodes per snapshot. Supply the same
ordered list of up to 32 keys, each 1–64 UTF-8 bytes without control bytes.

The projection follows [Rune’s semantic format](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/rewind/capture/format.rs).
It includes role, parent `p`, window bounds `r` in hundredths of a pixel,
opaque `o` of 1000 and available flags `f` such as focus, selection,
expansion and level. Missing bounds use zeros. Nodes with no role are
skipped. Direct Studio preserves actionable control IDs. Other IDs follow
tree order within a scene, so reordering can change identity. Only explicit
string keys in `allowKeys` can appear as names. Secure nodes and their
descendants omit names. Text, labels and values are excluded, so changing
only a value can yield an empty delta. Use `tree` when those fields matter.
The ordinary `tree` and `find` requests still expose model data.

## Local permissions

Use `--inspect-read-only` after the other flags to deny input, actions,
time advancement, resizing and snapshots. The transport still accepts a
confirmed quit. The default session can change the model. Only
`--inspect-dir DIR` grants snapshot writes, and it excludes read-only mode.

```sh
session=$(mktemp -d)
out/gallery --inspect-socket "$session/control" --scene transition --inspect-dir "$session"
```

Connect a local client to the socket and send the same JSON lines, for
example `{"jsonrpc":"2.0","id":3,"method":"snap","params":{"path":"log.png"}}`.
Use a private, trusted directory that other users cannot replace. The
socket pathname must fit 107 bytes. Oil creates a mode 0600 socket. One
blocking client runs at a time. Disconnecting cancels a held pointer
and allows another connection. A confirmed quit removes the socket if
it still belongs to this listener. An abrupt exit can leave a stale path.

Snapshot names allow ASCII letters, digits, hyphens and underscores,
followed by `.png`, up to 120 bytes total. Crude refuses existing files
and final symlinks. New files use mode 0600 subject to umask. A failed
write can leave a partial file. The next request can still use the
session. A full 800 × 512 browser frame fits. The working view for a
snapshot is limited to 934,464 pixels and the PNG to 1,325,000 bytes.
Use a crop to fit the encoded size limit.

## Bounds and verification

The [JSON reader](../src/json.oil) uses caller-owned cells and an iterative
parser. A line can contain up to 1 MiB, or 64 KiB for a snapshot request.
The parser accepts up to 65,536 tokens and 64 distinct keys per object.
A duplicate key, malformed UTF-8 or invalid surrogate pair is an error.
Request IDs are strings, numbers or null with at most 4,096 encoded bytes.
Responses fit 262,143 bytes. Each input batch accepts up to 4,096 events
after expanding typed text. Each text event accepts 128 UTF-8 bytes. Oil
byte snapshots for input strings use a process-lifetime arena. Restart a
long-running session if that arena fills.

The [cross-target tests](../tests/inspector.py) compare trees for every scene
with fresh CLI runs before and after replay and compare the resulting PNGs
byte for byte. They exercise split reads, oversize recovery, input
rollback, stale revisions, Unicode, animation, crops, file refusal,
reconnection and socket cleanup. [Parser tests](../tests/json.oil) also
exercise 4,096 nested arrays without recursion. The supported subset
excludes simultaneous clients, desktop attachment, wall time, tree diffs,
recording, arbitrary commands and file input.
