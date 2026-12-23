import csv
import hashlib
import io
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile


INSTALLER = Path(__file__).resolve().parents[1] / "install.sh"
WHEEL = "wojciechai-0.1.0-py3-none-any.whl"


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.assets = self.root / "assets"
        self.assets.mkdir()
        self.bin = self.root / "bin"
        self.bin.mkdir()
        curl = self.bin / "curl"
        curl.write_text(
            "#!/bin/sh\n"
            "while [ \"$#\" -gt 0 ]; do\n"
            "  case \"$1\" in\n"
            "    --output) out=$2; shift 2 ;;\n"
            "    https://*) url=$1; shift ;;\n"
            "    *) shift ;;\n"
            "  esac\n"
            "done\n"
            "cp \"$WOJAI_TEST_ASSETS/${url##*/}\" \"$out\"\n",
            encoding="utf-8",
        )
        curl.chmod(0o755)
        self.env = {
            **os.environ,
            "HOME": str(self.home),
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "WOJAI_TEST_ASSETS": str(self.assets),
            "PIP_NO_INDEX": "1",
        }
        files = {
            "wojciechai/__init__.py": "",
            "wojciechai/cli.py": "def main():\n    print('test installer')\n",
            "wojciechai-0.1.0.dist-info/METADATA":
                "Metadata-Version: 2.1\nName: wojciechai\nVersion: 0.1.0\n",
            "wojciechai-0.1.0.dist-info/WHEEL":
                "Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
            "wojciechai-0.1.0.dist-info/entry_points.txt":
                "[console_scripts]\nwojai = wojciechai.cli:main\n",
        }
        record = "wojciechai-0.1.0.dist-info/RECORD"
        records = io.StringIO(newline="")
        writer = csv.writer(records)
        for name in (*files, record):
            writer.writerow([name, "", ""])
        files[record] = records.getvalue()
        with zipfile.ZipFile(self.assets / WHEEL, "w") as archive:
            for name, content in files.items():
                archive.writestr(name, content)
        digest = hashlib.sha256((self.assets / WHEEL).read_bytes()).hexdigest()
        (self.assets / "SHA256SUMS").write_text(f"{digest}  {WHEEL}\n", encoding="utf-8")

    def run_installer(self, tag="v0.1.0"):
        return subprocess.run(
            ["sh", str(INSTALLER), tag], env=self.env, text=True, capture_output=True
        )

    def test_installs_and_upgrades_owned_launcher(self):
        first = self.run_installer()
        self.assertEqual(first.returncode, 0, first.stderr)
        link = self.home / ".local/bin/wojai"
        self.assertTrue(link.is_symlink())
        old_target = os.readlink(link)
        result = subprocess.run([str(link)], text=True, capture_output=True)
        self.assertEqual(result.stdout.strip(), "test installer")

        second = self.run_installer()
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertNotEqual(os.readlink(link), old_target)

    def test_rejects_bad_checksum_without_installing(self):
        (self.assets / "SHA256SUMS").write_text(f"{'0' * 64}  {WHEEL}\n", encoding="utf-8")
        result = self.run_installer()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("checksum verification failed", result.stderr)
        self.assertFalse((self.home / ".local/bin/wojai").exists())

    def test_refuses_to_replace_unrelated_launcher(self):
        link = self.home / ".local/bin/wojai"
        link.parent.mkdir(parents=True)
        link.write_text("existing", encoding="utf-8")
        result = self.run_installer()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(link.read_text(encoding="utf-8"), "existing")

    def test_rejects_invalid_tag(self):
        result = self.run_installer("v1.0.0/../../other")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Expected a release tag", result.stderr)


if __name__ == "__main__":
    unittest.main()
