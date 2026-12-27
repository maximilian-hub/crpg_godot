#!/bin/zsh
# Separate development preview. Keep the Wraith and Slime launchers intact.
set -eu
cd "${0:A:h}"
engine="${GODOT:-$PWD/../Godot 4.5.2.app/Contents/MacOS/Godot}"
scene=".cache/dupre_lab/c94fdab494c8b6fe99a49b4c0a6dc7e8f8840b84a762142abcf2883c1e4a948b/preview.tscn"
if [[ ! -x "$engine" ]]; then
    echo "Set GODOT to the Godot 4.5.2 executable."
    exit 1
fi
if [[ ! -f "$scene" ]]; then
    echo "Dupré Lab is missing. From the project folder on the development Mac, run"
    echo "python3 -B tools/install_dupre_lab.py"
    exit 1
fi
exec "$engine" --path "$PWD" "res://$scene" "$@"
