"""Core services for Sahsha IDLE++.

This module deliberately has no Qt dependency.  It keeps language discovery,
run plans, diagnostics and VSIX handling testable outside the GUI.
"""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


def _python_runtime() -> str:
    """Return a runnable Python interpreter, including from a frozen IDE."""
    if not getattr(sys, "frozen", False):
        return sys.executable
    candidates = ("python.exe", "python3.exe", "py.exe") if os.name == "nt" else ("python3", "python")
    return next((path for name in candidates if (path := shutil.which(name))), candidates[0])


PYTHON_RUNTIME = _python_runtime()


@dataclass(frozen=True)
class Language:
    name: str
    extensions: tuple[str, ...]
    run_candidates: tuple[tuple[str, ...], ...] = ()
    comment: str = "//"


LANGUAGES = (
    Language("Python", (".py", ".pyw"), ((PYTHON_RUNTIME, "{file}"),), "#"),
    Language("JavaScript", (".js", ".mjs", ".cjs"), (("node", "{file}"),)),
    Language("TypeScript", (".ts", ".tsx"), (("tsx", "{file}"), ("ts-node", "{file}"), ("npx", "tsx", "{file}"))),
    Language("Go", (".go",), (("go", "run", "{file}"),)),
    Language("Rust", (".rs",), (("rustc", "{file}", "-o", "{artifact}"),)),
    Language("Java", (".java",), (("java", "{file}"),)),
    Language("Kotlin", (".kt", ".kts"), (("kotlinc", "-script", "{file}"),)),
    Language("C", (".c",), (("gcc", "{file}", "-o", "{artifact}"),)),
    Language("C++", (".cc", ".cpp", ".cxx", ".h", ".hpp"), (("g++", "{file}", "-o", "{artifact}"),)),
    Language("C#", (".cs",), (("dotnet-script", "{file}"),)),
    Language("Ruby", (".rb",), (("ruby", "{file}"),), "#"),
    Language("PHP", (".php",), (("php", "{file}"),)),
    Language("Lua", (".lua",), (("lua", "{file}"),)),
    Language("Perl", (".pl", ".pm"), (("perl", "{file}"),), "#"),
    Language("PowerShell", (".ps1", ".psm1"), (("pwsh", "-File", "{file}"), ("powershell", "-ExecutionPolicy", "Bypass", "-File", "{file}")), "#"),
    Language("Shell", (".sh", ".bash"), (("bash", "{file}"),), "#"),
    Language("Dart", (".dart",), (("dart", "run", "{file}"),)),
    Language("R", (".r", ".R"), (("Rscript", "{file}"),), "#"),
    Language("Swift", (".swift",), (("swift", "{file}"),)),
    Language("Scala", (".scala",), (("scala", "{file}"),)),
    Language("Elixir", (".ex", ".exs"), (("elixir", "{file}"),), "#"),
    Language("Haskell", (".hs",), (("runghc", "{file}"),)),
    Language("SQL", (".sql",)),
    Language("HTML", (".html", ".htm")),
    Language("CSS", (".css", ".scss", ".sass", ".less")),
    Language("JSON", (".json", ".jsonc")),
    Language("YAML", (".yaml", ".yml"), (), "#"),
    Language("Markdown", (".md", ".markdown")),
    Language("XML", (".xml", ".svg")),
    Language("Vue", (".vue",)),
    Language("Svelte", (".svelte",)),
)

BY_EXTENSION = {ext.lower(): language for language in LANGUAGES for ext in language.extensions}


def language_for(path: str | None) -> Language:
    if not path:
        return Language("Plain Text", ())
    return BY_EXTENSION.get(Path(path).suffix.lower(), Language("Plain Text", ()))


def executable_exists(program: str) -> bool:
    if os.path.isabs(program) and os.path.isfile(program):
        return True
    return shutil.which(program) is not None


def available_command(path: str) -> tuple[list[str] | None, str | None, bool]:
    """Return command, error and whether the command creates a native artifact."""
    lang = language_for(path)
    artifact = str(Path(path).with_name(f".{Path(path).stem}_sahsha_run"))
    if os.name == "nt":
        artifact += ".exe"
    for candidate in lang.run_candidates:
        if executable_exists(candidate[0]):
            command = [part.format(file=os.path.abspath(path), artifact=artifact) for part in candidate]
            compiles = lang.name in {"C", "C++", "Rust"}
            return command, None, compiles
    if not lang.run_candidates:
        return None, f"{lang.name} files are preview/data files and do not have a direct runner.", False
    choices = ", ".join(command[0] for command in lang.run_candidates)
    return None, f"No {lang.name} runtime found. Install one of: {choices}", False


