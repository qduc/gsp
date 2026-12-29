"""Replay the reviewed sources in this checkout. Never accepts package commands."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
# Changes require renewed source and vector review. Digests detect drift, not trust.
REVIEWED = {
    "python/default.py": "5f21431175434b6b8ab764dbec39416c854cc57e7b0ec375d8ff8743f6df1168",
    "python/custom.py": "f7fe88da1efb277a8ec8c0d0ae2d07d8f0e3d30dad0c43d9e0e65e386afb5985",
    "node/default.cjs": "c724106c9d342f7452eab12443ecd23206233d7348d5955501b4ade62fb20d7e",
    "node/custom.cjs": "b3b04345e0cab1b9213b144bc35675de9e2f33493271cbdccfd0587f5aca7f03",
    "vectors.json": "e1fb7c6d7cf94337510b30c6ab944184833e93755a8880614320be61505ccef0",
}


def reviewed(name):
    data = (HERE / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != REVIEWED[name]:
        raise ValueError(f"{name} changed since review")
    return data


def replay():
    vectors = json.loads(reviewed("vectors.json"))
    for name in REVIEWED:
        if name == "vectors.json":
            continue
        variant = Path(name).stem
        command = [sys.executable, "-I", "-B"] if name.endswith(".py") else ["node", "--permission"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / Path(name).name
            path.write_bytes(reviewed(name))
            for vector in vectors:
                result = subprocess.run(
                    [*command, str(path)], cwd=directory, env={"PATH": os.environ["PATH"]},
                    input=bytes.fromhex(vector["stdin_hex"]), capture_output=True, timeout=5,
                )
                actual = {"stdout_hex": result.stdout.hex(), "stderr_hex": result.stderr.hex(),
                          "exit": result.returncode}
                yield name, vector, actual


if __name__ == "__main__":
    failures = total = 0
    for name, vector, actual in replay():
        total += 1
        if actual != vector[Path(name).stem]:
            failures += 1
            print(name, vector["name"], actual, file=sys.stderr)
    print(f"{total} byte comparisons, {failures} differences. TEST-1 requires separate review.")
    sys.exit(bool(failures))
