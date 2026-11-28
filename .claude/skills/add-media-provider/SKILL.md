---
name: add-media-provider
description: Add a new image or video generation service (Replicate, OpenRouter, WaveSpeed, MiniMax direct, OpenAI direct, a self-hosted server, ...) to NAIghbors' apartment tools, as an adapter in tools/providers/ that meets the project's requirements. Use when the user wants to generate apartment seed images or clips with a service that has no adapter yet, or asks to switch, add or compare providers.
---

# Add a generation provider

You add one file, `tools/providers/<name>.py`, so that `tools/make_clip.py` and `tools/make_image.py`
can send jobs to a service the user prefers. The tools keep the limits, the job log and the cost
records; the adapter only speaks the service's API. The contract is in `tools/providers/README.md`,
and `tools/providers/fal.py` is the reference implementation. Read both before you start.

**Spending rule.** Every step before step 6 is free. Step 6 spends real money (about $0.50) and
needs the user's yes, in words, first. Don't call the service's paid endpoints any other way:
the guard hook blocks it, and you must not work around the guard.

## The requirements

The apartments were tuned on two models. Look for them first, under the service's own names.

**Video: MiniMax H3**, image-to-video. The service must offer:
1. **Start and end frames together** (first-last-frame). Every loop and most clips need it. Required.
2. **End frame alone** (for `working_in`) and **start frame alone** (for `needs-you_in`). If one is
   missing, say which clip can't be made; the user may use another provider for that clip.
3. **Durations covering 5–8 s.** Clips are 3–8 s. A 5 s minimum is fine (loops and short clips
   become 5 s); a 10 s minimum isn't.
4. **About 0.5 MP output** (480p; the shipped clips are 1088x480). 720p/768p works but costs more.
5. **Prompt rewriting can be turned off.** Prompts use a strict structure
   (`.claude/skills/build-apartment/references/h3-prompts.md`); "prompt enhancement" breaks it.
   If it can't be turned off, say so as a risk.
6. **Generated sound effects** (H3 does this by default). The prompts keep music out.
7. **A seed**: nice to have. Without one, retries can't reproduce a result.
8. **An async job API with cancel**, or a sync call that returns in under ~10 minutes.

**Seed images: GPT-Image-2.6 Flare** (`gpt-image-2.6-flare`): a **custom 1520x656 size**,
**quality `xhigh`** and **complexity `medium`** (the setting may have another name, e.g.
`reasoning_effort`). Aspect-ratio presets only mean cropping, which loses the cutaway framing; treat
that as a gap.

**A different model** (not H3 or Flare) is the user's call. Tell them plainly: the prompt templates,
the QA thresholds and the take limits were all tuned on H3 and Flare, and a different model will
need its own prompt work. Get their go-ahead before you write the adapter.

## Recipe

### 1. Research (free)
- Find the service's **official** API reference for each model, ideally its OpenAPI/JSON schema,
  not blog posts or aggregator pages. Note the URL and today's date.
- Fill this table and show it to the user:

  | Requirement | Supported? | Field / value | Source URL |
  |---|---|---|---|

  Include: frames (both, start only, end only), duration range, resolutions, seed, prompt-rewrite
  switch, audio, price per second at ~0.5 MP, image size/quality/complexity, image price, auth
  header format, key variable name, how failure is reported, how to cancel, and whether a
  cancelled or failed job is billed.
- **Mark anything you couldn't confirm as unverified.** Don't fill gaps from memory.
- If a required item is missing, stop and ask the user whether to continue with that gap.

### 2. Key handling (free)
- The key lives in one environment variable (the service's own convention if it has one, else
  `<NAME>_KEY`). Tell the user to add `export <VAR>=...` to their shell profile and restart the agent.
  **Never ask them to paste a key into the chat, and never print, echo or log it.**
- Add the variable (lowercase) to `SECRET_VARS` in `tools/guard_video_api.py`.
- Add the service's API hostnames and SDK package name (lowercase) to `PROVIDER_MARKERS` there.
  Hostnames that only serve finished files (CDNs) don't need blocking.
