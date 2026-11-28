#!/usr/bin/env python3
"""PreToolUse hook for Bash and PowerShell: keep paid generation jobs going through the project tools.

tools/make_clip.py, tools/make_image.py and tools/make_sound.py enforce the limits in tools/clip_limits.json. A direct call
to a provider's API (curl, Invoke-RestMethod, an inline script that imports an adapter) would bypass
them, so this hook blocks any command that mentions a provider's API. Runs of the tools never do, so
they pass. Providers register their API markers in PROVIDER_MARKERS below (add-media-provider skill).

It also blocks commands that would print a provider API key into the transcript.

The one thing still allowed is a plain read-only status check of a local Image Studio job, such as
`curl http://127.0.0.1:8787/api/jobs/check`.

Reads the hook JSON on stdin. Exit 2 blocks the call and shows stderr to the model.
"""
import json
import re
import sys

# Lowercase substrings that only appear when talking to a provider's API directly.
PROVIDER_MARKERS = {
    "imagestudio": ["8787", "video-jobs"],
    "fal": ["fal.run", "rest.fal.ai", "fal_client", "fal-client"],
    "elevenlabs": ["api.elevenlabs.io/v1/sound-generation"],
    "openai": ["api.openai.com", "from openai", "import openai", "openai.images", "images.generate("],
}
# Calling an adapter from an inline script skips the limits just the same.
ADAPTER_MARKERS = ["run_job(", "from providers", "import providers", "import_module(", ".submit(",
                   "providers.fal", "providers.imagestudio", "providers.openai", "load_provider("]
# Printing an API key (env var names of every provider's key).
SECRET_VARS = ["fal_key", "openai_api_key", "imagestudio_key", "elevenlabs_api_key"]


def blocked_secret(low):
    for var in SECRET_VARS:
        if re.search(rf"(\$\{{?{var}\b|\$env:{var}\b|printenv\s+{var}\b)", low):
            return True
    return bool(re.search(r"\b(printenv|env)\s*(\||$)", low))


def is_imagestudio_status_get(low):
    write_flags = re.search(
        r"(\s-x\s|\s--request\b|\s-d\s|\s--data|\s-f\s|\s--form\b|\s-t\s|\s--upload|\s-method\b|\s-body\b"
        r"|\bpost\b|\bput\b|\bdelete\b|\bpatch\b)", low)
    return bool(
        "video-jobs" not in low
        and re.match(r"\s*(curl|invoke-webrequest|iwr)\b", low)
        and re.search(r"(127\.0\.0\.1|localhost):8787/api/jobs/", low)
        and not write_flags
    )


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0  # never block on a malformed payload
    command = (data.get("tool_input") or {}).get("command") or ""
    low = command.lower()

    if blocked_secret(low):
        print("BLOCKED: this command would print an API key into the conversation. Don't read or echo keys. "
              "To check a provider is set up, run `python3 tools/make_clip.py --check` (or make_image.py --check).",
              file=sys.stderr)
        return 2

    hits = [m for ms in PROVIDER_MARKERS.values() for m in ms if m in low]
    hits += [m for m in ADAPTER_MARKERS if m in low]
    if not hits or (set(hits) <= {"8787"} and is_imagestudio_status_get(low)):
        return 0

    print(
        f"BLOCKED: this command talks to a paid generation API directly (matched: {', '.join(sorted(set(hits)))}). "
        "Paid jobs must go through tools/make_clip.py or tools/make_image.py, which enforce the limits in "
        "tools/clip_limits.json. Use those (or `--status apartment-assets/<apartment>` to check usage). "
        "Do not work around this guard; if a limit is in your way, stop and tell the user.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
