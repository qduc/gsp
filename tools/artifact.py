"""Stage bounded applications and verify their portable ZIP bundles as data."""

import base64
import hashlib
import io
import os
import re
import stat
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from reader import Invalid, Unsupported, MAX_ENTRIES, MAX_FILE, MAX_PATH, MAX_TOTAL, inventory, snapshot, string
from reports import file_digest

MAX_SEGMENT = 80
MAX_NAME = 240
MAX_LAUNCH = 2048
PATH_SEGMENT = re.compile(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*")
DEVICE = re.compile(r"CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]", re.IGNORECASE)
ZIP_NAME = "artifact.zip"
APP_NAME = "app"
LAUNCH_KEYS = {"entrypoint", "launch"}


def instructions():
    return (
        'Return exactly {"entrypoint":"path","launch":"human instructions",'
        '"files":[{"path":"relative/path","content":"UTF-8 text"}]}. '
        "The entrypoint must be one of the files. Give nonblank launch instructions "
        f"within {MAX_LAUNCH} UTF-8 bytes. Use only relative, slash-separated paths with "
        "ASCII letters, digits, underscores, periods and dashes. Start each segment with "
        "a letter, digit or underscore and omit trailing periods and Windows device names. "
        "Avoid case aliases, duplicate paths and file/directory collisions. "
        f"Use at most {MAX_PATH} segments, {MAX_SEGMENT} characters per segment, "
        f"{MAX_NAME} characters per path and {MAX_ENTRIES} file and directory entries. "
        'Use "content" for UTF-8 text without NUL, or "base64" for a binary asset '
        'encoded with standard padded Base64. Do not use both. '
        f"Allow at most {MAX_FILE} decoded bytes per file and {MAX_TOTAL} bytes overall. "
        "Empty files are allowed."
    )


def _register(path, entries):
    if not isinstance(path, str):
        raise Invalid("expected a string path")
    if len(path) > MAX_NAME:
        raise Unsupported("path length limit exceeded")
    parts = path.split("/")
    if len(parts) > MAX_PATH or any(len(part) > MAX_SEGMENT for part in parts):
        raise Unsupported("path segment length or depth limit exceeded")
    for part in parts:
        if not PATH_SEGMENT.fullmatch(part) or part.endswith(".") or DEVICE.fullmatch(part.split(".", 1)[0]):
            raise Invalid("invalid or reserved artifact path segment")

    for index in range(1, len(parts) + 1):
        relative = "/".join(parts[:index])
        key = relative.lower()
        is_file = index == len(parts)
        previous = entries.get(key)
        if previous is not None and (is_file or previous != (relative, False)):
            raise Invalid(f"duplicate, aliased or colliding artifact path at {relative}")
        entries[key] = (relative, is_file)
        if len(entries) > MAX_ENTRIES:
            raise Unsupported("artifact directory entry limit exceeded")


def _encode(value, limit, kind):
    if not isinstance(value, str):
        raise Invalid(f"{kind} must be UTF-8 text without NUL")
    if len(value) > limit:
        raise Unsupported(f"{kind} size limit exceeded")
    if "\0" in value:
        raise Invalid(f"NUL in {kind}")
    try:
        encoded = value.encode("utf-8")
    except UnicodeError as exc:
        raise Invalid(f"{kind} must be UTF-8 text") from exc
    if len(encoded) > limit:
        raise Unsupported(f"{kind} size limit exceeded")
    return encoded


def _read_tree(root):
    # Inventory requires an immutable, mount-free source. Its bounds also
    # cover directory entries that cannot appear in the ZIP member list.
    files = inventory(root)
    entries = {}
    contents = {}
    for path, data in files.items():
        _register(path, entries)
        try:
            text = data.decode("utf-8")
        except UnicodeError:
            text = None
        if text is None or "\0" in text:
            contents[path] = {"base64": base64.b64encode(data).decode("ascii")}
        else:
            contents[path] = text
    directories = [root, *(root / path for path, is_file in entries.values() if not is_file)]
    for directory in directories:
        with os.scandir(directory) as children:
            for child in children:
                relative = Path(child.path).relative_to(root).as_posix()
                registered = entries.get(relative.lower())
                if registered is None or registered[0] != relative:
                    raise Invalid(f"unexpected artifact tree entry at {relative}")
    return files, contents


def _inline_files(rows):
    if not isinstance(rows, list):
        raise Invalid("expected a file list")
    if len(rows) > MAX_ENTRIES:
        raise Unsupported("artifact file count limit exceeded")
    entries = {}
    files = {}
    total = 0
    for row in rows:
        if not isinstance(row, dict) or row.keys() not in ({"path", "content"}, {"path", "base64"}):
            raise Invalid("expected a path with either content or base64 for each file")
        path = row["path"]
        _register(path, entries)
        if "content" in row:
            data = _encode(row["content"], MAX_FILE, "file")
        else:
            raw = row["base64"]
            if not isinstance(raw, str):
                raise Invalid("expected a Base64 string")
            if len(raw) > 4 * ((MAX_FILE + 2) // 3):
                raise Unsupported("encoded file size limit exceeded")
            try:
                data = base64.b64decode(raw, validate=True)
            except ValueError as exc:
                raise Invalid("invalid Base64 file") from exc
            if len(data) > MAX_FILE:
                raise Unsupported("file size limit exceeded")
            if base64.b64encode(data).decode("ascii") != raw:
                raise Invalid("expected canonical Base64")
        total += len(data)
        if total > MAX_TOTAL:
            raise Unsupported("artifact total size limit exceeded")
        files[path] = data
    return files


def _launch(record, files):
    entrypoint = record["entrypoint"]
    if not isinstance(entrypoint, str) or len(entrypoint) > MAX_NAME or entrypoint not in files:
        raise Invalid("entrypoint must name an artifact file")
    _encode(record["launch"], MAX_LAUNCH, "launch instructions")
    return {"entrypoint": entrypoint, "launch": string(record["launch"])}


def write_zip(stream, files):
    # Fixed headers and uncompressed bytes are identical across hosts and runs.
    with ZipFile(stream, "w", compression=ZIP_STORED) as bundle:
        for path, data in sorted(files.items()):
            item = ZipInfo(path, date_time=(1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | 0o644) << 16
            bundle.writestr(item, data)


def _directory(path):
    if not stat.S_ISDIR(path.lstat().st_mode):
        raise Invalid("artifact root must be a directory, not a link")


def materialize(directory, response, *, source=None):
    """Write a new app and ZIP into an empty, private staging directory."""
    directory = Path(directory)
    _directory(directory)
    with os.scandir(directory) as children:
        if next(children, None) is not None:
            raise Invalid("artifact staging directory must be empty")
    expected = LAUNCH_KEYS | {"files"} if source is None else LAUNCH_KEYS
    if not isinstance(response, dict) or response.keys() != expected:
        raise Invalid("unexpected build response fields")
    if source is None:
        files = _inline_files(response["files"])
    else:
        source = Path(source)
        _directory(source)
        source_path = source.resolve()
        destination = directory.resolve()
        if source_path.is_relative_to(destination) or destination.is_relative_to(source_path):
            raise Invalid("source and artifact staging directories must be separate")
        files, _ = _read_tree(source)
    metadata = _launch(response, files)

    app = directory / APP_NAME
    app.mkdir()
    for path, data in sorted(files.items()):
        target = app / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(data)
    archive = directory / ZIP_NAME
    with archive.open("xb") as stream:
        write_zip(stream, files)
    return {
        **metadata, "source": snapshot(files), "artifact": file_digest(archive), "files": sorted(files),
    }


def verify_artifact(directory, metadata):
    """Return verified files as text or Base64 objects for binary assets."""
    directory = Path(directory)
    _directory(directory)
    expected = LAUNCH_KEYS | {"source", "artifact", "files"}
    if not isinstance(metadata, dict) or metadata.keys() != expected:
        raise Invalid("unexpected artifact metadata fields")
    files, contents = _read_tree(directory / APP_NAME)
    _launch(metadata, files)
    if metadata["files"] != sorted(files) or metadata["source"] != snapshot(files):
        raise Invalid("artifact source snapshot or file list mismatch")

    # Compare against the canonical ZIP bytes without parsing an untrusted ZIP.
    # This covers its names, payload, headers and absence of additional data.
    with io.BytesIO() as expected_zip:
        write_zip(expected_zip, files)
        size = expected_zip.tell()
        expected_digest = "sha256:" + hashlib.sha256(expected_zip.getbuffer()).hexdigest()
    archive = directory / ZIP_NAME
    info = archive.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise Invalid("artifact ZIP must be a regular file without additional links")
    if (info.st_size != size or metadata["artifact"] != expected_digest
            or file_digest(archive) != expected_digest):
        raise Invalid("artifact ZIP bytes or digest mismatch")
    return {path: contents[path] for path in sorted(contents)}
