# H3 prompt format and templates

Source: https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/docs/VIDEO_PROMPT_WRITING_GUIDE_base_en.md
The API's `prompt` field is a plain string, but H3 is trained on this structure. Plain prose and
"no music" sentences still produced music; this structure did not.

## Structure

Line 1 is the alignment instruction, then one blank line, then three fields:

```
<alignment line>

integrated_multimodal_description: [Shot 1] ...

overall_soundscape: ...

non_diegetic_music: N/A
```

Alignment lines (S.SS is the clip length with two decimals, matching `--duration`):

- **I2VA** (start frame only):
  `For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.`
- **FL2VA** (start and end frame):
  `How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot 1) aligns with the S.SS-second mark of the target video.`
- **L2VA** (end frame only):
  `How the reference pictures align with the target video — <Picture 1> (from [Shot 1]) aligns with the S.SS-second mark of the target video.`

## Rules

- One shot, `[Shot 1]`. Camera: `a locked front-on view of ..., no camera movement`.
- **Frame rate (being tested):** right after the camera phrase add `rendered as smooth, continuous animation at a
  full 24 frames per second, every frame advancing the motion, with no stop-motion, no stutter and no held or
  repeated frames.` The provider has no fps setting (fal's H3 takes only prompt, duration, resolution, seed and
  keyframes), and about 1 take in 4 came back stop-motion without it (den: 3 of 11). First use: the den's
  `idle_loop` went from 0.30 held to 0.04 with the same action. One result isn't proof; keep using it and note
  the `fluid` scores in `scene.md`.
- Name the hand that does the action when a prop is already under one hand (`his left hand, the one already on
  the bag`); otherwise the model may reach in with one hand and pull out with the other.
