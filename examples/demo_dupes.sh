#!/bin/sh
# Reproducible --dupes demo. Builds a deterministic fixture, runs the tool,
# prints its output. Expected output: demo_dupes.expected.txt (exit code 1).
set -eu
DEMO_DIR="$(mktemp -d)"
trap 'rm -rf "$DEMO_DIR"' EXIT
printf 'hello world' > "$DEMO_DIR/a.mp3"
cp "$DEMO_DIR/a.mp3" "$DEMO_DIR/b.mp3"
printf 'unique' > "$DEMO_DIR/c.mp3"
printf 'media-manifest-demo-video-3000-bytes-payload-start' > "$DEMO_DIR/d.mp4"
i=0; while [ $i -lt 55 ]; do printf '0123456789abcdefghijklmnopqrstuvwxyz0123456789abcdefghijklm' >> "$DEMO_DIR/d.mp4"; i=$((i+1)); done
head -c 3000 "$DEMO_DIR/d.mp4" > "$DEMO_DIR/.tmp" && mv "$DEMO_DIR/.tmp" "$DEMO_DIR/d.mp4"
cp "$DEMO_DIR/d.mp4" "$DEMO_DIR/e.mp4"
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
python3 "$SCRIPT_DIR/../media_manifest.py" "$DEMO_DIR" --dupes
