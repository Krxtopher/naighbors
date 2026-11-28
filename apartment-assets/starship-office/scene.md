# starship-office: scene notes

**Character:** a small, cute robot (he) with a smooth round pinkish-beige head, receding silver-grey swept-back hair at the sides (Patrick Stewart-style), a stern brow, glossy black eyes, silver headphone/ear discs, a Starfleet red-and-black uniform top with a gold comm badge, segmented silver-grey limbs and rounded feet. Sits upright, feet on the floor.

**Room:** a Starfleet-style home office, cutaway diorama, warm amber evening light, cream curved bulkhead panels, wood floor. Left: desk with monitor (delta logo), keyboard, pen mug, model starship, bookshelf underneath, large rounded window showing a spired city and a planet against stars, a desk lamp, hanging plants. Centre-left: Star Trek starship poster. Centre: the door. Right of door: a FOOD REPLICATOR alcove with a steaming floral-patterned teacup and saucer on its pad. Far right: bookshelves, a delta emblem, a glass globe, a plant, a grey armchair with a red delta cushion. A dark grey delta-shaped rug on the floor in front of the door/replicator.

**Entrance:** tall rounded-rectangle red double door with a centre split and a small handle, Enterprise-style: the two halves slide apart sideways into the wall with a pneumatic whoosh, and a small three-colour control panel beside it. Centre of the image.

**Switch / lights:** none visible. Lights are motion-triggered (the robot's arrival wakes the room).

**Lights:** ceiling light strip over the window, desk lamp, warm glow inside the replicator alcove, monitor, glowing panel by the door.

**Route:** door (centre) -> left across the wood floor -> chair (left of door, at the desk). Replicator is right of the door, about 25% of the width from the chair side.

**Chair and workstation:** a grey swivel chair with delta logos, at the desk under the window. Hands on the keyboard.

**Free floor:** wide strip from the chair to the replicator, roughly the whole centre of the room, but shallow: walk left-right only.

**Time of day:** evening, with a night sky outside.

## Head crop and banner
- Crop box (source px, k_working.jpg 3056x1312): x=718 y=267 size=330 -> `keyframes/head.png`. Head and headphone disc fully inside.
- Banner: hi `#4f86d6`, lo `#1f3f7a` (Starfleet science-blue, complements the warm amber room; avoids orange/amber). Contrast OK (3.5 / 9.7).

## Entrance / exit (PROPOSED)
Dark start. `k_empty` = dark empty room, door closed, **window smart-glass fully opaque black**, replicator alcove dark and **empty** (no cup), monitor off.
- **working_in:** door halves slide apart with a whoosh, light from the corridor spills in, robot steps in; motion sensors fire and the lights come on together; the window glass wipes from opaque black to clear (left to right) revealing the city and planet; the replicator hums and the teacup materialises in a sparkle shimmer; the robot walks left to the chair, sits, the monitor wakes, he types. Door has slid shut behind him.
- **working_out:** he stands, the monitor sleeps, he walks to the door, which slides open with a whoosh; as he steps out the teacup dematerialises, the window wipes back to black and the lights go out; door slides shut with a whoosh. Ends in `k_empty`.
- Sounds: pneumatic door whoosh x2, soft hum, replicator shimmer chime-less (no music), footsteps, chair creak, keyboard.

## Attention animation candidates (PROPOSED: pick 1)
1. `red-alert-panel`: he swivels to the camera, raises one hand and taps the comm badge; loop = three even badge taps.
2. `make-it-so`: he turns to camera and points, the Picard "Make it so" gesture; loop = two even firm points.
3. `engage`: he turns his chair and points forward at the camera, then sweeps his arm forward (Engage!); loop = one even sweep.

Pick pending user approval (recommended 1).

## IDLE animation: `tea-break` (user's idea)
Pose `idle` (keyframe `k_idle.png` = last frame of `idle_in`): standing by the replicator holding the cup and saucer.
- **In (~5s):** he stands from the chair, walks right to the replicator, lifts the teacup from the pad, and holds it poised in front of his chest with a steady pose.
- **Loop (~4s):** he raises the cup, sips, lowers it with a contented blink, returns to the hold pose.
- **Out (~5s):** he sets the cup back on the replicator pad, walks back left and sits at the desk, ending on `k_working`.
