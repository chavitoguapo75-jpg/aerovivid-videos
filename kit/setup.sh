#!/bin/bash
# Prepara una carpeta de trabajo nueva: bash setup.sh /ruta/trabajo
set -e
K=$(cd "$(dirname "$0")" && pwd); W=${1:-$HOME/trabajo}; mkdir -p "$W"; cd "$W"
pip install --break-system-packages -q kokoro-onnx soundfile fonttools brotli pillow numpy opencv-python-headless cairocffi cairosvg pycountry pyworld
B=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
[ -f kokoro-full.onnx ] || curl -fsSL -o kokoro-full.onnx $B/kokoro-v1.0.onnx
[ -f voices.bin ] || curl -fsSL -o voices.bin $B/voices-v1.0.bin
for p in "flag-icons@7 fl" "@fontsource/montserrat@5 fm" "world-atlas@2 fw"; do set -- $p; [ -d $2 ] || { mkdir -p $2; tar xzf "$(npm pack $1 2>/dev/null | tail -1)" -C $2; }; done
python3 -c "
from fontTools.ttLib import TTFont
f=TTFont('fm/package/files/montserrat-latin-900-normal.woff2');f.flavor=None;f.save('mont.ttf')"
cp fw/package/countries-10m.json .
cp "$K"/*.py "$K"/ejemplos/*.py .
echo "Listo en $W"
