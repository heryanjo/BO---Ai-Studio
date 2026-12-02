"""Build the studio's original, shared simulation MP4 fixtures with FFmpeg."""

import argparse
import math
import os
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIZES = {"landscape": (768, 432), "portrait": (432, 768)}
DURATIONS = (5, 10, 15)
FPS = 24
RESOLUTIONS = {"": 432, "720p": 720, "1080p": 1080}


def render_planet(path, width, height):
    """Paint a ringed gas giant and star field; source artwork is entirely procedural."""
    radius = min(width, height) * 0.31
    pixels = bytearray(width * height * 3)
    tilt = -0.28
    cosine, sine = math.cos(tilt), math.sin(tilt)
    ring_flatness = 0.265
    for row in range(height):
        y = (row - height * 0.52) / radius
        for col in range(width):
            x = (col - width * 0.51) / radius
            distance = math.hypot(x, y)
            haze = math.exp(-0.95 * distance)
            red, green, blue = 3 + 4 * haze, 8 + 22 * haze, 16 + 22 * haze
            if distance < 1:
                depth = math.sqrt(1 - distance * distance)
                latitude = y * cosine - x * sine
                swirl = math.sin(9 * x + 4 * depth + 6 * latitude)
                bands = 0.79 + 0.12 * math.sin(23 * latitude + swirl)
                bands += 0.05 * math.sin(82 * latitude + 2.5 * swirl)
                light = max(0, -0.73 * x - 0.60 * y + 0.28 * depth)
                edge = max(0, 1 - depth) ** 3.6
                red = 4 + light * bands * 112 + edge * 36
                green = 16 + light * bands * 179 + edge * 58
                blue = 25 + light * bands * 152 + edge * 60
            elif distance < 1.20:
                glow = math.exp(-34 * (distance - 1)) * max(0.08, (-x - y) * 0.6)
                red += 32 * glow
                green += 126 * glow
                blue += 109 * glow

            ring_x, ring_y = x * cosine + y * sine, -x * sine + y * cosine
            ring_radius = math.hypot(ring_x, ring_y / ring_flatness)
            if 1.23 < ring_radius < 2.20 and (distance >= 1 or ring_y > 0):
                density = 0.6 + 0.18 * math.sin(94 * ring_radius)
                density += 0.14 * math.sin(213 * ring_radius)
                density *= min(1, (ring_radius - 1.23) * 14, (2.20 - ring_radius) * 6)
                if 1.74 < ring_radius < 1.81:
                    density *= 0.15
                warmth = max(0, min(1, (2.08 - ring_radius) * 1.9))
                shade = 0.66 + 0.25 * max(-1, min(1, -ring_x / 2))
                for_color = (95 + 134 * warmth, 189 + 29 * warmth, 187 - 28 * warmth)
                red, green, blue = (
                    base * (1 - density) + lit * shade * density
                    for base, lit in zip((red, green, blue), for_color)
                )
            offset = (row * width + col) * 3
            pixels[offset : offset + 3] = bytes(
                int(min(255, value)) for value in (red, green, blue)
            )

    stars = random.Random(415)
    for _ in range(width * height // 1000):
        col, row = stars.randrange(width), stars.randrange(height)
        if math.hypot(col - width * 0.51, row - height * 0.52) < 2.22 * radius:
            continue
        intensity = stars.randint(55, 154)
        offset = (row * width + col) * 3
        pixels[offset : offset + 3] = bytes((intensity - 12, intensity, intensity + 8))
    with path.open("wb") as out:
        out.write(f"P6\n{width} {height}\n255\n".encode("ascii"))
        out.write(pixels)


def build_orientation(ffmpeg, output, orientation, resolution, force):
    short_edge = RESOLUTIONS[resolution]
    long_edge = short_edge * 16 // 9
    width, height = (
        (long_edge, short_edge)
        if orientation == "landscape"
        else (short_edge, long_edge)
    )
    suffix = f"-{resolution}" if resolution else ""
    targets = {d: output / f"{orientation}-{d}{suffix}.mp4" for d in DURATIONS}
    needed = [d for d, target in targets.items() if force or not target.is_file()]
    if not needed:
        return
    command = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y"]
    with tempfile.TemporaryDirectory(dir=output) as directory:
        work = Path(directory)
        still = work / "original.ppm"
        source_width, source_height = SIZES[orientation]
        render_planet(still, source_width * 2, source_height * 2)
        master = work / "15.mp4"
        motion = (
            f"scale={source_width * 4}:{source_height * 4},"
            f"zoompan=z='1.02+0.00050*on':x='iw/2-iw/zoom/2':"
            f"y='ih/2-ih/zoom/2':d={15 * FPS}:s={width}x{height}:fps={FPS}"
        )
        subprocess.run(
            command
            + [
                "-i",
                str(still),
                "-vf",
                motion,
                "-c:v",
                "libx264",
                "-crf",
                "21",
                "-preset",
                "fast",
                "-pix_fmt",
                "yuv420p",
                "-bf",
                "0",
                "-movflags",
                "+faststart",
                str(master),
            ],
            check=True,
        )
        for seconds in needed:
            clip = work / f"{seconds}.mp4"
            if seconds != 15:
                subprocess.run(
                    command
                    + [
                        "-i",
                        str(master),
                        "-t",
                        str(seconds),
                        "-c",
                        "copy",
                        "-movflags",
                        "+faststart",
                        str(clip),
                    ],
                    check=True,
                )
            os.replace(clip, targets[seconds])
            print(f"Ready: {targets[seconds]}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "runtime" / "samples")
    parser.add_argument("--force", action="store_true", help="rebuild existing samples")
    args = parser.parse_args()
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        parser.exit(1, "Install FFmpeg with libx264 and add ffmpeg to PATH.\n")
    args.output.mkdir(parents=True, exist_ok=True)
    for orientation in SIZES:
        for resolution in RESOLUTIONS:
            build_orientation(ffmpeg, args.output, orientation, resolution, args.force)


if __name__ == "__main__":
    main()
