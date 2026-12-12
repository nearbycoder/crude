# Mixdesk

[Mixdesk](../examples/mixdesk.oil) is a 992 × 736 mixing console with six
inputs and a stereo master. It starts at 1:24 in a 3:20 loop with Guitar
muted and Kick selected. The thin amber outline marks the channel that
receives keyboard input. Tap a channel name to select it, or cycle with
Left and Right or Tab and Shift+Tab.

## Five things to try

Each command starts a fresh session. Use `png` in place of `tree` and
redirect stdout to a PNG file to see the same edit.

1. **Ride the kick fader.** Grab its silver cap and pull down to -12 dB.
   The left and right meters fall together. Move sideways across other
   channels while dragging to see that the original fader stays captured.
   Up and Down trim by 1 dB, Page Up and Page Down by 6 dB. Press 0 for
   unity, or tap the track above or below the cap to jump.

   ```sh
   out/gallery tree mixdesk grab 79 394 move 215 430 release 215 466
   ```

2. **Pan the bass.** Drag the knob horizontally to the right and trim
   with the closing bracket. The readout shows R45 and the left meter
   drops. Dragging changes pan by one point per pixel. Tap across the
   knob to set an absolute position, use the bracket keys to step by
   five points, or press C to center.

   ```sh
   out/gallery tree mixdesk grab 360 193 move 380 193 release 400 193 ']'
   ```

3. **Bring in the guitar.** Tap its lit M switch, then raise its fader
   one step to -9 dB. Its meters come alive, with more signal on the
   left. Press M again to mute without losing the gain or pan settings.

   ```sh
   out/gallery tree mixdesk tap 603 272 up
   ```

4. **Solo a pair.** Tap S on Kick and Snare. Only those two feed the
   master. Solo switches are independent. Mute overrides solo on the
   same input. Press S on a selected input to toggle its solo switch.

   ```sh
   out/gallery tree mixdesk tap 117 272 tap 253 272
   ```

5. **Pause, cue and resume.** Pause with the amber button, seek to
   2:00 on the waveform and resume with Space. The final time is 2:01.
   Dragging the waveform holds the clock during the scrub. Home rewinds,
   and comma and period move five seconds back and forward.

   ```sh
   out/gallery tree mixdesk tap 269 46 at 500 tap 630 46 space at 1500
   ```

On Master, the knob adjusts stereo balance. The Mono switch or N folds
the stereo bus to mono before balance. Master mute silences the output
while leaving the six input meters live. Reset or R restores the opening
mix and selection, preserving transport position and play state. Escape
during a drag restores the previous selection and value.

```sh
out/gallery tree mixdesk tap 933 272 tap 875 272
out/gallery tree mixdesk grab 215 434 move 215 500 escape
out/gallery png mixdesk at 800 tap 603 272 tap 933 272 > out/mixdesk.png
```

## Model and limits

[The model](../src/mixdesk.oil) uses 39 cells starting at the base passed
to `mixdesk_init`. Input strips are numbered 0 through 5 and the master
is 6. `mixdesk_strip` returns the address of gain, followed by pan, mute
and solo (mono for Master). Subtract 60 from stored gain and 100 from
stored pan to obtain the signed values in the tree. `mixdesk_tick` takes
absolute milliseconds. `mixdesk_meter` and `mixdesk_peak` return lit
segment counts from 0 through 46 for either side. The peak covers eight
80 ms samples under the current settings, so it also works after seeking.
The tree reports capture as 0 for idle, 1 for a fader, 2 for pan and
3 for the waveform. [Focused tests](../tests/mixdesk.oil) cover capture,
routing, timing, denied input and paint purity.

The source levels and overview waveform are synthetic. There is no audio
I/O, file import, recording or saved session. Pausing freezes the source
levels, so changes to the mix can still be compared on the meters. The
model approximates 6 dB per doubling and sums positive signal envelopes
with fixed headroom. It does not calculate audio phase or calibrated
loudness. The fader floor is -60 dB. Use Mute for complete silence.
