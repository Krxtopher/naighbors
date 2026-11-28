#!/usr/bin/env python
"""Frame and clip helpers for the apartment clips. Run with tools/.venv (it has imageio-ffmpeg).

  clip_tools.py first   clip.mp4 out.png        first frame
  clip_tools.py last    clip.mp4 out.png        last frame
  clip_tools.py seam    clip.mp4                SSIM of last frame vs first (1.0 = identical; loops want >= 0.95)
  clip_tools.py ssim    a.png b.png             SSIM between two images (any size; b is scaled to a)
  clip_tools.py settle  clip.mp4                SSIM of the frame 1.0 s from the end vs the last frame (low = still moving)
  clip_tools.py contact clip.mp4 out.png [n]    contact sheet of n evenly spaced frames (default 6), to view the motion
  clip_tools.py still   image out.mp4 [secs]    silent looping clip from a still image (default 4 s)
  clip_tools.py cuthold clip.mp4 [out.mp4] [silent_db] [--head=N] [--tail=N] [--dry-run]  straight-cut the frozen frames at either end of a clip
                                                (still frames, or slow ones over silence below silent_db, default -50); no fade.
                                                Without out.mp4 it only reports what it would cut. Try this before loopfade.
  clip_tools.py join    a.mp4 b.mp4             how hard the cut from a's last frame to b's first steps, vs their typical motion
  clip_tools.py loopfade clip.mp4 out.mp4 [secs] [trim]  cut video and audio to the same length (trim frames off each end, default 2;
                                                "H:T" trims the head and tail separately, e.g. to cut silence at either end),
                                                then crossfade the tail into the head, picture and sound (default 0.5 s)
  clip_tools.py info    clip.mp4                duration, size, audio?
  clip_tools.py head    image out.png x y size [px]   square crop of the character's head (x,y = top-left in source pixels), scaled to px (default 256)
  clip_tools.py palette image [n]               the n (default 8) dominant colours of the room, as hex with their share, to ground the banner colour choice
  clip_tools.py banner  hi lo                   contrast of the banner's cream text against a hi/lo gradient pair (hex); exits 1 if it fails

  clip_tools.py fluid   clip.mp4                share of held (duplicated) frames among moving frames; healthy <= ~0.15, stop-motion ~0.4+
  clip_tools.py smooth  clip.mp4 [out.mp4]      drop held frames and motion-interpolate back to 24 fps (keeps audio); default out = clip_smooth.mp4

head/palette/banner need Pillow (tools/.venv/bin/python -m pip install pillow; on Windows tools/.venv/Scripts/python).
"""
import os, re, subprocess, sys, tempfile

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()


def run(*args):
    return subprocess.run([FF, "-hide_banner", *args], capture_output=True, text=True)


def first(clip, out):
    run("-v", "error", "-y", "-i", clip, "-frames:v", "1", out)


def last(clip, out):
    run("-v", "error", "-y", "-sseof", "-0.1", "-i", clip, "-update", "1", "-frames:v", "1", out)


def ssim(a, b):
    r = run("-i", a, "-i", b, "-filter_complex", "[1][0]scale2ref[b][a];[a][b]ssim", "-f", "null", "-")
    m = re.search(r"All:([0-9.]+)", r.stderr)
    return float(m.group(1)) if m else None


def seam(clip):
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "a.png"), os.path.join(d, "b.png")
        first(clip, a)
        last(clip, b)
        return ssim(a, b)


def settle(clip):
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "a.png"), os.path.join(d, "b.png")
        run("-v", "error", "-y", "-sseof", "-1.0", "-i", clip, "-frames:v", "1", a)
        last(clip, b)
        return ssim(a, b)


def duration(clip):
    r = run("-i", clip)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else None


