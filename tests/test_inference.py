import hashlib
import io
import json
import subprocess
import tempfile
import unittest
import wave
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from bundle import ROLES, digest, platform_tag, verify_bundle
from infer import run


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "bundle"
        self.root.mkdir()
        self.release = "test-fixture-not-a-model"
        self.assets = {}
        for role in sorted(ROLES):
            name = f"models/{role}/fixture.txt"
            self.write(name, role.encode())
            self.assets[role] = [name]
        self.write("runtime/fixture", b"not an executable")
        self.write("models.json", json.dumps({
            "schema_version": 1, "release_id": self.release, "assets": self.assets
        }).encode())
        self.refresh()
        self.input = self.root.parent / "input.wav"
        self.input.write_bytes(b"fixture input")
        self.output = self.root.parent / "out.wav"

    def write(self, name, data):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)

    def refresh(self):
        self.manifest = {
            "schema_version": 2, "release_id": self.release,
            "platform": platform_tag(), "entrypoint": "runtime/fixture",
            "model_manifest": "models.json",
            "files": {p.relative_to(self.root).as_posix(): digest(p)
                      for p in self.root.rglob("*")
                      if p.is_file() and p.name != "manifest.json"},
        }
        self.save_manifest()

    def save_manifest(self):
        self.write("manifest.json", json.dumps(self.manifest).encode())

    def args(self, direction="vi_en"):
        return SimpleNamespace(bundle=self.root, check=False, manifest_sha256=None,
                               direction=direction, input=self.input, output=self.output,
                               timeout=30)

    def fake_runtime(self, status="COMMIT", code=0, wav=True, direction="vi_en"):
        def execute(command, **kwargs):
            if wav:
                p = Path(command[command.index("--output") + 1])
                with wave.open(str(p), "wb") as f:
                    f.setnchannels(1)
                    f.setsampwidth(2)
                    f.setframerate(16000)
                    f.writeframes(b"\x00\x00" * 160)
            report = {"status": status, "release_id": self.release, "direction": direction,
                      "source_text": "fixture", "translation": "fixture translation"}
            return subprocess.CompletedProcess(command, code, json.dumps(report), "")
        return execute

    def test_valid(self):
        _, _, meta = verify_bundle(self.root, digest(self.root / "manifest.json"))
        self.assertTrue(meta["trusted_hash_checked"])

    def test_corrupt_asset(self):
        self.write(self.assets["asr_vi"][0], b"corrupt")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            verify_bundle(self.root)

    def test_unlisted_file(self):
        self.write("unlisted.txt", b"extra")
        with self.assertRaisesRegex(ValueError, "unlisted"):
            verify_bundle(self.root)

    def test_untrusted_manifest_hash(self):
        with self.assertRaisesRegex(ValueError, "Manifest SHA-256 mismatch"):
            verify_bundle(self.root, "0" * 64)

    def test_wrong_platform(self):
        self.manifest["platform"] = "other-platform"
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "host is"):
            verify_bundle(self.root)

    def test_path_traversal(self):
        self.manifest["files"]["../outside"] = "0" * 64
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "Invalid bundle path"):
            verify_bundle(self.root)

    def test_commit_both_directions(self):
        for direction in ("vi_en", "en_vi"):
            with patch("infer.subprocess.run", side_effect=self.fake_runtime(direction=direction)) as mock:
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(run(self.args(direction)), 0)
                self.assertTrue(self.output.is_file())
                self.assertEqual(mock.call_args.kwargs["env"]["HF_HUB_OFFLINE"], "1")
                self.output.unlink()

    def test_flag_does_not_publish_audio_even_if_runtime_writes_it(self):
        with patch("infer.subprocess.run", side_effect=self.fake_runtime("FLAG", 3)):
            with redirect_stdout(io.StringIO()):
                self.assertEqual(run(self.args()), 3)
        self.assertFalse(self.output.exists())

    def test_missing_audio_rejected(self):
        with patch("infer.subprocess.run", side_effect=self.fake_runtime(wav=False)):
            with self.assertRaisesRegex(ValueError, "regular WAV"):
                run(self.args())
        self.assertFalse(self.output.exists())

    def test_inconsistent_status_rejected(self):
        with patch("infer.subprocess.run", side_effect=self.fake_runtime("FLAG", 0)):
            with self.assertRaisesRegex(ValueError, "inconsistent"):
                run(self.args())
        self.assertFalse(self.output.exists())

    def test_existing_output_not_overwritten(self):
        self.output.write_bytes(b"existing")
        with self.assertRaisesRegex(ValueError, "new path"):
            run(self.args())
        self.assertEqual(self.output.read_bytes(), b"existing")


if __name__ == "__main__":
    unittest.main()
