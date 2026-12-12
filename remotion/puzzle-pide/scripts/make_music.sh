#!/usr/bin/env bash
# Builds the 60 s ambient bed from shortcrew's MIT music library (ACE-Step, see ../../music/README.md).
# Swap SRC for any calm, royalty-free track; delete public/music/ambient.m4a to render silent.
set -euo pipefail
cd "$(dirname "$0")/.."
SRC="${1:-../../music/dreamy_chords.m4a}"
mkdir -p public/music
# loop the bed with a 6 s crossfade, trim to 60 s, fade in/out
ffmpeg -v error -y -i "$SRC" -i "$SRC" -i "$SRC" -filter_complex \
 "[0][1]acrossfade=d=6:c1=tri:c2=tri[a];[a][2]acrossfade=d=6:c1=tri:c2=tri,atrim=0:60,afade=t=in:d=1.5,afade=t=out:st=56.5:d=3.5,aresample=48000" \
 -c:a aac -b:a 192k public/music/ambient.m4a
echo "music: public/music/ambient.m4a"
