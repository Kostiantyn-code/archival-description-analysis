from pathlib import Path
import shutil
from subprocess import CalledProcessError
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import update_program as updater


@unittest.skipUnless(shutil.which("git"), "Git is required for checkout tests")
class ProgramUpdateTests(unittest.TestCase):
    def test_release_update_preserves_local_files_and_refuses_overwrite(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            upstream, installation = root / "upstream", root / "installation"
            upstream.mkdir()
            updater.git(upstream, "init", "-b", "main")
            updater.git(upstream, "config", "user.email", "test@example.com")
            updater.git(upstream, "config", "user.name", "Test")
            (upstream / ".gitignore").write_text("input/*.xlsx\noutputs/\nmap-data/\n", encoding="utf-8")
            (upstream / "config.yaml").write_text("default", encoding="utf-8")
            (upstream / "program.py").write_text("before", encoding="utf-8")
            updater.git(upstream, "add", ".")
            updater.git(upstream, "commit", "-m", "Initial install")
            updater.git(upstream, "bundle", "create", "../releases.bundle", "--all")
            updater.git(root, "clone", "-b", "main", "./releases.bundle", "installation")
            previous = updater.git(installation, "rev-parse", "HEAD")
            (upstream / "program.py").write_text("after", encoding="utf-8")
            updater.git(upstream, "commit", "-am", "New release")
            updater.git(upstream, "tag", "v1.0.1")
            updater.git(upstream, "commit", "--allow-empty", "-m", "Unreleased commit")
            updater.git(upstream, "bundle", "create", "../releases.bundle", "--all")

            local_files = ["input/book.xlsx", "outputs/report.html", "map-data/registry.sqlite"]
            for item in local_files:
                path = installation / item
                path.parent.mkdir()
                path.write_text(item, encoding="utf-8")
            config = installation / "config.yaml"
            config.write_text("custom", encoding="utf-8")
            with (patch.object(updater, "REPOSITORY_URL", "../releases.bundle"),
                  patch.object(updater, "read_release", return_value={"tag_name": "v1.0.1"}) as release):
                with self.assertRaisesRegex(ValueError, "local changes"):
                    updater.update_checkout(installation)
                release.assert_not_called()
                self.assertEqual(updater.git(installation, "rev-parse", "HEAD"), previous)
                self.assertEqual(config.read_text(encoding="utf-8"), "custom")

                config.write_text("default", encoding="utf-8")
                self.assertIn("Updated to v1.0.1", updater.update_checkout(installation))
                self.assertEqual(updater.git(installation, "rev-parse", "HEAD"),
                                 updater.git(upstream, "rev-parse", "v1.0.1"))
                self.assertEqual((installation / "program.py").read_text(encoding="utf-8"), "after")
                self.assertIn("already contains", updater.update_checkout(installation))
                for item in local_files:
                    self.assertEqual((installation / item).read_text(encoding="utf-8"), item)

                (upstream / "input").mkdir()
                (upstream / "input" / "book.xlsx").write_text("replacement", encoding="utf-8")
                updater.git(upstream, "add", "-f", "input/book.xlsx")
                updater.git(upstream, "commit", "-m", "Ignored file collision")
                updater.git(upstream, "tag", "v1.0.2")
                updater.git(upstream, "bundle", "create", "../releases.bundle", "--all")
                release.return_value = {"tag_name": "v1.0.2"}
                with self.assertRaises(CalledProcessError):
                    updater.update_checkout(installation)
                self.assertEqual((installation / "input" / "book.xlsx").read_text(encoding="utf-8"),
                                 "input/book.xlsx")
