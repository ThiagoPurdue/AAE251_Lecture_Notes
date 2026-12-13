# Chapter opening animations

One 10-second silent animation opens each chapter, on the first page of the chapter, above the box
that states the standard. They follow the course animation on the About page: three equations of the
chapter are written one at a time, each shrinks to a caption while its drawing draws itself above it,
something in the drawing moves as the equation says, and the chapter title sets below the row.

| File | What it is |
|---|---|
| `common.py` | Shared base: colors, timing, layout, the `ChapterOpening` scene (`lead`, `beat`, `play_for`, `hold`, `title`) and the drawing helpers of the course animation. The chapter number and title come from `../standards.json` |
| `chapter_N.py` | The scene `ChapterN` of Chapter N, with its own drawing helpers. Each equation is taken from a page of the chapter; the comment beside it names the page and the section |
| `render.sh` | Renders the scenes, checks 300 frames, copies each video and its last frame to `../../quickcheck/`, and rewrites the player pages with `../make_videos.py` |

| Chapter | Slot 0 | Slot 1 | Slot 2 |
|---|---|---|---|
| 1 | Layer temperature of the standard atmosphere: temperature against altitude | Bernoulli's equation: pitot-static tube and manometer | Takeoff weight of the sizing method: mission profile and weight bar |
| 2 | Orbit equation: ellipse with the planet at a focus | Total delta-V of a Hohmann transfer: the two burns | Speed on a hyperbola: departure to the sphere of influence |
| 3 | Continuity: wind tunnel contraction and test section | Induced drag coefficient: tip vortices and downwash | Drag polar: tangent from the origin at maximum lift-to-drag ratio |
| 4 | Thrust equation: thrust chamber with its plume | Rocket equation: delta-V against mass ratio | Sum of the stage delta-Vs: stage separation |
| 5 | Thrust required: the curve and its minimum | Breguet range (propeller): distance flown as fuel burns | Rate of climb: excess power between the power curves |

## Commands

```bash
# all five, or only the chapters named; the media folder must be outside OneDrive
scripts/videos/render.sh ~/aae251_work/chapter_videos/render
scripts/videos/render.sh ~/aae251_work/chapter_videos/render 3
```

A draft of one scene, at a quarter of the pixels:

```bash
cd scripts/videos
PYTHONDONTWRITEBYTECODE=1 manim render -r 960,540 --fps 30 --media_dir <folder outside OneDrive> -o draft chapter_3.py Chapter3
```

## Rules

- A scene spends time only through `lead`, `beat`, `play_for`, `hold` and `title`. They count frames,
  and `title` stops the render unless the scene is exactly 300 frames (10.000 s at 30 frames per second).
- What moves obeys the equation on screen, and the script asserts it on the drawn geometry or the motion.
- Every drawing is built at its final size and stays inside its box (`in_box`). Nothing moves after
  the title sets: the last frame is the poster.
- Gold, aged gold and gray on black; white only for the one thing the equation is about.
- No date, no assignment, and nothing from the problem bank, the checks or the homework.
- After a scene changes: run `render.sh`, look at the frames, and update the caption under the video
  on the chapter's first page (the caption is the text description of the silent video) if what it
  shows has changed. Then run the book's build check.
- Manim 0.18 traps are listed at the top of `common.py`.
