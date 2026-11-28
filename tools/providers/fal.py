"""fal.ai: hosted MiniMax H3 (video) and GPT-Image-2.6 Flare (seed images).

Auth: the FAL_KEY environment variable (from fal.ai > API keys). Never print it or put it in a URL.
Docs checked 2026-11-24:
  https://fal.ai/models/minimax/h3/image-to-video                 (OpenAPI: /api/openapi/queue/openapi.json?endpoint_id=...)
  https://fal.ai/models/openai/gpt-image-2.6/flare/text-to-image
  https://fal.ai/docs/model-apis/model-endpoints/queue            (queue flow, errors, cancel)
Prices (USD): H3 480P $0.05/s, 768P $0.06/s. GPT-Image is billed by tokens: no published per-image price.
Observed 2026-11-24 (fal dashboard): one 1520x656 seed image, quality xhigh, complexity medium, cost $0.04.
"""
import base64, mimetypes, os, sys
from . import _http

NAME = "fal"
QUEUE = "https://queue.fal.run"
VIDEO_APP = "minimax/h3/image-to-video"
IMAGE_APP = "openai/gpt-image-2.6/flare/text-to-image"

VIDEO = {
    "model": "MiniMax H3 (minimax/h3/image-to-video)",
    "durations": (5, 15),
    "frames": {"none", "start", "end", "both"},
    "seed": True,
    "usd_per_second": {"480P": 0.05, "768P": 0.06},
}
IMAGE = {
    "model": "GPT-Image-2.6 Flare (openai/gpt-image-2.6/flare/text-to-image)",
    "sizes": "any WxH, multiples of 16, ratio up to 3:1, 655,360 to 8,294,400 px",
    "qualities": {"low", "medium", "high", "xhigh", "max"},
    "complexities": {"low", "medium", "high"},
    "usd_per_image": 0.04,  # observed for 1520x656 xhigh/medium, not published (see docstring)
}

_jobs = {}  # request_id -> the status/response/cancel URLs fal returned on submit


def _key():
    key = os.environ.get("FAL_KEY", "").strip()
    if not key:
        sys.exit("FAL_KEY isn't set. Ask the user to create a key at https://fal.ai/dashboard/keys and add "
                 "`export FAL_KEY=...` to their shell profile, then restart the agent. "
                 "Don't ask them to paste the key into the chat.")
    return key


def _auth():
    return {"Authorization": f"Key {_key()}"}


def preflight(kind):
    _key()
    print(f"fal: FAL_KEY is set; {kind} model {(VIDEO if kind == 'video' else IMAGE)['model']}")


def _resolution(megapixels):
    return "480P" if megapixels <= 0.6 else "768P"


def estimate_usd(kind, req):
    if kind == "video":
        return round(VIDEO["usd_per_second"][_resolution(req["megapixels"])] * req["duration"], 4)
    return IMAGE["usd_per_image"]


def _data_uri(path):
    mime = mimetypes.guess_type(path)[0] or "image/png"
    with open(path, "rb") as f:
        return f"data:{mime};base64,{base64.b64encode(f.read()).decode()}"


def video_request(req):
    body = {"prompt": req["prompt"], "duration": req["duration"], "seed": req["seed"],
            "resolution": _resolution(req["megapixels"]),
            "prompt_expansion_mode": "disabled"}  # our prompts are structured; don't let fal rewrite them
    if req.get("start"):
        body["image_url"] = _data_uri(req["start"])
    if req.get("end"):
        body["end_image_url"] = _data_uri(req["end"])
    return f"{QUEUE}/{VIDEO_APP}", body


def image_request(req):
    body = {"prompt": req["prompt"], "image_size": {"width": req["width"], "height": req["height"]},
            "quality": req["quality"], "reasoning_effort": req["complexity"],
            "num_images": 1, "output_format": "png"}
    return f"{QUEUE}/{IMAGE_APP}", body


