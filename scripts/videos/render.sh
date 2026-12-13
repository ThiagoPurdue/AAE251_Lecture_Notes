#!/bin/bash
# Render the chapter opening animations and put them in quickcheck/.
#
#   scripts/videos/render.sh <media folder outside OneDrive> [chapter numbers, default 1 2 3 4 5]
#
# Needs Manim Community 0.18 (with LaTeX) and ffmpeg; on the instructor's computer both are in
# /opt/homebrew/bin. Manim writes only to the media folder. For each chapter the script renders
# the scene at 1920 x 1080 and 30 frames per second, stops unless the video has exactly 300 frames,
# copies it to quickcheck/chapter-N-video.mp4 (with a title tag, ready for streaming) and saves
# its last frame as quickcheck/chapter-N-video-poster.png. It then rewrites the player pages.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
BOOK=$(cd "$HERE/../.." && pwd)
MEDIA=${1:?give a media folder outside OneDrive}
shift
CHAPTERS=${*:-1 2 3 4 5}
case "$MEDIA" in *OneDrive*|*CloudStorage*) echo "the media folder must be outside OneDrive"; exit 1;; esac
export PATH=/opt/homebrew/bin:/Library/TeX/texbin:$PATH PYTHONDONTWRITEBYTECODE=1
mkdir -p "$MEDIA"
cd "$HERE"
for n in $CHAPTERS; do
  manim render -r 1920,1080 --fps 30 --media_dir "$MEDIA/chapter_$n" -o final "chapter_$n.py" "Chapter$n" > "$MEDIA/chapter_$n.log" 2>&1 \
    || { tail -20 "$MEDIA/chapter_$n.log"; exit 1; }
  mp4="$MEDIA/chapter_$n/videos/chapter_$n/1080p30/final.mp4"
  frames=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$mp4")
  [ "$frames" = "300" ] || { echo "chapter $n: $frames frames, not 300"; exit 1; }
  ffmpeg -v error -y -i "$mp4" -c copy -movflags +faststart \
    -metadata title="AAE251 Lecture Notes: opening animation of Chapter $n" "$BOOK/quickcheck/chapter-$n-video.mp4"
  ffmpeg -v error -y -sseof -0.1 -i "$mp4" -frames:v 1 "$BOOK/quickcheck/chapter-$n-video-poster.png"
  echo "chapter $n: 300 frames, copied to quickcheck/"
done
python3 -B "$BOOK/scripts/make_videos.py"
