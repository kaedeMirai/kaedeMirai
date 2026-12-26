"""Looping procedural black-hole artwork driven by GitHub commit contributions."""
import argparse
import json
import math
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
    }
  }
}
"""


def github_commits(username: str, days: int = 30) -> int:
    token = os.environ.get("SINGULARITY_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("Set SINGULARITY_TOKEN or GITHUB_TOKEN, or use --commits for an offline preview.")
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=days)
    variables = {"login": username, "from": start.isoformat(), "to": end.isoformat()}
    data = json.dumps({"query": QUERY, "variables": variables}).encode()
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "github-singularity"}
    req = urllib.request.Request("https://api.github.com/graphql", data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError("; ".join(error["message"] for error in result["errors"]))
    user = result["data"]["user"]
    if user is None:
        raise RuntimeError(f"GitHub user not found: {username}")
    return int(user["contributionsCollection"]["totalCommitContributions"])


def activity(commits: int) -> float:
    return float(np.clip(np.log1p(commits) / np.log1p(180), 0, 1))


def gaussian(x, center, width):
    return np.exp(-0.5 * ((x - center) / width) ** 2)


class Singularity:
    def __init__(self, width: int, height: int, commits: int, seed: int = 42):
        self.w, self.h = width, height
        self.energy = activity(commits)
        self.rng = np.random.default_rng(seed)
        self.scale = height / 340
        self.cx, self.cy = width / 2, height * 0.48
        y, x = np.indices((height, width), dtype=np.float32)
        x, y = (x - self.cx) / self.scale, (y - self.cy) / self.scale
        # A slight tilt prevents the image from feeling perfectly symmetric.
        tilt = -0.105
        self.x = x * np.cos(tilt) + y * np.sin(tilt)
        self.y = -x * np.sin(tilt) + y * np.cos(tilt)
        self.r = np.hypot(self.x, self.y)
        self.theta = np.arctan2(self.y, self.x)
        self.disk_r = np.hypot(self.x, (self.y - 14) / 0.195)
        self.disk_theta = np.arctan2((self.y - 14) / 0.195, self.x)
        self.shadow = 84
        self.hole = self.r < self.shadow
        self.bg = self.make_background()
        n = round(220 + 900 * self.energy)
        self.p_radius = self.rng.uniform(94, 290, n)
        self.p_phase = self.rng.uniform(0, 2 * np.pi, n)
        self.p_turns = np.clip(np.round(3.2 * (110 / self.p_radius) ** 1.4), 1, 4)
        self.p_brightness = self.rng.uniform(0.25, 1.0, n)
        self.p_size = self.rng.choice([0.45, 0.7, 1.0, 1.5], n, p=[0.35, 0.4, 0.2, 0.05])

    def make_background(self):
        image = Image.new("RGB", (self.w, self.h), (3, 5, 9))
        d = ImageDraw.Draw(image)
        # Sparse, softly colored stars; the shadow occludes the ones behind it.
        for _ in range(round(330 * self.w / 900)):
            x, y = self.rng.uniform(0, self.w), self.rng.uniform(0, self.h)
            intensity = int(13 + 115 * self.rng.random() ** 3)
            col = (int(intensity * .78), int(intensity * .88), intensity)
            d.point((int(x), int(y)), fill=col)
            if intensity > 106:
                d.point((int(x) + 1, int(y)), fill=(30, 34, 41))
        bg = np.asarray(image).astype(np.float32) / 255
        bg[self.hole] = 0.004
        halo = gaussian(self.r, 90, 75) * .045
        bg += halo[..., None] * np.array([.50, .19, .10], np.float32)
        bg[self.hole] = 0.004
        return bg

    def turbulence(self, radius, angle, t):
        # Integer angular and temporal frequencies make the last-to-first transition seamless.
        a = angle - t
        v = (0.32 * np.sin(5 * a + radius * .15 + 2 * np.sin(3 * a - radius * .045))
             + 0.23 * np.sin(13 * angle - 2 * t + radius * .26)
             + 0.15 * np.sin(23 * angle - 3 * t - radius * .38)
             + 0.1 * np.cos(7 * angle - t + radius * .61))
        return np.clip(.62 + v, .05, 1.35)

    def particles(self, t):
        layer = Image.new("RGB", (self.w, self.h))
        draw = ImageDraw.Draw(layer)
        theta = self.p_phase + t * self.p_turns
        px = self.p_radius * np.cos(theta)
        py = 14 + .195 * self.p_radius * np.sin(theta)
        tilt = -0.105
        for i in np.argsort(self.p_radius)[::-1]:
            if np.hypot(px[i], py[i]) < self.shadow and np.sin(theta[i]) < 0:
                continue
            x = self.cx + self.scale * (px[i] * np.cos(tilt) - py[i] * np.sin(tilt))
            y = self.cy + self.scale * (px[i] * np.sin(tilt) + py[i] * np.cos(tilt))
            intensity = self.p_brightness[i] * (.45 + .55 * self.energy) * (.8 + .2 * np.cos(theta[i]))
            color = (int(255 * intensity), int(145 * intensity), int(65 * intensity))
            s = max(.5, self.p_size[i] * self.scale)
            draw.ellipse((x - s, y - s * .55, x + s, y + s * .55), fill=color)
        return np.asarray(layer, dtype=np.float32) / 255

    def frame(self, t: float) -> Image.Image:
        x, y, r, a = self.x, self.y, self.r, self.theta
        energy = .70 + 1.10 * self.energy
        # A stylized lensed image of the far-side accretion disk.
        top = 1 / (1 + np.exp(np.clip((y + 3) / 12, -60, 60)))
        arc_radius = 92 + 13 * np.maximum(0, -np.sin(a))
        arc = gaussian(r, arc_radius, 4.2) + .36 * gaussian(r, arc_radius + 7, 8)
        arc += .16 * gaussian(r, arc_radius + 17, 15)
        arc *= (.18 + .82 * top) * (.65 + .35 * np.cos(a + .8)) * (r > self.shadow)
        arc *= .3 + self.turbulence(r, a, t)
        photon = gaussian(r, 85.5, 1.25) * (.3 + .7 * top) * (r >= self.shadow)
        # Foreshortened disk, with its back half hidden by the event horizon.
        dr, da = self.disk_r, self.disk_theta
        inner = np.clip((dr - 88) / 15, 0, 1)
        outer = np.exp(-((dr - 112) / 130) ** 2) * np.clip((310 - dr) / 65, 0, 1)
        bands = (.55 + .26 * np.sin(dr * .31 + 2 * np.sin(da * 3 - t))
                 + .19 * np.sin(dr * .78 - da * 5 + t))
        disk = inner * outer * np.maximum(bands, .03) * self.turbulence(dr, da, t)
        disk *= np.where(self.hole & (y < 14), 0, 1)
        disk *= .65 + .35 * (1 + np.cos(da + .35)) / 2
        hot = disk * gaussian(dr, 115, 35)
        # Black hole shadow remains dark except for the foreground disk.
        rgb = self.bg.copy()
        rgb += (energy * arc)[..., None] * np.array([1.13, .47, .12], np.float32)
        rgb += (energy * photon)[..., None] * np.array([.95, .65, .34], np.float32)
        rgb += (energy * disk)[..., None] * np.array([1.65, .57, .13], np.float32)
        rgb += (energy * hot)[..., None] * np.array([1.0, .74, .40], np.float32)
        rgb += self.particles(t) * .8
        # Filmic compression, soft optical bloom, slight vignette.
        rgb = 1 - np.exp(-rgb * 1.45)
        raw = Image.fromarray(np.uint8(np.clip(rgb, 0, 1) * 255))
        blur = np.asarray(raw.filter(ImageFilter.GaussianBlur(6 * self.scale)), dtype=np.float32) / 255
        vignette = 1 - .38 * np.clip((x / (self.w / self.scale * .53)) ** 2 + (y / 210) ** 2, 0, 1)
        rgb = np.clip((rgb + blur * .28) * vignette[..., None], 0, 1)
        return Image.fromarray(np.uint8(rgb * 255))


def render(output: Path, commits: int, width: int, height: int, frames: int, fps: int, seed: int):
    scene = Singularity(width, height, commits, seed)
    output.parent.mkdir(parents=True, exist_ok=True)
    # A shared adaptive palette reduces color flicker between frames.
    first = scene.frame(0)
    palette = first.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    images = [first.quantize(palette=palette, dither=Image.Dither.NONE)]
    for i in range(1, frames):
        frame = scene.frame(2 * math.pi * i / frames)
        images.append(frame.quantize(palette=palette, dither=Image.Dither.NONE))
    temporary = output.with_name(output.stem + ".tmp.gif")
    images[0].save(temporary, format="GIF", save_all=True, append_images=images[1:],
                   duration=round(1000 / fps / 10) * 10, loop=0, optimize=True, disposal=1)
    temporary.replace(output)
    print(f"{output}: {commits} commits | energy={scene.energy:.3f} | {output.stat().st_size / 1024**2:.2f} MiB")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--username", default=os.environ.get("GITHUB_REPOSITORY_OWNER"))
    parser.add_argument("--commits", type=int, help="Override GitHub count for an offline preview")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--output", type=Path, default=Path("assets/singularity.gif"))
    parser.add_argument("--width", type=int, default=900)
    parser.add_argument("--height", type=int, default=340)
    parser.add_argument("--frames", type=int, default=72)
    parser.add_argument("--fps", type=int, default=20)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if not 1 <= args.days <= 365 or args.width < 160 or args.height < 100 or args.frames < 2 or not 1 <= args.fps <= 50:
        parser.error("Use days=1..365, width>=160, height>=100, frames>=2 and fps=1..50.")
    if args.commits is not None and args.commits < 0:
        parser.error("--commits must be non-negative.")
    if args.commits is None and not args.username:
        parser.error("Provide --username or --commits.")
    commits = args.commits if args.commits is not None else github_commits(args.username, args.days)
    render(args.output, commits, args.width, args.height, args.frames, args.fps, args.seed)


if __name__ == "__main__":
    main()
