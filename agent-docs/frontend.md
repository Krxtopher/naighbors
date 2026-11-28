# Frontend notes (`index.html`)

Read this before changing layout, the building or anything drawn over it.

- Building geometry is authored at full size: `BUILDING_W` 1312, `ROOF_H` 764,
  `UNIT_H` 661. It is scaled by `s = min(1, innerWidth / (1312 + 2 * SIDE_MARGIN))`.
- `layout()` places everything that lives outside `#building`: the chimney
  smoke, the stage height, closed filler floors and the backdrop parallax.
- Blend modes don't work inside `#building` (its transform isolates them),
  which is why `#smoke` sits outside it and is positioned by `layout()`.
- `docs/how-it-works.md` ("The building art") has the art files and where an
  apartment's video sits behind `building_unit.png`'s window.
- Icons are Lucide only (`docs/design-notes.md`).
- Birds have their own notes: `birds.md`; the chimney smoke shader, `smoke.md`.
- Clicking the building plays a sound for what's under the pointer: `SCENERY`
  in `index.html` maps each art file to `[sound, hit test]` pairs in the art's
  own pixels, and transparent pixels fall through to the layer below. Changing
  or adding building art means re-measuring its map. Sounds are made with
  `tools/make_sound.py`, then `tools/prep_sound.py <name>` trims the lead-in
  silence and normalizes the take into the `.wav` the app plays (`/assets/`
  doesn't serve `.mp3`).
- Clicks that pass the building reach the backdrop: `assets/city-backdrop-1b-mask.png`
  (from `tools/make_backdrop_mask.py`: hand-traced skyline, trees by colour)
  says sky (silent), tree, or city. City clicks play `CITY_SOUNDS` in an order
  shuffled once per page load. A new backdrop needs a new mask. Far-off sounds
  get `tools/prep_sound.py --distant`.
- Each apartment has its own mute button (hover its window): the `.muted` class on
  its `.unit`, in memory only, so a reload unmutes every apartment. `Player.silent()`
  combines it with the building's speaker toggle. Unmuting one while the building is
  muted opens `#muteWarn`, which reuses the `#onboard` panel styles.
