"""Offline test of the openai adapter and the gen_core wait loop: OpenAI's HTTP is replaced by fakes,
so nothing is sent and nothing is billed.

  python3 tools/providers/tests/test_openai_offline.py
"""
import base64, json, os, sys, tempfile, threading
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ["OPENAI_API_KEY"] = "test-not-a-key"
import gen_core
from providers import openai, _http

calls = []
state = {"mode": "ok"}
hold = threading.Event()  # keeps a fake request "rendering" until set


def fake_request(method, url, body=None, headers=None, timeout=120):
    calls.append((method, url, body, headers, timeout))
    assert method == "POST" and url == openai.URL, (method, url)
    if state["mode"] == "reject":
        raise _http.HttpError(400, '{"error": {"message": "bad size"}}')
    if state["mode"] == "offline":
        sys.exit("Can't reach api: no route")
    hold.wait(10)
    if state["mode"] == "cut":
        raise _http.NetworkError("TimeoutError: cut off")
    return json.dumps({"data": [{"b64_json": base64.b64encode(b"PNGDATA").decode()}],
                       "usage": {"input_tokens": 100, "output_tokens": 1000,
                                 "input_tokens_details": {"text_tokens": 100, "image_tokens": 0}}}).encode(), "application/json"


_http.request = fake_request
openai.REJECT_WAIT = 0.2
d = tempfile.mkdtemp()
req = {"prompt": "p", "width": 1520, "height": 656, "quality": "xhigh", "complexity": "medium"}
entry = {"out": "seeds/seed_1.png", "estUsd": openai.estimate_usd("image", req)}


def run(name):
    out = os.path.join(d, "seeds", name)
    gen_core.run_job(openai, "image", req, out, d, dict(entry, out=f"seeds/{name}"), poll_every=0.05)
    return out


def job(name):
    return [j for j in gen_core.read_jobs(d) if j.get("out") == f"seeds/{name}"]


url, body = openai.image_request(req)
assert body == {"model": "gpt-image-2.6-flare", "prompt": "p", "size": "1520x656", "quality": "xhigh",
                "complexity": "medium", "n": 1, "output_format": "png"}, body
assert url == openai.URL
picture = os.path.join(d, "room.png")
with open(picture, "wb") as f:
    f.write(b"ROOM")
url, body = openai.image_request(dict(req, image=picture))
assert url == openai.EDIT_URL
assert body["images"] == [{"image_url": "data:image/png;base64," + base64.b64encode(b"ROOM").decode()}], body

# Slow success: logged while still rendering (pending), then saved.
seen = []
real_poll = openai.poll


def watching_poll(job_id):
    s = real_poll(job_id)
    if s["status"] == "pending" and not seen:
        seen.append(job("seed_1.png")[0]["status"])
        hold.set()
    return s


openai.poll = watching_poll
out = run("seed_1.png")
openai.poll = real_poll
assert open(out, "rb").read() == b"PNGDATA"
assert seen == ["submitted"], seen
assert job("seed_1.png")[0]["status"] == "completed"
assert calls[0][3] == {"Authorization": "Bearer test-not-a-key"} and calls[0][4] == openai.TIMEOUT
assert abs(openai._usage_usd({"output_tokens": 1000, "input_tokens_details": {"text_tokens": 100}}) - 0.0305) < 1e-9
print("success path ok")

# Immediate rejection: exits, nothing logged or counted.
state["mode"] = "reject"
try:
    run("seed_2.png")
    raise AssertionError("should have exited")
except SystemExit as e:
    assert "rejected" in str(e) and "test-not-a-key" not in str(e), e
assert not job("seed_2.png")
state["mode"] = "offline"
try:
    run("seed_2.png")
    raise AssertionError("should have exited")
except SystemExit as e:
    assert "Nothing was billed" in str(e), e
assert not job("seed_2.png")
print("rejection ok")

# A failure after the job is under way is logged and counted.
state["mode"] = "cut"
hold.clear()
threading.Timer(0.5, hold.set).start()
try:
    run("seed_3.png")
    raise AssertionError("should have exited")
except SystemExit as e:
    print("failure exit:", e)
assert job("seed_3.png")[0]["status"] == "failed" and job("seed_3.png")[0]["billable"] is True
assert gen_core.usage(d, "image")[1] == 2, gen_core.usage(d, "image")
print("failure path ok")

# Interrupted mid-run: no cancel exists; the job stays logged and counted.
state["mode"] = "ok"
hold.clear()
openai.poll = lambda jid: (_ for _ in ()).throw(KeyboardInterrupt())
try:
    run("seed_4.png")
except KeyboardInterrupt:
    pass
hold.set()
openai.poll = real_poll
assert job("seed_4.png")[0]["status"] == "submitted" and not openai._jobs
assert gen_core.usage(d, "image")[1] == 3
assert not os.path.exists(os.path.join(d, "seeds", "seed_4.png"))
assert all(c[0] == "POST" for c in calls)
print("interrupt ok")
gen_core.show_status(d)
