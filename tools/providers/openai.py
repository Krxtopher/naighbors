"""OpenAI, called directly: GPT-Image-2.6 Flare seed images. Images only (OpenAI has no MiniMax H3).

Auth: the OPENAI_API_KEY environment variable. Never print it or put it in a URL.
Docs checked 2026-11-26:
  https://developers.openai.com/api/reference/resources/images/methods/generate
  https://developers.openai.com/api/reference/resources/images/methods/edit
  https://developers.openai.com/api/docs/models/gpt-image-2.6-flare.md
  https://developers.openai.com/api/docs/guides/image-generation.md  (read only in part)
  https://developers.openai.com/api/docs/pricing.md
Prices (USD per 1M tokens, standard): text input $5.00, image input $8.00, image output $30.00.
No per-image price is published, so there's no estimate; the cost is worked out from the usage the
reply reports and printed after the image.

Observed 2026-11-26: one edit (blank-room template in), 1520x656, quality xhigh, complexity medium,
was accepted and cost about $0.049 by its usage counts (not checked against the dashboard).
Still untried: a text-only generation, and quality max (the reference names xhigh/max and custom
sizes only for the 2.5 and older models). Whether a failed or rejected request is billed isn't
documented. No seed and no prompt-rewrite switch are documented.

The Images API is synchronous, with no job id and no cancel. So submit() sends the request on a
background thread and returns a local id, which lets the job be logged while it is still rendering.
A result that doesn't reach us can't be fetched again, so there is no resume().
"""
import base64, json, mimetypes, os, sys, threading, time, uuid
from . import _http

NAME = "openai"
URL = "https://api.openai.com/v1/images/generations"
EDIT_URL = "https://api.openai.com/v1/images/edits"  # used when the request has an input image
MODEL = "gpt-image-2.6-flare"
TIMEOUT = 600  # seconds; the guide says complex prompts can take minutes
REJECT_WAIT = 5  # seconds submit() waits so an immediate rejection is reported, not logged
USD_PER_MTOK = {"text_in": 5.00, "image_in": 8.00, "image_out": 30.00}

VIDEO = None
IMAGE = {
    "model": f"GPT-Image-2.6 Flare ({MODEL})",
    "sizes": "any WxH, multiples of 16, ratio up to 3:1, 655,360 to 8,294,400 px",
    "qualities": {"low", "medium", "high", "xhigh", "max"},
    "complexities": {"low", "medium", "high"},
    "usd_per_image": None,  # token-billed; no published per-image price
    "input_image": True,
}

_jobs = {}  # local id -> {"thread", "started", "ms", "result", "error"}


def _key():
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not key:
        sys.exit("OPENAI_API_KEY isn't set. Ask the user to create a key at https://platform.openai.com/api-keys, "
                 "save it as an environment variable named OPENAI_API_KEY (shell profile, or on Windows "
                 "'Edit environment variables for your account'), then restart the agent. "
                 "Don't ask them to paste the key into the chat.")
    return key


def preflight(kind):
    _key()
    print(f"openai: OPENAI_API_KEY is set; {kind} model {IMAGE['model']}")


def estimate_usd(kind, req):
    return IMAGE["usd_per_image"]


def _data_uri(path):
    mime = mimetypes.guess_type(path)[0] or "image/png"
    with open(path, "rb") as f:
        return f"data:{mime};base64,{base64.b64encode(f.read()).decode()}"


def image_request(req):
    body = {"model": MODEL, "prompt": req["prompt"], "size": f"{req['width']}x{req['height']}",
            "quality": req["quality"], "complexity": req["complexity"],
            "n": 1, "output_format": "png"}
    if not req.get("image"):
        return URL, body
    body["images"] = [{"image_url": _data_uri(req["image"])}]
    return EDIT_URL, body


def _send(job, url, body, headers):
    try:
        job["result"] = json.loads(_http.request("POST", url, body, headers, TIMEOUT)[0])
    except BaseException as e:  # noqa: BLE001 - includes SystemExit ("can't reach"); poll() reports it
        job["error"] = e
    job["ms"] = int((time.time() - job["started"]) * 1000)


def submit(url, body):
    headers = {"Authorization": f"Bearer {_key()}"}
    job = {"started": time.time(), "ms": None, "result": None, "error": None}
    job["thread"] = threading.Thread(target=_send, args=(job, url, body, headers), daemon=True)
    job["thread"].start()
    job["thread"].join(REJECT_WAIT)
    e = job["error"]
    if isinstance(e, _http.HttpError) and e.code < 500:
        hint = " Check OPENAI_API_KEY." if e.code == 401 else ""
        hint += " Check your OpenAI credit balance and rate limits." if e.code == 429 else ""
        hint += " The model may need API Organization Verification." if e.code == 403 else ""
        sys.exit(f"openai rejected the request (no image was made): {e}.{hint}")
    if isinstance(e, SystemExit):  # never reached the service
        sys.exit(f"{e} Nothing was billed.")
    job_id = f"local-{uuid.uuid4().hex[:12]}"  # the API has no job id of its own
    _jobs[job_id] = job
    return job_id


def poll(job_id):
    job = _jobs[job_id]
    if job["thread"].is_alive():
        return {"status": "pending", "phase": "generating"}
    if job["error"] is not None:
        return {"status": "failed", "error": str(job["error"])[:500], "free": False}
    return {"status": "completed", "result": job["result"], "generationMs": job["ms"]}


def _usage_usd(usage):
    """Cost of this call from the token counts in the reply, or None if they're missing."""
    detail = usage.get("input_tokens_details") or {}
    if "output_tokens" not in usage or "text_tokens" not in detail:
        return None
    return (detail["text_tokens"] * USD_PER_MTOK["text_in"]
            + detail.get("image_tokens", 0) * USD_PER_MTOK["image_in"]
            + usage["output_tokens"] * USD_PER_MTOK["image_out"]) / 1_000_000


def fetch(job_id, status):
    result = status["result"]
    item = (result.get("data") or [None])[0]
    if not item or not item.get("b64_json"):
        sys.exit(f"openai finished but returned no image: {str(result)[:500]}")
    data = base64.b64decode(item["b64_json"])
    cost = _usage_usd(result.get("usage") or {})
    if cost is not None:
        print(f"openai: {result['usage']['output_tokens']} output tokens, about ${cost:.3f}")
    return data, "png"


def release(job_id, finished):
    _jobs.pop(job_id, None)
    if not finished:
        print("openai has no cancel: the interrupted request may still finish and be billed, "
              "and its image is lost.", file=sys.stderr)
