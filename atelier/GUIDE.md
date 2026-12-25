# Atelier guide

Each plate is an original botanical illustration: a 3D model written in numpy, rendered once in Blender to small color and relief maps, then printed in the browser as a hand-colored stipple engraving. The reader sees two registered views and wipes between them with a knife: `whole()` and `section()`.

## The job

A person who knows the plant should recognize it at once. A person who does not should want to pick it up. Think Redouté, Ferdinand Bauer or a Curtis's Botanical Magazine plate: one subject, real structure, generous paper around it.

## Method

1. Read `atelier.py` (helpers and comments), then `specimens/butterfly_pea.py` (flower, petals, leaf spray) and `specimens/finger_lime.py` (fruit, cut face, instanced beads).
2. Check the morphology before modeling: real dimensions in centimeters, colors, number of parts, how it is attached, what the inside really looks like. Use floras, Wikipedia or a reference photo to understand the plant. Do not trace or copy anyone's picture.
3. Write `specimens/<id with underscores>.py` with `FRAME`, `whole()` and `section()`. Same frame, same object position, so the outlines register. The section is the same specimen after the front half is lifted away along a plane parallel to the paper, or a classic half-flower.
4. Proof: `atelier/proof.sh <id>` draws `$ATELIER_OUT/proof-<id>.png` through the real print shader. Open the image and look at it critically. Fix and repeat until it is right. Expect 5 to 10 rounds.
5. Finish: `ATELIER_OUT=/home/user/origin-five/public/plates python atelier/build.py <id>` (1000 px, 24 samples) and delete the `.preview.png` files there. Look at the final maps once through the proof page.

## What good looks like

- The subject fills about 70 to 80% of the frame width and nothing important touches or leaves the edge. Portrait or square: aspect 1.0 to 1.2. Usually one main subject, one supporting part (leaf, flower or cut slice) and a few loose pieces.
- Color is the real plant's, slightly richer than life because the print is on ivory paper. Mottle it with `fbm`. Nothing is one flat color.
- Surface detail comes from geometry (`bump`), so the light finds it. Pores, ribs, veins, scars, fuzz as fine relief.
- The cut face explains the plant: skin, flesh, seed cavity, fibers, seeds in the right place, right number and right size. Give it slight relief and wet or dry character.
- Leaves have a midrib and side veins, sit at different heights and tilt slightly.
- Contour lines are drawn where `tag` changes or depth jumps. Give separate parts separate tags. Use one tag for surfaces that should merge without a line.
- Everything rests on the paper: keep minimum z near 0 so the shadow stays attached.

## Traps

- Parts that float, pass through each other or have holes.
- Straight, mechanical edges where a plant would be soft. Add noise to outlines.
- Too many small parts: under 40 cm² of paper per hundred beads the ink closes up.
- Very dark albedo prints as a black blob. Lift it: nothing under about 0.03 linear.
- A pale specimen on pale paper needs shadow and contour to hold it.
- Meshes over about 1.5 million vertices in total are slow for no gain.

Drafts at 520 px draw contours about twice as heavy as the final. Do not thin them for that reason.
