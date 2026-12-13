#!/usr/bin/env python3
"""Write the player page of each opening animation: quickcheck/<name>-video.html.

    python3 -B scripts/make_videos.py

One page for the course animation of the About page (intro-video) and one for each chapter
(chapter-N-video), all from one template, so they look and behave the same: the browser's own
controls, no sound, no autoplay and no loop (WCAG 2.2.2). Chapter titles come from
scripts/standards.json. The video (<name>.mp4) and its last frame (<name>-poster.png) sit beside
the page; the script stops if one is missing. The text description of a video is the caption
under its frame on the page that shows it.

The frame is 56 px taller than the picture (notes/_static/site.css) and the picture is pinned to
the top, so the controls sit under the title and do not cover it.

Never put a video in a {figure}: the theme then plays it by itself, in a loop, with no controls.
"""
import json
import sys
from pathlib import Path

BOOK = Path(__file__).resolve().parent.parent
OUT = BOOK / "quickcheck"

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<!-- Written by scripts/make_videos.py; do not edit by hand. -->
<style>
  html, body {{ margin: 0; height: 100%; background: #000; }}
  main {{ height: 100%; }}
  video {{ display: block; width: 100%; height: 100%; object-fit: contain; object-position: center top; background: #000; }}
  p {{ margin: 1em; color: #fff; font: 16px/1.5 Arial, Helvetica, sans-serif; }}
  a {{ color: #CFB991; }}
</style>
</head>
<body>
<main>
  <video controls playsinline preload="none" poster="{name}-poster.png"
         aria-label="{label} 10 seconds, no sound.">
    <source src="{name}.mp4" type="video/mp4">
    <p>Your browser cannot play this video. <a href="{name}.mp4">Download the animation (MP4).</a></p>
  </video>
</main>
</body>
</html>
"""


def videos():
    """(file name, page title, label of the video) for every opening animation."""
    course = "AAE 25100 Introduction to Aerospace Design"
    yield "intro-video", f"Opening animation of {course}", "Opening animation of the course."
    chapters = json.loads((BOOK / "scripts" / "standards.json").read_text(encoding="utf-8"))["chapters"]
    for c in chapters:
        yield (f"chapter-{c['number']}-video", f"Opening animation of {c['title']}",
               f"Opening animation of Chapter {c['number']}.")


def main():
    missing = []
    for name, title, label in videos():
        for media in (f"{name}.mp4", f"{name}-poster.png"):
            if not (OUT / media).is_file():
                missing.append(media)
        (OUT / f"{name}.html").write_text(PAGE.format(name=name, title=title, label=label), encoding="utf-8")
        print(f"wrote quickcheck/{name}.html")
    if missing:
        sys.exit("make_videos: missing in quickcheck/: " + ", ".join(missing))


if __name__ == "__main__":
    main()