def contact(clip, out, n=6):
    cols = 3 if n <= 6 else 4
    rows = -(-n // cols)
    fps = n / duration(clip)
    run("-v", "error", "-y", "-i", clip, "-vf", f"fps={fps},scale=420:-1,tile={cols}x{rows}", "-frames:v", "1", out)


def _diffs(clip):
    """Mean absolute difference between consecutive frames (small grey copy). d[i] is frame i -> i+1."""
    import numpy as np
    raw = subprocess.run([FF, "-v", "error", "-i", clip, "-vf", "scale=272:120,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, 120, 272).astype(float)
    return np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))


def _held(d):
    """Indices of frames that are (near-)copies of the previous frame while the picture around them is moving."""
    return [i + 1 for i in range(1, len(d) - 1) if d[i] < 0.3 * max(d[i - 1], d[i + 1]) and max(d[i - 1], d[i + 1]) > 0.15]


def fluid(clip):
    d = _diffs(clip)
    active = sum(1 for i in range(1, len(d) - 1) if max(d[i - 1], d[i], d[i + 1]) > 0.15)
    return len(_held(d)) / max(active, 1)


def smooth(clip, out):
    """The video model sometimes emits every frame twice (12 fps of motion in a 24 fps file = stop-motion look).
    Drop the held frames, then let motion interpolation rebuild the missing in-betweens. Audio is copied untouched."""
    held = _held(_diffs(clip))
    if not held:
        return 0
    expr = "not(" + "+".join(f"eq(n\\,{n})" for n in held) + ")"
    vf = f"select='{expr}',minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"
    tmp = out + ".v.mp4"
    run("-v", "error", "-y", "-i", clip, "-vf", vf, "-fps_mode", "vfr", "-an", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", tmp)
    r = run("-v", "error", "-y", "-i", tmp, "-i", clip, "-map", "0:v", "-map", "1:a?", "-c", "copy", "-shortest", out)
    os.remove(tmp)
    return len(held)


def _frame_db(clip, nframes, fps=24, rate=24000):
    """Loudness (dBFS RMS, mono) of the audio under each video frame; None if the clip has no audio."""
    import numpy as np
    pcm = subprocess.run([FF, "-v", "error", "-i", clip, "-map", "0:a", "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"],
                         capture_output=True).stdout
    if not pcm:
        return None, None
    a = np.frombuffer(pcm, np.int16).astype(float) / 32768
    step = rate // fps
    db = [20 * np.log10(np.sqrt(np.mean(a[i * step:(i + 1) * step] ** 2)) + 1e-9) if i * step < len(a) else -180.0
          for i in range(nframes)]
    return np.array(db), a


def _zero_cross(a, t, rate=24000, window=0.002):
    """The time of the zero crossing nearest t (within +-window s), so a straight audio cut doesn't click."""
    import numpy as np
    i, w = int(round(t * rate)), int(window * rate)
    lo, hi = max(i - w, 1), min(i + w, len(a) - 1)
    if lo >= hi:
        return t
    seg = a[lo - 1:hi]
    xs = np.where(np.signbit(seg[:-1]) != np.signbit(seg[1:]))[0] + lo
    return (xs[np.argmin(np.abs(xs - i))] / rate) if len(xs) else t


def cuthold(clip, out, silent_db=-50.0, dry=False, head=None, tail=None):
    """Cut the frozen frames at either end of a loop with a straight cut (no fade), picture and sound.

    The video model often eases into its first frame and holds its last, which a loop shows as a freeze at
    the seam. A frame is dropped from an end when it's still (it moves less than a quarter of the clip's
    median frame-to-frame change), or when it's only slow (under half the median) and the audio under it is
    silent (below silent_db). Dropping stops at the first frame that moves, or that's slow but has sound.    The audio is cut at the same moments, snapped to the nearest zero crossing (within 2 ms) so it doesn't
    click. Returns a report dict; with dry=True it only reports.
    """
    import numpy as np
    fps = 24
    d = _diffs(clip)
    n = len(d) + 1
    med = float(np.median(d))
    still, slow = 0.25 * med, 0.5 * med
    db, pcm = _frame_db(clip, n)
    quiet = (lambda i: db is not None and db[i] < silent_db)
    held = lambda move, i: move < still or (move < slow and quiet(i))

    # Don't drop an end frame just because it jumps into its neighbour: that frame is usually the reference
    # image, and it matches the clip next door better than the generated frame after it (den working_out:
    # dropping it made the join from working_loop 2.47 -> 3.54).
    h = 0                                   # frame h is the first frame kept
    while h < n // 3 and held(d[h], h):     # frame h barely changes into h+1
        h += 1
    t = 0                                   # t frames come off the end
    while t < n // 3 and held(d[n - 2 - t], n - 1 - t):   # frame n-1-t barely changes from the one before
        t += 1
    # Manual override, for a hold the rules miss: e.g. a clip whose long held pose drags the median down, a
    # first frame that jumps out of the reference image, or a steady hum under frames that don't move.
    h = h if head is None else int(head)
    t = t if tail is None else int(tail)
    keep = n - h - t
    report = {"frames": n, "median_motion": round(med, 2), "head_cut": h, "tail_cut": t, "kept": keep,
              "secs": round(keep / fps, 3)}
    if dry or (h == 0 and t == 0):
        return report
    v0, v1 = h / fps, (n - t) / fps
    graph = f"[0:v]trim=start={v0:.6f}:end={v1:.6f},setpts=PTS-STARTPTS[v]"
    maps = ["-map", "[v]"]
    if pcm is not None:
        a0, a1 = _zero_cross(pcm, v0), _zero_cross(pcm, v1)
        graph += f";[0:a]atrim=start={a0:.6f}:end={a1:.6f},asetpts=PTS-STARTPTS[a]"
        maps += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    r = run("-v", "error", "-y", "-i", clip, "-filter_complex", graph, *maps,
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out)
    if r.returncode:
        raise SystemExit(r.stderr.strip()[-2000:])
    report["seam"] = round(seam(out), 3)
    return report


def join(a, b):
    """How hard the cut from clip a's last frame to clip b's first frame steps, against each clip's own
    typical frame-to-frame change. (step, median a, median b); a step near the medians reads as motion."""
    import numpy as np
    def ends(clip):
        raw = subprocess.run([FF, "-v", "error", "-i", clip, "-vf", "scale=272:120,format=gray", "-f", "rawvideo", "-"],
                             capture_output=True).stdout
        f = np.frombuffer(raw, np.uint8).reshape(-1, 120, 272).astype(float)
        return f[0], f[-1]
    step = float(np.abs(ends(b)[0] - ends(a)[1]).mean())
    return step, float(np.median(_diffs(a))), float(np.median(_diffs(b)))


def stream_duration(clip, kind):
    """Decoded length of the clip's video ('v') or audio ('a') stream, in seconds (None if it has none)."""
    r = run("-i", clip, "-map", f"0:{kind}", "-f", "null", "-")
    times = re.findall(r"time=(\d+):(\d+):([\d.]+)", r.stderr)
    return int(times[-1][0]) * 3600 + int(times[-1][1]) * 60 + float(times[-1][2]) if times and r.returncode == 0 else None


def loopfade(clip, out, secs=0.5, trim=2):
    """Make a loop seamless by crossfading its tail into its head, picture and sound together.

    First both streams are cut to the same length: `trim` frames come off each end ("H:T" trims H frames
    off the head and T off the tail, e.g. to cut silence the model left at either end), and the longer
    stream loses whatever it has past the shorter one. (The video model's audio often ends a few tens of ms before
    its picture, which a native loop plays as a gap of silence on every pass.) Then the last `secs` of that
    segment are crossfaded into its first `secs`, so the end flows straight into the start. Picture and
    sound come out the same length, a whole number of frames.

    The first frame is the clip's frame at about trim + secs, not frame 0, so keep both small to stay close
    to the pose the clips around it expect.
    """
    fps = 24
    vdur, adur = stream_duration(clip, "v"), stream_duration(clip, "a")
    if not vdur:
        raise SystemExit(f"{clip} has no video")
    head_t, _, tail_t = str(trim).partition(":")
    start, tail = int(head_t) / fps, int(tail_t or head_t) / fps
    usable = min(vdur, adur) if adur else vdur
    n = int((usable - start - tail) * fps)       # whole frames in the cut segment
    k = max(1, round(float(secs) * fps))          # whole frames in the crossfade
    if n <= 3 * k:
        raise SystemExit(f"{clip} is too short to crossfade {secs} s ({usable:.2f} s usable)")
    seg, d = n / fps, k / fps
    end = start + seg
    graph = (f"[0:v]trim=start={start:.6f}:end={end:.6f},setpts=PTS-STARTPTS,split[v1][v2];"
             f"[v1]trim=start={d:.6f},setpts=PTS-STARTPTS[vmain];[v2]trim=end={d:.6f},setpts=PTS-STARTPTS[vhead];"
             f"[vmain][vhead]xfade=transition=fade:duration={d:.6f}:offset={seg - 2 * d:.6f},format=yuv420p[v]")
    maps = ["-map", "[v]"]
    if adur:
        # Equal-power curves, so a sound that runs through the seam doesn't dip in the middle of the fade.
        graph += (f";[0:a]atrim=start={start:.6f}:end={end:.6f},asetpts=PTS-STARTPTS,asplit[a1][a2];"
                  f"[a1]atrim=start={d:.6f},asetpts=PTS-STARTPTS[amain];[a2]atrim=end={d:.6f},asetpts=PTS-STARTPTS[ahead];"
                  f"[amain][ahead]acrossfade=d={d:.6f}:c1=qsin:c2=qsin[a]")
        maps += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    r = run("-v", "error", "-y", "-i", clip, "-filter_complex", graph, *maps,
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-t", f"{seg - d:.6f}", out)
    if r.returncode:
        raise SystemExit(r.stderr.strip()[-2000:])
    return stream_duration(out, "v"), stream_duration(out, "a")


def still(image, out, secs=4):
    run("-v", "error", "-y", "-loop", "1", "-framerate", "24", "-i", image, "-t", str(secs),
        # Keep the frame's own size (it comes from the clips: 1088x480 Image Studio, 960x416 fal), so the
        # still lines up with the clips it sits between. Only round to even dimensions for yuv420p.
        "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", out)


def info(clip):
    r = run("-i", clip)
    return "\n".join(l.strip() for l in r.stderr.splitlines() if "Duration" in l or "Stream" in l)


def head(image, out, x, y, size, px=256):
    from PIL import Image
    im = Image.open(image).convert("RGB")
    if x < 0 or y < 0 or x + size > im.width or y + size > im.height:
        sys.exit(f"crop {x},{y},{size} falls outside the {im.width}x{im.height} image")
    im.crop((x, y, x + size, y + size)).resize((px, px), Image.LANCZOS).save(out)


def palette(image, n=8):
    from PIL import Image
    im = Image.open(image).convert("RGB")
    im.thumbnail((200, 200))
    q = im.quantize(colors=n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    total = im.width * im.height
    return [("#%02x%02x%02x" % tuple(pal[i * 3:i * 3 + 3]), c / total) for c, i in sorted(q.getcolors(), reverse=True)]


def _lum(hexc):
    h = hexc.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


CREAM = "#fff8e6"   # the banner's text colour (index.html .info)


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    if cmd == "first":
        first(*args)
    elif cmd == "last":
        last(*args)
    elif cmd == "seam":
        print(f"seam SSIM {seam(args[0])}")
    elif cmd == "ssim":
        print(f"SSIM {ssim(args[0], args[1])}")
    elif cmd == "settle":
        print(f"settle SSIM {settle(args[0])}")
    elif cmd == "contact":
        contact(args[0], args[1], int(args[2]) if len(args) > 2 else 6)
    elif cmd == "fluid":
        f = fluid(args[0])
        print(f"held-frame share {f:.2f} -> {'OK' if f <= 0.15 else 'STOP-MOTION (run: clip_tools.py smooth)'}")
    elif cmd == "smooth":
        o = args[1] if len(args) > 1 else args[0].replace(".mp4", "_smooth.mp4")
        n = smooth(args[0], o)
        print(f"dropped {n} held frames -> {o}; held-frame share now {fluid(o):.2f}")
    elif cmd == "join":
        s, ma, mb = join(args[0], args[1])
        print(f"join step {s:.2f} (typical motion: {ma:.2f} in {os.path.basename(args[0])}, {mb:.2f} in {os.path.basename(args[1])})"
              # 3x the busier clip's motion, but never under 1.5: in a very still clip (a sulk, a nap) 3x its
              # tiny motion would flag steps nobody can see (den needs-you_loop seam: 1.16, SSIM 0.963).
              f" -> {'OK' if s <= max(3 * max(ma, mb), 1.5) else 'JUMP'}")
    elif cmd == "cuthold":
        dry = "--dry-run" in args
        opt = {k[2:]: int(v) for k, _, v in (x.partition("=") for x in args if x.startswith(("--head=", "--tail=")))}
        args = [x for x in args if x != "--dry-run" and not x.startswith(("--head=", "--tail="))]
        r = cuthold(args[0], args[1] if len(args) > 1 else None, float(args[2]) if len(args) > 2 else -50.0,
                    dry or len(args) < 2, opt.get("head"), opt.get("tail"))
        print(f"{r['frames']} frames, median motion {r['median_motion']}: cut {r['head_cut']} frozen frames off the head, "
              f"{r['tail_cut']} off the tail -> {r['kept']} frames ({r['secs']} s)"
              + (f"; seam SSIM now {r['seam']} -> {args[1]}" if "seam" in r else " (nothing written)"))
    elif cmd == "loopfade":
        v, a = loopfade(args[0], args[1], args[2] if len(args) > 2 else 0.5, args[3] if len(args) > 3 else 2)
        print(f"crossfaded the seam -> {args[1]} (video {v:.3f} s, audio {a or 0:.3f} s); seam SSIM now {seam(args[1])}")
    elif cmd == "still":
        still(args[0], args[1], args[2] if len(args) > 2 else 4)
    elif cmd == "info":
        print(info(args[0]))
    elif cmd == "head":
        head(args[0], args[1], *map(int, args[2:]))
    elif cmd == "palette":
        for c, share in palette(args[0], int(args[1]) if len(args) > 1 else 8):
            print(f"{c}  {share:5.1%}")
    elif cmd == "banner":
        hi, lo = args
        ch, cl = contrast(CREAM, hi), contrast(CREAM, lo)
        # The text sits over the gradient, mostly towards the lower colour; the bottom must be readable, the top not washed out.
        ok = cl >= 4.5 and ch >= 2.0
        print(f"hi {hi} contrast {ch:.1f} (want >= 2.0) | lo {lo} contrast {cl:.1f} (want >= 4.5) -> {'OK' if ok else 'FAIL'}")
        sys.exit(0 if ok else 1)
    else:
        sys.exit(__doc__)
