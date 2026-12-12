# Afterglow

A 992 × 736 music player with six illustrated jackets. Open `library` in
the [gallery](gallery.md). The first track starts at 1:26. Each command
below starts a fresh session. Replace `tree` with `png` and redirect stdout
to a file to see the same frame.

## Five ways to try it

1. **Pause and resume.** Tap the large center button or press Space,
   Enter or `press`. The equalizer stops moving during the pause. The
   position here ends at 89,500 ms after four seconds on hold.

   ```sh
   out/gallery tree library at 2000 tap 244 662 at 6000 space at 7500
   ```

2. **Choose and rearrange songs.** Tap a row or press 1–6 to play from
   the start. Drag Night Drive ahead of Afterglow. Tidal Bloom continues
   playing in slot three. Page Up and Page Down move the playing song.
   Up and Down, or the buttons beside Play, skip backward and forward
   through the queue.

   ```sh
   out/gallery tree library tap 632 255 at 1200 grab 632 443 move 632 161 release 632 161
   ```

3. **Scrub a track.** Tap the rail or drag the thumb. This example
   releases at three quarters and backs up ten seconds to 2:38.
   Left and Right step by ten seconds. Home seeks to zero. Escape
   cancels a drag on the rail or in the queue.

   ```sh
   out/gallery tree library grab 198 563 move 404 563 release 344 563 left
   ```

4. **Save favorites.** Tap the heart beside Tidal Bloom before playing it.
   Skip to Soft Focus and press F to save that song too. The large heart
   and the corresponding queue heart always show the same state.

   ```sh
   out/gallery tree library tap 911 255 tap 632 255 down f
   ```

5. **Shuffle and repeat.** Tap the crossed arrows or press S to put the
   playing song first and mix the rest. The looping arrows or R toggle
   repeat. Advance through the end of the shuffled queue to see the
   clock start over at 0:01 on Afterglow. Switching shuffle off restores
   the previous order. Manually moving a song adopts the edited order
   and switches shuffle off.

   ```sh
   out/gallery tree library tap 72 662 r at 1400000
   ```

## Model and limits

`library_init(base)` initializes 28 cells. The scene uses 41000–41027.
`library_action` handles discrete controls. `library_scrub` and
`library_reorder` accept down, move, up and cancel. `library_tick` takes
absolute milliseconds, carries excess time into subsequent tracks, and
stops at the final track unless repeat is on. Time freezes while scrubbing
and continues while rearranging rows. The tree exposes the active jacket,
favorite buttons, millisecond slider, transport and preview queue order.

Playback is a silent simulation using the gallery clock. The catalog is
fictional and fixed. Artwork is drawn in Oil. The shuffle sequence is
reproducible. Favorites and order reset on scene setup.