@dataclass
class Diagnostic:
    source: str
    severity: str
    line: int
    column: int
    message: str


def _python_diagnostics(path: str, text: str) -> list[Diagnostic]:
    try:
        ast.parse(text, filename=path)
    except SyntaxError as exc:
        return [Diagnostic("Python", "error", exc.lineno or 1, exc.offset or 1, exc.msg)]
    return []


def _json_diagnostics(text: str) -> list[Diagnostic]:
    try:
        json.loads(text)
    except json.JSONDecodeError as exc:
        return [Diagnostic("JSON", "error", exc.lineno, exc.colno, exc.msg)]
    return []


def _run_tool(command: list[str], timeout: int = 8) -> subprocess.CompletedProcess[str] | None:
    if not executable_exists(command[0]):
        return None
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired):
        return None


def diagnose(path: str, text: str) -> list[Diagnostic]:
    """Fast built-in checks plus an installed ecosystem linter when available."""
    lang = language_for(path).name
    result: list[Diagnostic] = []
    if lang == "Python":
        result.extend(_python_diagnostics(path, text))
        if not result:
            proc = _run_tool(["ruff", "check", "--output-format", "json", path])
            if proc and proc.stdout.strip():
                try:
                    for item in json.loads(proc.stdout):
                        loc = item.get("location", {})
                        result.append(Diagnostic("Ruff", "warning", loc.get("row", 1), loc.get("column", 1), f"{item.get('code', '')}: {item.get('message', '')}"))
                except json.JSONDecodeError:
                    pass
    elif lang == "JSON":
        result.extend(_json_diagnostics(text))
    elif lang in {"JavaScript", "TypeScript"}:
        proc = _run_tool(["eslint", "-f", "json", path])
        if proc and proc.stdout.strip():
            try:
                reports = json.loads(proc.stdout)
                for report in reports:
                    for item in report.get("messages", []):
                        result.append(Diagnostic("ESLint", "error" if item.get("severity") == 2 else "warning", item.get("line", 1), item.get("column", 1), item.get("message", "")))
            except json.JSONDecodeError:
                pass
    return result


class VSIXManager:
    """Safe, partial VS Code extension compatibility layer.

    VSIX JavaScript cannot run without Microsoft's Extension Host.  We import
    declarative contributions (metadata and snippets), which are portable.
    """

    def __init__(self, root: str):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def install(self, vsix_path: str) -> dict:
        source = Path(vsix_path)
        if source.suffix.lower() != ".vsix":
            raise ValueError("The selected file is not a .vsix package")
        with zipfile.ZipFile(source) as archive:
            try:
                raw = archive.read("extension/package.json")
            except KeyError as exc:
                raise ValueError("Invalid VSIX: extension/package.json is missing") from exc
            manifest = json.loads(raw.decode("utf-8-sig"))
            identity = re.sub(r"[^a-zA-Z0-9._-]", "_", f"{manifest.get('publisher', 'local')}.{manifest.get('name', source.stem)}")
            destination = (self.root / identity).resolve()
            root = self.root.resolve()
            if root not in destination.parents:
                raise ValueError("Unsafe extension identity")
            destination.mkdir(parents=True, exist_ok=True)
            for member in archive.infolist():
                if not member.filename.startswith("extension/") or member.is_dir():
                    continue
                relative = Path(member.filename).relative_to("extension")
                target = (destination / relative).resolve()
                if destination != target and destination not in target.parents:
                    raise ValueError("Unsafe path found in VSIX")
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(member) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)
            (destination / ".sahsha-extension.json").write_text(json.dumps({"source": str(source), "compatibility": "declarative"}, indent=2), encoding="utf-8")
            return manifest

    def installed(self) -> list[dict]:
        extensions = []
        for manifest_path in self.root.glob("*/package.json"):
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
                manifest["_path"] = str(manifest_path.parent)
                extensions.append(manifest)
            except (OSError, json.JSONDecodeError):
                continue
        return sorted(extensions, key=lambda item: item.get("displayName", item.get("name", "")).lower())

    def snippets(self, extension: str) -> set[str]:
        words: set[str] = set()
        normalized = extension.lstrip(".").lower()
        for manifest in self.installed():
            contributes = manifest.get("contributes", {})
            for entry in contributes.get("snippets", []):
                language = str(entry.get("language", "")).lower()
                if language not in {normalized, language_for("x." + normalized).name.lower()}:
                    continue
                path = Path(manifest["_path"]) / entry.get("path", "")
                try:
                    data = json.loads(path.read_text(encoding="utf-8-sig"))
                    for snippet in data.values():
                        prefix = snippet.get("prefix", []) if isinstance(snippet, dict) else []
                        if isinstance(prefix, str):
                            words.add(prefix)
                        else:
                            words.update(str(value) for value in prefix)
                except (OSError, json.JSONDecodeError, TypeError):
                    continue
        return words


