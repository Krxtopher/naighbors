"""Shared plumbing for the paid generators (make_clip.py, make_image.py).

This module owns everything that must behave the same for every provider:
the spend limits, the job log, cost estimates and the wait loop. Providers
(tools/providers/<name>.py) only translate a request into their own API.
See tools/providers/README.md for the contract.

Job log: one JSON object per line in <apartment>/jobs.jsonl. A job is logged
the moment it is submitted, so a killed process still counts. Later lines with
the same jobId are merged into it (status, bytes, error, ...).
"""
import importlib, json, os, re, sys, time

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
LIMITS_PATH = os.path.join(TOOLS_DIR, "clip_limits.json")
DEFAULT_LIMITS = {"max_takes_per_clip": 3, "max_jobs_per_apartment": 16, "max_images_per_apartment": 6}
DEFAULT_PROVIDER = "fal"
SUFFIX = re.compile(r"(_(v\d+|r\d+|take\d*|retry\d*|alt|[a-z]))+$")
KNOWN_CLIPS = {"away_loop", "working_in", "working_out", "working_loop",
               "needs-you_in", "needs-you_loop", "needs-you_out",
               "idle_in", "idle_loop", "idle_out"}


# ---- providers ------------------------------------------------------------
def provider_names():
    pdir = os.path.join(TOOLS_DIR, "providers")
    return sorted(f[:-3] for f in os.listdir(pdir) if f.endswith(".py") and not f.startswith("_"))


def load_provider(name, kind):
    """Import tools/providers/<name>.py and check it supports `kind` ('video' or 'image')."""
    name = name or os.environ.get("NAIGHBORS_PROVIDER") or DEFAULT_PROVIDER
    if name not in provider_names():
        sys.exit(f"Unknown provider '{name}'. Available: {', '.join(provider_names())}. "
                 "To add one, use the add-media-provider skill (.claude/skills/add-media-provider/).")
    if TOOLS_DIR not in sys.path:
        sys.path.insert(0, TOOLS_DIR)
    mod = importlib.import_module(f"providers.{name}")
    caps = getattr(mod, kind.upper(), None)
    if not caps:
        supported = [k for k in ("video", "image") if getattr(mod, k.upper(), None)]
        sys.exit(f"Provider '{name}' doesn't do {kind}. It supports: {', '.join(supported) or 'nothing'}.")
    return mod, caps


# ---- limits ---------------------------------------------------------------
def load_limits():
    limits = dict(DEFAULT_LIMITS)
    try:
        with open(LIMITS_PATH, encoding="utf-8") as f:
            limits.update(json.load(f))
    except FileNotFoundError:
        pass
    return limits


def clip_key(name):
    return SUFFIX.sub("", os.path.splitext(os.path.basename(name))[0])


def jobs_path(directory):
    return os.path.join(directory, "jobs.jsonl")


def read_jobs(directory):
    """Jobs in this folder, one entry per job (a 'submitted' line is merged with its result lines)."""
    merged = {}
    try:
        with open(jobs_path(directory), encoding="utf-8") as f:
            for n, line in enumerate(f):
                if not line.strip():
                    continue
                e = json.loads(line)
                key = e.get("jobId") or f"legacy-{n}"
                merged.setdefault(key, {}).update(e)
    except FileNotFoundError:
        pass
    return list(merged.values())


def billable(job):
    if "billable" in job:
        return bool(job["billable"])
    # Older Image Studio entries: a failure for lack of GPU capacity cost nothing.
    return not (job.get("status") == "failed" and "capacity" in str(job.get("error", "")).lower())


def kind_of(job):
    return job.get("kind", "video")


def usage(directory, kind="video"):
    jobs = [j for j in read_jobs(directory) if billable(j) and kind_of(j) == kind]
    per_clip = {}
    for j in jobs:
        k = clip_key(j.get("out", ""))
        per_clip[k] = per_clip.get(k, 0) + 1
    return per_clip, len(jobs)


