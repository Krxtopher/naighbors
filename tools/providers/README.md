# Generation providers

`tools/make_clip.py` (video) and `tools/make_image.py` (seed images) send paid jobs through a
**provider adapter**: one Python file here per service. The tools own everything that must not vary
between services (limits, the job log, cost estimates, the wait loop, file naming; see
`tools/gen_core.py`). An adapter only translates a request into its service's API.

Pick one with `--provider <name>`, or set `NAIGHBORS_PROVIDER` in your shell. Default: `fal`.

| Provider | Video | Seed images | Key | Notes |
|---|---|---|---|---|
| `fal` | MiniMax H3, 5–15 s, 480P $0.05/s | GPT-Image-2.6 Flare, any size, token-billed | `FAL_KEY` | Pay as you go. Clips can't be shorter than 5 s. |
| `imagestudio` | MiniMax H3 on Runpod, 2–15 s | none | none locally; `IMAGESTUDIO_KEY` from another computer | The original setup: an app the user starts. API in `docs/video-api-for-agents.md`. Set `IMAGESTUDIO_URL` to reach it on another computer (needs LAN access on the server). |
| `openai` | none | GPT-Image-2.6 Flare, called directly, token-billed | `OPENAI_API_KEY` | Images only: pass `--provider openai` to `make_image.py`. No cancel or resume. |

To add a service, use the `add-media-provider` skill (`.claude/skills/add-media-provider/SKILL.md`).

## Adapter contract

A module `tools/providers/<name>.py` (lowercase, no leading underscore), standard library only.
Use `_http.py` for requests. Reference implementation: `fal.py`.

### Attributes

```python
NAME = "<name>"                 # same as the file name
VIDEO = {                       # or None if the service has no video model
    "model": "MiniMax H3 (<the service's model id>)",
    "durations": (5, 15),       # whole seconds, inclusive
    "frames": {"none", "start", "end", "both"},   # which frame combinations it accepts
    "seed": True,               # does it honour a seed?
    "usd_per_second": {...} or float or None,     # what estimate_usd uses; None if not published
}
IMAGE = {                       # or None if the service has no image model
    "model": "GPT-Image-2.6 Flare (<id>)",
    "qualities": {...},         # optional: values make_image.py may pass as quality
    "complexities": {...},      # optional: values it may pass as complexity
    "usd_per_image": None,
    "input_image": True,        # optional: image_request honours req["image"] (a picture to edit)
}
```

### Functions

| Function | Does | Must |
|---|---|---|
| `preflight(kind)` | Checks the service is usable: key present, local app up. | Spend nothing. Exit with a message that tells the agent what to ask the user. Never print the key. |
| `estimate_usd(kind, req)` | Estimated cost of this request. | Return a float or `None`. No network. |
| `video_request(req)` | Builds the submit call. `req` has `prompt`, `start`, `end` (file paths or `None`), `duration` (int s), `seed` (int), `megapixels` (float, 0.5 = the shipped 1088x480). | Return `(url, json_body)`. No network: `--dry-run` prints this. Turn off any prompt rewriting or "enhancement". |
| `image_request(req)` | Same for images. `req` has `prompt`, `width`, `height`, `quality`, `complexity`, and `image` (a file path) only if `IMAGE["input_image"]`. | Return `(url, json_body)`. No network. |
| `submit(url, body)` | Sends the job. | Return an opaque job id string. On a rejected request, `sys.exit` with the service's error and say nothing was billed. Don't retry. |
| `poll(job_id)` | One status check. | Return `{"status": "pending", "phase": ...}`, `{"status": "completed", ...anything fetch needs}`, or `{"status": "failed", "error": "...", "free": bool}`. `free` is true only when the service guarantees no charge (e.g. no GPU capacity). Treat a network blip as pending. |
| `fetch(job_id, status)` | Downloads the result. | Return `(bytes, ext)`. Use `_http.download`, which retries a cut-off transfer. Don't send the API key to a public CDN URL. If it raises, the tool logs `fetch_failed`, doesn't cancel, and tells the agent to `--resume`. |
| `resume(job_id, kind)` | Optional. Lets `--resume <jobId>` finish a job an earlier run submitted (e.g. its download broke). | Set up whatever `poll`/`fetch` need for that id, from the id alone. Submit nothing. Exit with a message if the service no longer has the job. Leave it out if the service can't look jobs up later. |
| `release(job_id, finished)` | Runs in a `finally` after every job. | If `finished` is false, cancel the job so it stops costing. Clean up server-side state if the service needs it. Never raise. |

The tools reject durations and frame combinations outside `VIDEO` before calling the adapter, so the
adapter can assume a valid request.

### Rules

- **Key:** read it from one environment variable (`<NAME>_KEY` or the service's own convention), only
  inside the adapter, and add that variable to `SECRET_VARS` in `tools/guard_video_api.py`.
- **Guard:** add the service's API hostnames (and any SDK package name) to `PROVIDER_MARKERS` in
  `tools/guard_video_api.py`, so a direct call can't skip the limits.
- **Frames go inline** (base64 or data URI) when the service accepts them. Uploading frames to a
  service's public file storage makes them fetchable by URL; ask the user before you do that.
- **Record what you checked:** the module docstring lists the doc URLs, the date you read them and
  the prices used.
