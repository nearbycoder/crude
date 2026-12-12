# Streaming overview

Explore daily streams, saves and shares on a 992 × 736 surface. Each example
starts from April 1–30, 2026. Coordinates are local physical pixels.
Replace `tree` with `png` and redirect stdout to a file to see any result.

## Five walkthroughs

1. Tap the Saves card, then use Down to switch to Shares. Up and Down cycle
   the cards. The main chart and the overview strip both follow the metric.
   April's 5,398 shares are down 24.0% from the preceding 30 days.

   ```sh
   out/gallery tree analytics tap 456 145 down
   ```

2. Press 1 for a week, then tap 14D for April 17–30. Keys 1 through 4
   select the last 7, 14, 30 or 60 days. Each preset resets the range,
   clears the cursor and recalculates all three cards and sparklines.

   ```sh
   out/gallery tree analytics 1 tap 755 48
   ```

3. Tap the Previous switch and inspect the final point with End. Only the
   blue series and its April 30 value of 9,127 remain in the plot. Use C
   or Space to restore the cyan comparison. The card percentages always
   compare with the immediately preceding interval of equal length.

   ```sh
   out/gallery tree analytics tap 900 282 end
   ```

4. Hover to preview a day, tap to pin it, then step right. The crosshair
   shows April 22 with 7,244 streams and March 23 with 5,028. Left and Right
   step a day, Home and End jump to the endpoints, and dragging scrubs.
   Tap the pinned day again or press Escape to clear it.

   ```sh
   out/gallery tree analytics move 450 420 tap 654 435 right
   ```

5. Drag the left grip to April 11, then move the shaded window ten days
   earlier. The result spans April 1–20. A tap in the overview moves the
   nearer edge. A and D adjust the start, J and L adjust the end. Escape
   during a drag restores the previous range and pin. A custom range
   clears the preset highlight until it matches a preset.

   ```sh
   out/gallery tree analytics grab 503 638 move 620 638 release 649 638 grab 758 635 move 612 635 release 612 635
   ```

## Model and limits

[The model](../src/analytics.oil) stores 11 cells starting at the base
passed to `analytics_init`. Dates are inclusive zero-based offsets from
January 1. `analytics_range` accepts 3–60 days within offsets 60–119.
`analytics_edit` clamps individual handles. `analytics_count` and
`analytics_total` read the fixed sample by metric index (0 streams,
1 saves, 2 shares). `analytics_change` returns the magnitude in tenths
of a percent. The tree reports signed changes, ISO dates, daily counts
and the two constrained sliders. The scene uses 41000–41013 for state
and 41100–44640 for temporary raster data.

The 120 daily observations per metric are illustrative and stored locally.
Only March 2 through April 30 can be brushed. The earlier 60 days provide
comparison history. Both series align by day within their respective
intervals. The smooth lines interpolate between counts without exceeding
adjacent observations. Tooltips snap to daily counts. The scene has no
live account connection, timezone conversion or persistent settings.
