"""Advanced workspace services and widgets for Sahsha IDLE++."""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

import requests
from PyQt6.QtCore import QThread, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFormLayout, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPushButton,
    QSplitter, QTabWidget, QTableWidget, QTableWidgetItem, QTextEdit,
    QVBoxLayout, QWidget,
)


BUILTIN_EXTENSIONS = (
    ("Sahsha Python", "Python IntelliSense, syntax checks and Smart Debug", "Built-in"),
    ("Sahsha Web Tools", "HTML, CSS, JavaScript and TypeScript tooling", "Built-in"),
    ("Sahsha C/C++", "Build and run integration for GCC and G++", "Built-in"),
    ("Sahsha REST Client", "Postman-style HTTP workspace", "Built-in"),
    ("Sahsha AI", "OpenAI, Gemini, DeepSeek and local Ollama assistant", "Built-in"),
    ("Sahsha Smart Backup", "Compressed version history and restore", "Built-in"),
    ("Sahsha Git Essentials", "Repository status integration", "Built-in"),
    ("Sahsha Media", "Workspace music player", "Built-in"),
    ("Mirror Auto", "Iranian package mirror discovery and latency selector", "Built-in"),
)


MIRROR_CATALOG = (
    ("سازمان فناوری اطلاعات ایران (ITO)", "Python,npm,Yarn,CentOS,Fedora,Rocky,Linux", "https://repo-portal.ito.gov.ir/repo"),
    ("Jamko / ایران ریپازیتوری", "Maven,Gradle,Android SDK,NuGet,Yarn,Composer,pip,APT,RPM", "https://jamko.ir"),
    ("Runflare Mirror", "PyPI,npm,NuGet,Go,Maven,Gradle,Docker,Yarn,Composer,Linux", "https://runflare.com/mirrors/"),
    ("Liara Mirrors", "PyPI,npm,Go,NuGet,GitHub,GHCR,Docker,Composer,Registry", "https://liara.ir/mirrors"),
    ("CHRepo / Iran Repository", "npm,PyPI,NuGet,Maven,Composer,Docker", "https://npm.chrepo.ir/"),
    ("Kargadan", "NuGet,PyPI,Yarn,Docker,MCR,Maven,Gradle,Go,Composer", "https://mirror.kargadan.ir/"),
    ("Hyperclouds", "Cargo,Go,PyPI,Docker,RubyGems", "https://mirrors.hyperclouds.ir/"),
    ("PardisCo", "PyPI,npm,Go,NuGet,Docker,Linux", "https://mirrors.pardisco.co"),
    ("Chabokan ایران", "npm,Python,PHP,Docker,NuGet", "https://iran.chabokan.net/"),
    ("Myket Maven", "Maven Central,Google Maven,JitPack", "https://maven.myket.ir"),
    ("IranGit", "GitHub,Git", "https://scorpian.ir/"),
    ("GitHub release proxy", "GitHub Releases,GitHub", "https://gitdl.theazizi.ir"),
    ("ArvanCloud Linux Mirror", "Ubuntu,Debian,Alpine,Arch,Manjaro,CentOS,OpenSUSE,Linux", "https://mirror.arvancloud.ir"),
    ("Shatel Mirror", "Ubuntu,Debian,Kali,Linux", "https://mirror.shatel.ir"),
    ("KubarCloud Mirrors", "Ubuntu,Debian,Alpine,Arch Linux,Kernel,Linux", "https://mirrors.kubarcloud.com"),
    ("University of Isfahan Repo", "Debian,Ubuntu,Mint,Arch,Manjaro,Alpine,Rocky,Fedora,OpenSUSE,Linux", "https://repo.iut.ac.ir"),
    ("MobinHost Docker Mirror", "Docker", "https://docker.mobinhost.com"),
    ("Focker", "Docker", "https://focker.ir"),
    ("HamDocker", "Docker,Docker Registry", "https://hub.hamdocker.ir"),
)


class MirrorProbeWorker(QThread):
    completed = pyqtSignal(list)

    def __init__(self, mirrors, parent=None):
        super().__init__(parent)
        self.mirrors = mirrors

    @staticmethod
    def probe(entry):
        name, ecosystems, url = entry
        started = time.perf_counter()
        try:
            response = requests.get(url, timeout=8, stream=True, allow_redirects=True, headers={"User-Agent": "Sahsha-MirrorAuto/1.0"})
            elapsed = (time.perf_counter() - started) * 1000
            return {"name": name, "url": url, "ok": response.status_code < 500, "status": response.status_code, "latency": elapsed}
        except requests.RequestException as exc:
            return {"name": name, "url": url, "ok": False, "status": 0, "latency": None, "error": str(exc)}

    def run(self):
        results = []
        with ThreadPoolExecutor(max_workers=min(10, len(self.mirrors))) as pool:
            futures = [pool.submit(self.probe, entry) for entry in self.mirrors]
            for future in as_completed(futures):
                results.append(future.result())
        self.completed.emit(results)


