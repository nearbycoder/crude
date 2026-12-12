# Postbox

Explore an eight-message studio mailbox with a reading pane at 992 × 736.
Maya's cover illustration is drawn directly in Oil. All tap positions below
are local to this scene. Each example starts from a fresh setup.

## Try the five flows

1. **Read a message.** Open Theo's launch note, then use the right chevron
   to read the print update. In All, opening unread mail clears the dot on
   the avatar and reduces the Inbox badge. The arrows, Home and End also
   open messages. Enter opens the current preview.

   ```sh
   out/gallery tree inbox tap 170 290 tap 943 114
   ```

2. **Star without opening.** Tap the star beside Studio North. Maya's
   letter stays open. Press S to star hers too, then visit Starred to find
   both. The star beside the large subject also toggles the current letter.

   ```sh
   out/gallery tree inbox tap 340 396 s 2
   ```

3. **Archive and restore.** Read and archive Theo's note, open Archive, then
   press E to restore it. Return to Inbox to see it back in the second row. E
   performs the same action as the Archive or Restore toolbar button.

   ```sh
   out/gallery tree inbox down tap 460 114 tap 610 39 e 1
   ```

4. **Follow a message between mailboxes.** Open Starred and jump to the
   last message, Robin's type specimens. Switch to Archive and the same
   letter stays selected. Starred includes archived mail. Keys 1, 2 and 3
   choose Inbox, Starred and Archive. Tab cycles through them. Opening
   a mailbox clears the unread filter.

   ```sh
   out/gallery tree inbox tap 465 39 end tab
   ```

5. **Work through unread mail.** Choose Unread, preview the second item
   and tap Mark read. The next unread letter moves into its place. Use M
   twice to clear the rest. Press U to switch back to All. In Unread,
   previewing a letter leaves it unread until you mark it read explicitly.

   ```sh
   out/gallery tree inbox tap 302 114 tap 120 290 tap 620 114 m m
   ```

Replace `tree` with `png` and redirect stdout to a file for a snapshot.
For example, the following shows the filtered reading pane.

```sh
out/gallery png inbox u down > out/unread.png
```

## Model and limits

`inbox_init(base, capacity)` reserves six header cells plus one per message,
with capacity from 1 to 256. Add messages newest first with `inbox_add`.
IDs start at zero and survive changes to the view. The flag bits are
1 for archived, 2 for starred and 4 for unread. The empty selection is 256.
`inbox_view`, `inbox_open` and `inbox_toggle` take the visible row count
and an input permission. Opening uses a zero-based rank in the filtered
list. Toggling uses a stable message ID. When a selection leaves a view,
the next message is previewed, or the previous one at the end of the list.

The example uses six visible rows. The reading pane arrows or keyboard
reveal further rows after restoring older mail. Messages and artwork are
local samples. There is no network, persistence, composition or sending.
Setup restores the original mailbox. The scene uses the shared HiDPI
font and drawing modules. Its tree exposes mailbox counts, visible rows,
stars, toolbar states and the selected letter.
