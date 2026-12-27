#!/bin/zsh
# Separate development preview. Keep all other previews and campaign defaults intact.
set -eu
cd "${0:A:h}"
engine="${GODOT:-$PWD/../Godot 4.5.2.app/Contents/MacOS/Godot}"
scene=".cache/dupre_openings/a6c96608e78fd45e5d8be09f8271f01b9555e8528c75b6293d0ca3a71c6298f3/preview.tscn"
if [[ ! -x "$engine" ]]; then
    echo "Set GODOT to the Godot 4.5.2 executable."
    exit 1
fi
if [[ ! -f "$scene" ]]; then
    echo "Dupré Openings is missing. From the project folder on the development Mac, run"
    echo "python3 -B tools/install_dupre_openings.py"
    exit 1
fi
exec "$engine" --path "$PWD" "res://$scene" "$@"
