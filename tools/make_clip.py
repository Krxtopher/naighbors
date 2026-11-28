#!/usr/bin/env python3
"""Generate one apartment clip through a video provider (tools/providers/).

Each run submits ONE paid job. Every job is logged to jobs.jsonl next to the output file, and
the limits in tools/clip_limits.json are enforced before anything is sent:

  max_takes_per_clip       jobs allowed for one clip (a take is a job, kept or rejected)
  max_jobs_per_apartment   video jobs allowed in one apartment folder

A job counts from the moment it is submitted, even if the process is killed before it finishes.
Jobs the provider reports as not billed (e.g. no GPU capacity) are not counted.
Output names are normalized, so working_loop_r1.mp4, working_loop_b.mp4 and working_loop_v2.mp4 all count
as the clip `working_loop`.

Provider: --provider, else $NAIGHBORS_PROVIDER, else fal. See tools/providers/README.md.

  python3 tools/make_clip.py --check                                 # is the provider ready? (free)
  python3 tools/make_clip.py --start k_working.webp --end k_working.webp \\
      --prompt-file prompt.txt --out apartment-assets/cozy-loft/working_loop.mp4 --duration 5
  python3 tools/make_clip.py --status apartment-assets/plant-flat        # usage against the limits, est. spend
  python3 tools/make_clip.py --out apartment-assets/cozy-loft/working_loop.mp4 --resume <jobId>  # re-fetch, no new job
"""
import argparse, os, random, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_core  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--status", metavar="DIR", help="show job usage for an apartment folder and exit")
    p.add_argument("--check", action="store_true", help="check the provider is ready (no paid job) and exit")
    p.add_argument("--provider", help=f"one of: {', '.join(gen_core.provider_names())}")
    p.add_argument("--dry-run", action="store_true", help="print the request it would send; send nothing (free)")
    p.add_argument("--prompt")
    p.add_argument("--prompt-file")
    p.add_argument("--out")
    p.add_argument("--start")
    p.add_argument("--end")
    p.add_argument("--duration", type=int, default=5)
    p.add_argument("--megapixels", type=float, default=0.5)
    p.add_argument("--seed", type=int, default=random.randint(0, 2**31))
    p.add_argument("--resume", metavar="JOB_ID",
                   help="download a finished job logged in --out's folder that wasn't saved (submits nothing)")
    a = p.parse_args()

    if a.status:
        return gen_core.show_status(a.status)
    provider, caps = gen_core.load_provider(a.provider, "video")
    if a.check:
        lo, hi = caps["durations"]
        print(f"{provider.NAME}: clips {lo}-{hi} s, frames {sorted(caps['frames'])}, seed {'yes' if caps['seed'] else 'no'}")
        return provider.preflight("video")
    if not a.out:
        sys.exit("Give --out (or --status DIR, or --check)")
    if a.resume:
        provider.preflight("video")
        return gen_core.resume_job(provider, "video", a.resume, os.path.dirname(os.path.abspath(a.out)))

    if a.prompt_file:
        with open(a.prompt_file, encoding="utf-8") as f:
            prompt = f.read().strip()
    elif a.prompt is not None:
        prompt = a.prompt
    else:
        sys.exit("Give --prompt or --prompt-file")

    lo, hi = caps["durations"]
    if not lo <= a.duration <= hi:
        sys.exit(f"{provider.NAME} renders {lo}-{hi} s clips; --duration {a.duration} is outside that. "
                 "Nothing was submitted. Change the duration (and the S.SS in the prompt's alignment line).")
    frames = {(False, False): "none", (True, False): "start", (False, True): "end", (True, True): "both"}[
        (bool(a.start), bool(a.end))]
    if frames not in caps["frames"]:
        sys.exit(f"{provider.NAME} can't do frames='{frames}' (it supports {sorted(caps['frames'])}). Nothing was submitted.")
    for path in (a.start, a.end):
        if path and not os.path.isfile(path):
            sys.exit(f"No such frame: {path}")

    req = {"prompt": prompt, "start": a.start, "end": a.end, "duration": a.duration,
           "seed": a.seed, "megapixels": a.megapixels}
    if a.dry_run:
        return gen_core.dry_run(provider, "video", req, provider.estimate_usd("video", req))

    provider.preflight("video")
    gen_core.enforce_clip_limits(a.out)
    entry = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "out": os.path.basename(a.out), "seed": a.seed,
             "duration": a.duration, "megapixels": a.megapixels, "start": a.start, "end": a.end,
             "estUsd": provider.estimate_usd("video", req), "prompt": prompt}
    gen_core.run_job(provider, "video", req, a.out, os.path.dirname(os.path.abspath(a.out)), entry)


if __name__ == "__main__":
    main()
