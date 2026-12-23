#!/bin/zsh
# Opt-in desktop preview. The Wraith release is independent of the Slime pointer.
set -eu
cd "${0:A:h}"
engine="${GODOT:-$PWD/../Godot 4.5.2.app/Contents/MacOS/Godot}"
scene=".cache/dupre_wraith/36fed8f515898338fc5ff78714edf9599b7e18d84e0e9c50704ca858bcbf847e/preview.tscn"
if [[ ! -x "$engine" ]]; then
    echo "Set GODOT to the Godot 4.5.2 executable."
    exit 1
fi
if [[ ! -f "$scene" ]]; then
    echo "Wraith preview missing. To return to six kings, run this from the project folder."
    echo "python3 -B tools/install_dupre_wraith.py --rollback"
    exit 1
fi
exec "$engine" --path "$PWD" "res://$scene" "$@"
