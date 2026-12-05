#!/usr/bin/env bash
# Instala la skill "estilos-video" para Claude Code en este equipo (macOS / Linux).
set -e
cd "$(dirname "$0")"
DEST="$HOME/.claude/skills/estilos-video"
echo "Copiando la skill a $DEST ..."
mkdir -p "$DEST"
cp -R ./ "$DEST"/
if ! command -v ffmpeg >/dev/null; then
  if command -v brew >/dev/null; then brew install ffmpeg
  elif command -v apt-get >/dev/null; then sudo apt-get install -y ffmpeg
  else echo "Instala ffmpeg manualmente."; fi
fi
PY=$(command -v python3 || command -v python)
"$PY" -m pip install -q -U faster-whisper || "$PY" -m pip install -q -U --user faster-whisper || \
  echo "Instala faster-whisper con: pip install faster-whisper (necesario solo para subtitulos automaticos)"
echo
echo 'Listo. Abre Claude Code y pidele por ejemplo: "ponle subtitulos estilo hormozi a mi video.mp4"'
