#!/usr/bin/env python3
"""Generate one seed (starting) image for an apartment through an image provider (tools/providers/).

Each run submits ONE paid job, logged to <apartment>/jobs.jsonl as kind "image". The cap is
max_images_per_apartment in tools/clip_limits.json. Images are saved as <apartment>/seeds/seed_<n>.png;
the one the user picks is then copied to keyframes/k_working.png (build-apartment skill, step 1).

The prompt comes from <apartment>/starting-image-prompt.txt by default. Its header lines
(Size: 1520x656, Quality: xhigh, Complexity: medium) set the model settings; the text after
"Prompt:" is the prompt. See apartment-assets/cozy-loft/starting-image-prompt.txt.

Preferred: a header line `Input: assets/blank_room.png` sends that empty-room template with the
prompt, which keeps the perspective and the frame consistent. The path is from the project root.
Write the prompt as the room description alone: the tool puts "Replace this empty room with: " in
front when the template goes with it. A provider that can't take an input image (no "input_image"
in its IMAGE) gets the description alone, and the tool says so. --input-image FILE overrides the
header and, being an explicit request, stops instead of falling back.

Provider: --provider, else $NAIGHBORS_PROVIDER, else fal. See tools/providers/README.md.

  python3 tools/make_image.py --check
  python3 tools/make_image.py --apartment apartment-assets/attic
  python3 tools/make_image.py --apartment apartment-assets/attic --resume <jobId>   # re-fetch, no new job
"""
import argparse, os, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_core  # noqa: E402

DEFAULTS = {"size": "1520x656", "quality": "xhigh", "complexity": "medium"}
LEAD_IN = "Replace this empty room with:"  # goes in front of the description when a template is sent


def read_prompt_file(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    settings = dict(DEFAULTS)
    head, sep, body = text.partition("\nPrompt:")
    if not sep:
        return text.strip(), settings
    for key in settings:
        m = re.search(rf"^{key}:\s*(\S+)", head, re.IGNORECASE | re.MULTILINE)
        if m:
            settings[key] = m.group(1).lower()
    m = re.search(r"^Input:[ \t]*(.+?)[ \t]*$", head, re.IGNORECASE | re.MULTILINE)
    if m:
        settings["input"] = m.group(1)  # a path: keep its case
    return body.strip(), settings


def next_name(seeds_dir):
    n = 1
    while os.path.exists(os.path.join(seeds_dir, f"seed_{n}.png")):
        n += 1
    return f"seed_{n}.png"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--apartment", metavar="DIR", help="apartment folder, e.g. apartment-assets/attic")
    p.add_argument("--prompt-file", help="default: <apartment>/starting-image-prompt.txt")
    p.add_argument("--input-image", metavar="FILE", help="picture to edit; overrides the prompt file's Input: line")
    p.add_argument("--check", action="store_true", help="check the provider is ready (no paid job) and exit")
    p.add_argument("--provider", help=f"one of: {', '.join(gen_core.provider_names())}")
    p.add_argument("--dry-run", action="store_true", help="print the request it would send; send nothing (free)")
    p.add_argument("--resume", metavar="JOB_ID",
                   help="download a finished job from this apartment's log that wasn't saved (submits nothing)")
    a = p.parse_args()

    provider, caps = gen_core.load_provider(a.provider, "image")
    if a.check:
        return provider.preflight("image")
    if not a.apartment:
        sys.exit("Give --apartment DIR (or --check)")
    if a.resume:
        provider.preflight("image")
        return gen_core.resume_job(provider, "image", a.resume, a.apartment)

    prompt_file = a.prompt_file or os.path.join(a.apartment, "starting-image-prompt.txt")
    if not os.path.isfile(prompt_file):
        sys.exit(f"No prompt file at {prompt_file}. Save the approved prompt there first.")
    prompt, s = read_prompt_file(prompt_file)
    m = re.fullmatch(r"(\d+)x(\d+)", s["size"])
    if not m:
        sys.exit(f"Size must look like 1520x656, got '{s['size']}'")
    width, height = int(m.group(1)), int(m.group(2))
    for field, allowed in (("quality", caps.get("qualities")), ("complexity", caps.get("complexities"))):
        if allowed and s[field] not in allowed:
            sys.exit(f"{provider.NAME} doesn't support {field} '{s[field]}' (it takes {sorted(allowed)}).")

    req = {"prompt": prompt, "width": width, "height": height,
           "quality": s["quality"], "complexity": s["complexity"]}
    image = a.input_image or s.get("input")
    if prompt.lower().startswith(LEAD_IN.lower()):
        prompt = prompt[len(LEAD_IN):].strip()
    if image and not caps.get("input_image"):  # an adapter that ignored it would bill for the wrong thing
        if a.input_image:
            sys.exit(f"{provider.NAME} can't take an input image. Nothing was submitted.")
        print(f"NOTE: {provider.NAME} can't take an input image, so {image} is NOT sent: generating from the "
              "prompt alone. Perspective and frame will vary more.", flush=True)
        image = None
    if image:
        if not os.path.isfile(image):
            sys.exit(f"No input image at {image}. Nothing was submitted.")
        req["image"] = image
        req["prompt"] = prompt = f"{LEAD_IN} {prompt}"
    else:
        req["prompt"] = prompt
    if a.dry_run:
        return gen_core.dry_run(provider, "image", req, provider.estimate_usd("image", req))

    provider.preflight("image")
    gen_core.enforce_image_limits(a.apartment)

    seeds_dir = os.path.join(a.apartment, "seeds")
    out = os.path.join(seeds_dir, next_name(seeds_dir))
    entry = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "out": os.path.relpath(out, a.apartment),
             "size": s["size"], "quality": s["quality"], "complexity": s["complexity"],
             "estUsd": provider.estimate_usd("image", req), "prompt": prompt}
    if image:
        entry["input"] = image
    gen_core.run_job(provider, "image", req, out, a.apartment, entry)


if __name__ == "__main__":
    main()
