"""Check Cask generation against a local test ZIP; no release or network access."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/update-cask.py"


class CaskGenerationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.version = "0.1.0-beta.99"
        self.archive = self.root / f"Hafthi-{self.version}-macOS-arm64.zip"
        with zipfile.ZipFile(self.archive, "w") as archive:
            archive.writestr("Hafþi.app/Contents/Info.plist", "fixture")
        self.cask = self.root / "Casks/hafthi.rb"

    def run_generator(self, version, archive):
        return subprocess.run([sys.executable, str(SCRIPT), version, str(archive)],
                              cwd=self.root, capture_output=True, text=True)

    def test_exact_release_checksum(self):
        result = self.run_generator(self.version, self.archive)
        self.assertEqual(result.returncode, 0, result.stderr)
        content = self.cask.read_text(encoding="utf-8")
        digest = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        self.assertIn(f'version "{self.version}"', content)
        self.assertIn(f'sha256 "{digest}"', content)
        self.assertIn('releases/download/v#{version}/Hafthi-#{version}-macOS-arm64.zip', content)
        self.assertIn('app "Hafþi.app"', content)

    def test_reject_invalid_inputs_without_overwriting_cask(self):
        self.cask.parent.mkdir()
        self.cask.write_text("existing cask")
        for version, archive in (
            ("invalid", self.archive),
            ("0.1.0-beta.98", self.archive),
            (self.version, self.root / "missing" / self.archive.name),
        ):
            with self.subTest(version=version, archive=archive):
                self.assertNotEqual(self.run_generator(version, archive).returncode, 0)
                self.assertEqual(self.cask.read_text(), "existing cask")


if __name__ == "__main__":
    unittest.main()
