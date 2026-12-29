"""Assemble a local review archive from one clean Git revision. Never publishes."""

import argparse
import hashlib
import io
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def assemble(output):
    if git("status", "--porcelain"):
        raise SystemExit("Commit or set aside local edits before building a review archive.")
    revision = git("rev-parse", "HEAD").decode("ascii").strip()
    name = f"gsp-0.1-{revision[:12]}"
    # Git ZIP entries for ordinary non-executables can omit POSIX mode bits.
    # Validate types against the selected Git tree, before extraction.
    for record in git("ls-tree", "-rz", revision).split(b"\0"):
        if record and not record.startswith((b"100644 blob ", b"100755 blob ")):
            raise ValueError(f"expected only tracked regular files: {record!r}")
    source = git("archive", "--format=zip", revision)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        # Only trusted, tracked regular files are inputs. Never include caches
        # or ignored local files when discovering Markdown for the reading copy.
        with ZipFile(io.BytesIO(source)) as snapshot:
            for entry in snapshot.infolist():
                if entry.is_dir():
                    continue
                snapshot.extract(entry, folder / "source")
            stamp = snapshot.getinfo("README.md").date_time
        subprocess.run([sys.executable, "tools/site.py", "--output", str(folder / "reading")],
                       cwd=folder / "source", check=True)
        if (folder / "reading/REVISION.txt").read_text().strip() != revision:
            raise ValueError("archive revision and reading copy differ")
        (folder / "REVISION.txt").write_text(revision + "\n", encoding="ascii")
        files = sorted(path for path in folder.rglob("*") if path.is_file())
        checksums = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(folder).as_posix()}\n"
                            for p in files)
        sums = folder / "SHA256SUMS"
        sums.write_bytes(checksums.encode("utf-8"))
        output.mkdir(exist_ok=True, parents=True)
        archive = output / f"{name}.zip"
        with ZipFile(archive, "x") as bundle:
            for path in [*files, sums]:
                info = ZipInfo(f"{name}/{path.relative_to(folder).as_posix()}", stamp)
                info.external_attr = (stat.S_IFREG | 0o644) << 16
                bundle.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
        with ZipFile(archive) as bundle:
            if bundle.testzip():
                raise ValueError("archive CRC mismatch")
        print(hashlib.sha256(archive.read_bytes()).hexdigest(), archive)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    assemble(parser.parse_args().output)
