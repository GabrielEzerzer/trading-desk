# Helpers for the repo's own rule tests: scan sample files with the pack's ast-grep rules.
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

PACK = Path(__file__).resolve().parent.parent
CONFIG = PACK / "sgconfig.yml"
AST_GREP_MISSING = ("ast-grep is not on PATH. Install it with `uv tool install ast-grep-cli==0.51.1` "
                    "or `pip install ast-grep-cli==0.51.1`, then rerun the tests.")
GIT_MISSING = "git is not on PATH. Install Git and add its folder to PATH, then rerun the tests."


def tool(name, missing):
    path = shutil.which(name)
    if path is None:
        raise RuntimeError(missing)
    return path


def setUpModule():
    tool("ast-grep", AST_GREP_MISSING)


def scan_matches(files):
    with tempfile.TemporaryDirectory() as tmp:
        for name, text in files.items():
            path = Path(tmp, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        proc = subprocess.run(
            [tool("ast-grep", AST_GREP_MISSING), "scan", "-c", str(CONFIG), "--json=compact", "."],
            cwd=tmp,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    if proc.returncode not in (0, 1):
        raise AssertionError(proc.stderr)
    return json.loads(proc.stdout)