- Style comes from the image; say `3D CG` (or the image's style) once at the start of the shot.
- Describe the **motion path** between frames, never two static descriptions. Every detail visible or audible.
- Say what the end looks like: `settling into the exact seated pose, lighting and composition established by Picture 2`.
- Always end the description with `The character's movements are smooth and unhurried. Everything else in the room stays still.`
- `overall_soundscape`: 1–4 sentences, effects and ambience only (footsteps, door, switch, chair, keyboard, room tone).
- `non_diegetic_music: N/A` always. Never write the word "music" anywhere else.
- Never ask for text, bubbles, icons or captions. A prop with writing on it is allowed only for the `help-sign` variant.
- Use the character's name or "the small white robot" style description from `scene.md`, not a generic word.

## Templates (adapt every noun to `scene.md`)

### Dark or lit entrance
Prefer a dark start; start lit only when the image argues against darkness (bright daylight, always-on neon). The lights can come from a switch, a motion sensor, or the character's arrival itself. Choose per image:
- **Dark start (preferred)** (lamp-lit evening images): `The room starts dark and empty, with {{ENTRANCE}} closed, the only light a faint blue dusk glow.` then the switch beat, then `the lights come on all at once: ...`. Worked well in the garden: the contact sheet showed a dusk-blue room, the door opening, the lights coming on, the walk and the sit.
- **Lit start** (bright daylight images): `The room starts as in Picture 1 but empty, lit as it is, with {{ENTRANCE}} closed.` Drop the switch beat and the lighting change; add a small entrance beat that suits the character (hangs a jacket, sets down a bag, waves hello to a plant). For `working_out`, mirror it: she leaves and the room stays lit.
`{{BEYOND}}` is the "Beyond the entrance" sentence from `scene.md`, word for word, in every clip where the entrance opens, so the view through it matches on the way in and out.
In both cases the first frame of `working_in` becomes `k_empty`, so describe the starting room as it should look when no one is home.

### working_in (L2VA, 8.00)
```
How the reference pictures align with the target video — <Picture 1> (from [Shot 1]) aligns with the 8.00-second mark of the target video.

integrated_multimodal_description: [Shot 1] 3D CG, a locked front-on view of {{ROOM}}, no camera movement. The room starts dark and empty, with {{ENTRANCE}} closed. {{ENTRANCE_OPENS}} {{BEYOND}} {{CHAR}} steps inside, then closes it behind them. {{CHAR}} reaches for {{SWITCH}} and flips it, and the lights come on all at once: {{LIGHTS}} glow warmly. {{CHAR}} walks {{ROUTE}} to {{CHAIR}}, turns, sits down, rests its hands on {{WORKSTATION}} and begins typing as the screen lights up. Toward the end, {{CHAR}} settles into the exact seated pose, lighting and composition established by <Picture 1>. Everything else in the room stays still.

overall_soundscape: {{ENTRANCE}} creaks open and clicks shut, and the light switch clacks once. Soft footsteps cross the floor, the chair creaks as {{CHAR}} sits, and light keyboard clicks begin over quiet room tone.

non_diegetic_music: N/A
```

### working_out (FL2VA, 8.00; start k_working, end k_dark)
```
How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot 1) aligns with the 8.00-second mark of the target video.

integrated_multimodal_description: [Shot 1] 3D CG, a locked front-on view of {{ROOM}}, no camera movement. {{CHAR}} begins in the seated typing pose established by Picture 1. It stops typing, lifts its hands, and stands up from the chair, leaving it {{CHAIR_END}} (match the chair in Picture 2). The screen goes dark. {{CHAR}} walks {{ROUTE_BACK}} to {{ENTRANCE}}, reaches for {{SWITCH}} and flips it, and {{LIGHTS}} go out together, leaving the room dim. {{CHAR}} opens {{ENTRANCE}}. {{BEYOND}} It steps out and closes it behind it. The room is left empty and dark with {{ENTRANCE}} closed, matching the composition established by Picture 2 at the end of the shot. Everything else in the room stays still.

overall_soundscape: The keyboard clicks stop and the chair rolls back as {{CHAR}} stands. Soft footsteps cross the floor, the light switch clacks, {{ENTRANCE}} opens and clicks shut, and the room falls to quiet room tone.

non_diegetic_music: N/A
```

### working_loop (FL2VA, 4.00; start = end = k_working)
```
{{FL2VA line, 4.00}}

integrated_multimodal_description: [Shot 1] 3D CG, a locked front-on view of {{ROOM}}, no camera movement. {{CHAR}} sits at {{WORKSTATION}} in the pose established by Picture 1. It types steadily, fingers alternating across the keys, head tilted slightly toward the screen, while the screen content scrolls slowly. In the final moment the fingers slow and the hands settle flat, in the exact pose, head position and composition established by Picture 2. Everything else in the room stays still.

overall_soundscape: Soft, steady keyboard clicks, a faint electronic hum and quiet room tone.

non_diegetic_music: N/A
```
(`working_loop` was the first clip made, in plain prose, and scored a 0.973 seam. This structured version is untested; check its seam.)

### needs-you_in, needs-you_loop, needs-you_out
Variant-specific: see `attention-variants.md`. Common requirements:
- `-in` (I2VA from `k_working`): ends on the **hold pose**: gesture arrived but not repeating, steady, with "small signs of life" (breathing, a blink, a slight head shift).
- `needs-you_loop` (FL2VA, start = end = `k_attention`): the repeated gesture, evenly paced, ending exactly in the starting pose.
- `-out` (FL2VA, start `k_attention`, end `k_working`): reverse the transition and settle into the working pose.

### Attention soundscape examples
`The keyboard clicks stop and the chair squeaks as it swivels, over quiet room tone.` Keep effects physical and quiet.

## Manifest template (`apartment-assets/<slug>/manifest.json`)

```json
{
  "id": "<slug>",
  "attentionVariant": "<variant id>",
  "attentionSummary": "<one sentence>",
  "head": "keyframes/head.png",
  "banner": { "hi": "<lighter hex>", "lo": "<darker hex>" },
  "poses": { "empty": "keyframes/k_empty.png", "working": "keyframes/k_working.<ext>", "attention": "keyframes/k_attention.png" },
  "clips": {
    "away_loop":          { "file": "away_loop.mp4",          "from": "empty",     "to": "empty",     "loop": true,  "secs": 4 },
    "working_in":         { "file": "working_in.mp4",         "from": "empty",     "to": "working",    "loop": false, "secs": 8 },
    "working_loop":           { "file": "working_loop.mp4",           "from": "working",    "to": "working",    "loop": true,  "secs": 4 },
    "needs-you_in":  { "file": "needs-you_in.mp4",  "from": "working",    "to": "attention", "loop": false, "secs": 3 },
    "needs-you_loop":      { "file": "needs-you_loop.mp4",      "from": "attention", "to": "attention", "loop": true,  "secs": 4 },
    "needs-you_out": { "file": "needs-you_out.mp4", "from": "attention", "to": "working",    "loop": false, "secs": 3 },
    "working_out":         { "file": "working_out.mp4",         "from": "working",    "to": "empty",     "loop": false, "secs": 8 }
  },
  "states": {
    "away":      { "pose": "empty",     "loop": "away_loop" },
    "working":   { "pose": "working",    "loop": "working_loop" },
    "needs-you": { "pose": "attention", "loop": "needs-you_loop" }
  }
}
```
Set each `secs` to the real duration (`clip_tools.py info`). The page needs the clip names, `from`/`to`, `loop` and `states` exactly as above. `head` and `banner` come from SKILL.md step 1b; the floor selector and status banners read them.
