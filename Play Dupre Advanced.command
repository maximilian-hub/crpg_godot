#!/bin/zsh
# Separate development preview. Keep all other previews and campaign defaults intact.
set -eu
cd "${0:A:h}"
engine="${GODOT:-$PWD/../Godot 4.5.2.app/Contents/MacOS/Godot}"
scene=".cache/dupre_advanced/7664f4b112500c4f0eb8f9098e3c527499dd303fc8736e5ab5ce8c6cea5fd652/preview.tscn"
if [[ ! -x "$engine" ]]; then
    echo "Set GODOT to the Godot 4.5.2 executable."
    exit 1
fi
if [[ ! -f "$scene" ]]; then
    echo "Dupré Advanced is missing. From the project folder on the development Mac, run"
    echo "python3 -B tools/install_dupre_advanced.py"
    exit 1
fi
exec "$engine" --path "$PWD" "res://$scene" "$@"
