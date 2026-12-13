"""Generates the example GIFs in this folder (64x64, looping).

Usage: python examples/generate.py   (needs Pillow, which pixel-webui already depends on)
"""
import colorsys
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

N = 64
OUT = Path(__file__).parent
TAU = 2 * math.pi


def hsv(h, s, v):
    return tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h % 1, s, v))


def save(name, frames, ms):
    frames = [f.quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    frames[0].save(OUT / name, save_all=True, append_images=frames[1:], duration=ms, loop=0, optimize=True)
    print(f"{name}: {len(frames)} frames, {(OUT / name).stat().st_size // 1024} KB")


def fire():
    rng = random.Random(1)
    heat = [[0.0] * N for _ in range(N + 2)]
    frames = []
    for t in range(132):
        for x in range(N):
            heat[N][x] = heat[N + 1][x] = rng.random() ** 0.6
        for y in range(N):
            for x in range(N):
                s = heat[y + 1][x] + heat[y + 1][(x - 1) % N] + heat[y + 1][(x + 1) % N] + heat[y + 2][x]
                heat[y][x] = max(0.0, s / 4.0 - 0.018)
        if t < 100:
            continue  # let the flames build up
        img = Image.new("RGB", (N, N))
        img.putdata([(min(255, int(h * 3 * 255)), min(255, int(max(0, h * 3 - 1) * 255)),
                      min(255, int(max(0, h * 3 - 2) * 200))) for row in heat[:N] for h in row])
        frames.append(img)
    save("fire.gif", frames, 50)


def starfield():
    rng = random.Random(3)
    stars = [(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.random()) for _ in range(90)]
    frames = []
    count = 40
    for t in range(count):
        img = Image.new("RGB", (N, N), (2, 2, 14))
        d = ImageDraw.Draw(img)
        for sx, sy, phase in stars:
            z = 1 - ((phase + t / count) % 1) * 0.95  # every star flies in once per loop
            x, y = int(32 + sx / z * 14), int(32 + sy / z * 14)
            b = int(255 * min(1, (1 - z) * 1.4))
            size = 1 if z > 0.3 else 2
            if 0 <= x < N and 0 <= y < N:
                d.rectangle([x, y, x + size - 1, y + size - 1], fill=(b, b, min(255, b + 50)))
        frames.append(img)
    save("starfield.gif", frames, 50)


def digital_rain():
    rng = random.Random(5)
    count = 32
    drops = [(x, rng.randrange(N), rng.choice([1, 2, 2, 3]), rng.randint(6, 18)) for x in range(0, N, 3)]
    glyphs = [[rng.random() < 0.55 for _ in range(N)] for _ in range(N)]
    frames = []
    for t in range(count):
        img = Image.new("RGB", (N, N), (0, 6, 2))
        px = img.load()
        for x, start, speed, length in drops:
            head = (start + t * speed * 2) % N  # speed*2*count is a multiple of N: seamless loop
            for i in range(length):
                y = (head - i) % N
                if not glyphs[y][x] and i:
                    continue
                g = int(255 * (1 - i / length))
                color = (200, 255, 200) if i == 0 else (0, g, g // 4)
                for dx in (0, 1):
                    px[(x + dx) % N, y] = color
        frames.append(img)
    save("digital-rain.gif", frames, 70)


def heartbeat():
    shape = ["..XX...XX..", ".XXXX.XXXX.", "XXXXXXXXXXX", "XXXXXXXXXXX", "XXXXXXXXXXX",
             ".XXXXXXXXX.", "..XXXXXXX..", "...XXXXX...", "....XXX....", ".....X....."]
    count = 24
    frames = []
    for t in range(count):
        # two quick beats, then a pause
        p = t / count
        beat = max(math.exp(-((p - 0.1) * 18) ** 2), 0.7 * math.exp(-((p - 0.3) * 18) ** 2))
        cell = 4 + beat * 1.2
        img = Image.new("RGB", (N, N), (18, 4, 22))
        d = ImageDraw.Draw(img)
        for r in range(0, N, 8):  # soft glow rings
            d.ellipse([32 - r, 32 - r, 32 + r, 32 + r], outline=(int(30 + 60 * beat * (1 - r / 64)), 6, 30))
        w = len(shape[0]) * cell
        for row, line in enumerate(shape):
            for col, ch in enumerate(line):
                if ch == "X":
                    x0 = 32 - w / 2 + col * cell
                    y0 = 33 - len(shape) * cell / 2 + row * cell
                    d.rectangle([round(x0), round(y0), round(x0 + cell) - 1, round(y0 + cell) - 1],
                                fill=(int(200 + 55 * beat), int(30 + row * 6), int(70 + row * 4)))
        frames.append(img)
    save("heartbeat.gif", frames, 60)


def rainbow_plasma():
    count = 30
    frames = []
    for t in range(count):
        a = t / count * TAU
        img = Image.new("RGB", (N, N))
        px = img.load()
        for y in range(N):
            for x in range(N):
                v = (math.sin(x / 8 + a) + math.sin((y / 6) + 2 * a) + math.sin((x + y) / 12 - a)
                     + math.sin(math.hypot(x - 32, y - 32) / 6 - a))
                px[x, y] = hsv(v / 8 + t / count, 0.85, 0.95)
        frames.append(img)
    save("rainbow-plasma.gif", frames, 60)


if __name__ == "__main__":
    fire()
    starfield()
    digital_rain()
    heartbeat()
    rainbow_plasma()
