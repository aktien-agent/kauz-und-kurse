#!/usr/bin/env bash
# Richtet Stimme, Spracherkennung und Python-Pakete ein (idempotent).
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p modelle
[ -d .venv ] || python3 -m venv .venv
.venv/bin/python -c "import sherpa_onnx,num2words,soundfile" 2>/dev/null || .venv/bin/pip -q install sherpa-onnx num2words soundfile numpy
B=https://github.com/k2-fsa/sherpa-onnx/releases/download
hol(){ [ -d "modelle/$2" ] || { curl -fsSL --retry 3 "$B/$1/$2.tar.bz2" | tar xj -C modelle; }; }
hol tts-models sherpa-onnx-supertonic-3-tts-int8-2026-05-11 &
hol asr-models sherpa-onnx-whisper-small & wait
ls modelle
