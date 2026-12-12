#!/usr/bin/env bash
# Copy the music beds from the shortcrew library (MIT, generated with ACE-Step) into public/music.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
lib="$here/../../music"
mkdir -p "$here/public/music"
cp "$lib/playful_classical.m4a" "$here/public/music/playful.m4a"
cp "$lib/moonlit_tension.m4a" "$here/public/music/tension.m4a"
cp "$lib/dreamy_chords.m4a" "$here/public/music/dreamy.m4a"
cp "$lib/funk_groove.m4a" "$here/public/music/groove.m4a"
ls -1 "$here/public/music"
