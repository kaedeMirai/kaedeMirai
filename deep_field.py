"""DEEP FIELD — a cyclic cinematic montage of real 2026 telescope photographs."""
import argparse
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageFilter

ROOT = Path(__file__).resolve().parent
SCENES = (
    ("webb.jpg", (0.50, 0.48), (0.033, -0.024)),
    ("euclid.jpg", (0.51, 0.48), (-0.035, 0.025)),
    ("roman.jpg", (0.50, 0.48), (0.032, 0.015)),
    ("nebula.jpg", (0.50, 0.51), (-0.025, -0.030)),
)


def smoothstep(x):
    x = float(np.clip(x, 0, 1))
    return x * x * (3 - 2 * x)


class Scene:
    def __init__(self, path, center, drift, size, parallax):
        self.size = size
        self.center = center
        self.drift = drift
        self.parallax = parallax
        original = Image.open(path).convert("RGB")
        # Work at roughly 2x output width for smooth subpixel motion.
        original.thumbnail((max(size[0] * 2, 2000), max(size[1] * 4, 1400)), Image.Resampling.LANCZOS)
        self.w, self.h = original.size
        self.base_w = min(self.w, self.h * size[0] / size[1])
        self.base_h = self.base_w * size[1] / size[0]
        # Isolate luminous compact features as an artistic foreground layer.
        # This is not a measured astronomical depth map.
        pixels = np.asarray(original, dtype=np.float32)
        blurred = np.asarray(original.filter(ImageFilter.GaussianBlur(5)), dtype=np.float32)
        detail = np.maximum(pixels - blurred, 0)
        luminance = pixels.max(axis=2)
        mask = np.clip((luminance - 150) / 100, 0, 1)[..., None]
        foreground = detail * mask * 0.65
        self.foreground = Image.fromarray(np.uint8(foreground))
        self.background = Image.fromarray(np.uint8(np.clip(pixels - foreground, 0, 255)))

    def camera(self, layer, phase, speed=1.0):
        # phase = -0.30..1.0 while visible; zoom is continuous and monotonic.
        z = math.exp(0.13 + 0.23 * (phase + .3) * speed)
        cw, ch = self.base_w / z, self.base_h / z
        px = self.w * (self.center[0] + self.drift[0] * phase * speed)
        py = self.h * (self.center[1] + self.drift[1] * phase * speed)
        px = np.clip(px, cw / 2 + 1, self.w - cw / 2 - 1)
        py = np.clip(py, ch / 2 + 1, self.h - ch / 2 - 1)
        box = (px - cw / 2, py - ch / 2, px + cw / 2, py + ch / 2)
        return layer.resize(self.size, Image.Resampling.BICUBIC, box=box)

    def frame(self, phase):
        background = self.camera(self.background, phase)
        foreground = self.camera(self.foreground, phase, 1.0 + self.parallax)
        return ImageChops.add(background, foreground)


class Journey:
    def __init__(self, size=(1200, 450), duration=24.0, parallax=0.16, sources=ROOT / "sources"):
        self.duration = duration
        self.size = size
        self.scenes = [Scene(sources / name, center, drift, size, parallax) for name, center, drift in SCENES]
        self.segment = duration / len(self.scenes)
        self.fade = .30
        y, x = np.indices((size[1], size[0]), dtype=np.float32)
        radial = ((x - size[0] / 2) / (size[0] / 2)) ** 2 + ((y - size[1] / 2) / (size[1] / 2)) ** 2
        self.vignette = (1 - .13 * np.clip(radial / 2, 0, 1))[..., None]

    def frame(self, t):
        p = (t % self.duration) / self.segment
        i = int(p) % len(self.scenes)
        f = p - int(p)
        first = self.scenes[i].frame(f)
        if f > 1 - self.fade:
            alpha = smoothstep((f - (1 - self.fade)) / self.fade)
            second = self.scenes[(i + 1) % len(self.scenes)].frame(f - 1)
            first = Image.blend(first, second, alpha)
        pixels = np.asarray(first, dtype=np.float32)
        return Image.fromarray(np.uint8(np.clip(pixels * self.vignette + .5, 0, 255)))


def run(cmd):
    subprocess.run(cmd, check=True)


def render(args):
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise RuntimeError("FFmpeg is required (with libwebp_anim support).")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    journey = Journey((args.width, args.height), args.duration, args.parallax, args.sources)
    frame_count = round(args.duration * args.fps)
    with tempfile.TemporaryDirectory(prefix="deep-field-") as work:
        master = Path(work) / "master.mp4"
        cmd = [ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
               "-video_size", f"{args.width}x{args.height}", "-framerate", str(args.fps), "-i", "-",
               "-an", "-c:v", "libx264", "-threads", "4", "-preset", "fast", "-crf", "12",
               "-pix_fmt", "yuv444p", str(master)]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
            try:
                for i in range(frame_count):
                    process.stdin.write(journey.frame(i * args.duration / frame_count).tobytes())
                    if i % args.fps == 0:
                        print(f"Render {i // args.fps}/{args.duration:g}s", flush=True)
            finally:
                process.stdin.close()
            if process.wait():
                raise RuntimeError("FFmpeg master encode failed.")
        if args.format in ("both", "webp"):
            run([ffmpeg, "-y", "-loglevel", "error", "-i", str(master), "-an", "-c:v", "libwebp_anim",
                 "-quality", str(args.quality), "-compression_level", "3", "-loop", "0",
                 str(output / "deep-field.webp")])
        if args.format in ("both", "gif"):
            # GIF has only 256 colors; use a stable palette and lower frame rate to limit file size.
            filt = f"fps={args.gif_fps},scale={args.gif_width}:-1:flags=lanczos"
            run([ffmpeg, "-y", "-loglevel", "error", "-i", str(master), "-filter_complex_threads", "2",
                 "-filter_complex", f"{filt},split[a][b];[a]palettegen=stats_mode=full[p];"
                 "[b][p]paletteuse=dither=bayer:bayer_scale=4", "-loop", "0", str(output / "deep-field.gif")])
    for file in sorted(output.glob("deep-field.*")):
        print(f"{file.name}: {file.stat().st_size / 1024**2:.2f} MiB")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width", type=int, default=1200)
    parser.add_argument("--height", type=int, default=450)
    parser.add_argument("--duration", type=float, default=24)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--gif-width", type=int, default=640)
    parser.add_argument("--gif-fps", type=int, default=10)
    parser.add_argument("--quality", type=int, default=78)
    parser.add_argument("--parallax", type=float, default=.16)
    parser.add_argument("--format", choices=("both", "gif", "webp"), default="both")
    parser.add_argument("--sources", type=Path, default=ROOT / "sources")
    parser.add_argument("--output", type=Path, default=ROOT / "assets")
    args = parser.parse_args()
    if args.width < 160 or args.height < 90 or args.duration < 4 or args.fps < 1:
        parser.error("Use width >=160, height >=90, duration >=4 and fps >=1.")
    if not (1 <= args.quality <= 100 and 0 <= args.parallax <= .6 and args.gif_width >= 160 and args.gif_fps >= 1):
        parser.error("Invalid quality, parallax or GIF encoding parameters.")
    render(args)


if __name__ == "__main__":
    main()
