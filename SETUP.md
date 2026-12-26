# DEEP FIELD

## GitHub profile
Copy README.md, CREDITS.md and assets/ to your existing public profile repository (the repository name must equal your GitHub login). Back up the old README first. Commit and push. No GitHub Actions, API or server.

The README uses WebP by default for color quality and file size. GitHub/browser support for animation may vary; if the picture isn't animated, replace its src with `./assets/deep-field.gif`. Keep the credit lines immediately below the image. You can omit sources/ and the Python files from your profile repo if you only want the finished artwork.

## Re-render locally
Python 3.10+ and FFmpeg with libx264 and libwebp_anim support are required.

```bash
python -m pip install -r requirements.txt
python deep_field.py
```

All four original publication JPEGs are included under sources/. No network access is needed to render.
Default: 24 seconds, 1200×450, 24 FPS WebP; smaller 640×240, 10 FPS GIF fallback. The full archival originals may be much larger than the publication JPEGs included here; their official release links are in CREDITS.md.

```bash
python deep_field.py --duration 32 --parallax 0.1 --format webp
python deep_field.py --gif-width 720 --gif-fps 10 --format gif
python -m unittest discover -s tests -v
```

The four camera paths can be edited in SCENES in deep_field.py. The crossfades are cyclic, including the final image back to the first. Foreground parallax is approximate, based on isolating bright compact features in the photos; it is not a scientific 3D model.

The delivered GIF was rendered with the lighter intermediate settings below:

```bash
python deep_field.py --width 800 --height 300 --fps 12 --gif-width 640 --gif-fps 10 --format gif
```
For the best results use WebP. The finished files are large enough that pushing via Git CLI is preferable to the GitHub web uploader.
