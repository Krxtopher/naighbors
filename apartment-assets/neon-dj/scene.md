# neon-dj: scene notes

**Character:** a small white robot (she) with a round white head, glowing cyan smile-shaped eyes and big headphones with cyan rings, a small equalizer-bars chest panel. Segmented white and grey limbs.

**Room:** a dark neon DJ den in a cutaway diorama, purple and blue LED strip along the ceiling, dark wooden floor. Disco ball hanging at centre, DJ/headphone/vinyl/equalizer posters, "GOOD VIBES ONLY" neon sign, shelves of records, plants, a lava lamp, a warm table lamp, a dark sofa with a vinyl cushion on the left.

**Entrance:** a dark wooden door right of centre with a silver lever handle, an intercom beside it, a coat hanging on a hook rack to the right. A round black rug with a vinyl record in the middle lies in front of it.

**Switch:** none visible. Lighting is neon/LED, always on.

**Lights:** ceiling LED strip, disco ball, speaker rings (cyan), turntable rings, laptop logo, glowing headphone sign on the desk front, lava lamp (pink/orange), warm table lamp at right.

**Route:** from the door, left across the dark floor past the rug, to the DJ desk, behind it (the character stands/sits behind the desk at the centre).

**Chair and workstation:** the character sits behind a wide DJ desk with two turntables, a mixer, a laptop on a stand and two studio monitors with cyan rings. Hands on the turntable/mixer.

**Free floor:** the strip right of the desk, from the desk to the door (about 25% of the width). Shallow, so walk left-right.

**Time of day:** night.

## Attention animation candidates
1. `scratch-drop` : she raises one arm, points/beckons, then does a big DJ record scratch. Loop = one scratch motion.
2. `headphone-pump` : she pulls one headphone cup off one ear, looks at the camera and pumps a fist; loop = even fist pumps.
3. `dance-wave` : she steps back from the desk and does an even side-to-side dance step with both arms up, glancing at the camera.

Pick pending user approval (recommended 2: `headphone-pump`, stays behind the desk, a clean periodic loop, clearly says "listen/look at me").

## APPROVED PLAN (user)
- The character STANDS behind the DJ desk (not seated). `k_working` is the standing DJ pose.
- Entrance/exit: room stays lit (neon is always on). She walks in through the door, closes it, goes behind the desk and starts grooving; exit mirrors it.
- `working_loop`: grooving while DJing (head bob, shoulder sway, hands working decks).
- Attention: `scratch-drop`. In = looks to camera, left hand flat on the left turntable record, poised (not scratching). Loop = two even scratches, returns to hold pose. Out = lifts hand, back to decks.

## IDLE animation: `robot-dance` (user's idea, PENDING approval/generation)
Pose `idle` (keyframe `k_idle.png` = last frame of `idle_in`). She leaves the decks and does "the robot" dance in the open floor right of the desk.
- **In (~5s):** she steps out from behind the desk, walks right (left-right line only; the floor is shallow) to the open strip between desk and door, turns to face the camera and stops in a stiff upright pose, arms at her sides, head level. Holds steadily: slow breathing, a blink, a slight head shift. Neon stays the same.
- **Loop (~4s):** the robot dance: angular, stop-motion-like moves, arms bending at sharp right angles one after the other, head snapping side to side, returning exactly to the hold pose.
- **Out (~5s):** drops the dance, walks back left behind the desk and resumes DJing (ends on `k_working`).

## Attention animation CHANGE (2026-11-22, user): `smoke-spark` replaces `scratch-drop`
The scratch-drop takes are archived in `rejected/*_scratchdrop.*`. New idea: her equipment misbehaves and she's surprised.
- **In (~5s):** she DJs, then a small puff of smoke rises from the mixer; she startles, lifts her hands off the decks and turns to look at the camera, hands raised a little, a thin wisp of smoke still rising. Holds steadily with blinks and slow breathing.
- **Loop (~4s):** a few small sparks pop intermittently from the mixer (never a fire), she flinches slightly each time and blinks at the viewer, then settles back to the hold pose.
- **Out (~5s):** the sparks stop, she waves the last wisp away, puts her hands back on the decks and resumes DJing (ends on `k_working`).
Smoke and sparks are in-world effects, not overlays.
- (2026-11-22) `needs-you_out` is the fire-extinguisher take: she fetches a small red extinguisher, sprays the mixer, stows it and returns to DJing. The wave-away version is kept in `rejected/needs-you_out_wave_backup.mp4`; the first extinguisher take in `rejected/needs-you_out_extinguisher_v1.mp4`.
