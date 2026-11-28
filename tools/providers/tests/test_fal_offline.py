"""Offline test of the fal adapter and the gen_core wait loop: fal's HTTP is replaced by fakes,
so nothing is sent and nothing is billed. A model for testing a new adapter (add-media-provider skill).

  python3 tools/providers/tests/test_fal_offline.py
"""
import json, os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ["FAL_KEY"] = "test-not-a-key"
import gen_core
from providers import fal, _http

calls = []
state = {"polls": 0, "mode": "ok"}


def fake_request(method, url, body=None, headers=None, timeout=120):
    calls.append((method, url, headers))
    if method == "POST":
        state["n"] = state.get("n", 0) + 1
        rid = "req-123" if state["n"] == 1 else f"req-{state['n']}"
        return json.dumps({"request_id": rid, "status_url": url + f"/requests/{rid}/status",
                           "response_url": url + f"/requests/{rid}", "cancel_url": url + f"/requests/{rid}/cancel"}).encode(), "application/json"
    if url.endswith("/status"):
        state["polls"] += 1
        if state["polls"] < 3:
            return json.dumps({"status": "IN_QUEUE" if state["polls"] == 1 else "IN_PROGRESS"}).encode(), "application/json"
        if state["mode"] == "fail":
            return json.dumps({"status": "COMPLETED", "error": "bad frame", "error_type": "validation"}).encode(), "application/json"
        return json.dumps({"status": "COMPLETED", "metrics": {"inference_time": 12.5}}).encode(), "application/json"
    if re.search(r"/requests/req-\d+$", url):
        return json.dumps({"video": {"url": "https://v3.fal.media/files/x.mp4", "content_type": "video/mp4"}}).encode(), "application/json"
    if "fal.media" in url:
        assert not headers, "must not send the key to the CDN"
        return b"MP4DATA", "video/mp4"
    if method == "PUT":
        return b"{}", "application/json"
    raise AssertionError(url)


_http.request = fake_request
d = tempfile.mkdtemp()
out = os.path.join(d, "working_loop.mp4")
req = {"prompt": "p", "start": None, "end": None, "duration": 5, "seed": 1, "megapixels": 0.5}
entry = {"out": "working_loop.mp4", "seed": 1, "estUsd": fal.estimate_usd("video", req)}
gen_core.run_job(fal, "video", req, out, d, entry, poll_every=0)
assert open(out, "rb").read() == b"MP4DATA"
assert not any(m == "PUT" for m, _, _ in calls), "no cancel after success"
assert all(h is None or h.get("Authorization") == "Key test-not-a-key" for _, u, h in calls if "fal.run" in u)
jobs = gen_core.read_jobs(d)
assert jobs[0]["status"] == "completed" and jobs[0]["generationMs"] == 12500 and jobs[0]["estUsd"] == 0.25, jobs
print("success path ok")

state.update(polls=0, mode="fail"); calls.clear()
out2 = os.path.join(d, "working_loop_r1.mp4")
try:
    gen_core.run_job(fal, "video", req, out2, d, dict(entry, out="working_loop_r1.mp4"), poll_every=0)
except SystemExit as e:
    print("failure exit:", e)
per_clip, total = gen_core.usage(d)
assert per_clip == {"working_loop": 2} and total == 2, (per_clip, total)
print("failure path ok; usage", per_clip)

# Interrupted mid-run -> cancel is sent.
state.update(polls=0, mode="ok"); calls.clear()
orig = fal.poll
fal.poll = lambda jid: (_ for _ in ()).throw(KeyboardInterrupt())
try:
    gen_core.run_job(fal, "video", req, os.path.join(d, "working_loop_r2.mp4"), d, dict(entry, out="working_loop_r2.mp4"), poll_every=0)
except KeyboardInterrupt:
    pass
assert any(m == "PUT" and u.endswith("/cancel") for m, u, _ in calls), calls
print("interrupt cancels ok")
fal.poll = orig

# A cut-off download is retried, without a new job.
_http.RETRY_WAIT = 0
real_fake = fake_request
cdn = {"fail": 1}


def flaky_request(method, url, body=None, headers=None, timeout=120):
    if "fal.media" in url and cdn["fail"] > 0:
        cdn["fail"] -= 1
        calls.append((method, url, headers))
        raise _http.NetworkError("IncompleteRead from v3.fal.media: cut off")
    return real_fake(method, url, body, headers, timeout)


_http.request = flaky_request
state.update(polls=0, mode="ok"); calls.clear()
out3 = os.path.join(d, "needs-you_in.mp4")
gen_core.run_job(fal, "video", req, out3, d, dict(entry, out="needs-you_in.mp4"), poll_every=0)
assert open(out3, "rb").read() == b"MP4DATA"
assert sum(1 for m, _, _ in calls if m == "POST") == 1, "one job only"
assert sum(1 for _, u, _ in calls if "fal.media" in u) == 2, "download retried once"
print("download retry ok")

# Every download attempt fails -> logged fetch_failed, no cancel, exit names --resume; then resume saves it.
state.update(polls=0, mode="ok"); calls.clear()
cdn["fail"] = _http.DOWNLOAD_ATTEMPTS
out4 = os.path.join(d, "needs-you_out.mp4")
try:
    gen_core.run_job(fal, "video", req, out4, d, dict(entry, out="needs-you_out.mp4"), poll_every=0)
    raise AssertionError("should have exited")
except SystemExit as e:
    assert "--resume req-5" in str(e), e
assert not os.path.exists(out4)
assert not any(m == "PUT" for m, _, _ in calls), "must not cancel a finished job"
_, before = gen_core.usage(d)
job = [j for j in gen_core.read_jobs(d) if j.get("out") == "needs-you_out.mp4"][0]
assert job["status"] == "fetch_failed", job

fal._jobs.clear(); state.update(polls=2); calls.clear()


def resume_request(method, url, body=None, headers=None, timeout=120):
    if method == "POST":
        raise AssertionError("resume must not submit")
    return real_fake(method, url.replace("minimax/h3/requests", "minimax/h3/image-to-video/requests"), body, headers, timeout)


_http.request = resume_request
gen_core.resume_job(fal, "video", "req-5", d, poll_every=0)
assert open(out4, "rb").read() == b"MP4DATA"
_, after = gen_core.usage(d)
assert after == before, (before, after)
assert [j for j in gen_core.read_jobs(d) if j.get("out") == "needs-you_out.mp4"][0]["status"] == "completed"
print("resume ok; still", after, "jobs")
try:
    gen_core.resume_job(fal, "video", "req-5", d, poll_every=0)
    raise AssertionError("second resume should refuse")
except SystemExit as e:
    assert "already saved" in str(e), e
try:
    gen_core.resume_job(fal, "video", "nope", d, poll_every=0)
    raise AssertionError("unknown job should refuse")
except SystemExit as e:
    assert "isn't in" in str(e), e
print("resume refusals ok")
gen_core.show_status(d)
