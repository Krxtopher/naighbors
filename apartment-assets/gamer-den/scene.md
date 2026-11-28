# gamer-den: scene notes

**Character:** a small, slightly pudgy white robot (he). Round white head with a dark face screen and glowing cyan smile-shaped eyes, a black gaming headset with purple-lit ear cups and a microphone boom on his left. Rounded white body and limbs with grey joints and purple-blue accent lights. Holds a black game controller with a blue light bar in both hands. Sits on the sofa with his legs out, feet resting on the front edge of the seat cushion.

**Room:** a cozy gamer's den in a cutaway diorama, evening, warm and fairly bright. Cream walls with posters of made-up games (a floating castle, a spaceship, a purple fantasy castle, floating islands), a shelf of gold trophies, bookshelves, many potted plants, a purple patterned rug, wooden floor.

**TV:** a giant curved TV on a low wooden stand at the front left, facing the sofa with its back to the viewer. We see only its back panel, cables and a blue-purple edge glow. Its colourful light falls on the robot's front.

**Entrance:** a plain wooden door in the back wall, centre-left, with a dark lever handle. No light switch is visible.

**Beyond the door** (use this sentence verbatim in every clip where the door opens): `Through the open doorway is a plain, softly lit hallway: a bare pale-blue wall, with no furniture, windows or people.` This matches what `working_in` showed (a flat pale-blue glow).

**Lights:** a floor lamp behind the TV at the far left, a table lamp on the shelf to the right of the door, the TV glow. The lamps don't need switching: the room stays lit.

**Route:** from the door, forward and right across the wooden floor, around the right end of the coffee table, to the sofa; turn and sit in the middle-left seat.

**Sofa:** a teal sofa on the right, facing left toward the TV, with a striped cushion behind him, a purple knit throw over the right arm, and an open bag of cheese puffs on the seat to his right with a few puffs spilled.

**Free floor:** the strip between the door and the coffee table, and in front of the coffee table. Shallow; keep movement left-right.

**Props:** wooden coffee table in front of the sofa with a purple mug, a stack of books and a potted plant. Trophies, plants, books. The mug carries a small pixel-alien motif (the only near-brand detail).

**Time of day:** evening, lamp-lit.

## Head crop and banner

- Head crop: `962 205 180` (square, source pixels) -> `keyframes/head.png`. Includes the whole headset and the mic; first try, centred.
- Banner: hi `#4aaec4`, lo `#1d5873`. A cool cyan from his eyes and the TV's edge glow, against the room's warm mauve and rose. `banner` check: OK (hi 2.4, lo 7.4).

## Entrance (lit start, TV off)

The room starts as in the image but empty, lamps lit, door closed, the TV dark (no edge glow, no coloured light on the sofa), his controller lying on the sofa seat. He opens the door, steps in and closes it, walks around the coffee table, sits on the sofa, picks up the controller, and the TV glow comes on: the blue-purple edge light and the colourful light across the sofa. He settles into the seated playing pose.

Risk: the model may leave the TV glowing in the empty frame. That's acceptable (the room just looks like he left the TV on), so no retry is spent on it alone.

## Exit (mirror)

He stops playing, sets the controller down on the sofa seat, the TV glow fades off, he stands, walks around the coffee table to the door, steps out and closes it. The lamps stay on.

## Working loop

He plays: thumbs working the sticks and buttons, a small lean left and right with the action, head bobbing slightly. The TV glow stays steady (flicker would break the seam).

## Idle: `cheese-puffs` (the user's idea)

- **In:** he presses a button to pause, the TV glow stays steady, he lowers the controller to his lap, slouches back into the sofa cushions, and rests his right hand on the open cheese-puff bag. Holds: slow breathing, a blink, a slight head shift.
- **Loop (revised by the user, 2026-11-25):** his right hand dips into the bag, pulls out one cheese puff, tosses it a little way up into the air; he tilts his head back, catches it at his face screen (it disappears there) and chomps (head bobs twice), then settles back to the relaxed pose with his hand resting on the bag. One even cycle, about 4–5 s.
- **Out:** he sits up, lifts the controller off his lap into both hands and resumes playing.

