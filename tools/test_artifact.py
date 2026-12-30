"""Test app bundling and verification without executing app content."""

import base64
import os
import tempfile
import unittest
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile

from artifact import MAX_LAUNCH, MAX_NAME, MAX_SEGMENT, materialize, verify_artifact
from reader import Invalid, Unsupported, MAX_ENTRIES, MAX_FILE, MAX_PATH, MAX_TOTAL, snapshot
from reports import file_digest


def response(files, entrypoint=None, launch="Open the entrypoint in a browser."):
    return {
        "entrypoint": entrypoint if entrypoint is not None else files[0][0],
        "launch": launch,
        "files": [{"path": path, "content": content} for path, content in files],
    }


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.output = self.root / "out"
        self.output.mkdir()

    def test_bundle_contains_only_app_files_with_exact_bytes(self):
        source = {"src/index.html": "<p>🐈</p>\r\n", "src/empty.css": ""}
        binary = {path: content.encode("utf-8") for path, content in source.items()}
        (self.root / "private.txt").write_text("out of scope", encoding="utf-8")
        record = materialize(self.output, response(list(source.items())))
        self.assertEqual(record, {
            "entrypoint": "src/index.html", "launch": "Open the entrypoint in a browser.",
            "source": snapshot(binary), "artifact": file_digest(self.output / "artifact.zip"),
            "files": sorted(source),
        })
        with ZipFile(self.output / "artifact.zip") as archive:
            self.assertEqual(archive.namelist(), sorted(source))
            for path, data in binary.items():
                self.assertEqual(archive.read(path), data)
                self.assertEqual((self.output / "app" / path).read_bytes(), data)
                self.assertEqual(archive.getinfo(path).compress_type, ZIP_STORED)
        self.assertEqual(verify_artifact(self.output, record), source)

    def test_deterministic_across_response_order_and_staged_source(self):
        files = [("index.html", "<p>text</p>"), ("static/style.css", "p {color: red}\n")]
        first = materialize(self.output, response(files))
        second = self.root / "second"
        second.mkdir()
        self.assertEqual(materialize(second, response(files[::-1], "index.html")), first)
        self.assertEqual((second / "artifact.zip").read_bytes(), (self.output / "artifact.zip").read_bytes())

        source = self.root / "source"
        (source / "static").mkdir(parents=True)
        for path, content in files:
            (source / path).write_bytes(content.encode("utf-8"))
        third = self.root / "third"
        third.mkdir()
        manifest = {"entrypoint": first["entrypoint"], "launch": first["launch"]}
        self.assertEqual(materialize(third, manifest, source=source), first)
        self.assertEqual(verify_artifact(third, first), dict(files))

    def test_rejects_unsafe_paths_before_writing(self):
        for path in ("../escape", "/absolute", "a/../a", "a//b", "a/", "a\\b", "C:/a",
                     "a/./b", ".git/config", ".env", "aux.txt", "a/COn.js", "COM1",
                     "a/LPT9", "a.", "-n", "a b", "a/ſ", "a\0b"):
            with self.subTest(path=path), self.assertRaises(Invalid):
                materialize(self.output, response([(path, "")]))
        self.assertEqual(list(self.output.iterdir()), [])
        self.assertFalse((self.root / "escape").exists())

    def test_rejects_duplicate_alias_or_colliding_paths(self):
        for paths in (("a", "a"), ("a", "A"), ("a/x", "A/y"), ("a", "a/b"), ("a/b", "a")):
            with self.subTest(paths=paths), self.assertRaises(Invalid):
                materialize(self.output, response([(path, "") for path in paths]))
        self.assertEqual(list(self.output.iterdir()), [])

    def test_rejects_malformed_response_and_no_clobber(self):
        valid = response([("index.html", "")])
        for record in (None, {**valid, "unexpected": True}, {**valid, "files": []},
                       {**valid, "files": [{"path": "index.html"}]}, {**valid, "entrypoint": "../index.html"},
                       {**valid, "launch": " \r\n"}, response([("index.html", "a\0b")]),
                       response([("index.html", "\ud800")])):
            with self.subTest(record=record), self.assertRaises(Invalid):
                materialize(self.output, record)
        self.assertEqual(list(self.output.iterdir()), [])
        sentinel = self.output / "artifact.zip"
        sentinel.write_bytes(b"keep")
        with self.assertRaises(Invalid):
            materialize(self.output, valid)
        self.assertEqual(sentinel.read_bytes(), b"keep")
        self.assertFalse((self.output / "app").exists())

    def test_rejects_limits_before_writing(self):
        large = "é" * (MAX_FILE // 2 + 1)
        full = "a" * MAX_FILE
        long_name = "/".join(["a" * MAX_SEGMENT] * (MAX_NAME // MAX_SEGMENT + 1))
        for label, record in {
            "file size": response([("a", large)]),
            "total bytes": response([(f"f{i}", full) for i in range(MAX_TOTAL // MAX_FILE + 1)]),
            "launch": response([("a", "")], launch="é" * (MAX_LAUNCH // 2 + 1)),
            "file count": response([(f"f{i}", "") for i in range(MAX_ENTRIES + 1)]),
            "file and directory count": response([(f"d{i}/f", "") for i in range(MAX_ENTRIES // 2 + 1)]),
            "segment length": response([("a" * (MAX_SEGMENT + 1), "")]),
            "path depth": response([("/".join(["a"] * (MAX_PATH + 1)), "")]),
            "path length": response([(long_name, "")]),
        }.items():
            with self.subTest(label=label), self.assertRaises(Unsupported):
                materialize(self.output, record)
        self.assertEqual(list(self.output.iterdir()), [])

    def test_rejects_links_and_extra_directories_in_staged_source(self):
        source = self.root / "source"
        source.mkdir()
        entry = source / "index.html"
        entry.write_bytes(b"hello")
        private = self.root / "private.txt"
        private.write_bytes(b"private")
        manifest = {"entrypoint": "index.html", "launch": "Open index.html."}
        extra = source / "extra"
        extra.symlink_to(private)
        with self.assertRaises(Invalid):
            materialize(self.output, manifest, source=source)
        extra.unlink()
        os.link(private, extra)
        with self.assertRaises(Invalid):
            materialize(self.output, manifest, source=source)
        extra.unlink()
        extra.mkdir()
        with self.assertRaises(Invalid):
            materialize(self.output, manifest, source=source)
        self.assertEqual(list(self.output.iterdir()), [])

    def test_binary_assets_round_trip_and_reject_noncanonical_or_oversized_data(self):
        data = b"\x89PNG\r\n\x1a\n\x00"
        encoded = base64.b64encode(data).decode()
        record = response([("main.js", "draw()")])
        for bad in ("invalid*", "a", "YV==", 1, "aa==\n", base64.b64encode(b"x" * (MAX_FILE + 1)).decode()):
            with self.assertRaises((Invalid, Unsupported)):
                materialize(self.output, {**record, "files": [*record["files"], {"path":"a.png", "base64":bad}]})
        record["files"].append({"path": "icons/a.png", "base64": encoded})
        metadata = materialize(self.output, record)
        self.assertEqual((self.output / "app/icons/a.png").read_bytes(), data)
        self.assertEqual(verify_artifact(self.output, metadata)["icons/a.png"], {"base64": encoded})
        copy = self.root / "copy"
        copy.mkdir()
        del record["files"]
        self.assertEqual(materialize(copy, record, source=self.output / "app"), metadata)

    def test_detects_app_and_metadata_drift(self):
        record = materialize(self.output, response([("index.html", "one"), ("other.html", "two")]))
        app = self.output / "app"
        entry = app / "index.html"
        for metadata in ({**record, "entrypoint": "missing"}, {**record, "source": "sha256:bad"},
                         {**record, "files": record["files"][::-1]}, {**record, "artifact": "sha256:bad"}):
            with self.subTest(metadata=metadata), self.assertRaises(Invalid):
                verify_artifact(self.output, metadata)
        entry.write_bytes(b"two")
        with self.assertRaises(Invalid):
            verify_artifact(self.output, record)
        entry.write_bytes(b"one")
        (app / "extra").mkdir()
        with self.assertRaises(Invalid):
            verify_artifact(self.output, record)

    def test_detects_zip_drift_even_with_a_recomputed_digest(self):
        record = materialize(self.output, response([("index.html", "one")]))
        archive = self.output / "artifact.zip"
        initial = archive.read_bytes()
        archive.write_bytes(initial.replace(b"one", b"two"))
        with self.assertRaises(Invalid):
            verify_artifact(self.output, {**record, "artifact": file_digest(archive)})
        archive.write_bytes(initial + b"trailing data")
        with self.assertRaises(Invalid):
            verify_artifact(self.output, {**record, "artifact": file_digest(archive)})
        archive.write_bytes(initial)
        hardlink = self.root / "hardlink.zip"
        os.link(archive, hardlink)
        with self.assertRaises(Invalid):
            verify_artifact(self.output, record)
        archive.unlink()
        archive.symlink_to(hardlink)
        with self.assertRaises(Invalid):
            verify_artifact(self.output, record)


if __name__ == "__main__":
    unittest.main()