class MirrorAutoWidget(QWidget):
    """Discover, filter and benchmark Iranian package mirrors."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.worker = None
        self.results = {}
        self._build_ui()
        self.populate()

    def _build_ui(self):
        root = QVBoxLayout(self); root.setContentsMargins(10, 10, 10, 10)
        header = QHBoxLayout()
        title = QLabel("MIRROR AUTO"); title.setObjectName("sectionTitle"); header.addWidget(title)
        self.ecosystem = QComboBox()
        ecosystems = sorted({part.strip() for _, values, _ in MIRROR_CATALOG for part in values.split(",")})
        self.ecosystem.addItems(["All ecosystems", *ecosystems]); self.ecosystem.currentTextChanged.connect(self.populate)
        header.addWidget(self.ecosystem)
        self.search = QLineEdit(); self.search.setPlaceholderText("Search providers or ecosystems"); self.search.textChanged.connect(self.populate); header.addWidget(self.search, 1)
        self.test_btn = QPushButton("Test all mirrors"); self.test_btn.setObjectName("primaryButton"); self.test_btn.clicked.connect(self.test_all); header.addWidget(self.test_btn)
        root.addLayout(header)
        self.summary = QLabel("19 mirror providers available — select an ecosystem and run the latency test.")
        root.addWidget(self.summary)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Provider", "Ecosystems", "Portal URL", "Availability", "Latency"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.doubleClicked.connect(self.open_selected)
        root.addWidget(self.table, 1)
        actions = QHBoxLayout()
        self.best_label = QLabel("Fastest: not tested"); actions.addWidget(self.best_label); actions.addStretch()
        copy_btn = QPushButton("Copy portal URL"); copy_btn.clicked.connect(self.copy_selected); actions.addWidget(copy_btn)
        open_btn = QPushButton("Open documentation / mirror"); open_btn.clicked.connect(self.open_selected); actions.addWidget(open_btn)
        root.addLayout(actions)

    def filtered(self):
        ecosystem = self.ecosystem.currentText() if hasattr(self, "ecosystem") else "All ecosystems"
        query = self.search.text().lower() if hasattr(self, "search") else ""
        result = []
        for entry in MIRROR_CATALOG:
            haystack = " ".join(entry).lower()
            if ecosystem != "All ecosystems" and ecosystem.lower() not in entry[1].lower(): continue
            if query and query not in haystack: continue
            result.append(entry)
        return result

    def populate(self):
        entries = self.filtered(); self.table.setRowCount(len(entries))
        for row, (name, ecosystems, url) in enumerate(entries):
            probe = self.results.get(url, {})
            availability = f'✓ Online ({probe.get("status", "")})' if probe.get("ok") else (f'× Offline ({probe.get("status", 0)})' if probe else "Not tested")
            latency = f'{probe["latency"]:.0f} ms' if probe.get("latency") is not None else "—"
            for column, value in enumerate((name, ecosystems, url, availability, latency)):
                item = QTableWidgetItem(value); item.setData(Qt.ItemDataRole.UserRole, url); self.table.setItem(row, column, item)

    def test_all(self):
        entries = self.filtered()
        if not entries: return
        self.test_btn.setEnabled(False); self.test_btn.setText("Testing…"); self.summary.setText(f"Testing {len(entries)} providers in parallel…")
        self.worker = MirrorProbeWorker(entries, self)
        self.worker.completed.connect(self.show_results); self.worker.start()

    def show_results(self, results):
        self.results.update({item["url"]: item for item in results})
        self.test_btn.setEnabled(True); self.test_btn.setText("Test all mirrors"); self.populate()
        online = [item for item in results if item.get("ok") and item.get("latency") is not None]
        if online:
            fastest = min(online, key=lambda item: item["latency"])
            self.best_label.setText(f'Fastest: {fastest["name"]} ({fastest["latency"]:.0f} ms)')
            self.summary.setText(f'{len(online)}/{len(results)} providers reachable. Mirror Auto selected {fastest["name"]}.')
            for row in range(self.table.rowCount()):
                if self.table.item(row, 2).text() == fastest["url"]:
                    self.table.selectRow(row); break
        else:
            self.summary.setText("No mirror responded. Check the network or try again.")

    def selected_url(self):
        row = self.table.currentRow()
        return self.table.item(row, 2).text() if row >= 0 and self.table.item(row, 2) else None

    def open_selected(self, *_):
        url = self.selected_url()
        if url: QDesktopServices.openUrl(QUrl(url))

    def copy_selected(self):
        url = self.selected_url()
        if url: QApplication.clipboard().setText(url); self.summary.setText(f"Copied: {url}")


@dataclass
class Snapshot:
    id: str
    source: str
    created_at: str
    reason: str
    content_hash: str
    size: int
    compressed_size: int


class SmartBackupManager:
    """Content-addressed compressed snapshots with bounded retention."""

    def __init__(self, root: str, retention: int = 60):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.retention = max(5, retention)

    def _bucket(self, source: str) -> Path:
        identity = hashlib.sha256(os.path.abspath(source).encode("utf-8")).hexdigest()[:20]
        bucket = self.root / identity
        bucket.mkdir(parents=True, exist_ok=True)
        return bucket

    def _index_path(self, source: str) -> Path:
        return self._bucket(source) / "index.json"

    def list_snapshots(self, source: str) -> list[Snapshot]:
        try:
            raw = json.loads(self._index_path(source).read_text(encoding="utf-8"))
            return [Snapshot(**item) for item in raw]
        except (OSError, json.JSONDecodeError, TypeError):
            return []

    def snapshot(self, source: str, content: str, reason: str = "auto") -> Snapshot | None:
        payload = content.encode("utf-8")
        digest = hashlib.sha256(payload).hexdigest()
        existing = self.list_snapshots(source)
        if existing and existing[0].content_hash == digest:
            return None
        stamp = datetime.now().strftime("%Y%m%dT%H%M%S.%f")
        snapshot_id = f"{stamp}-{digest[:8]}"
        destination = self._bucket(source) / f"{snapshot_id}.txt.gz"
        with gzip.open(destination, "wb", compresslevel=6) as handle:
            handle.write(payload)
        item = Snapshot(snapshot_id, os.path.abspath(source), datetime.now().isoformat(timespec="seconds"), reason, digest, len(payload), destination.stat().st_size)
        snapshots = [item, *existing]
        for stale in snapshots[self.retention:]:
            try:
                (self._bucket(source) / f"{stale.id}.txt.gz").unlink()
            except OSError:
                pass
        self._index_path(source).write_text(json.dumps([asdict(entry) for entry in snapshots[:self.retention]], ensure_ascii=False, indent=2), encoding="utf-8")
        return item

    def read(self, snapshot: Snapshot) -> str:
        with gzip.open(self._bucket(snapshot.source) / f"{snapshot.id}.txt.gz", "rb") as handle:
            return handle.read().decode("utf-8")


class RequestWorker(QThread):
    completed = pyqtSignal(dict)

    def __init__(self, spec: dict, parent=None):
        super().__init__(parent)
        self.spec = spec

    def run(self):
        started = time.perf_counter()
        try:
            response = requests.request(
                self.spec["method"], self.spec["url"], params=self.spec.get("params"),
                headers=self.spec.get("headers"), data=self.spec.get("data"),
                json=self.spec.get("json"), auth=self.spec.get("auth"),
                timeout=self.spec.get("timeout", 30), verify=self.spec.get("verify", True),
                allow_redirects=self.spec.get("redirects", True),
            )
            elapsed = (time.perf_counter() - started) * 1000
            try:
                pretty = json.dumps(response.json(), ensure_ascii=False, indent=2)
            except (ValueError, json.JSONDecodeError):
                pretty = response.text
            self.completed.emit({
                "ok": True, "status": response.status_code, "reason": response.reason,
                "elapsed": elapsed, "size": len(response.content), "body": pretty,
                "headers": dict(response.headers), "cookies": response.cookies.get_dict(),
                "url": response.url,
            })
        except Exception as exc:
            self.completed.emit({"ok": False, "error": str(exc), "elapsed": (time.perf_counter() - started) * 1000})


class KeyValueTable(QTableWidget):
    def __init__(self, headers=("Key", "Value"), parent=None):
        super().__init__(3, len(headers), parent)
        self.setHorizontalHeaderLabels(headers)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.verticalHeader().hide()

    def values(self) -> dict[str, str]:
        result = {}
        for row in range(self.rowCount()):
            key = self.item(row, 0)
            value = self.item(row, 1)
            if key and key.text().strip():
                result[key.text().strip()] = value.text() if value else ""
        return result

    def add_empty_row(self):
        self.insertRow(self.rowCount())


class RestClientWidget(QWidget):
    """An integrated Postman-style REST workbench."""

    def __init__(self, storage_dir: str, parent=None):
        super().__init__(parent)
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.history_path = self.storage_dir / "rest-history.json"
        self.worker = None
        self.history = self._load_history()
        self._build_ui()
        self._render_history()

    def _build_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        root.addWidget(splitter)

        history_panel = QWidget()
        history_layout = QVBoxLayout(history_panel)
        history_layout.setContentsMargins(6, 6, 6, 6)
        history_layout.addWidget(QLabel("HISTORY"))
        self.history_search = QLineEdit()
        self.history_search.setPlaceholderText("Filter requests")
        self.history_search.textChanged.connect(self._render_history)
        history_layout.addWidget(self.history_search)
        self.history_list = QListWidget()
        self.history_list.itemDoubleClicked.connect(self.load_history_item)
        history_layout.addWidget(self.history_list)
        clear = QPushButton("Clear history")
        clear.clicked.connect(self.clear_history)
        history_layout.addWidget(clear)
        splitter.addWidget(history_panel)

        request_panel = QWidget()
        layout = QVBoxLayout(request_panel)
        layout.setContentsMargins(8, 8, 8, 8)
        address = QHBoxLayout()
        self.method = QComboBox(); self.method.addItems(["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"])
        self.url = QLineEdit(); self.url.setPlaceholderText("https://api.example.com/v1/resource")
        self.send = QPushButton("Send")
        self.send.setObjectName("primaryButton")
        self.send.clicked.connect(self.send_request)
        address.addWidget(self.method); address.addWidget(self.url, 1); address.addWidget(self.send)
        layout.addLayout(address)

        self.request_tabs = QTabWidget()
        self.params = KeyValueTable(); self.headers = KeyValueTable()
        self.request_tabs.addTab(self.params, "Params")
        self.request_tabs.addTab(self.headers, "Headers")
        self.request_tabs.addTab(self._auth_widget(), "Authorization")
        self.request_tabs.addTab(self._body_widget(), "Body")
        self.variables = KeyValueTable(("Variable", "Current value"))
        self.request_tabs.addTab(self.variables, "Variables")
        self.request_tabs.addTab(self._settings_widget(), "Settings")
        layout.addWidget(self.request_tabs, 1)

        response_header = QHBoxLayout()
        response_header.addWidget(QLabel("RESPONSE"))
        response_header.addStretch()
        self.response_meta = QLabel("Ready")
        response_header.addWidget(self.response_meta)
        layout.addLayout(response_header)
        self.response_tabs = QTabWidget()
        self.response_body = QTextEdit(); self.response_body.setReadOnly(True)
        self.response_headers = QTextEdit(); self.response_headers.setReadOnly(True)
        self.response_cookies = QTextEdit(); self.response_cookies.setReadOnly(True)
        self.response_tabs.addTab(self.response_body, "Body")
        self.response_tabs.addTab(self.response_headers, "Headers")
        self.response_tabs.addTab(self.response_cookies, "Cookies")
        layout.addWidget(self.response_tabs, 2)
        splitter.addWidget(request_panel)
        splitter.setSizes([230, 900])

    def _auth_widget(self):
        widget = QWidget(); form = QFormLayout(widget)
        self.auth_type = QComboBox(); self.auth_type.addItems(["No Auth", "Bearer Token", "Basic Auth", "API Key"])
        self.auth_token = QLineEdit(); self.auth_token.setEchoMode(QLineEdit.EchoMode.Password)
        self.auth_user = QLineEdit(); self.auth_password = QLineEdit(); self.auth_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_name = QLineEdit("X-API-Key"); self.api_key_value = QLineEdit(); self.api_key_value.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Type", self.auth_type); form.addRow("Token", self.auth_token)
        form.addRow("Username", self.auth_user); form.addRow("Password", self.auth_password)
        form.addRow("API key header", self.api_key_name); form.addRow("API key value", self.api_key_value)
        return widget

    def _body_widget(self):
        tabs = QTabWidget()
        self.body_none = QWidget(); self.body_raw = QTextEdit(); self.body_raw.setPlaceholderText("Raw request body")
        self.body_json = QTextEdit(); self.body_json.setPlaceholderText('{\n  "key": "value"\n}')
        self.body_form = KeyValueTable()
        tabs.addTab(self.body_none, "none"); tabs.addTab(self.body_json, "JSON"); tabs.addTab(self.body_raw, "Raw"); tabs.addTab(self.body_form, "Form")
        self.body_tabs = tabs
        return tabs

    def _settings_widget(self):
        widget = QWidget(); form = QFormLayout(widget)
        self.timeout = QLineEdit("30")
        self.verify_ssl = QCheckBox("Verify TLS certificates"); self.verify_ssl.setChecked(True)
        self.follow_redirects = QCheckBox("Follow redirects"); self.follow_redirects.setChecked(True)
        form.addRow("Timeout (seconds)", self.timeout); form.addRow(self.verify_ssl); form.addRow(self.follow_redirects)
        return widget

    def _spec(self):
        variables = self.variables.values()
        def resolve(value):
            result = str(value)
            for key, replacement in variables.items():
                result = result.replace("{{" + key + "}}", replacement)
            return result
        headers = {key: resolve(value) for key, value in self.headers.values().items()}
        auth = None
        if self.auth_type.currentText() == "Bearer Token" and self.auth_token.text():
            headers["Authorization"] = f"Bearer {self.auth_token.text()}"
        elif self.auth_type.currentText() == "Basic Auth":
            auth = (self.auth_user.text(), self.auth_password.text())
        elif self.auth_type.currentText() == "API Key" and self.api_key_name.text():
            headers[self.api_key_name.text()] = self.api_key_value.text()
        spec = {"method": self.method.currentText(), "url": resolve(self.url.text().strip()), "params": {key: resolve(value) for key, value in self.params.values().items()}, "headers": headers, "auth": auth,
                "timeout": float(self.timeout.text() or 30), "verify": self.verify_ssl.isChecked(), "redirects": self.follow_redirects.isChecked()}
        if self.body_tabs.currentIndex() == 1 and self.body_json.toPlainText().strip():
            spec["json"] = json.loads(resolve(self.body_json.toPlainText()))
        elif self.body_tabs.currentIndex() == 2:
            spec["data"] = resolve(self.body_raw.toPlainText())
        elif self.body_tabs.currentIndex() == 3:
            spec["data"] = {key: resolve(value) for key, value in self.body_form.values().items()}
        return spec

    def send_request(self):
        if not self.url.text().strip():
            QMessageBox.warning(self, "REST Client", "Enter a request URL first.")
            return
        try:
            spec = self._spec()
        except (ValueError, json.JSONDecodeError) as exc:
            QMessageBox.warning(self, "Invalid request", str(exc)); return
        self.send.setEnabled(False); self.send.setText("Sending…"); self.response_meta.setText("Working…")
        self.worker = RequestWorker(spec, self)
        self.worker.completed.connect(lambda result, request=spec: self.show_response(result, request))
        self.worker.start()

    def show_response(self, result, request):
        self.send.setEnabled(True); self.send.setText("Send")
        if result.get("ok"):
            status = result["status"]
            color = "#4ec9b0" if status < 400 else "#f48771"
            self.response_meta.setText(f'<span style="color:{color}">{status} {result["reason"]}</span>  {result["elapsed"]:.0f} ms  {result["size"]} B')
            self.response_body.setPlainText(result["body"])
            self.response_headers.setPlainText("\n".join(f"{k}: {v}" for k, v in result["headers"].items()))
            self.response_cookies.setPlainText(json.dumps(result["cookies"], indent=2))
        else:
            self.response_meta.setText(f'Failed in {result["elapsed"]:.0f} ms')
            self.response_body.setPlainText(result["error"])
        record = {"method": request["method"], "url": request["url"], "time": datetime.now().isoformat(timespec="seconds"), "status": result.get("status")}
        self.history.insert(0, record); self.history = self.history[:100]; self._save_history(); self._render_history()

    def _load_history(self):
        try: return json.loads(self.history_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError): return []

    def _save_history(self):
        self.history_path.write_text(json.dumps(self.history, ensure_ascii=False, indent=2), encoding="utf-8")

    def _render_history(self):
        if not hasattr(self, "history_list"): return
        query = self.history_search.text().lower(); self.history_list.clear()
        for record in self.history:
            label = f'{record["method"]}  {record["url"]}'
            if query and query not in label.lower(): continue
            item = QListWidgetItem(label); item.setData(Qt.ItemDataRole.UserRole, record); self.history_list.addItem(item)

    def load_history_item(self, item):
        record = item.data(Qt.ItemDataRole.UserRole); self.method.setCurrentText(record["method"]); self.url.setText(record["url"])

    def clear_history(self):
        self.history = []; self._save_history(); self._render_history()
