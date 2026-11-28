# Apartment clip prompts (MiniMax H3)

Six clips per apartment. Every loop starts and ends on the same working keyframe,
so any loop can cut to any other at a loop boundary.

## Poses (the seams)

| Pose | Keyframe file | Description |
|------|---------------|-------------|
| `dark` | `keyframes/k_dark.png` | Empty apartment, lights off, door closed, only the monitor standby LED and faint moon-lamp glow |
| `working` | `keyframes/k_working.png` | Lights on, robot seated at the desk, hands resting on the keyboard, monitor on, head upright |

Use ONE `k_working.png` as both the first and last frame of every loop. Identical
pixels at the seam is what makes the cuts invisible. Generate the keyframes first
with an image model, using the reference image for style and the robot's design.

## Clip list

| Clip | From | To | Length | Plays |
|------|------|----|--------|-------|
| `away_loop` | dark | dark | 6s (or just use the still) | between turns |
| `working_in` | dark | working | 8s | prompt submitted |
| `working_loop` | working | working | 6s | working |
| `think_loop` | working | working | 6s | thinking |
| `needs-you_loop` | working | working | 6s | needs you |
| `working_out` | working | dark | 8s | Stop |

Check MiniMax's current docs for supported durations and aspect ratios. The
reference image is about 2.3:1; if that is not offered, generate 16:9 and crop,
or design the keyframes at 16:9 from the start.

## Prompt rules (from MiniMax's own H3 guide)

- Two-frame mode (first and last image) wants a SINGLE shot. Don't add cuts.
- Describe the motion path between the frames, not two static descriptions. Don't
  re-describe what the images already show.
- Every detail must be visible or audible. No mood words like "cozy" or "tense"
  for actions; say what moves.
- Style comes from the reference images; name it once.
- Camera language is plain English: "Static Shot", "pushes in with small
  amplitude at slow speed". Ours is always Static Shot.
- The prompt's first line is an alignment instruction, then a blank line, then
  the three fields: `integrated_multimodal_description`, `overall_soundscape`,
  `non_diegetic_music`.
- The guide says nothing about loops or first frame == last frame. That is what
  we are doing, so test one clip before generating the rest.

The alignment line below is reconstructed from the guide. Copy the exact wording
from the source before use:
https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/docs/VIDEO_PROMPT_WRITING_GUIDE_base_en.md

## Per-apartment variables

Fill these in per apartment and paste into the templates:

- `{{ROOM}}`: the apartment's visible details (door, furniture, plants, lamps)
- `{{ROBOT}}`: the robot's look (white shell, round head, glowing blue eyes, antenna, headphones)

Keep everything except the robot completely still in every loop. Ambient motion
(lava lamp, flickering lights) will not match at the loop seam.

---

## working_loop (working to working, 6.00s)

```
How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot 1) aligns with the 6.00-second mark of the target video.

integrated_multimodal_description: Stylized 3D CG miniature diorama, fixed front-on cutaway view of a warmly lit apartment room, matching the reference pictures. [Shot 1] Static Shot. {{ROBOT}} sits at the desk. Within the first second it starts typing, fingers alternating across the keyboard, head tilted slightly toward the monitor, antenna bobbing gently. Typing continues steadily, shoulders making small shifts, and the code on the monitor scrolls slowly upward. In the final second the fingers slow and stop, the hands settle flat on the keyboard and the head returns upright, matching Picture 2. Everything else in {{ROOM}} stays perfectly still.

overall_soundscape: Soft, steady keyboard clicks, a faint electronic hum and quiet room tone.

non_diegetic_music: N/A
```

## think_loop (working to working, 6.00s)

```
How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot 1) aligns with the 6.00-second mark of the target video.

integrated_multimodal_description: Stylized 3D CG miniature diorama, fixed front-on cutaway view of a warmly lit apartment room, matching the reference pictures. [Shot 1] Static Shot. {{ROBOT}} lifts its hands from the keyboard. Its right hand rises and rests its chin, the head tilts back and up as the glowing eyes look toward the ceiling, and it blinks slowly once. The left index finger taps the desk twice and the antenna tilts to one side. After a pause, the eyes drop back to the monitor, the hand lowers, the head returns upright and both hands settle onto the keyboard, matching Picture 2. Everything else in {{ROOM}} stays perfectly still.

overall_soundscape: Two soft taps on the desk and quiet room tone.

non_diegetic_music: N/A
```

## needs-you_loop (working to working, 6.00s)

