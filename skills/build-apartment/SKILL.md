---
name: build-apartment
description: Build a complete apartment for NAIghbors (starting image, keyframes, seven clips, head crop, banner colours, manifest), using GPT-Image-2.6 Flare and MiniMax H3 through a provider adapter (fal by default, or the local Image Studio). Proposes the creative plan for approval first, then generates clip by clip, with the user reviewing each clip before the next. Use when the user asks for a new apartment, floor or room for NAIghbors, with a starting image or just an idea (it drafts the image prompt and can generate the image).
---

# Build an apartment for NAIghbors

You turn one starting image into a full set of clips that the building UI plays for one agent.

**Propose first, then generate.** Before any paid job, show the user your creative plan (step 3) and get
their approval or guidance. After they approve, the request **authorizes up to 16 paid generation jobs**
(about 9 are normally needed; failed and retried jobs count). Use a different cap if the user gives one.
Stop and report if the cap is reached.

**The user reviews every clip before the next one.** After a clip passes your QA (step 5), show it to the
user and wait for their answer before you write or submit the next clip's prompt. Their answer decides
whether it's accepted or retried. A retry they ask for is covered by the approved cap and the take limit;
you don't need fresh approval to spend it, but say which take it will be.

Read these before writing the proposal or any prompt:
- `references/h3-prompts.md`: the prompt format that works, with templates.
- `references/attention-variants.md`: the contract and design process for the "I need you" animation.
- `tools/providers/README.md`: the providers, how to pick one, and what each can do. If the user wants a
  service that isn't listed, use the `add-media-provider` skill first.

## The clip set (every apartment has exactly these)

| Clip | From → to | Frames sent | Secs | Mode |
|---|---|---|---|---|
| `working_in` | empty → working | end = `k_working` | 8 | L2VA |
| `working_out` | working → empty | start = `k_working`, end = `k_empty` | 8 | FL2VA |
| `working_loop` | working → working | start = end = `k_working` | 4 | FL2VA |
| `needs-you_in` | working → attention | start = `k_working` | 3–5 | I2VA |
| `needs-you_loop` | attention → attention | start = end = `k_attention` | 4–6 | FL2VA |
| `needs-you_out` | attention → working | start = `k_attention`, end = `k_working` | 3–5 | FL2VA |
| `away_loop` | empty → empty | still of `k_empty`, no job | 4 | ffmpeg |

Durations are the targets. If the provider's minimum is longer (`make_clip.py --check` prints its range;
fal's is 5–15 s), use its minimum for the shorter clips and say so in the plan. Don't shorten a clip to a
target length afterwards: that breaks the loop seams and the matched end poses. (Cutting only its frozen
ends with `cuthold`, step 5, is different and standard.)

**Longer `_in` / `_out` clips are fine when the idea calls for it** (a gag with several beats, like a
tantrum, or a long walk): give the action the seconds it needs, up to about 8 s, and say why in the plan.
Mind two costs: price (roughly linear in seconds) and, for `needs-you_in`, how soon the state reads: the
user should notice within a few seconds, so the first beat must already say "something's up". Keep loops
short (4–6 s): more motion is more to bring back to the same pose.

Naming: `<state>_in`, `<state>_loop`, `<state>_out`, where the state is one of `away`, `idle`, `needs-you`,
`working`. `_in` leads into the state's loop and `_out` leaves it, so `working_in` is the resident walking
in and `working_out` is them leaving. Take suffixes go after (`working_loop_r1.mp4`, `needs-you_in_v2.mp4`).

