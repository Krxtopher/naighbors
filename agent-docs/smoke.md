# Chimney smoke

Read this before touching the `// ---- Chimney smoke` section of `index.html`.

A WebGL fragment shader draws the plume on the `#smoke` canvas, which
`layoutSmoke()` places over the stack right of the water tower. The canvas
covers `SMOKE_BOX_W` building px across, from the page top down to
the mouth: the building starts at the page top, so that's all of the
plume anyone can see. It uses premultiplied alpha, so no blend mode, and sits behind the building
(z-index 0): the plume's mouth is `SMOKE_FOOT` px below `CHIMNEY_TOP`, inside
the chimney cap, so its bottom edge never shows.

The old clip (`assets/videos/smoke_grey_smooth.mp4`, screen-blended) is the
fallback without WebGL, and `#smoke=video` shows it for comparison.

## Model

- Height above the mouth stands in for age: the column widens (`spread`),
  thins, fades (`fade`) and gets more turbulent with height.
- The centre line leans with `wind` and snakes; the snake and all the noise
  scroll upward at `rise`, so shapes ride up with the smoke. `evolve` changes
  the strands on their own as well; `turbspeed` is the warp field's own clock. `scale` sets the size of the swirls (it divides
  the noise frequency, and the scroll speed with it so `rise` stays in px/s).
- The mask then gets `brightness` (a gain), `contrast` (an S-curve about 0.5
  that keeps 0 and 1 fixed, so the box never fogs) and `opacity`, in that order.
- Look: a soft gaussian body, domain-warped by fbm, holding three thin strands
  (level sets of a warped offset). `wisp` blends billows to strands.
- Scroll offsets accumulate in JS and wrap at 867, the 3D simplex noise's
  period along one axis, so floats stay small however long the page runs.
  Octaves must keep exactly 2x lacunarity for the wrap to stay seamless.

## Cursor gusts (easter egg)

Swiping the mouse through the plume slices it. The smoke has no particles, so
`stirSmoke()` drops up to `SMOKE_GUSTS` short-lived gusts along the cursor's
path. In the shader each clears a stretch of the path (a capsule, joined with
`max`) and drags the sampling coordinates just beyond that slit along the
cursor's travel, tapering out within `gustsize` px. This is the look the user
sketched: a nearly see-through slit whose edges shear slightly the way the
cursor went. They rejected a broad bend of the plume (still too much even when
tightened) and swirl or return flow (read as a sine wave). Cursor speed,
measured in building px/s (`GUST_SPEED`), sets the shear and how clear the
slit is. By default (`gustheal=0`, the user's choice) the slit never closes: it
rides up with the smoke until it leaves the box. Every swipe stays open
on its own (the user rejected a new swipe closing earlier ones), so each gust
covers a long stretch of path (`spacing`) to fit about ten swipes in
`SMOKE_GUSTS`; the oldest is dropped beyond that. `gustheal=1` closes it over
`gustlife` seconds. The
listener is on `window` because the canvas is behind the building; it isn't
added with reduced motion, and the video fallback has no gusts. To test, call
`stirSmoke({clientX, clientY, timeStamp})` in a loop: the browser tool's drag
sends only one `pointermove`.

## Cost and pausing

About 0.2 ms of GPU a frame at full size, 1 canvas px per CSS px (device
resolution costs 4x and looks the same; it's used only when the building is
small). The loop stops while the roof is scrolled out of view or the page is
hidden; with reduced motion it draws one still frame.

## Tuning from the URL hash

`#smoke=tune` shows sliders for every knob; they rewrite the hash in place,
so Copy URL reproduces the look. Zoom magnifies the chimney.

| Option | Effect |
|--------|--------|
| `smoke=tune` | Slider panel (also shows fps) |
| `smoke=video` / `smoke=off` | The old clip / no smoke |
| `rise`, `density`, `turb`, `fade`, `spread`, `width`, `wind`, `wisp`, `evolve`, `turbspeed`, `scale`, `brightness`, `contrast`, `opacity`, `gust`, `gustsize`, `gustcut`, `gustlife`, `gustheal` | Override a knob; defaults and ranges in `SMOKE_PARAMS` |
| `color=rrggbb` | Smoke colour |
| `res=N` | Canvas px per CSS px |
| `zoom=N` | Start zoomed (tune mode) |