def enforce_clip_limits(out):
    limits = load_limits()
    directory = os.path.dirname(os.path.abspath(out))
    key = clip_key(out)
    if key not in KNOWN_CLIPS:
        sys.exit(f"UNKNOWN CLIP NAME: '{os.path.basename(out)}' is not one of {sorted(KNOWN_CLIPS)} "
                 "(optionally with a _r1 / _v2 / _b style suffix). Nothing was submitted. "
                 "Use the real clip name so the take limits can count it.")
    per_clip, total = usage(directory, "video")
    used = per_clip.get(key, 0)
    if used >= limits["max_takes_per_clip"]:
        sys.exit(f"LIMIT REACHED: '{key}' already has {used} takes (max {limits['max_takes_per_clip']}). "
                 "Nothing was submitted. Stop, tell the user which clip is stuck and what you tried, "
                 "and let them decide. Do not rename the output or call the API another way to get around this.")
    if total >= limits["max_jobs_per_apartment"]:
        sys.exit(f"LIMIT REACHED: this folder already has {total} video jobs (max {limits['max_jobs_per_apartment']}). "
                 "Nothing was submitted. Stop and report to the user.")
    print(f"limits ok: take {used + 1} of {limits['max_takes_per_clip']} for '{key}', "
          f"job {total + 1} of {limits['max_jobs_per_apartment']} in this folder", flush=True)


def enforce_image_limits(directory):
    limits = load_limits()
    _, total = usage(directory, "image")
    cap = limits["max_images_per_apartment"]
    if total >= cap:
        sys.exit(f"LIMIT REACHED: this apartment already has {total} seed images (max {cap}). "
                 "Nothing was submitted. Stop and report to the user.")
    print(f"limits ok: image {total + 1} of {cap} for this apartment", flush=True)


def show_status(directory):
    limits = load_limits()
    jobs = read_jobs(directory)
    per_clip, total = usage(directory, "video")
    _, images = usage(directory, "image")
    print(f"{directory}: {total} of {limits['max_jobs_per_apartment']} video jobs, "
          f"{images} of {limits['max_images_per_apartment']} seed images")
    for k, n in sorted(per_clip.items()):
        flag = "  <- at the limit" if n >= limits["max_takes_per_clip"] else ""
        print(f"  {k}: {n} of {limits['max_takes_per_clip']} takes{flag}")
    known = [j["estUsd"] for j in jobs if billable(j) and isinstance(j.get("estUsd"), (int, float))]
    unknown = sum(1 for j in jobs if billable(j) and not isinstance(j.get("estUsd"), (int, float)))
    line = f"  estimated spend: ${sum(known):.2f} over {len(known)} priced jobs"
    if unknown:
        line += f" (+{unknown} jobs with no price on record)"
    print(line)