def submit(url, body):
    try:
        r = _http.get_json("POST", url, body, _auth())
    except _http.HttpError as e:
        hint = " Check FAL_KEY." if e.code in (401, 403) else ""
        hint += " Your fal balance may be empty." if e.code == 402 else ""
        sys.exit(f"fal rejected the request (nothing was billed): {e}.{hint}")
    rid = r["request_id"]
    base = f"{url}/requests/{rid}"
    _jobs[rid] = {"status_url": r.get("status_url") or f"{base}/status",
                  "response_url": r.get("response_url") or base,
                  "cancel_url": r.get("cancel_url") or f"{base}/cancel"}
    return rid


def poll(job_id):
    urls = _jobs[job_id]
    try:
        s = _http.get_json("GET", urls["status_url"], headers=_auth())
    except (SystemExit, _http.NetworkError):  # network blip; the job is still running at fal, keep waiting
        return {"status": "pending", "phase": "network error, retrying"}
    except _http.HttpError as e:
        if e.code >= 500:  # transient; keep waiting
            return {"status": "pending", "phase": f"status check failed ({e.code})"}
        return {"status": "failed", "error": str(e), "free": False}
    st = s.get("status")
    if st in ("IN_QUEUE", "IN_PROGRESS"):
        phase = "queued" if st == "IN_QUEUE" else "generating"
        return {"status": "pending", "phase": phase}
    if s.get("error"):
        return {"status": "failed", "error": f"{s.get('error_type') or 'error'}: {s['error']}", "free": False}
    try:
        result = _http.get_json("GET", urls["response_url"], headers=_auth())
    except (SystemExit, _http.NetworkError):  # the job is done at fal; ask again on the next poll
        return {"status": "pending", "phase": "network error fetching the result, retrying"}
    except _http.HttpError as e:
        if e.code >= 500:
            return {"status": "pending", "phase": f"result fetch failed ({e.code})"}
        return {"status": "failed", "error": str(e), "free": False}
    metrics = s.get("metrics") or {}
    ms = metrics.get("inference_time")
    return {"status": "completed", "result": result,
            "generationMs": int(ms * 1000) if isinstance(ms, (int, float)) else None}


def fetch(job_id, status):
    result = status["result"]
    f = result.get("video") or (result.get("images") or [None])[0]
    if not f or not f.get("url"):
        sys.exit(f"fal finished but returned no file: {str(result)[:500]}")
    data, ctype = _http.download(f["url"])  # public CDN URL; don't send the key
    return data, _http.ext_for(f.get("content_type") or ctype, "bin")


def resume(job_id, kind):
    """Pick up a job submitted by an earlier run (its URLs aren't stored), so poll/fetch can finish it.

    fal's request URLs usually drop the endpoint's sub-path (openai/gpt-image-2.6/requests/<id>), so try
    that first, then the full endpoint path. Each try is one status GET; nothing is submitted.
    """
    app = VIDEO_APP if kind == "video" else IMAGE_APP
    parts = app.split("/")
    for base_app in dict.fromkeys(["/".join(parts[:2]), app]):
        base = f"{QUEUE}/{base_app}/requests/{job_id}"
        try:
            _http.get_json("GET", f"{base}/status", headers=_auth())
        except (_http.HttpError, _http.NetworkError):
            continue
        _jobs[job_id] = {"status_url": f"{base}/status", "response_url": base, "cancel_url": f"{base}/cancel"}
        return
    sys.exit(f"fal doesn't know job {job_id} (or no longer keeps its result), so it can't be fetched again.")


def release(job_id, finished):
    if finished:
        return
    # Interrupted: cancel so a queued job never runs. A job already rendering may still be billed.
    try:
        _http.request("PUT", _jobs[job_id]["cancel_url"], headers=_auth())
        print(f"cancelled fal job {job_id}", file=sys.stderr)
    except (_http.HttpError, SystemExit, KeyError):
        pass
