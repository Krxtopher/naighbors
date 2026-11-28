"""Offline test of make_image.py's template path and its prompt-only fallback. Dry runs only.

  python3 tools/providers/tests/test_template_offline.py
"""
import os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
d = tempfile.mkdtemp()
template = os.path.join(ROOT, "assets", "blank_room.png")


def dry(provider, body, header="Input: assets/blank_room.png\n", extra=()):
    with open(os.path.join(d, "starting-image-prompt.txt"), "w", encoding="utf-8") as f:
        f.write(f"Size: 1520x656\n{header}\nPrompt:\n{body}\n")
    return subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_image.py"), "--provider", provider,
                           "--dry-run", "--apartment", d, *extra], cwd=ROOT, capture_output=True, text=True)


assert os.path.isfile(template)
for body in ("A DJ room.", "Replace this empty room with: A DJ room."):
    r = dry("openai", body)
    assert r.returncode == 0 and "/images/edits" in r.stdout, r
    assert '"prompt": "Replace this empty room with: A DJ room."' in r.stdout and "image_url" in r.stdout, r.stdout
    r = dry("fal", body)
    assert r.returncode == 0 and "NOTE: fal can't take an input image" in r.stdout, r
    assert '"prompt": "A DJ room."' in r.stdout and "image_url" not in r.stdout, r.stdout
print("template and fallback ok")

r = dry("openai", "A DJ room.", header="")
assert "/images/generations" in r.stdout and '"prompt": "A DJ room."' in r.stdout, r
r = dry("fal", "A DJ room.", extra=("--input-image", template))
assert r.returncode != 0 and "Nothing was submitted" in r.stderr, r
r = dry("openai", "A DJ room.", header="Input: assets/missing.png\n")
assert r.returncode != 0 and "No input image" in r.stderr, r
print("prompt-only, explicit flag and missing file ok")