Risks: robot "eating" may look odd (the puff just disappears at the face screen; fine); the bag must not move or empty; a tossed puff may miss, multiply or hang in the air at the seam, so the loop must start and end with no puff in the air.

## Needs-you: three ideas

1. **`player-two` (pick):** he pauses, turns his head and body toward the camera and holds his controller out toward the viewer in both hands, offering it. Loop: two small, even "here, take it" nudges forward and back. Out: draws the controller back, turns to the TV and resumes playing.
2. **`headset-call`:** he turns to the camera, presses his left ear cup with one hand and pulls the mic boom close, as if calling the viewer. Loop: a small wave with the free hand. Out: lets go of the ear cup and resumes.
3. **`sofa-bounce`:** he stands up on the sofa cushions facing the camera and holds the controller overhead. Loop: a little bounce. Out: sits back down and resumes. (Riskier: standing on cushions, moving the sofa.)

~~**Pick: `player-two`.**~~ Superseded by the user's idea below; `player-two` is now the fallback, then `headset-call`, then `wave`.

## Needs-you: `rage-quit` (the user's idea, 2026-11-24; meant to be melodramatic)

- **In (7 s, I2VA from k_working):** he stops playing and shakes the controller at the TV, hops off the sofa onto the open floor right of the coffee table (in front of the sofa's right end), turns to face the viewer, throws both arms up while looking up at the ceiling, then flings the controller down onto the rug in front of his feet, where it lands and stays. He ends slumped forward a little, facing the viewer, head tilted to one side, shoulders heaving. Sound: a garbled, angry electronic squawk like a robot curse cut off by a censor bleep (no words), the controller's thud on the rug.
- **Hold / loop (5 s, k_attention -> k_attention):** the slump, staring at the viewer with a dejected head tilt, two heavy breaths (shoulders rise and fall), back to the same pose. The controller stays on the rug.
- **Out (6 s, k_attention -> k_working):** a resigned little sigh, he bends and picks the controller up off the rug, climbs back onto the sofa, sits, and resumes playing in the seated pose.
- **Final `needs-you_in` (user's pick):** take 1 (the arms-up tantrum, controller lands on the rug), with its half-second frozen start kept and 13 frozen frames cut off the end (6.75 s), plus take 2's game-over sound (its first 1.88 s: high bleeps, then a falling 600 -> 500 Hz tone) mixed over the start. He freezes as it plays, then erupts at about 0.8 s. Neither take produced the censored cuss; a synthesized squawk + 1 kHz bleep was tried and set aside. `k_attention` is take 1's last frame. Take 2 (straight-down throw, slit-eyed sulk) is in `rejected/`.
- Risks: the thrown controller may vanish or duplicate (say exactly where it lands and that it stays); hopping off may move the sofa; standing room is shallow, so he stays near the sofa's right end. Longer in/out clips (7 and 6 s) at the user's suggestion.

## Clips and durations (fal minimum is 5 s)

| Clip | Frames | Secs |
|---|---|---|
| working_in | end k_working | 8 |
| working_out | k_working -> k_empty | 8 |
| working_loop | k_working -> k_working | 5 |
| needs-you_in | start k_working | 7 (rage-quit) |
| needs-you_loop | k_attention -> k_attention | 5 |
| needs-you_out | k_attention -> k_working | 5 |
| idle_in | start k_working | 5 |
| idle_loop | k_idle -> k_idle | 5 |
| idle_out | k_idle -> k_working | 5 |
| away_loop | still of k_empty | 4 (no job) |

9 paid video jobs, 51 s at 480P ($0.05/s) = about $2.55 if nothing is retried. Cap: 16 jobs (up to about $5.35 if all 7 spare jobs were 8 s retries).
