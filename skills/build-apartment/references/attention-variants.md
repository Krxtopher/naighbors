# Designing the "I need you" animation

The needs-you state is the one the user must read from across the building. **Each apartment gets an
animation designed for its own setting.** There is no fixed menu: a plant room waters its plants, a
workshop might tap a tool, a library might shelve and reshelve a book. The examples at the end are
inspiration and fallbacks, not a list to pick from.

## The contract every animation must honor
- `-in` starts from `k_working` and ends on a **hold pose** that is steady with small signs of life
  (breathing, a blink, a tiny shift). The repeating action is **not** started in the in-clip.
- `needs-you_loop` starts and ends on the same hold-pose frame and repeats **one evenly paced action**,
  under 6 seconds, returning exactly to the starting pose.
- `-out` returns to the working pose (or whatever `k_working` shows).
- Pantomime only. No overlays or captions. In-world props are fine. Everything except the character stays still.
- Hold wording: `holds this pose steadily, with slow breathing, a blink, and a slight head shift`. The body part
  that moves in the loop stays still in the hold.
- Walking is fine when the floor allows it. Floor depth in a cutaway is often shallow, so prefer movement
  along the room (left-right), not toward the camera.

## Design process
1. Study `scene.md`: props, plants, books, tools, pets, windows, the character's outfit. Ask what this
   person does in this room when they're occupied and waiting.
2. Write three candidate animations, each as: in beats, hold pose, loop action (period), out beats, and
   the props it needs.
3. Reject candidates that need props the room can't plausibly supply. A small prop the character can
   fetch from beside the furniture (a watering can, a book) is fine; describe where she gets it so it
   doesn't appear from nowhere. Reject loops that can't repeat evenly (changing water levels, accumulating mess).
4. Check the loop closes: the loop action must start and end in the same pose with nothing permanently
   changed in the room. Pouring water, turning pages and tapping all close; filling a cup does not.
5. Pick the one that most clearly says "I'm waiting for you" without words. Prefer one that's charming to
   watch for a long time, because a long wait loops it many times.
6. Record all three candidates, the pick and the reason in `scene.md`. Put a short slug in
   `attentionVariant` and one sentence in `attentionSummary` in the manifest.

## Prompt hints
- The prop goes in the in-clip: say where it comes from and that she picks it up, then holds it poised.
- Keep the hold pose's action poised, not started: the can is held just above the plant, the book is open in hand, the tool is raised.
- Make the loop action's tempo explicit and even: "pours for two seconds, then tips the can back upright".
- A second, simpler retry for a failed loop: shrink the motion (smaller arc, fewer repeats).

## Fallback and inspiration
- **`wave` (fallback; used by the loft):** in = swivel to face the camera, head tilt, one arm raised, palm open, hold. Loop = four even waves
  returning to the raised hand. Out = lower the hand, swivel back, hands on the keyboard.
- Other ideas that have worked on paper: pacing with head bowed, jumping up and down beside the chair, holding a hand-made sign,
  knocking on the glass at the front of the diorama, flicking a desk lamp on and off, beckoning "come here" at the front of the room.
  Walking toward the camera needs deep floor; signs may garble lettering; lamp flicker hurts loop seams.