```
How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot 1) aligns with the 6.00-second mark of the target video.

integrated_multimodal_description: Stylized 3D CG miniature diorama, fixed front-on cutaway view of a warmly lit apartment room, matching the reference pictures. [Shot 1] Static Shot. {{ROBOT}} stops typing and swivels its chair toward the camera until it faces the viewer. It raises its right arm high and waves side to side three times, quickly, with the eyes wide and fixed on the camera. It lowers the arm, swivels the chair back to the desk, and rests the hands on the keyboard, matching Picture 2. Everything else in {{ROOM}} stays perfectly still.

overall_soundscape: A soft squeak of the chair swivelling twice and quiet room tone.

non_diegetic_music: N/A
```

The red "!" should be an HTML overlay, not baked into the video, so it can pulse
for as long as the agent waits.

## working_in (dark to working, 8.00s)

First frame: `k_dark.png`. Last frame: `k_working.png`.

```
How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot 1) aligns with the 8.00-second mark of the target video.

integrated_multimodal_description: Stylized 3D CG miniature diorama, fixed front-on cutaway view of an apartment room, matching the reference pictures. [Shot 1] Static Shot. The room is dark. The front door swings inward, and warm hallway light spills across the floor as {{ROBOT}} steps in as a dark silhouette and pushes the door shut. The robot reaches to the switch on the wall beside the door and flips it. The lamps, moon lamp, wall panels and shelf lights fade up one after another until the room is warmly lit. The robot walks across the rug past the beanbag to the desk, turns, sits in the chair, and places its hands on the keyboard as the monitor lights up, matching Picture 2.

overall_soundscape: A door handle clicking, the door opening and closing, a light switch clack, soft footsteps on wood flooring, a chair creaking and the monitor chiming on.

non_diegetic_music: N/A
```

If the model struggles with the lighting change and the walk in one shot, split it
into `working_in_a` (dark to robot at the switch) and `working_in_b` (lights on
to working) with an extra mid keyframe.

## working_out (working to dark, 8.00s)

First frame: `k_working.png`. Last frame: `k_dark.png`.

```
How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot 1) aligns with the 8.00-second mark of the target video.

integrated_multimodal_description: Stylized 3D CG miniature diorama, fixed front-on cutaway view of an apartment room, matching the reference pictures. [Shot 1] Static Shot. {{ROBOT}} makes a small fist pump at the desk, then stands, pushes the chair in, and the monitor goes dark. It walks across the rug to the door, pausing at the wall switch to flip it, and the room's lights fade out one after another. It opens the door, hallway light spills in around its silhouette, it steps out and the door closes, leaving the room dark, matching Picture 2.

overall_soundscape: A small servo whirr, a chair rolling in, a light switch clack, soft footsteps, a door opening and closing.

non_diegetic_music: N/A
```

## away_loop (dark to dark, 6.00s)

A still image of `k_dark.png` works and costs nothing. If you want motion:

```
How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot 1) aligns with the 6.00-second mark of the target video.

integrated_multimodal_description: Stylized 3D CG miniature diorama, fixed front-on cutaway view of a dark apartment room, matching the reference pictures. [Shot 1] Static Shot. The room is empty and dark. The only motion is the small standby light on the monitor, which pulses once slowly and returns to its starting brightness. Nothing else moves.

overall_soundscape: Very quiet room tone and a faint electronic hum.

non_diegetic_music: N/A
```

## Naming

```
apartment-assets/
  building.json                  floor order, top to bottom
  loft/
    manifest.json
    keyframes/k_dark.png  k_working.png
    away_loop.mp4  working_in.mp4  working_loop.mp4
    think_loop.mp4  needs-you_loop.mp4  working_out.mp4
```

- Apartment id is a stable slug (`loft`), not a floor number. Floors live in
  `building.json`, so rearranging the tower doesn't rename files.
- Clip names are identical in every apartment, so the player is data-driven.
- `*_loop` repeats; `*_in` and `*_out` play once. `k_*` are keyframe stills.
- If you regenerate, add `_v2` to the new file and switch the manifest over.

`manifest.json`:

```json
{
  "id": "loft",
  "poses": { "dark": "keyframes/k_dark.png", "working": "keyframes/k_working.png" },
  "clips": {
    "away_loop":     { "from": "dark",   "to": "dark",   "loop": true,  "secs": 6 },
    "working_in":    { "from": "dark",   "to": "working", "loop": false, "secs": 8 },
    "working_loop":      { "from": "working", "to": "working", "loop": true,  "secs": 6 },
    "think_loop":     { "from": "working", "to": "working", "loop": true,  "secs": 6 },
    "needs-you_loop": { "from": "working", "to": "working", "loop": true,  "secs": 6 },
    "working_out":    { "from": "working", "to": "dark",   "loop": false, "secs": 8 }
  }
}
```
