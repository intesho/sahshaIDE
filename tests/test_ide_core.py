import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from ide_core import ExtensionBridge, ExtensionRecord, VSIXManager, diagnose, language_for
from advanced_features import MIRROR_CATALOG, SmartBackupManager


class CoreTests(unittest.TestCase):
    def test_language_detection(self):
        self.assertEqual(language_for("main.py").name, "Python")
        self.assertEqual(language_for("main.cpp").name, "C++")
        self.assertEqual(language_for("app.tsx").name, "TypeScript")

    def test_python_syntax_diagnostic(self):
        items = diagnose("broken.py", "def broken(:\n    pass")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].severity, "error")

    def test_json_diagnostic(self):
        self.assertEqual(diagnose("good.json", '{"ok": true}'), [])
        self.assertTrue(diagnose("bad.json", '{"ok": }'))

    def test_vsix_snippet_import(self):
        with tempfile.TemporaryDirectory() as temp:
            archive_path = Path(temp) / "demo.vsix"
            manifest = {
                "name": "demo", "publisher": "tests", "version": "1.0.0",
                "contributes": {"snippets": [{"language": "python", "path": "snippets/python.json"}]},
            }
            snippets = {"Print": {"prefix": "pprint", "body": "print($1)"}}
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("extension/package.json", json.dumps(manifest))
                archive.writestr("extension/snippets/python.json", json.dumps(snippets))
            manager = VSIXManager(str(Path(temp) / "installed"))
            manager.install(str(archive_path))
            self.assertIn("pprint", manager.snippets(".py"))

    def test_smart_backup_deduplicates_and_restores(self):
        with tempfile.TemporaryDirectory() as temp:
            manager = SmartBackupManager(str(Path(temp) / "backups"), retention=5)
            source = str(Path(temp) / "app.py")
            first = manager.snapshot(source, "print('one')", "auto")
            duplicate = manager.snapshot(source, "print('one')", "auto")
            second = manager.snapshot(source, "print('two')", "save")
            self.assertIsNotNone(first)
            self.assertIsNone(duplicate)
            self.assertEqual(len(manager.list_snapshots(source)), 2)
            self.assertEqual(manager.read(second), "print('two')")

    def test_mirror_catalog_has_all_providers(self):
        self.assertEqual(len(MIRROR_CATALOG), 19)
        self.assertTrue(any("Docker" in ecosystems for _, ecosystems, _ in MIRROR_CATALOG))
        self.assertTrue(all(url.startswith("https://") for _, _, url in MIRROR_CATALOG))

    def test_extension_bridge_reads_manifest_and_jsonc_theme(self):
        with tempfile.TemporaryDirectory() as temp:
            package = Path(temp) / "demo"
            package.mkdir()
            manifest = {"name": "demo", "displayName": "Demo", "publisher": "tests", "version": "1.2.3", "engines": {"vscode": "*"}, "contributes": {"themes": [{"label": "Demo Dark", "path": "theme.json"}]}}
            (package / "package.json").write_text(json.dumps(manifest), encoding="utf-8")
            (package / "theme.json").write_text('{ // comment\n "colors": {"editor.background": "#010203",},\n}', encoding="utf-8")
            record = ExtensionBridge._record(package / "package.json", "Cursor")
            self.assertTrue(record.vscode_extension)
            bridge = ExtensionBridge(str(Path(temp) / "installed"))
            bridge.records = [record]
            theme = bridge.themes()[0]
            self.assertEqual(bridge.theme_colors(theme)["editor.background"], "#010203")


if __name__ == "__main__":
    unittest.main()
