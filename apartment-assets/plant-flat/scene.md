# plant-flat: scene notes

**Character:** a small white robot (she) with a round white head, glowing blue smile-shaped eyes and large round headphones, wearing a green knit sweater with a white leaf motif. Segmented white and grey limbs.

**Room:** a cozy, plant-filled apartment in a cutaway diorama, warm sunset light, wooden floor. Hanging plants, shelves of plants and books, framed leaf prints, a glass terrarium dome, a cat-shaped planter.

**Entrance:** a wooden front door on the right-centre wall with a black handle and lock. A coat hook rack to its right holds a green jacket and a leaf-print tote bag. A leaf-pattern doormat lies in front of it.

**Switch:** a small light switch plate on the wall to the left of the door (beside the wooden shelving unit).

**Lights:** a glowing mushroom lamp on the upper shelf, a leaf-shaped glowing lamp on the small bookshelf at the far right, warm sunset light from the window at the far left (a city skyline outside).

**Route:** from the door, left across the wooden floor, past the cabinet and shelving unit, onto the green rug, to the chair.

**Chair and workstation:** green office chair on the green rug, facing left. A wooden desk at the far left with a monitor, keyboard, mug and a cup of pencils.

**Free floor:** a long strip of wooden floor between the green rug and the door (the right half of the room). The floor is shallow, so walking toward the camera is not an option.

**Props:** many plants, a large monstera in a woven basket at the right, a leafy plant in a white pot at the front left beside the desk, a trailing vine in front of the desk, a cat-shaped planter, a pencil cup, a mug.

## Attention animation: `water-plants` (chosen by the user)

The user's idea: she waters her plants while she waits for their attention. It suits the room, which is all plants, and it reads as "waiting" through pantomime.

Beats, designed to meet the contract in `references/attention-variants.md`:
- **In (5s):** she stops typing, stands from the chair, picks up a small watering can from the floor beside the large potted plant at the front left (it is fetched from beside the pot, not from nowhere), steps to the plant and holds the can poised just above its leaves, spout pointing at it. Steady, with slow breathing, a blink and a slight head shift.
- **Loop (4s):** she tilts the can forward and pours a thin stream of water onto the leaves for about two seconds, then tips it back upright to the poised position.
- **Out (5s):** she lowers the can, sets it on the floor beside the pot, walks back to the chair, sits and puts her hands on the keyboard.

Risks: the can may appear without being picked up (say where it is, name the action); the water stream is a moving effect and must start and end with no stream; the position of the can relative to the plant must match at both ends of the loop.

## Notes

- The window shows a bright city in the seated frame, so the room stays lit for the entrance and exit (see the decision below).

## Entrance and exit decision (user feedback)

The first entrance started dark and the lights (and window) came up when she flipped the switch, which made it look like the switch turned on the sun. The user wants the room to stay lit as in the image. So: the room is lit and empty at the start, she walks in, closes the door and sits. The exit mirrors it: she walks out and the room stays lit. The dusk take is kept in `rejected/`.

## Adaptation after the first two attention-in takes

Both takes ended with the can tilted over the plant and a thin stream of water falling, even when the prompt said the can stays level (second take: steadiness 0.987, so the pose itself is steady). The model wants to pour. Rather than keep fighting it, the hold pose is now "pouring steadily": she stands beside the pot with the can tilted and a thin stream falling on the leaves, with only breathing, blinks and a slight head movement. The loop keeps her pouring (the can sways a little and returns to the same tilt, the stream never stops), so the seam frame has water in it at both ends. The out clip stops the pour, levels the can, lowers it, sets it by the basket and walks back to the chair. Attempts used on needs-you_in: 2 takes (the first is in rejected/).

## Change (2026-11-22, user): watering becomes the IDLE animation
The `water-plants` clips are now `idle_in`, `idle_loop`, `idle_out` (pose `idle`, keyframe `k_idle.png`); jobs.jsonl was renamed to match, so those takes count under the idle names. "Needs you" needs something that addresses the user directly.

## Needs-you animation: `bow` (user's idea, PENDING generation)
- **In (~5s):** she stops typing, stands from the chair, steps onto the open floor/rug beside it, turns to face the camera and stands upright with her hands clasped in front of her. Holds steadily: slow breathing, a blink, a slight head shift. Hands stay clasped.
- **Loop (~4s):** a slow respectful bow from the waist (about 30 degrees), a short pause, then back upright; hands stay clasped; returns exactly to the hold pose.
- **Out (~5s):** unclasps her hands, turns, walks back to the chair, sits and puts her hands on the keyboard. Risks: standing and clasping hands may be misread by the model; the floor is shallow so she stays on the left-right line near the chair.
