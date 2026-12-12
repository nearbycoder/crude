# Forma lighting

Choose a finish for the Mori Lamp, switch the light on or off and inspect
the brass pull chain up close. The 992 x 736 [store scene](../examples/store.oil)
draws the studio, lacquer, light, shadows and controls in Oil. Zoom samples
the lamp again at twice the scale. The three bag thumbnails use the same
lamp geometry.

## Try it

Each command starts with a fresh store. Replace `tree` with `png` and
redirect stdout to a file to see the corresponding frame.

1. **Preview a finish.** Tap Olive, switch off the light and zoom in.

   ```sh
   out/gallery tree store tap 647 376 l z
   ```

2. **Check the product information.** Open the dimensions, then tap the
   relocated delivery row. Only the delivery policy stays open.

   ```sh
   out/gallery tree store d tap 930 658
   ```

3. **Choose a quantity.** Select Oat, increase twice and add all three
   lamps to the bag for $555.

   ```sh
   out/gallery tree store left up tap 668 463 enter
   ```

4. **Edit the bag.** Add Persimmon, return to the product, add two Olive
   lamps, then remove Persimmon with its trash button. The bag contains
   two Olive lamps for $370.

   ```sh
   out/gallery tree store enter b right up enter tap 668 288
   ```

5. **Review and confirm.** Add two lamps, choose express delivery and
   place a demo order. The receipt shows $388 and the bag clears.
   Omit the final Enter to inspect the review first.

   ```sh
   out/gallery tree store up enter enter tap 790 461 enter
   ```

| Control | Action |
|---|---|
| Left / Right | Cycle finishes on the product page or switch delivery at review |
| Up / Down or + / - | Adjust the pending quantity or the focused or last edited bag line |
| L / Z | Toggle illumination or zoom on any page |
| D / S | Toggle dimensions or delivery information on the product page |
| B | Open the bag or return from the bag to the product |
| Tab / Back | Visit enabled controls in either direction |
| Enter, Space or Press | Activate the focused control, or use the page's primary action without focus |
| Escape | Go back one page or exit product zoom |

## Model and limits

The [store model](../src/store.oil) uses 12 caller-owned cells starting at
`b` in 41000..48988. Call `store_init(b, price, express)` with whole
currency units. The example uses $185 per lamp and $18 for express delivery.
Standard delivery is free. The scene owns cells 41000..41015 including
the four view settings.

`store_pick` selects a finish (0..2). `store_quantity` sets an absolute
quantity on the product page or an existing bag line. Zero removes a bag
line. `store_add` merges matching finishes and opens the bag. Each finish
is limited to nine units. At the cap, the pending quantity is zero and
**View bag** replaces **Add to bag**.

`store_page` opens the product (0), bag (1) or review (2). Review requires a
nonempty bag. `store_delivery` selects standard (0) or express (1).
`store_confirm` saves the count and total, empties the bag and opens the
confirmation (3). These actions take a final permission flag. Denied
actions return error 1 and invalid transitions return error 2.

This is a local single-product simulation. It has no persistent inventory,
tax calculation, address collection, payment, shipping or order submission.
Starting the scene again discards the session. See the
[focused tests](../tests/store.oil) and [review replay](../tests/store.replay).
