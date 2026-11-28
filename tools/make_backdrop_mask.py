#!/usr/bin/env python3
"""Build the click mask for the city backdrop: which parts are sky, trees or the rest of the city.

Writes assets/city-backdrop-1b-mask.png, a greyscale PNG at 1/SCALE of the backdrop's size:
0 = city, 128 = tree, 255 = sky. index.html reads it to pick a sound for a click on the backdrop.

- Sky is everything above SKYLINE, a hand-traced line over the rooftops and towers, in backdrop
  pixels (the towers glow in the same pinks as the sky, so colour alone can't tell them apart).
- Trees are the green pixels below it (the only green in the picture), smoothed so the gaps between
  leaves count too.

A new backdrop needs a new SKYLINE and a check of the tree colours: run with --preview to write an
overlay to look at. Needs ffmpeg. No network, no cost.

  python3 tools/make_backdrop_mask.py [--preview /tmp/mask-preview.png]
"""
import argparse, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "city-backdrop-1b.png")
OUT = os.path.join(ROOT, "assets", "city-backdrop-1b-mask.png")
SCALE = 4
CITY, TREE, SKY = 0, 128, 255
MIN_TREE_CELLS = 14   # tree cells needed within a 7x7 neighbourhood, or it's a speck

# (x, y) along the top of the city, left to right, in backdrop pixels (1312 x 2267).
SKYLINE = [(x, y + 400) for x, y in [
    (0, 310), (45, 265), (55, 255), (65, 270), (100, 300), (102, 450), (130, 430), (150, 420), (178, 440),
    (200, 500), (230, 500), (265, 455), (300, 455), (330, 420), (345, 415), (360, 440), (385, 450),
    (405, 405), (430, 405), (450, 440), (485, 400), (495, 305), (540, 305), (555, 365), (575, 370),
    (590, 440), (625, 290), (645, 150), (665, 105), (675, 40), (685, 105), (705, 150), (725, 250),
    (740, 420), (755, 345), (795, 340), (800, 300), (830, 300), (840, 340), (865, 470), (895, 470),
    (915, 400), (930, 385), (950, 400), (965, 400), (975, 315), (1005, 300), (1015, 285), (1025, 300),
    (1050, 320), (1052, 490), (1090, 480), (1110, 400), (1125, 365), (1140, 400), (1160, 430),
    (1180, 440), (1188, 260), (1210, 180), (1222, 110), (1235, 180), (1262, 260), (1262, 400),
    (1290, 370), (1312, 360),
]]


def skyline_y(x):
    for (x0, y0), (x1, y1) in zip(SKYLINE, SKYLINE[1:]):
        if x0 <= x <= x1:
            return y0 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return SKYLINE[-1][1]


def is_green(r, g, b):
    # Sunset-lit foliage is olive: little blue, and green close to red. Lit windows are redder (g < 0.7 r).
    return g >= r * 0.75 and b <= g * 0.65 and 20 < g and r < 190


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--preview", metavar="PNG", help="also write the mask tinted over the backdrop")
    a = p.parse_args()
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", SRC], capture_output=True, text=True, check=True).stdout
    W, H = map(int, probe.strip().split(","))
    w, h = W // SCALE, H // SCALE
    rgb = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-vf", f"scale={w}:{h}:flags=area",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    green = [is_green(*rgb[i * 3:i * 3 + 3]) for i in range(w * h)]
    # Majority over a 5x5 neighbourhood: fills the gaps between leaves, drops stray green pixels.
    mask = bytearray(w * h)
    for y in range(h):
        for x in range(w):
            if y * SCALE < skyline_y((x + 0.5) * SCALE):
                mask[y * w + x] = SKY
                continue
            n = t = 0
            for yy in range(max(0, y - 2), min(h, y + 3)):
                for xx in range(max(0, x - 2), min(w, x + 3)):
                    n += 1; t += green[yy * w + xx]
            mask[y * w + x] = TREE if t * 2 > n else CITY

    def count(m, x, y, r):   # tree cells within r of (x, y)
        return sum(m[yy * w + xx] == TREE for yy in range(max(0, y - r), min(h, y + r + 1))
                   for xx in range(max(0, x - r), min(w, x + r + 1)))
    # Drop specks (a warm lit window can pass as green), then grow the trees a cell to cover shaded leaf edges.
    cleaned = bytearray(mask)
    for y in range(h):
        for x in range(w):
            if mask[y * w + x] == TREE and count(mask, x, y, 3) < MIN_TREE_CELLS:
                cleaned[y * w + x] = CITY
    mask = bytearray(cleaned)
    for y in range(h):
        for x in range(w):
            if cleaned[y * w + x] == CITY and count(cleaned, x, y, 1):
                mask[y * w + x] = TREE
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{w}x{h}", "-i", "-",
                    OUT], input=bytes(mask), check=True)
    print(f"wrote {os.path.relpath(OUT, ROOT)} ({w}x{h}); tree {sum(m == TREE for m in mask) / len(mask):.0%}, "
          f"sky {sum(m == SKY for m in mask) / len(mask):.0%}")
    if a.preview:
        # Sky tinted blue, trees red, city as it is.
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-i", OUT, "-filter_complex",
                        f"[1]scale={W}:{H}:flags=neighbor,format=gray,split[m1][m2];"
                        "[m1]format=rgb24,lutrgb=r='if(eq(val,128),255,0)':g=0:b='if(eq(val,255),255,0)'[tint];"
                        "[m2]lut='if(gt(val,0),150,0)'[al];[tint][al]alphamerge[ov];[0][ov]overlay",
                        a.preview], check=True)
        print(f"preview {a.preview}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