@dataclass
class ExtensionRecord:
    identity: str
    name: str
    version: str
    publisher: str
    description: str
    source: str
    path: str
    vscode_extension: bool
    contributions: tuple[str, ...]


class ExtensionBridge:
    """Discover declarative extensions from VS Code, Cursor and global npm.

    Executable VS Code extensions still require a real Extension Host. The
    bridge exposes their portable contributions and delegates CLI operations
    to Code/Cursor when those applications are installed.
    """

    def __init__(self, sahsha_root: str):
        self.sahsha_root = Path(sahsha_root)
        self.sahsha_root.mkdir(parents=True, exist_ok=True)
        self.disabled_path = self.sahsha_root / "disabled-extensions.json"
        self.records: list[ExtensionRecord] = []

    @staticmethod
    def extension_roots() -> list[tuple[str, Path]]:
        home = Path.home()
        candidates = [
            ("VS Code", home / ".vscode" / "extensions"),
            ("VS Code Insiders", home / ".vscode-insiders" / "extensions"),
            ("Cursor", home / ".cursor" / "extensions"),
            ("VSCodium", home / ".vscode-oss" / "extensions"),
        ]
        return [(source, path) for source, path in candidates if path.is_dir()]

    @staticmethod
    def available_clis() -> dict[str, str]:
        result = {}
        for name in ("code", "code-insiders", "cursor", "codium"):
            executable = shutil.which(name)
            if executable:
                result[name] = executable
        if os.name == "nt":
            local = Path(os.environ.get("LOCALAPPDATA", ""))
            known = {
                "code": local / "Programs" / "Microsoft VS Code" / "bin" / "code.cmd",
                "cursor": local / "Programs" / "cursor" / "resources" / "app" / "bin" / "cursor.cmd",
            }
            for name, path in known.items():
                if name not in result and path.is_file():
                    result[name] = str(path)
        return result

    @staticmethod
    def npm_global_root() -> Path | None:
        npm = shutil.which("npm")
        if not npm:
            return None
        try:
            proc = subprocess.run([npm, "root", "-g"], capture_output=True, text=True, timeout=8, encoding="utf-8", errors="replace")
            path = Path(proc.stdout.strip())
            return path if proc.returncode == 0 and path.is_dir() else None
        except (OSError, subprocess.TimeoutExpired):
            return None

    @staticmethod
    def _manifest_paths(root: Path, npm=False) -> Iterable[Path]:
        if npm:
            yield from root.glob("*/package.json")
            yield from root.glob("@*/*/package.json")
        else:
            yield from root.glob("*/package.json")

    @staticmethod
    def _record(manifest_path: Path, source: str) -> ExtensionRecord | None:
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            return None
        name = str(data.get("displayName") or data.get("name") or manifest_path.parent.name)
        package_name = str(data.get("name") or manifest_path.parent.name)
        publisher = str(data.get("publisher") or (package_name.split("/")[0].lstrip("@") if package_name.startswith("@") else "npm"))
        identity = f"{publisher}.{package_name.split('/')[-1]}"
        contributes = data.get("contributes") if isinstance(data.get("contributes"), dict) else {}
        vscode = bool(data.get("engines", {}).get("vscode") or contributes)
        return ExtensionRecord(
            identity=identity, name=name, version=str(data.get("version", "?")), publisher=publisher,
            description=str(data.get("description", "")), source=source, path=str(manifest_path.parent),
            vscode_extension=vscode, contributions=tuple(sorted(contributes.keys())),
        )

    def scan(self) -> list[ExtensionRecord]:
        found: dict[tuple[str, str], ExtensionRecord] = {}
        roots = [("Sahsha VSIX", self.sahsha_root)] + self.extension_roots()
        for source, root in roots:
            for manifest in self._manifest_paths(root):
                record = self._record(manifest, source)
                if record:
                    found[(record.source, record.path)] = record
        npm_root = self.npm_global_root()
        if npm_root:
            for manifest in self._manifest_paths(npm_root, npm=True):
                record = self._record(manifest, "npm global")
                if record:
                    found[(record.source, record.path)] = record
        self.records = sorted(found.values(), key=lambda item: (item.name.lower(), item.source))
        return self.records

    def disabled(self) -> set[str]:
        try:
            return set(json.loads(self.disabled_path.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError, TypeError):
            return set()

    def set_enabled(self, record: ExtensionRecord, enabled: bool):
        disabled = self.disabled()
        key = f"{record.source}:{record.path}"
        disabled.discard(key) if enabled else disabled.add(key)
        self.disabled_path.write_text(json.dumps(sorted(disabled), indent=2), encoding="utf-8")

    def is_enabled(self, record: ExtensionRecord) -> bool:
        return f"{record.source}:{record.path}" not in self.disabled()

    def snippets(self, extension: str) -> set[str]:
        normalized = extension.lstrip(".").lower()
        language_names = {normalized, language_for("x." + normalized).name.lower()}
        words: set[str] = set()
        for record in self.records:
            if not record.vscode_extension or not self.is_enabled(record):
                continue
            try:
                manifest = json.loads((Path(record.path) / "package.json").read_text(encoding="utf-8-sig"))
            except (OSError, json.JSONDecodeError):
                continue
            for entry in manifest.get("contributes", {}).get("snippets", []):
                if str(entry.get("language", "")).lower() not in language_names:
                    continue
                snippet_path = Path(record.path) / entry.get("path", "")
                try:
                    data = json.loads(snippet_path.read_text(encoding="utf-8-sig"))
                    for snippet in data.values():
                        prefix = snippet.get("prefix", []) if isinstance(snippet, dict) else []
                        words.update([prefix] if isinstance(prefix, str) else map(str, prefix))
                except (OSError, json.JSONDecodeError, TypeError):
                    continue
        return words

    def themes(self) -> list[dict]:
        themes = []
        for record in self.records:
            if not record.vscode_extension or not self.is_enabled(record):
                continue
            try:
                manifest = json.loads((Path(record.path) / "package.json").read_text(encoding="utf-8-sig"))
            except (OSError, json.JSONDecodeError):
                continue
            for theme in manifest.get("contributes", {}).get("themes", []):
                themes.append({"label": theme.get("label", theme.get("id", record.name)), "uiTheme": theme.get("uiTheme", "vs-dark"), "path": str(Path(record.path) / theme.get("path", "")), "extension": record.identity})
        return themes

    @staticmethod
    def _read_jsonc(path: Path) -> dict:
        text = path.read_text(encoding="utf-8-sig")
        output = []
        in_string = False
        escaped = False
        index = 0
        while index < len(text):
            char = text[index]
            if in_string:
                output.append(char)
                if escaped: escaped = False
                elif char == "\\": escaped = True
                elif char == '"': in_string = False
                index += 1; continue
            if char == '"':
                in_string = True; output.append(char); index += 1; continue
            if char == "/" and index + 1 < len(text) and text[index + 1] == "/":
                index += 2
                while index < len(text) and text[index] not in "\r\n": index += 1
                continue
            if char == "/" and index + 1 < len(text) and text[index + 1] == "*":
                index += 2
                while index + 1 < len(text) and text[index:index + 2] != "*/": index += 1
                index += 2; continue
            output.append(char); index += 1
        cleaned = re.sub(r",\s*([}\]])", r"\1", "".join(output))
        return json.loads(cleaned)

    def theme_colors(self, theme: dict) -> dict[str, str]:
        path = Path(theme["path"])
        try:
            data = self._read_jsonc(path)
        except (OSError, json.JSONDecodeError):
            return {}
        colors = {}
        include = data.get("include")
        if include:
            parent = {**theme, "path": str((path.parent / include).resolve())}
            colors.update(self.theme_colors(parent))
        colors.update({str(key): str(value) for key, value in data.get("colors", {}).items() if isinstance(value, str)})
        return colors

    def install_with_cli(self, target: str, cli: str) -> subprocess.CompletedProcess[str]:
        executable = self.available_clis().get(cli)
        if not executable:
            raise RuntimeError(f"{cli} CLI is not available")
        return subprocess.run([executable, "--install-extension", target, "--force"], capture_output=True, text=True, timeout=120, encoding="utf-8", errors="replace")
