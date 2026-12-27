#!/bin/bash
# hochladen.sh NAME: legt ausgabe/NAME in den Zweig "medien", damit Metricool die Dateien abholen kann. Veröffentlicht nichts.
set -euo pipefail
W="$(cd "$(dirname "$0")" && pwd)"; N="$1"; A="$W/ausgabe/$N"; [ -f "$A/video.mp4" ] || { echo "STOPP: $A/video.mp4 fehlt"; exit 1; }
grep -q "| $N |" "$W/FREIGABEN.md" || { echo "STOPP: $N fehlt in FREIGABEN.md"; exit 1; }
URL="$(git -C "$W" remote get-url origin)"; T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
git clone -q --depth 1 --branch medien "$URL" "$T/m"; cd "$T/m"; mkdir -p "$N"; cp "$A/video.mp4" "$N/"; [ -f "$A/titelbild.jpg" ] && cp "$A/titelbild.jpg" "$N/"
git add -A; git diff --cached --quiet || { git -c user.name="Kauz & Kurse" -c user.email="noreply@anthropic.com" commit -q -m "Mediendateien $N"; git push -q origin medien; }
R="https://raw.githubusercontent.com/$(echo "$URL" | sed -E 's#.*github\.com[:/]##; s#\.git$##')/$(git rev-parse HEAD)/$N"
for f in "$N"/*; do b="$(basename "$f")"
  for i in 1 2 3 4 5; do curl -sfL "$R/$b" -o "$T/dl" && cmp -s "$T/dl" "$f" && break; [ $i = 5 ] && { echo "STOPP: $b nicht abrufbar"; exit 1; }; sleep 3; done
  echo "$R/$b"; done
