#!/bin/sh
# join.sh PARTS_DIR FILM.wav OUT.mp4 : put the scenes in order and add the sound
set -e
here=$(dirname "$0"); list=$(mktemp)
python3 -c "import json,os,sys; [print(\"file '%s/%s.mp4'\" % (os.path.abspath(sys.argv[2]), s['id'])) for s in json.load(open(sys.argv[1]))['scenes']]" "$here/timeline.json" "$1" > "$list"
ffmpeg -v error -y -f concat -safe 0 -i "$list" -i "$2" -map 0:v -map 1:a -c:v libx264 -preset medium -crf 19 -maxrate 12M -bufsize 24M -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart "$3"
rm "$list"