Keyframes: `k_working` is the user's image. `k_empty` is the **first frame of `working_in`**: the room
before the character arrives. `k_attention` is the **last frame of `needs-you_in`**.
(The loft, the first apartment, calls its empty pose `dark`; the page doesn't care about pose names.)

## Rules that came from the user (do not relax these)

- **No overlays in the video.** No thought bubbles, "!" marks, captions or UI. Indicators are added by
  the page. The video communicates by pantomime only. In-world props (a sign, a watering can) are fine.
- **Music must be absent, sound effects kept.** Always use the H3 structure with
  `non_diegetic_music: N/A` and the effects in `overall_soundscape`. Never rely on "no music" sentences.
- **Hold poses stay alive but calm.** The in-clip must end on a steady pose with small signs of life
  (breathing, blink, tiny head or antenna movement), not frozen and not mid-gesture. The repeated
  action belongs to `needs-you_loop`, never to the in-clip.
- **Thinking is not a state.** Do not make thinking clips.
- **The animations suit the setting.** The attention animation is designed from the room's own props and
  mood. The entrance and exit are too. **Prefer rooms that start dark:** the character walks into a dark,
  empty room and their arrival brings it to life (lights come on, screens wake, a setting-specific effect
  such as a replicator materialising or smart glass clearing); on the way out the room goes dark again.
  Stay lit only when darkness plainly doesn't suit the image (a bright daylight room, always-on neon) and
  say why in the plan.
- Loops use one image as both first and last frame. Keep movement small and periodic.
- Everything outside the character stays still ("Everything else in the room stays still").

## Procedure

Work in `apartment-assets/<slug>/`. Slug: short lowercase word for the room (`loft`, `garden`, `attic`).
Run the Python helpers in `tools/` with the venv's Python: `tools/.venv/bin/python` on macOS and Linux,
`tools/.venv/Scripts/python` on Windows (written `$PY` below). `make_clip.py` and `make_image.py` need only
the standard library, so plain `python3` works for them.

### 0. Preflight
1. `python3 tools/make_clip.py --check` must end with the provider reporting ready. The provider is
   `$NAIGHBORS_PROVIDER`, else `fal`; pass `--provider` to override. If it says a key is missing, give the user
   its instructions (never ask for the key in chat). For Image Studio, if it can't connect, ask the user to
   start Image Studio (Runpod) and stop; never start it yourself. Note the clip length range it prints.
2. `tools/.venv` must exist with `imageio_ffmpeg`. If not: `python3 -m venv tools/.venv` then
   `$PY -m pip install imageio-ffmpeg` (tell the user you did).
3. `python3 tools/make_clip.py --status apartment-assets/<slug>` shows jobs used so far (none for a new apartment).

### 1a. No starting image yet? Draft the prompt
If the user wants a new apartment but has no image, you can't make one. Write the starting-image
prompt for them instead, then stop and wait for the image. Follow the pattern in `docs/apartments.md`, section
"Prompting the starting image":
- Keep the first three sentences exactly: `Cozy 3D. A cross section of an apartment interior, single room.
  Straight camera framing.`
- Write one short theme sentence from the user's idea (decor, mood, lighting). Keep it short; don't list
  props, the image model fills those in.
- Add the character sentence with a named workstation (and where it sits, if it matters), the pronoun the
  user chose (ask only if they haven't said; otherwise leave it neutral), and the door sentence.
- **Prefer the empty-room template.** Add the header line `Input: assets/blank_room.png` to the prompt file:
  the template keeps the perspective and the frame consistent. Write the prompt as the room description only;
  `make_image.py` adds "Replace this empty room with:" itself. It needs a provider that takes an input image
  (`openai`: pass `--provider openai`). With one that can't (`fal`, today), the tool sends the description
  alone and prints a NOTE; tell the user before that paid job, since framing will vary more. A dry run shows
  which path a job will take.
- Offer two or three theme variants if the idea is loose, and give the settings the other apartments used:
  GPT-Image-2.6 Flare (`gpt-image-2.6-flare`), 1520x656, quality `xhigh`, complexity `medium`.
- Once the user approves a prompt, save it as `apartment-assets/<slug>/starting-image-prompt.txt` in the same
  format as the loft's (`make_image.py` reads the Size, Quality and Complexity lines from it).
- Then offer to generate it. Each image is a paid job, so ask first and say the price if the provider
  publishes one (`make_image.py --dry-run --apartment apartment-assets/<slug>` shows the request and estimate).
  On a yes: `python3 tools/make_image.py --apartment apartment-assets/<slug>`, run in the background. It saves
  `seeds/seed_<n>.png` and refuses past `max_images_per_apartment` (6). **View each image** against the checks
  in step 1.2, show it to the user, and let them pick or ask for another. A failing image is fixed by a prompt
  change, not by retrying the same prompt. The picked one becomes the starting image for step 1.
- If the user would rather make the image themselves, wait for it.

### 1. Intake the starting image
1. Copy it to `apartment-assets/<slug>/keyframes/k_working.<ext>` (PNG/JPEG/WebP, at most 3.5 MB; shrink with ffmpeg if larger).
2. **View it.** It must show: the whole room in a fixed cutaway view, the character **seated at a
   workstation** with hands on the keyboard or desk, and a way into the room (door, hatch, curtain,
   anything the character can plausibly come through) plus some floor to walk on. If it doesn't, stop
   and tell the user exactly what is missing. You cannot edit images.
3. Write `apartment-assets/<slug>/scene.md`: the character (look, name, pronoun if the user gave one), the
   entrance, the light sources and whether there is a switch, the route from entrance to the chair,
   the chair and workstation, free floor, notable props, and the time of day the image suggests.
   Every prompt is written from these notes. Do not copy another apartment's details.
4. Add a **"Beyond the entrance"** sentence: one fixed description of what shows through the open entrance,
   used word for word in every clip where it opens (`{{BEYOND}}` in the templates). Left to itself, the model
   shows something different on the way in and on the way out. Keep it plain and featureless (a bare, softly
   lit hallway wall) so it's easy to reproduce. If `working_in` already showed something plain, describe that
   and use it from then on.

### 1b. Head crop and banner colour (free, no video jobs)
The floor selector shows a **square crop of the character's head**, and the status banner uses a
**two-colour gradient** chosen to suit the room. Both are made here from `k_working` and stored in the manifest.
Off-the-shelf face detectors don't work on these stylised characters, so you pick the crop by eye and verify it.
1. **Head crop.** View `k_working` and estimate the head's box in source pixels (include antennae, ears,
   headphones and hair; leave a little margin; the head should fill roughly 60 to 80% of the square).
   Choose a square `x y size`, then run
   `clip_tools.py head apartment-assets/<slug>/keyframes/k_working.<ext> apartment-assets/<slug>/keyframes/head.png x y size`
   (output is 256x256). **View `head.png`.** If any part of the head is clipped, or it is badly off-centre,
   adjust and redo. Two or three tries is normal. Needs Pillow in `tools/.venv`
   (`$PY -m pip install pillow`; tell the user if you install it).
2. **Banner colours.** Run `clip_tools.py palette <k_working>` to see the room's dominant colours, then pick `hi`
   (top of the gradient, lighter) and `lo` (bottom, darker) that **complement** the room rather than copy
   it: a warm orange room suits a cool indigo, a purple neon room a bright violet, a green room a muted sage.
   Avoid orange-red and amber, which the page reserves for "needs you". Check legibility of the banner's
   cream text with `clip_tools.py banner <hi> <lo>`; it must print `OK` (lo contrast >= 4.5, hi >= 2.0).
3. Note both in `scene.md` (crop box, colours, one line on why). They go in the manifest in step 7.

### 2. Design the three setting-specific animations
- **Entrance:** default to a dark start: how does the character come in, and what wakes the room (a switch,
  a motion sensor, a voice, the screen)? Add arrival effects drawn from the room's own tech or props.
  Start lit (she just walks in, perhaps hangs a jacket, drops a bag) only when the image argues against
  darkness, such as a bright daylight window or always-on neon, and justify it in the plan.
- **Attention ("needs you"):** follow `references/attention-variants.md`. Three ideas from the room's
  props, a pick, and the beats (in / hold / loop / out). If the user already named an idea, use it.
- **Exit:** mirror the entrance: the lights and effects shut down and the room goes dark as they leave
  (or, for a room that starts lit, they just walk out and leave it lit).
- Optional small flourishes (a gesture, a prop) are welcome, as long as they don't break the contract
  or the clip's ending pose.
Write all of it into `scene.md`.

### 3. Propose and get approval (no paid jobs before this)
Show the user a short plan in the chat and **wait for their answer**:
- the room and character as you read them (and anything in the image you're unsure about),
- the entrance idea and whether the room starts dark or lit, and why,
- the attention animation: your three ideas, your pick and why, with the in / hold / loop / out beats,
- the exit idea, and any flourishes,
- the head crop (show `head.png`) and the banner colours with a line on why they suit the room,
- the clip list with durations, the job estimate and the cap.
Ask for approval or guidance, fold their changes into `scene.md`, then continue. Skip this only if
the user already approved a plan for this apartment in this conversation or said to proceed without one.

### 4. Generate, in this order
For each clip: write the prompt to `apartment-assets/<slug>/prompts/<clip>.txt` (adapted from the templates and
scene notes), then run it in the background and wait for the completion notice (never poll or sleep):

```
python3 tools/make_clip.py --start <img> --end <img> --duration N --out apartment-assets/<slug>/<clip>.mp4 --prompt-file apartment-assets/<slug>/prompts/<clip>.txt
```
Omit `--start` or `--end` where the table says. Never submit two jobs at once.
Then QA the result (below). If it fails your QA, retry it (step 6). If it passes, **show it to the user for
review** and stop until they answer: give the clip's path, the contact sheet, and the scores (including how
many frozen frames `cuthold` cut and the `join` results), plus anything you're unsure about. Put it in the
clip preview (`/clip-preview?room=<slug>`, with a draft manifest of the clips made so far) so they can watch
it in sequence. On their OK, go on to the next clip; on their notes, write a fix and retry it.

Order: `working_in` → extract `k_empty` (first frame of the uncut take; view it: the room without the
character, the entrance closed) → `working_out` → `working_loop` → `needs-you_in` → extract `k_attention`
(last frame of the uncut take) → `needs-you_loop` → `needs-you_out` → `idle_in` → extract `k_idle` (last frame
of the uncut take) → `idle_loop` → `idle_out` → `away_loop` (`clip_tools.py still k_empty.png away_loop.mp4 4`).
Every clip gets the frozen-end cut (step 5) before the user sees it.

Extract frames with `clip_tools.py first|last`. Keep the extracted PNGs in `keyframes/`.

### 5. QA every clip (look at it, don't just trust the numbers)
- `clip_tools.py contact <clip> <sheet.png> 6`, then **view the sheet**. Confirm the story beats happened
  (entrance opens, lighting change if planned, character walks and sits, the attention action, the exit).
  Confirm no overlays, text artifacts or extra characters, and that the room didn't change.
- **Frame rate, every clip:** `clip_tools.py fluid <clip>` must print `OK` (held-frame share ≤ 0.15). The video
  model sometimes emits each frame twice, so a 24 fps file carries 12 fps of motion and looks like stop-motion
  (it hit the loft's `idle_in/out`: 0.45 and 0.39, vs 0.01–0.10 for good clips). Slow, low-amplitude
  motion (sleeping, breathing) is where it shows most. This is a free fix, not a retry: run
  `clip_tools.py smooth <clip>` (drops the held frames, motion-interpolates back to 24 fps, keeps the audio),
  re-run `fluid` (should be ~0.04), view a contact sheet or zoomed mid-motion frames for ghosting, and re-check
  `seam` for loops. Keep the raw take in `rejected/<clip>_stopmotion.mp4`. Do this before the pose and seam checks below.
- Loops: `clip_tools.py seam <clip>` must be **≥ 0.95**. Also listen for silence at either end (the model
  sometimes leaves a fraction of a second of dead air there, which a loop plays as a gap).
  `clip_tools.py loopfade` (trim, then crossfade the seam) is the last resort: offer it only if `cuthold`
  (below) leaves a problem, and apply it only if the user wants it.
- **Cut the frozen ends of every clip (standard, all clips except the `away_loop` still).** The model eases
  into its first frame and holds its last, often over silence, which shows as a freeze at every transition
  and loop seam. Extract any keyframe you need from the clip first (`k_empty`, `k_attention`), then move the
  take to `rejected/<clip>_uncut.mp4` and run
  `clip_tools.py cuthold rejected/<clip>_uncut.mp4 <clip>.mp4`. It's a straight cut, picture and sound, with
  no fade (it reports how many frames it cut from each end; run it without the output path to only look).
  Then check each join with the clips it meets, e.g. `clip_tools.py join working_in.mp4 working_loop.mp4`:
  `OK` means the step reads as motion. The building crossfades 0.15 s between clips but not at a loop's
  own seam, so the loop seam matters most. Don't drop an end frame just because it jumps: it's usually
  the reference image, and it matches the neighbouring clip best.
- Clips that must end on a pose: `clip_tools.py ssim <last_frame.png> <target.png>` ≥ **0.88**
  (against `k_empty` for `working_out`; against `working_loop`'s first frame for `needs-you_out`).
  Compare video frames to video frames: the original image scores ~0.93 against video frames even when correct.
- `needs-you_in`: view the last frame; the pose must be the planned hold pose. Run `settle`;
  below ~0.96 means it keeps moving, which is fine only if it's small life, not a half-finished action.
- `working_in`: `k_empty` must be the room without the character, entrance closed, in the planned lighting.
- **Then the user's review.** Passing these checks only means the clip is worth their time. You can't
  judge motion quality or hear the audio, so the user's review is what accepts a clip.

### 6. Retries and the take limit
**Never more than 3 takes of any one clip** (the first try plus 2 retries). This is enforced in code:
`tools/make_clip.py` reads `tools/clip_limits.json` (`max_takes_per_clip: 3`, `max_jobs_per_apartment: 16`)
and refuses to submit a job past either limit, printing `LIMIT REACHED`. It counts every submitted job from
the moment it's submitted, including killed ones and ones you moved to `rejected/`; only jobs the provider
reports as not billed (e.g. no GPU capacity) are free. Clip names must be the real ones (optionally with a
`_r1`-style suffix); anything else is refused. `python3 tools/make_clip.py --status apartment-assets/<slug>`
shows usage and the estimated spend.

- **Always run jobs through `make_clip.py` / `make_image.py`.** Never call a provider's API directly (curl,
  your own script, importing an adapter) and never rename an output to dodge the count. A project hook
  (`tools/guard_video_api.py`, registered in `.claude/settings.json`) blocks any Bash or PowerShell command
  that mentions a provider's API or imports an adapter, and any command that would print an API key. If it
  blocks you, that is the guard working: don't edit the hook or the settings to get around it.
- **Never edit `clip_limits.json`** or the limit code yourself. Only the user may raise a limit, in words.
- Each retry uses a **new seed and a prompt fix aimed at the observed problem** (e.g. state the missed beat
  more explicitly, shorten the motion). Reusing a seed is only for comparing a prompt change. Check
  `--status` before retrying so you know how many takes are left.
- When a clip hits the limit, **stop that clip**: if it's the attention animation, fall back to `wave` (its own
  clips get fresh counts under the same names, so tell the user you're doing so; if the limit blocks it, stop).
  For any other clip, stop and report which clip is stuck, the three takes' problems and what you'd try next.
  Let the user decide; don't pick the least-bad take silently.
- On a capacity failure wait several minutes, try at most twice, then stop and report.
- Move rejected takes to `apartment-assets/<slug>/rejected/` with a suffix (`working_loop_r1.mp4`); keep the final set clean.

### 7. Register and verify
1. Write `apartment-assets/<slug>/manifest.json` from the template in `references/h3-prompts.md`, including
   `"attentionVariant"` (a short slug like `water-plants`) and `"attentionSummary"` (one sentence), `"head": "keyframes/head.png"` and `"banner": { "hi": "#…", "lo": "#…" }` from step 1b.
2. Add `<slug>` to `apartment-assets/building.json` (keep existing entries).
3. Open `http://127.0.0.1:4747/clip-preview?room=<slug>` in the browser pane (the user starts
   `node server.js`; if it's down, say so). Use the state buttons to run working, then needs-you,
   then away, watching the status line and log. All routes must complete with no console errors.

### 8. Report
Reply with: the room and character, what you built and why, a table of clips (seed, seam or
match score, retries), jobs used out of the cap, the estimated spend from `--status`, anything rejected,
and what **you can't judge**: how
the motion looks, and whether any music slipped into the audio. Ask the user to watch and listen,
and offer to redo any clip. Do not claim a clip is good beyond what you verified.
