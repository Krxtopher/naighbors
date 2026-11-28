# Birds

Read this before touching the birds in `index.html` (the `// ---- Birds` and
`// ---- Bird sprites` sections).

Procedural birds cross the sky just behind the building, drawn on the
`#birds` canvas. There are two kinds in `SPECIES`: a glider, shaped like a
gull (long wings, flaps in bursts and glides with its arms raised and hands
angled down), and a sparrow (short wings, quick bursts, then wings folded for
a bounding path). The glider's glide is set in `SPECIES` (`glide`,
`glideEase`, `lift`, `sink`, `bob`; `rest` is how long each glide lasts). The
pose library is built from `glide`, so a new glide pose needs no other change.
Bird-lab's Swift and Swallow shape presets keep the earlier glider looks.
Each species' head, bill, body and tail are one side-on outline (`profile`,
traced from photos: gulls for the glider, a chaffinch checked against house
sparrows for the sparrow), drawn flat in the body's vertical plane with a slim
ellipsoid for width; birds are only ever seen within 45° of profile. A species
without `profile` would get the body ellipsoid, head sphere and tail fan.

## Performance rule

Never put `ctx.filter` (blur) or a full-canvas clear on `#birds`. The browser
blurs a canvas-sized layer for every filtered draw; with three birds in a tall
window that cost about 89 ms per frame. Instead each pose is painted once onto
a small, pre-blurred tile (`birdSprite()`, cached with least-recently-used
eviction under a pixel budget), and frames only copy tiles and clear the boxes
they drew into. New looks or poses go into `paintBird()` and
`buildPoseLibrary()`.

## Model

- Each bird is a small 3D model drawn from its heading (`yaw`). Perspective
  changes its distance as it flies (`BIRD_FOCAL`, closest `BIRD_NEAR`), so it
  grows or shrinks and speeds up or slows down.
- Sizes and speeds in `SPECIES` are in building pixels and scale with `s`.
- Seen from below: `PITCH` drops farther parts of the model lower, and a
  flock's path sinks toward the horizon (the middle of the backdrop image,
  following its parallax: `birdHorizon()`) as it recedes and rises as it
  nears. Its height is picked so the whole path stays in the band.
- Each flock scrolls on its own parallax plane, by apparent distance, between
  the backdrop's rate and `BIRD_PARALLAX_MAX`.
- Heights: from the top of the page down to the horizon (`birdHorizon()`),
  limited to what's on screen at spawn. A species' `sky` share narrows that
  (the gull's `[0, .5]` keeps it to the upper half; the sparrow has none).

## Randomness

Spawning is deterministic per seed. A spawn stream (`spawnRng`) decides
timing and hands each flock a seed; the flock's own stream decides everything
else, including flap timing in flight. Draw any new per-flock randomness from
`rnd()`, not `Math.random()`, or seeds stop replaying. `BIRD_SEED` (300) was
picked by the user for the startup sequence.

## Tuning from the URL hash

Editing the hash reloads the page.

| Option | Effect |
|--------|--------|
| `birds=demo` | A flock every few seconds forever, alternating kinds |
| `birds=sparrow` / `birds=glider` | The same, one kind only |
| `birds=low` | Alternating kinds, bottom 40% of the height range |
| `rate=N` | N times as often (no upper limit) |
| `max=N` | Birds in the air at once (default `BIRD_MAX`, 10; no upper limit) |
| `seed=N` | A different deterministic sequence |
| `gliders=N` | Share of flocks that are gliders, 0 to 1 (default `BIRD_GLIDERS`, .3); in `demo`/`low` it replaces the alternating kinds |

Example: `#birds=demo&rate=20&max=40`. `spawnBirds(n, kind)` in the console
sends one at once (unseeded).

## Bird lab

`/bird-lab` (`tools/bird-lab.html`) flies one bird of each kind across its own
strip on a loop, with the `SPECIES` values and the flight constants in
`birdTick()` on sliders; "Export changes" lists what to carry back. Its Model
tab draws the same 3D parts under a full rotation (drag to turn, view and
pose presets, editable wing outline), and "App's projection" shows the app's
own yaw-plus-shear drawing for comparison. It holds a copy of the flight
model, shape and pose library, so when you change those in `index.html`, make
the same change there.