def log_job(directory, entry):
    os.makedirs(directory, exist_ok=True)
    with open(jobs_path(directory), "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


# ---- running a job ----------------------------------------------------------
def dry_run(provider, kind, request, estimate):
    """Print the exact request the provider would send, without sending, logging or spending anything."""
    url, body = getattr(provider, f"{kind}_request")(request)

    def short(v):
        if isinstance(v, str) and len(v) > 120:
            return f"{v[:60]}...<{len(v)} chars>"
        if isinstance(v, dict):
            return {k: short(x) for k, x in v.items()}
        if isinstance(v, list):
            return [short(x) for x in v]
        return v
    print(f"DRY RUN ({provider.NAME} {kind}): nothing was sent, logged or billed.")
    print(f"POST {url}")
    print(json.dumps(short(body), indent=2, ensure_ascii=False))
    print(f"estimated cost: {'$%.2f' % estimate if isinstance(estimate, (int, float)) else 'unknown'}")


def run_job(provider, kind, request, out, log_dir, entry, poll_every=8):
    """Submit one paid job, log it, wait for it, save the result to `out`. Exits on failure.

    `provider` is the module from load_provider(); `request` is the dict its <kind>_request() takes.
    """
    url, body = getattr(provider, f"{kind}_request")(request)
    job_id = provider.submit(url, body)  # exits on a rejected request, before anything is logged or billed
    entry = dict(entry, kind=kind, provider=provider.NAME, jobId=job_id, status="submitted")
    log_job(log_dir, entry)
    print(f"submitted {provider.NAME} {kind} job {job_id}", flush=True)
    done = [False]
    try:
        return _wait_and_save(provider, kind, job_id, out, log_dir, entry, poll_every, done)
    finally:
        provider.release(job_id, done[0])


def resume_job(provider, kind, job_id, log_dir, poll_every=8):
    """Finish a job an earlier run submitted but didn't save (e.g. its download broke). Submits nothing.

    The job must be in `log_dir`'s jobs.jsonl; it is saved to the `out` recorded there.
    """
    entry = next((j for j in read_jobs(log_dir) if j.get("jobId") == job_id), None)
    if not entry:
        sys.exit(f"Job {job_id} isn't in {jobs_path(log_dir)}. Only jobs logged in this folder can be resumed.")
    if entry.get("provider") != provider.NAME or kind_of(entry) != kind:
        sys.exit(f"Job {job_id} is a {entry.get('provider')} {kind_of(entry)} job; "
                 f"this is {provider.NAME} {kind}. Use the matching tool and --provider.")
    out = os.path.join(log_dir, entry["out"])
    if entry.get("status") == "completed" and os.path.exists(out):
        sys.exit(f"Job {job_id} is already saved at {out}.")
    if entry.get("status") == "failed":
        sys.exit(f"Job {job_id} failed at {provider.NAME} ({entry.get('error')}); there's nothing to fetch.")
    if not hasattr(provider, "resume"):
        sys.exit(f"The {provider.NAME} adapter can't resume jobs.")
    provider.resume(job_id, kind)
    print(f"resuming {provider.NAME} {kind} job {job_id} -> {out} (no new job, no new charge)", flush=True)
    try:
        return _wait_and_save(provider, kind, job_id, out, log_dir, entry, poll_every, [False])
    finally:
        provider.release(job_id, True)  # never cancel a job this run didn't start


def _resume_hint(kind, job_id, out, log_dir):
    if kind == "image":
        return f"python3 tools/make_image.py --apartment {os.path.relpath(log_dir)} --resume {job_id}"
    return f"python3 tools/make_clip.py --out {os.path.relpath(out)} --resume {job_id}"


def _wait_and_save(provider, kind, job_id, out, log_dir, entry, poll_every, done):
    """Poll until the job ends, then download and save it. Sets done[0] once the provider has finished it."""
    last = None
    while True:
        s = provider.poll(job_id)
        tag = (s["status"], s.get("phase"))
        if tag != last:
            print(f"status={s['status']} phase={s.get('phase')}", flush=True)
            last = tag
        if s["status"] == "completed":
            done[0] = True  # finished and billed at the provider: never cancel from here on
            try:
                data, ext = provider.fetch(job_id, s)
            except Exception as e:  # noqa: BLE001 - any download failure leaves a paid result to pick up
                log_job(log_dir, {"jobId": job_id, "out": entry["out"], "status": "fetch_failed",
                                  "error": str(e)[:500]})
                sys.exit(f"The job finished (and is billed) but downloading it failed: {e}\n"
                         f"Don't generate it again. Fetch the finished result, free, with:\n"
                         f"  {_resume_hint(kind, job_id, out, log_dir)}")
            os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
            with open(out, "wb") as f:
                f.write(data)
            log_job(log_dir, {"jobId": job_id, "out": entry["out"], "status": "completed",
                              "generationMs": s.get("generationMs"), "bytes": len(data)})
            print(f"saved {out} ({len(data)} bytes, {ext}, seed {entry.get('seed')})")
            return s
        if s["status"] == "failed":
            done[0] = True
            free = bool(s.get("free"))
            log_job(log_dir, {"jobId": job_id, "out": entry["out"], "status": "failed",
                              "error": s.get("error"), "billable": not free})
            sys.exit(f"job failed{' (not billed)' if free else ''}: {s.get('error')}")
        time.sleep(poll_every)
