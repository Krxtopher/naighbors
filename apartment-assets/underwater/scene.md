# underwater: scene notes

**Character:** the small white NAIghbors robot (neutral pronoun), round white head with a black visor and glowing blue arc eyes, small antennae, grey ear discs, segmented white arms and legs, a black-and-white diving-tank style backpack on his back. Here he is already swimming (not seated): body horizontal, head up-right, facing right, right hand holding an open oyster with a pearl inside, left arm trailing back.

**Room:** a flooded apartment, cutaway diorama full of water, warm-lamp-and-teal underwater light, rippling water surface at the top edge, wood frame. Left: yellow sofa with a knitted purple/cream blanket and a diamond-pattern cushion, round wooden coffee table with a cat-face mug and books, round woven rug on a sandy floor, shelves with books, a lit table lamp, a white cat figurine, jellyfish painting, hanging plants. Centre-back: large round brass porthole (open, sunlit blue water beyond). Right: a big mound of rock and coral with an oyster bed (a dozen or so open oysters, some with pearls), kelp, anemones, a fish painting, shelves.

**Working pose (user-defined):** hovering at the oyster bed on the right, plucking pearls from the oysters and tucking them in his backpack. This is `k_working`.

**Entrance:** the round brass porthole, centre. Swims in through it (a hatch door swings inward on a hinge).

**Switch / lights:** none. The lamp and the room's glow wake when he arrives (motion-sensor style): lamp warms on, coral and oysters gleam, sunbeams pour through the porthole.

**Route:** porthole (centre) -> swim right and slightly down across the open water to the oyster bed. Couch is far left (about 30% of the width left of the porthole).

**Chair/workstation:** none. Working spot = hovering just above the oyster mound, right of centre.

**Free floor:** open water everywhere; the sandy floor in the middle and left is shallow, so swim left-right and up-down, not toward the camera.

**Time of day:** sunlit daytime outside the porthole, warm lamp glow indoors.

## All movement is swimming
Every clip: no walking, no standing. He kicks, glides and drifts with slow arm sweeps, bubbles trail from his backpack and his movements are smooth, floaty and unhurried.

## Head crop and banner
- Crop box (source px, k_working.jpg 3056x1312): x=1615 y=425 size=350 -> `keyframes/head.png`. Head, ear disc and both antennae inside.
- Banner: hi `#8a7ae0`, lo `#3b2f8f` (deep violet-indigo, echoes the purple coral, avoids the teal of the water and the amber the page reserves). Contrast OK (3.3 / 10.0).

## Entrance / exit (dark start)
`k_empty` = dim, deep-blue room: lamp off, porthole closed by its round brass hatch, no sunbeams, oyster bed dull, nobody home.
- **working_in:** the hatch swings open inward, sunbeams pour in and a cascade of bubbles rises, the robot swims in through the porthole. As he drifts through, the lamp fades on, the coral and oysters gleam softly, caustics shimmer. He swims right across the room, tilts down to the oyster bed, picks up an oyster, and settles into the `k_working` pose.
- **working_out:** he lets go of the oyster, swims back up and left to the porthole; as he passes through, the lamp fades off, the sunbeams fade, the room dims; the hatch swings shut. Ends on `k_empty`.

## Working loop: pearl plucking (backpack chosen)
He holds the open oyster in his right hand, plucks the pearl with his left fingertips, lifts it, tucks it into the open top flap of his backpack over his shoulder (the flap clicks), reaches for the next pearl, and returns to the exact start pose (oyster held open, pearl visible). Backpack beats a pouch: it is already in the image, so no prop appears from nowhere, and the flap is a natural drop point.

## Attention candidates (needs-you)
1. `show-the-pearl`: he plucks the big pearl, turns to the camera and holds it up on an open palm, then offers it forward and back in a gentle "look at this, come here" bob. Loop = two even forward offers.
2. `bubble-knock`: he swims to the front glass and knocks on it with a knuckle. Needs swimming toward camera (shallow depth), risky.
3. `jelly-beckon`: he swims over to the jellyfish painting and gestures at it, then beckons. Needs a long swim and loses the character from the working spot. **Pick: 1.** Reads clearly as "come here, I have something for you", uses the room's pearls, closes cleanly, and charming for a long wait.
- **in (3-5s):** pulls the pearl free with the free hand, rotates body to face the camera (still hovering), holds the pearl on an open palm at chest height, steady, slow breathing, blink, slight head shift. Hand does not yet bob.
- **loop (4-6s):** the palm lifts the pearl slightly forward and up, holds, returns, twice, evenly; body bobs gently with it; ends exactly on the hold pose.
- **out (3-5s):** tucks the pearl into the backpack flap, turns back toward the oyster bed, takes up the oyster pose of `k_working`.

## Idle: couch float (user's idea)
Pose `idle` (keyframe `k_idle.png` = last frame of `idle_in`): reclined on the couch but floating a little above the cushions, eyes closed, arms loose.
- **in (~5s):** swims left across the room to the couch, turns and begins to lie back on it, but in the water he lifts gently off the cushions and drifts upward, settling into a relaxed floating recline above the couch.
- **loop (~4s):** slow, even float upward a little and sink back down toward the cushions, eyes closed, limbs loose; returns to the start pose.
- **out (~5s):** eyes open, a stretch, he swims out from the couch back right to the oyster bed and settles into the `k_working` pose.