- Edit these files with the file edit tool, not the shell: the guard blocks shell commands that
  mention the hostnames.

### 3. Write the adapter (free)
- Copy the shape of `tools/providers/fal.py`. Standard library only, through `_http.py`.
- Docstring: service, models, auth, the doc URLs and date from step 1, the prices used.
- Map `megapixels` to the service's nearest resolution (0.5 → 480p). Turn prompt rewriting off.
  Send frames inline (base64 / data URI) if the service accepts them. If it only takes URLs, **ask
  the user** before uploading frames to its storage, since they become fetchable by URL.
- `poll()` sets `free: true` only when the service documents that the failure isn't billed.
- `release()` cancels unfinished jobs.
- Add a row to the table in `tools/providers/README.md`.

### 4. Check without spending (free)
Run each of these and confirm the output:
```
python3 tools/make_clip.py --provider <name> --check
python3 tools/make_image.py --provider <name> --check        # if it does images
python3 tools/make_clip.py --provider <name> --dry-run --start apartment-assets/plant-flat/keyframes/k_working.webp \
    --end apartment-assets/plant-flat/keyframes/k_working.webp --duration 5 \
    --prompt-file apartment-assets/plant-flat/prompts/working_loop.txt --out /tmp/working_loop.mp4
python3 tools/make_clip.py --provider <name> --dry-run --end apartment-assets/plant-flat/keyframes/k_working.webp \
    --duration 8 --prompt x --out /tmp/working_in.mp4
python3 tools/make_image.py --provider <name> --dry-run --apartment apartment-assets/cozy-loft
```
Compare every field of each dry-run body with the schema from step 1. Then test `poll`, `fetch`
and `release` offline: copy `tools/providers/tests/test_fal_offline.py` to `test_<name>_offline.py`
and rewrite its fake `_http.request` to answer the way the service's docs say it does. It must
cover queued → running → completed, a failed job (counted as a take), an interrupted run (cancel
sent) and no key sent to the file CDN. Run it and keep it in the commit.

### 5. Ask before the paid smoke test
Tell the user what it will cost (from the step 1 prices) and ask for a yes:
- one video: `working_loop`, 5 s (or the service's minimum), ~0.5 MP;
- one image, if the adapter does images.

### 6. Paid smoke test (only after the user's yes)
Work in the scratch folder `apartment-assets/_provider-test/<name>/` (git-ignored, not loaded by
the page). The usual limits apply there too.
```
cp apartment-assets/plant-flat/prompts/working_loop.txt $TMPDIR/p.txt    # then set S.SS to the duration
python3 tools/make_clip.py --provider <name> --start apartment-assets/plant-flat/keyframes/k_working.webp \
    --end apartment-assets/plant-flat/keyframes/k_working.webp --duration 5 --prompt-file $TMPDIR/p.txt \
    --out apartment-assets/_provider-test/<name>/working_loop.mp4
mkdir -p apartment-assets/_provider-test/<name> && cp apartment-assets/cozy-loft/starting-image-prompt.txt apartment-assets/_provider-test/<name>/
python3 tools/make_image.py --provider <name> --apartment apartment-assets/_provider-test/<name>
```
Run each in the background and wait for it to finish; never submit two at once. Then QA with
`tools/clip_tools.py` (in `tools/.venv`; see the build-apartment skill, step 0):
- `info` gives 1088x480-ish, the requested duration and an audio track;
- `fluid` prints `OK`, `seam` is ≥ 0.95, and the `contact` sheet shows the same room, still
  camera, no overlays or text;
- the seed image is 1520x656 and shows the whole cutaway room.

Compare with `apartment-assets/plant-flat/working_loop.mp4`. If the result is clearly worse, report
that rather than calling the adapter done. Ask the user to check the real charge on the service's
dashboard and put it in the module docstring if it differs from your estimate.

### 7. Finish
- Commit on a branch (`feat/<name>-provider`): the adapter, the README row, the guard markers.
  Stage the files by name.
- Tell the user how to use it: `export NAIGHBORS_PROVIDER=<name>` (or `--provider <name>`), the key
  variable, the clip length range, the price, and every gap or unverified item from step 1.
