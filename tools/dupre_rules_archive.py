"""Replay the pre-Wraith source locks in a disposable copy, including negative tests."""
from functools import wraps
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from check_dupre_native import compare
from dupre_supplement import digest, read

ROOT = Path("tools/dupre_native")
PATCH = ROOT/"wraith/promotion.patch"
CORE = "scripts/core/pure/classic_chess_core.gd"
BRIDGE = "scripts/core/classic_core_live_bridge.gd"
CODEC = "scripts/state/chess_position_codec.gd"


def old_sources():
    return {path: read(ROOT/folder/"checks.json")["sources"][path] for path, folder in
            [(CORE, "slime"), (BRIDGE, "handoff"), (CODEC, "mixed")]}


def reconstruct(dest):
    """Undo just the three rules changes on copies. Require identical archived bytes."""
    for folder in ("scripts", "scenes", "tools"):
        shutil.copytree(folder, dest/folder, ignore=shutil.ignore_patterns("__pycache__", "*.crpggame"))
    shutil.copy2("Play Experimental Dupre.command", dest)
    subprocess.run(["patch", "-f", "-R", "-F", "0", "-p1", "-i", PATCH.resolve()],
                   cwd=dest, check=True, stdout=subprocess.PIPE)
    for name, expected in old_sources().items():
        compare(expected, digest(dest/name), name)


def before_wraith(test):
    """Run the unchanged assertions with modules and relative paths from the same tree."""
    @wraps(test)
    def archived(self):
        previous = old_sources()
        if all(digest(Path(p)) == expected for p, expected in previous.items()):
            return test(self)
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            reconstruct(dest)
            module = Path(sys.modules[test.__module__].__file__).stem
            name = f"{module}.{test.__qualname__}"
            result = subprocess.run([sys.executable, "-B", "-m", "unittest", name], cwd=dest,
                                    env=dict(os.environ, PYTHONPATH=str(dest/"tools")),
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
    return archived
