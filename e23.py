import sys
import os
import subprocess
import shutil
import json
import difflib
from datetime import datetime
import importlib.util
import requests
import zipfile
import io
import os
import sys
import html as html_lib

from ide_core import (PYTHON_RUNTIME, ExtensionBridge, ExtensionRecord, VSIXManager, available_command, diagnose, language_for)
from advanced_features import BUILTIN_EXTENSIONS, MirrorAutoWidget, RestClientWidget, SmartBackupManager
import importlib
import inspect
from PyQt6.QtWidgets import QGridLayout
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QMenuBar, QMenu, QFileDialog, QTabWidget, QTextEdit,
                             QTreeWidget, QTreeWidgetItem, QSplitter, QDockWidget,
                             QListWidget, QListWidgetItem, QPushButton, QLabel,
                             QInputDialog, QMessageBox, QTextBrowser, QFrame, QCheckBox, QDialog, QCompleter, QAbstractItemView, QLineEdit, QSlider, QStyle, QComboBox, QFormLayout, QGroupBox, QScrollArea, QToolBar, QToolButton, QSizePolicy, QSpinBox, QFontComboBox, QStackedWidget)
from PyQt6.QtCore import Qt, QProcess, QDir, QTimer, QSize, QSettings, pyqtSignal, QRegularExpression, QStringListModel, QPoint, QUrl, QThread, QMutex, QWaitCondition
from PyQt6.QtGui import QAction, QIcon, QSyntaxHighlighter, QTextCharFormat, QTextFormat, QTextOption, QColor, QFont, QFontMetricsF, QPalette, QKeySequence, QTextDocument, QTextCursor, QWheelEvent, QDesktopServices, QTextBlock
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget
import importlib.util
import requests
import zipfile
import io
import os
import sys

class PluginManager:
    def __init__(self, main_window):
        self.main_window = main_window
        self.plugins_dir = os.path.join(self.main_window.get_appdata_path(), "plugins")
        if not os.path.exists(self.plugins_dir):
            os.makedirs(self.plugins_dir)
        self.loaded_plugins = {}

    def fetch_plugins_list(self):
        try:
            response = requests.get("http://solve.captcha.sahsha.ir/sahshaidlepl/plugins.json", timeout=10)
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            self.main_window.debug_widget.append(f"Error fetching plugins: {e}")
        return []

    def install_plugin(self, plugin_info):
        install_url = plugin_info.get("install")
        name = plugin_info.get("name")
        if not install_url:
            return False
        try:
            self.main_window.debug_widget.append(f"Downloading {name}...")
            response = requests.get(install_url, timeout=30)
            if response.status_code == 200:
                file_path = os.path.join(self.plugins_dir, f"{name}.extn")
                with open(file_path, 'wb') as f:
                    f.write(response.content)
                self.main_window.debug_widget.append(f"Installed {name} to {file_path}")
                return True
        except Exception as e:
            self.main_window.debug_widget.append(f"Error installing plugin: {e}")
        return False



    def load_plugins(self):
        if self.plugins_dir not in sys.path:
            sys.path.append(self.plugins_dir)
        
        for item in os.listdir(self.plugins_dir):
            item_path = os.path.join(self.plugins_dir, item)
            
            if os.path.isfile(item_path) and item.endswith('.extn'):
                self.load_single_plugin(item, item_path)
            
            elif os.path.isdir(item_path):
                plugin_file = os.path.join(item_path, "plugin.py")
                if not os.path.exists(plugin_file):
                    plugin_file = os.path.join(item_path, "__init__.py")
                if os.path.exists(plugin_file):
                    self.load_single_plugin(item, plugin_file)



    def load_single_plugin(self, file_name, file_path):
        try:
            module_name = f"plugin_{file_name.replace('.', '_')}_{id(self)}"
            
            spec = importlib.util.spec_from_file_location(module_name, file_path)
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                sys.modules[module_name] = module
                
                spec.loader.exec_module(module)
                
                plugin_name = getattr(module, 'name', file_name)
                
                init_func = getattr(module, 'initialize', None)
                
                if init_func:
                    self.main_window.debug_widget.append(f"Initializing {plugin_name}...")
                    init_func(self.main_window)
                    
                    self.loaded_plugins[plugin_name] = module
                    self.main_window.debug_widget.append(f"Plugin loaded successfully: {plugin_name}")
                else:
                    self.main_window.debug_widget.append(f"Plugin {plugin_name} found, but 'initialize' function is missing.")
                    
        except ImportError as e:
            self.main_window.debug_widget.append(f"<span style='color: red;'>Import Error in {file_name}: {str(e)}</span>")
            self.main_window.debug_widget.append("Please install required libraries (e.g., pip install PyQt6-WebEngine)")
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            self.main_window.debug_widget.append(f"<span style='color: red;'>Error loading plugin {file_name}:</span>")
            self.main_window.debug_widget.append(error_details)



class PluginStoreDialog(QDialog):
    def __init__(self, main_window, plugin_manager):
        super().__init__(main_window)
        self.main_window = main_window
        self.plugin_manager = plugin_manager
        self.setWindowTitle("Extension Store")
        self.resize(800, 600)
        
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)

        header_widget = QWidget()
        header_layout = QHBoxLayout(header_widget)
        header_layout.setContentsMargins(10, 10, 10, 10)
        
        title_label = QLabel("Available Extensions")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()
        
        self.refresh_btn = QPushButton("Refresh List")
        self.refresh_btn.clicked.connect(self.load_plugins)
        header_layout.addWidget(self.refresh_btn)
        
        self.layout.addWidget(header_widget)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        self.scroll_content = QWidget()
        self.grid_layout = QGridLayout(self.scroll_content)
        self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.grid_layout.setSpacing(15) 
        self.grid_layout.setContentsMargins(20, 20, 20, 20)
        
        self.scroll.setWidget(self.scroll_content)
        self.layout.addWidget(self.scroll)

        self.plugins_data = []
        self.load_plugins()

    def load_plugins(self):
        if hasattr(self, 'scroll_content') and self.scroll_content:
            self.scroll_content.deleteLater()
        
        self.scroll_content = QWidget()
        self.grid_layout = QGridLayout(self.scroll_content)
        self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.grid_layout.setSpacing(15)
        self.grid_layout.setContentsMargins(20, 20, 20, 20)
        self.scroll.setWidget(self.scroll_content)
        
        self.plugins_data = self.plugin_manager.fetch_plugins_list()
        row, col = 0, 0
        for p in self.plugins_data:
            card = self.create_plugin_card(p)
            self.grid_layout.addWidget(card, row, col)
            col += 1
            if col >= 2:
                col = 0
                row += 1
        self.grid_layout.setRowStretch(row, 1)





        

    def create_plugin_card(self, plugin_info):
        card = QFrame()
        card.setFrameShape(QFrame.Shape.StyledPanel)
        card.setStyleSheet("""
            QFrame {
                background-color: #333333;
                border-radius: 8px;
                border: 1px solid #444;
            }
            QFrame:hover {
                border: 1px solid #007acc;
                background-color: #3d3d3d;
            }
            QLabel { color: #ffffff; border: none; }
            QPushButton {
                background-color: #007acc;
                color: white;
                border-radius: 4px;
                padding: 6px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #0098ff; }
            QPushButton:pressed { background-color: #005a9e; }
        """)
        card.setFixedHeight(220)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(10, 10, 10, 10)

        name_lbl = QLabel(plugin_info.get("name", "Unknown"))
        name_lbl.setStyleSheet("font-size: 14px; font-weight: bold; color: #4fc1ff;")
        layout.addWidget(name_lbl)

        meta_lbl = QLabel(f"By {plugin_info.get('author', 'Unknown')} | v{plugin_info.get('version', '1.0')}")
        meta_lbl.setStyleSheet("font-size: 10px; color: #aaaaaa;")
        layout.addWidget(meta_lbl)

        desc_lbl = QLabel(plugin_info.get("description", "No description available."))
        desc_lbl.setWordWrap(True)
        desc_lbl.setStyleSheet("font-size: 11px; color: #dddddd;")
        layout.addWidget(desc_lbl)

        layout.addStretch()

        install_btn = QPushButton("Install")
        install_btn.clicked.connect(lambda checked, p=plugin_info: self.install_plugin(p, install_btn))
        layout.addWidget(install_btn)

        return card

    def install_plugin(self, plugin_info, btn):
        name = plugin_info.get("name")
        btn.setText("Installing...")
        btn.setEnabled(False)
        QApplication.processEvents()

        success = self.plugin_manager.install_plugin(plugin_info)
        
        if success:
            btn.setText("Installed")
            btn.setStyleSheet("background-color: #28a745; color: white; border-radius: 4px; padding: 6px;")
            self.main_window.debug_widget.append(f"Plugin {name} installed successfully.")
            self.plugin_manager.load_plugins()
        else:
            btn.setText("Failed")
            btn.setStyleSheet("background-color: #dc3545; color: white; border-radius: 4px; padding: 6px;")
            QMessageBox.critical(self, "Error", "Failed to install plugin.")



class ThemeManager:
    def __init__(self):
        self.dark_palette = QPalette()
        self.dark_palette.setColor(QPalette.ColorRole.Window, QColor(53, 53, 53))
        self.dark_palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.white)
        self.dark_palette.setColor(QPalette.ColorRole.Base, QColor(25, 25, 25))
        self.dark_palette.setColor(QPalette.ColorRole.AlternateBase, QColor(53, 53, 53))
        self.dark_palette.setColor(QPalette.ColorRole.ToolTipBase, Qt.GlobalColor.white)
        self.dark_palette.setColor(QPalette.ColorRole.ToolTipText, Qt.GlobalColor.white)
        self.dark_palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.white)
        self.dark_palette.setColor(QPalette.ColorRole.Button, QColor(53, 53, 53))
        self.dark_palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.white)
        self.dark_palette.setColor(QPalette.ColorRole.BrightText, Qt.GlobalColor.red)
        self.dark_palette.setColor(QPalette.ColorRole.Link, QColor(42, 130, 218))
        self.dark_palette.setColor(QPalette.ColorRole.Highlight, QColor(42, 130, 218))
        self.dark_palette.setColor(QPalette.ColorRole.HighlightedText, Qt.GlobalColor.black)
        self.light_palette = QApplication.style().standardPalette()

    def apply_theme(self, app, is_dark):
        if is_dark:
            app.setPalette(self.dark_palette)
        else:
            app.setPalette(self.light_palette)

class DiffViewer(QTextBrowser):
    def __init__(self):
        super().__init__()
        self.setStyleSheet("font-family: Consolas; font-size: 10pt;")

    def show_diff(self, old_text, new_text):
        self.clear()
        diff = difflib.unified_diff(old_text.splitlines(keepends=True), new_text.splitlines(keepends=True), lineterm='')
        output = ""
        for line in diff:
            if line.startswith('+') and not line.startswith('+++'):
                output += f'<span style="color: green;">{line}</span>'
            elif line.startswith('-') and not line.startswith('---'):
                output += f'<span style="color: red;">{line}</span>'
            elif line.startswith('@@'):
                output += f'<span style="color: blue; font-weight: bold;">{line}</span>'
            else:
                output += f'<span>{line}</span>'
        self.setHtml(output)

class PythonHighlighter(QSyntaxHighlighter):
    def __init__(self, document):
        super().__init__(document)
        self.highlighting_rules = []
        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor("#569CD6"))
        keyword_format.setFontWeight(QFont.Weight.Bold)
        keywords = [
            "False", "None", "True", "and", "as", "assert", "async", "await", "break", "class",
            "continue", "def", "del", "elif", "else", "except", "finally", "for", "from", "global",
            "if", "import", "in", "is", "lambda", "nonlocal", "not", "or", "pass", "raise", "return",
            "try", "while", "with", "yield", "print", "range", "len", "str", "int", "float", "list",
            "dict", "set", "tuple", "open", "os", "sys", "json", "subprocess", "datetime", "math",
            "random", "time", "re", "collections", "itertools", "functools", "pathlib", "typing",
            "enum", "threading", "multiprocessing", "logging", "unittest", "hashlib", "base64",
            "urllib", "http", "socket", "ssl", "csv", "xml", "html", "sqlite3", "pickle", "typing",
            "numpy", "pandas", "matplotlib", "requests", "flask", "django", "sqlalchemy", "pytest",
            "self", "cls", "super", "object", "bool", "bytes", "bytearray", "complex", "frozenset",
            "memoryview", "type", "Ellipsis", "NotImplemented", "abs", "all", "any", "ascii", "bin",
            "chr", "compile", "complex", "delattr", "dir", "divmod", "eval", "exec", "filter",
            "format", "getattr", "globals", "hasattr", "hash", "help", "hex", "id", "input",
            "isinstance", "issubclass", "iter", "locals", "map", "max", "min", "next", "oct",
            "ord", "pow", "print", "property", "repr", "round", "setattr", "slice", "sorted",
            "staticmethod", "sum", "vars", "zip"
        ]
        for word in keywords:
            pattern = QRegularExpression(r'\b' + word + r'\b')
            self.highlighting_rules.append((pattern, keyword_format))
        string_format = QTextCharFormat()
        string_format.setForeground(QColor("#CE9178"))
        self.highlighting_rules.append((QRegularExpression(r'".*?"|\'.*?\''), string_format))
        comment_format = QTextCharFormat()
        comment_format.setForeground(QColor("#6A9955"))
        self.highlighting_rules.append((QRegularExpression(r'#.*'), comment_format))
        function_format = QTextCharFormat()
        function_format.setForeground(QColor("#DCDCAA"))
        self.highlighting_rules.append((QRegularExpression(r'\b[A-Za-z0-9_]+(?=\()'), function_format))
        number_format = QTextCharFormat()
        number_format.setForeground(QColor("#B5CEA8"))
        self.highlighting_rules.append((QRegularExpression(r'\b\d+\b'), number_format))
        self.import_format = QTextCharFormat()
        self.import_format.setForeground(QColor("#9CDCFE"))
        self.highlighting_rules.append((QRegularExpression(r'\b(?:import|from)\s+[a-zA-Z0-9_.]+'), self.import_format))

    def highlightBlock(self, text):
        for pattern, format in self.highlighting_rules:
            match_iterator = pattern.globalMatch(text)
            while match_iterator.hasNext():
                match = match_iterator.next()
                self.setFormat(match.capturedStart(), match.capturedLength(), format)

class HtmlHighlighter(QSyntaxHighlighter):
    def __init__(self, document):
        super().__init__(document)
        self.highlighting_rules = []
        tag_format = QTextCharFormat()
        tag_format.setForeground(QColor("#569CD6"))
        self.highlighting_rules.append((QRegularExpression(r'<[^>]+>'), tag_format))
        attr_format = QTextCharFormat()
        attr_format.setForeground(QColor("#9CDCFE"))
        self.highlighting_rules.append((QRegularExpression(r'\s[a-zA-Z-]+='), attr_format))
        string_format = QTextCharFormat()
        string_format.setForeground(QColor("#CE9178"))
        self.highlighting_rules.append((QRegularExpression(r'".*?"|\'.*?\''), string_format))
        comment_format = QTextCharFormat()
        comment_format.setForeground(QColor("#6A9955"))
        self.highlighting_rules.append((QRegularExpression(r'<!--.*?-->'), comment_format))

    def highlightBlock(self, text):
        for pattern, format in self.highlighting_rules:
            match_iterator = pattern.globalMatch(text)
            while match_iterator.hasNext():
                match = match_iterator.next()
                self.setFormat(match.capturedStart(), match.capturedLength(), format)

class CssHighlighter(QSyntaxHighlighter):
    def __init__(self, document):
        super().__init__(document)
        self.highlighting_rules = []
        selector_format = QTextCharFormat()
        selector_format.setForeground(QColor("#D7BA7D"))
        self.highlighting_rules.append((QRegularExpression(r'[.#]?[a-zA-Z0-9_-]+(?=\s*\{)'), selector_format))
        property_format = QTextCharFormat()
        property_format.setForeground(QColor("#9CDCFE"))
        self.highlighting_rules.append((QRegularExpression(r'[a-zA-Z-]+(?=\s*:)'), property_format))
        value_format = QTextCharFormat()
        value_format.setForeground(QColor("#CE9178"))
        self.highlighting_rules.append((QRegularExpression(r':.*?(?=;)'), value_format))

    def highlightBlock(self, text):
        for pattern, format in self.highlighting_rules:
            match_iterator = pattern.globalMatch(text)
            while match_iterator.hasNext():
                match = match_iterator.next()
                self.setFormat(match.capturedStart(), match.capturedLength(), format)

class JsHighlighter(QSyntaxHighlighter):
    def __init__(self, document):
        super().__init__(document)
        self.highlighting_rules = []
        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor("#569CD6"))
        keyword_format.setFontWeight(QFont.Weight.Bold)
        keywords = [
            "var", "let", "const", "function", "return", "if", "else", "for", "while",
            "switch", "case", "break", "continue", "new", "this", "class", "extends",
            "import", "export", "default", "try", "catch", "finally", "throw", "async", "await", "true", "false", "null", "undefined",
            "console", "document", "window", "alert", "prompt", "confirm", "Array", "Object", "String", "Number", "Boolean", "Date", "Math", "JSON", "RegExp", "Error", "Promise", "Map", "Set", "Symbol", "typeof", "instanceof", "void", "delete", "in", "of"
        ]
        for word in keywords:
            pattern = QRegularExpression(r'\b' + word + r'\b')
            self.highlighting_rules.append((pattern, keyword_format))
        string_format = QTextCharFormat()
        string_format.setForeground(QColor("#CE9178"))
        self.highlighting_rules.append((QRegularExpression(r'".*?"|\'.*?\'|`.*?`'), string_format))
        comment_format = QTextCharFormat()
        comment_format.setForeground(QColor("#6A9955"))
        self.highlighting_rules.append((QRegularExpression(r'//.*|/\*.*?\*/'), comment_format))
        function_format = QTextCharFormat()
        function_format.setForeground(QColor("#DCDCAA"))
        self.highlighting_rules.append((QRegularExpression(r'\b[A-Za-z0-9_]+(?=\()'), function_format))
        number_format = QTextCharFormat()
        number_format.setForeground(QColor("#B5CEA8"))
        self.highlighting_rules.append((QRegularExpression(r'\b\d+\b'), number_format))

    def highlightBlock(self, text):
        for pattern, format in self.highlighting_rules:
            match_iterator = pattern.globalMatch(text)
            while match_iterator.hasNext():
                match = match_iterator.next()
                self.setFormat(match.capturedStart(), match.capturedLength(), format)

class UniversalHighlighter(QSyntaxHighlighter):
    """VS Code inspired fallback highlighting for the wider language registry."""
    def __init__(self, document, extension=""):
        super().__init__(document)
        self.rules = []
        keyword = QTextCharFormat()
        keyword.setForeground(QColor("#C586C0"))
        keyword.setFontWeight(QFont.Weight.Bold)
        words = ("abstract alias as async await break case catch class const continue def do else "
                 "enum export extends false final finally fn for foreach from func function if "
                 "implements import in interface let match module namespace new nil null of package "
                 "private protected public raise return self static struct super switch this throw "
                 "trait true try type typeof using var void while with yield").split()
        self.rules.append((QRegularExpression(r"\b(?:" + "|".join(words) + r")\b"), keyword))
        string = QTextCharFormat(); string.setForeground(QColor("#CE9178"))
        self.rules.append((QRegularExpression(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\''), string))
        number = QTextCharFormat(); number.setForeground(QColor("#B5CEA8"))
        self.rules.append((QRegularExpression(r"\b(?:0x[\dA-Fa-f]+|\d+(?:\.\d+)?)\b"), number))
        comment = QTextCharFormat(); comment.setForeground(QColor("#6A9955"))
        marker = "#" if extension in {".rb", ".r", ".R", ".sh", ".yaml", ".yml", ".ps1"} else "//"
        pattern = r"#.*" if marker == "#" else r"//.*|/\*.*?\*/"
        self.rules.append((QRegularExpression(pattern), comment))

    def highlightBlock(self, text):
        for pattern, fmt in self.rules:
            matches = pattern.globalMatch(text)
            while matches.hasNext():
                match = matches.next()
                self.setFormat(match.capturedStart(), match.capturedLength(), fmt)

class DiagnosticsWorker(QThread):
    completed = pyqtSignal(str, list)
    def __init__(self, path, text, parent=None):
        super().__init__(parent)
        self.path = path
        self.text = text

    def run(self):
        self.completed.emit(self.path, diagnose(self.path, self.text))

class ExtensionScanWorker(QThread):
    completed = pyqtSignal(list)
    def __init__(self, bridge, parent=None):
        super().__init__(parent)
        self.bridge = bridge

    def run(self):
        self.completed.emit(self.bridge.scan())

class CodeEditor(QTextEdit):
    text_changed = pyqtSignal()
    def __init__(self, file_path=None, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        font = QFont("Cascadia Code", 11)
        font.setStyleHint(QFont.StyleHint.Monospace)
        font.setFixedPitch(True)
        self.setFont(font)
        self.setTabStopDistance(QFontMetricsF(font).horizontalAdvance(" ") * 4)
        self.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        self.setAcceptRichText(False)
        self.highlighter = None
        self.completer = None
        self.autocomplete_enabled = True
        self.whitespace_visible = False
        self.apply_highlighter()
        self.setup_completer()
        self.textChanged.connect(self.text_changed.emit)
        self.cursorPositionChanged.connect(self.highlight_current_line)
        self.highlight_current_line()

    def highlight_current_line(self):
        selection = QTextEdit.ExtraSelection()
        selection.format.setBackground(QColor("#252526"))
        selection.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
        selection.cursor = self.textCursor()
        selection.cursor.clearSelection()
        self.setExtraSelections([selection])

    def set_whitespace_visible(self, visible):
        self.whitespace_visible = visible
        option = self.document().defaultTextOption()
        flags = option.flags()
        marker = QTextOption.Flag.ShowTabsAndSpaces
        option.setFlags(flags | marker if visible else flags & ~marker)
        self.document().setDefaultTextOption(option)

    def setup_completer(self):
        self.completer = QCompleter(self)
        self.completer.setWidget(self)
        self.completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.activated.connect(self.insert_completion)
        self.update_completer_model()

    def update_completer_model(self, extra_words=None):
        ext = ""
        if self.file_path:
            ext = os.path.splitext(self.file_path)[1].lower()
        words = []
        if ext == '.py':
            words = [
                "False", "None", "True", "and", "as", "assert", "async", "await", "break", "class",
                "continue", "def", "del", "elif", "else", "except", "finally", "for", "from", "global",
                "if", "import", "in", "is", "lambda", "nonlocal", "not", "or", "pass", "raise", "return",
                "try", "while", "with", "yield", "print", "range", "len", "str", "int", "float", "list",
                "dict", "set", "tuple", "open", "os", "sys", "json", "subprocess", "datetime", "math",
                "random", "time", "re", "collections", "itertools", "functools", "pathlib", "typing",
                "enum", "threading", "multiprocessing", "logging", "unittest", "hashlib", "base64",
                "urllib", "http", "socket", "ssl", "csv", "xml", "html", "sqlite3", "pickle", "typing",
                "numpy", "pandas", "matplotlib", "requests", "flask", "django", "sqlalchemy", "pytest",
                "self", "cls", "super", "object", "bool", "bytes", "bytearray", "complex", "frozenset",
                "memoryview", "type", "Ellipsis", "NotImplemented", "abs", "all", "any", "ascii", "bin",
                "chr", "compile", "complex", "delattr", "dir", "divmod", "eval", "exec", "filter",
                "format", "getattr", "globals", "hasattr", "hash", "help", "hex", "id", "input",
                "isinstance", "issubclass", "iter", "locals", "map", "max", "min", "next", "oct",
                "ord", "pow", "print", "property", "repr", "round", "setattr", "slice", "sorted",
                "staticmethod", "sum", "vars", "zip", "Exception", "ValueError", "TypeError", "KeyError"
            ]
        elif ext == '.html':
            words = [
                "html", "head", "body", "div", "span", "p", "a", "img", "ul", "ol", "li", "table", "tr", "td", "th", "form", "input", "button", "script", "style", "link", "meta", "title", "header", "footer", "nav", "section", "article", "aside", "main", "h1", "h2", "h3", "h4", "h5", "h6", "br", "hr", "iframe", "canvas", "svg", "video", "audio", "source", "track", "embed", "object", "param", "map", "area", "blockquote", "pre", "code", "strong", "em", "b", "i", "u", "s", "sub", "sup", "small", "mark", "del", "ins", "abbr", "address", "bdo", "bdi", "cite", "q", "dfn", "kbd", "samp", "var", "data", "time", "ruby", "rt", "rp", "wbr", "col", "colgroup", "tbody", "thead", "tfoot", "caption", "fieldset", "legend", "label", "select", "optgroup", "option", "textarea", "datalist", "keygen", "output", "progress", "meter", "details", "summary", "dialog", "menu", "menuitem", "template", "slot", "canvas", "noscript"
            ]
        elif ext == '.css':
            words = [
                "align-content", "align-items", "align-self", "all", "animation", "animation-delay", "animation-direction", "animation-duration", "animation-fill-mode", "animation-iteration-count", "animation-name", "animation-play-state", "animation-timing-function", "backface-visibility", "background", "background-attachment", "background-blend-mode", "background-clip", "background-color", "background-image", "background-origin", "background-position", "background-repeat", "background-size", "border", "border-bottom", "border-bottom-color", "border-bottom-left-radius", "border-bottom-right-radius", "border-bottom-style", "border-bottom-width", "border-collapse", "border-color", "border-image", "border-image-outset", "border-image-repeat", "border-image-slice", "border-image-source", "border-image-width", "border-left", "border-left-color", "border-left-style", "border-left-width", "border-radius", "border-right", "border-right-color", "border-right-style", "border-right-width", "border-spacing", "border-style", "border-top", "border-top-color", "border-top-left-radius", "border-top-right-radius", "border-top-style", "border-top-width", "border-width", "bottom", "box-decoration-break", "box-shadow", "box-sizing", "break-after", "break-before", "break-inside", "caption-side", "clear", "clip", "color", "column-count", "column-fill", "column-gap", "column-rule", "column-rule-color", "column-rule-style", "column-rule-width", "column-span", "column-width", "columns", "content", "counter-increment", "counter-reset", "cursor", "direction", "display", "empty-cells", "filter", "flex", "flex-basis", "flex-direction", "flex-flow", "flex-grow", "flex-shrink", "flex-wrap", "float", "font", "font-family", "font-feature-settings", "font-kerning", "font-language-override", "font-size", "font-size-adjust", "font-stretch", "font-style", "font-synthesis", "font-variant", "font-variant-alternates", "font-variant-caps", "font-variant-east-asian", "font-variant-ligatures", "font-variant-numeric", "font-weight", "grid", "grid-area", "grid-auto-columns", "grid-auto-flow", "grid-auto-rows", "grid-column", "grid-column-end", "grid-column-gap", "grid-column-start", "grid-gap", "grid-row", "grid-row-end", "grid-row-gap", "grid-row-start", "grid-template", "grid-template-areas", "grid-template-columns", "grid-template-rows", "hanging-punctuation", "height", "hyphens", "icon", "image-orientation", "image-rendering", "ime-mode", "isolation", "justify-content", "left", "letter-spacing", "line-break", "line-height", "list-style", "list-style-image", "list-style-position", "list-style-type", "margin", "margin-bottom", "margin-left", "margin-right", "margin-top", "marks", "mask", "mask-type", "max-height", "max-width", "min-height", "min-width", "mix-blend-mode", "nav-down", "nav-index", "nav-left", "nav-right", "nav-up", "opacity", "order", "orphans", "outline", "outline-color", "outline-offset", "outline-style", "outline-width", "overflow", "overflow-wrap", "overflow-x", "overflow-y", "padding", "padding-bottom", "padding-left", "padding-right", "padding-top", "page-break-after", "page-break-before", "page-break-inside", "perspective", "perspective-origin", "pointer-events", "position", "quotes", "resize", "right", "tab-size", "table-layout", "text-align", "text-align-last", "text-combine-upright", "text-decoration", "text-decoration-color", "text-decoration-line", "text-decoration-style", "text-indent", "text-justify", "text-orientation", "text-overflow", "text-shadow", "text-transform", "text-underline-position", "top", "transform", "transform-origin", "transform-style", "transition", "transition-delay", "transition-duration", "transition-property", "transition-timing-function", "unicode-bidi", "vertical-align", "visibility", "white-space", "widows", "width", "word-break", "word-spacing", "word-wrap", "writing-mode", "z-index"
            ]
        elif ext == '.js':
            words = [
                "var", "let", "const", "function", "return", "if", "else", "for", "while",
                "switch", "case", "break", "continue", "new", "this", "class", "extends",
                "import", "export", "default", "try", "catch", "finally", "throw", "async", "await", "true", "false", "null", "undefined",
                "console", "document", "window", "alert", "prompt", "confirm", "Array", "Object", "String", "Number", "Boolean", "Date", "Math", "JSON", "RegExp", "Error", "Promise", "Map", "Set", "Symbol", "typeof", "instanceof", "void", "delete", "in", "of", "addEventListener", "getElementById", "querySelector", "querySelectorAll", "createElement", "appendChild", "removeChild", "innerHTML", "innerText", "textContent", "classList", "className", "style", "setAttribute", "getAttribute", "fetch", "then", "catch", "async", "await", "JSON.stringify", "JSON.parse", "localStorage", "sessionStorage", "setTimeout", "setInterval", "clearTimeout", "clearInterval", "requestAnimationFrame", "cancelAnimationFrame", "scrollTo", "scrollBy", "getBoundingClientRect", "offsetTop", "offsetLeft", "offsetWidth", "offsetHeight", "clientTop", "clientLeft", "clientWidth", "clientHeight", "scrollWidth", "scrollHeight", "scrollTop", "scrollLeft", "preventDefault", "stopPropagation", "target", "currentTarget", "bubbles", "cancelable", "defaultPrevented", "eventPhase", "timeStamp", "type", "which", "keyCode", "charCode", "shiftKey", "ctrlKey", "altKey", "metaKey", "button", "buttons", "clientX", "clientY", "screenX", "screenY", "pageX", "pageY", "relatedTarget", "fromElement", "toElement", "view", "detail", "dataTransfer", "clipboardData", "deltaX", "deltaY", "deltaZ", "deltaMode"
            ]
        else:
            words = [
                "False", "None", "True", "and", "as", "assert", "async", "await", "break", "class",
                "continue", "def", "del", "elif", "else", "except", "finally", "for", "from", "global",
                "if", "import", "in", "is", "lambda", "nonlocal", "not", "or", "pass", "raise", "return",
                "try", "while", "with", "yield", "print", "range", "len", "str", "int", "float", "list",
                "dict", "set", "tuple", "open", "os", "sys", "json", "subprocess", "datetime", "math",
                "random", "time", "re", "collections", "itertools", "functools", "pathlib", "typing",
                "enum", "threading", "multiprocessing", "logging", "unittest", "hashlib", "base64",
                "urllib", "http", "socket", "ssl", "csv", "xml", "html", "sqlite3", "pickle", "typing",
                "numpy", "pandas", "matplotlib", "requests", "flask", "django", "sqlalchemy", "pytest",
                "self", "cls", "super", "object", "bool", "bytes", "bytearray", "complex", "frozenset",
                "memoryview", "type", "Ellipsis", "NotImplemented", "abs", "all", "any", "ascii", "bin",
                "chr", "compile", "complex", "delattr", "dir", "divmod", "eval", "exec", "filter",
                "format", "getattr", "globals", "hasattr", "hash", "help", "hex", "id", "input",
                "isinstance", "issubclass", "iter", "locals", "map", "max", "min", "next", "oct",
                "ord", "pow", "print", "property", "repr", "round", "setattr", "slice", "sorted",
                "staticmethod", "sum", "vars", "zip",
                "var", "let", "const", "function", "console", "document", "window", "alert", "prompt", "confirm",
                "body", "div", "span", "p", "a", "img", "ul", "ol", "li", "table", "tr", "td", "th", "form", "input", "button", "script", "style", "link", "meta", "head", "html", "title"
            ]
        local_words = self.get_local_variables()
        words.extend(local_words)
        cursor = self.textCursor()
        block = cursor.block()
        line_text = block.text()
        if '.' in line_text:
            parts = line_text.split('.')
            if len(parts) > 1:
                object_name = parts[-2].strip()
                if object_name and object_name.isidentifier():
                    try:
                        imported_module = importlib.import_module(object_name)
                        module_members = dir(imported_module)
                        clean_members = [m for m in module_members if not m.startswith('__')]
                        words.extend(clean_members)
                    except ImportError:
                        pass
                    except Exception:
                        pass
        if extra_words:
            words.extend(extra_words)
        model = QStringListModel(words, self.completer)
        self.completer.setModel(model)


        
    def get_local_variables(self):
        text = self.toPlainText()
        words = set()
        lines = text.split('\n')
        for line in lines:
            if '=' in line:
                parts = line.split('=')
                var_part = parts[0].strip()
                if var_part and not var_part.startswith('#'):
                    words.add(var_part.split()[0])
            elif 'def ' in line:
                parts = line.split('def ')
                if len(parts) > 1:
                    func_name = parts[1].split('(')[0].strip()
                    if func_name:
                        words.add(func_name)
            elif 'class ' in line:
                parts = line.split('class ')
                if len(parts) > 1:
                    class_name = parts[1].split('(')[0].split(':')[0].strip()
                    if class_name:
                        words.add(class_name)
        return list(words)

    def insert_completion(self, completion):
        tc = self.textCursor()
        tc.select(QTextCursor.SelectionType.WordUnderCursor)
        tc.insertText(completion)
        self.completer.popup().hide()

    def text_under_cursor(self):
        tc = self.textCursor()
        if tc.isNull() or tc.position() == 0:
            return ""
        tc.select(QTextCursor.SelectionType.WordUnderCursor)
        return tc.selectedText()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Backspace:
            cursor = self.textCursor()
            block_text = cursor.block().text()
            pos_in_block = cursor.positionInBlock()
            
            text_before_cursor = block_text[:pos_in_block]
            
            if text_before_cursor.endswith("    "):
                cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor, 4)
                cursor.removeSelectedText()
                return
        if self.completer and self.completer.popup().isVisible():
            if event.key() in (Qt.Key.Key_Enter, Qt.Key.Key_Return, Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
                event.ignore()
                return
            if event.key() == Qt.Key.Key_Escape:
                self.completer.popup().hide()
                return
            if event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Home, Qt.Key.Key_End, Qt.Key.Key_PageUp, Qt.Key.Key_PageDown):
                super().keyPressEvent(event)
                return
        if event.key() == Qt.Key.Key_Tab:
            if self.completer and self.completer.popup().isVisible():
                completion = self.completer.popup().currentIndex().data()
                if completion:
                    tc = self.textCursor()
                    tc.select(QTextCursor.SelectionType.WordUnderCursor)
                    tc.insertText(completion)
                    self.completer.popup().hide()
                return
            cursor = self.textCursor()
            cursor.insertText("    ")
        else:
            super().keyPressEvent(event)
            if self.autocomplete_enabled and self.completer:
                try:
                    prefix = self.text_under_cursor()
                    if len(prefix) >= 1:
                        self.completer.setCompletionPrefix(prefix)
                        popup = self.completer.popup()
                        popup.setCurrentIndex(self.completer.completionModel().index(0, 0))
                        cr = self.cursorRect()
                        cr.setWidth(popup.sizeHintForColumn(0) + popup.verticalScrollBar().sizeHint().width())
                        self.completer.complete(cr)
                        current_word = self.text_under_cursor()
                        if current_word and self.completer:
                            model = self.completer.model()
                            if model:
                                for row in range(model.rowCount()):
                                    index = model.index(row, 0)
                                    word = model.data(index)
                                    if word == current_word:
                                        self.completer.popup().hide()
                                        break
                        
                    else:
                        self.completer.popup().hide()
                except Exception:
                    pass

    def wheelEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if event.angleDelta().y() > 0:
                self.zoomIn(2)
            else:
                self.zoomOut(2)
        else:
            super().wheelEvent(event)

    def apply_highlighter(self):
        if self.highlighter:
            self.highlighter.deleteLater()
        ext = ""
        if self.file_path:
            ext = os.path.splitext(self.file_path)[1].lower()
        if ext == '.py':
            self.highlighter = PythonHighlighter(self.document())
        elif ext == '.html':
            self.highlighter = HtmlHighlighter(self.document())
        elif ext == '.css':
            self.highlighter = CssHighlighter(self.document())
        elif ext in ['.js', '.mjs', '.cjs', '.ts', '.tsx']:
            self.highlighter = JsHighlighter(self.document())
        else:
            self.highlighter = UniversalHighlighter(self.document(), ext)

    def keyPressEvent(self, event):
        if self.completer and self.completer.popup().isVisible():
            if event.key() == Qt.Key.Key_Escape:
                self.completer.popup().hide(); return

        if event.key() == Qt.Key.Key_Tab and not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            if self.completer and self.completer.popup().isVisible():
                completion = self.completer.popup().currentIndex().data()
                if completion:
                    self.insert_completion(completion)
                return
            self.indent_selection(False)
            return
        if event.key() == Qt.Key.Key_Backtab or (event.key() == Qt.Key.Key_Tab and event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            self.indent_selection(True)
            return
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            cursor = self.textCursor()
            line = cursor.block().text(); position = cursor.positionInBlock()
            before, after = line[:position], line[position:]
            base_indent = before[:len(before) - len(before.lstrip(" \t"))]
            increase = before.rstrip().endswith((":", "{", "[", "("))
            indent = base_indent + ("    " if increase else "")
            paired = before.rstrip().endswith(("{", "[", "(")) and after.lstrip().startswith(("}", "]", ")"))
            cursor.insertText("\n" + indent)
            if paired:
                cursor.insertText("\n" + base_indent)
                cursor.movePosition(QTextCursor.MoveOperation.Up)
                cursor.movePosition(QTextCursor.MoveOperation.EndOfLine)
                self.setTextCursor(cursor)
            return
        if event.key() == Qt.Key.Key_Backspace:
            cursor = self.textCursor(); line = cursor.block().text(); pos = cursor.positionInBlock()
            pairs = {"()", "[]", "{}", "''", '\"\"'}
            if pos > 0 and pos < len(line) and line[pos - 1:pos + 1] in pairs:
                cursor.deletePreviousChar(); cursor.deleteChar(); return
            before = line[:pos]
            if before and not before.strip() and len(before.expandtabs(4)) % 4 == 0:
                remove = min(4, len(before)); cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor, remove); cursor.removeSelectedText(); return
        text = event.text()
        pairs = {"(": ")", "[": "]", "{": "}", '"': '"', "'": "'"}
        if text in pairs:
            cursor = self.textCursor()
            if cursor.hasSelection():
                selected = cursor.selectedText(); cursor.insertText(text + selected + pairs[text]); return
            cursor.insertText(text + pairs[text]); cursor.movePosition(QTextCursor.MoveOperation.Left); self.setTextCursor(cursor); return
        if text in (")", "]", "}", "'", '"'):
            cursor = self.textCursor(); line = cursor.block().text(); pos = cursor.positionInBlock()
            if pos < len(line) and line[pos] == text:
                cursor.movePosition(QTextCursor.MoveOperation.Right); self.setTextCursor(cursor); return
        super().keyPressEvent(event)
        self.show_completions()

    def indent_selection(self, outdent=False):
        cursor = self.textCursor()
        if not cursor.hasSelection():
            if outdent:
                cursor.movePosition(QTextCursor.MoveOperation.StartOfLine)
                cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, min(4, len(cursor.block().text()) - len(cursor.block().text().lstrip())))
                cursor.removeSelectedText()
            else:
                cursor.insertText("    ")
            return
        start, end = cursor.selectionStart(), cursor.selectionEnd()
        cursor.setPosition(start); cursor.movePosition(QTextCursor.MoveOperation.StartOfLine)
        cursor.beginEditBlock()
        while cursor.position() <= end:
            if outdent:
                cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, min(4, len(cursor.block().text()) - len(cursor.block().text().lstrip())))
                removed = len(cursor.selectedText()); cursor.removeSelectedText(); end -= removed
            else:
                cursor.insertText("    "); end += 4
            if not cursor.movePosition(QTextCursor.MoveOperation.NextBlock): break
        cursor.endEditBlock()

    def show_completions(self):
        if not self.autocomplete_enabled or not self.completer:
            return
        prefix = self.text_under_cursor()
        if len(prefix) < 2:
            self.completer.popup().hide(); return
        self.completer.setCompletionPrefix(prefix)
        popup = self.completer.popup(); popup.setCurrentIndex(self.completer.completionModel().index(0, 0))
        rect = self.cursorRect(); rect.setWidth(max(260, popup.sizeHintForColumn(0) + popup.verticalScrollBar().sizeHint().width()))
        self.completer.complete(rect)



class SearchDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Find")
        self.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        h_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Find...")
        self.search_input.textChanged.connect(self.perform_search)
        h_layout.addWidget(self.search_input)
        self.prev_btn = QPushButton("▲")
        self.prev_btn.setFixedWidth(30)
        self.prev_btn.clicked.connect(self.find_prev)
        h_layout.addWidget(self.prev_btn)
        self.next_btn = QPushButton("▼")
        self.next_btn.setFixedWidth(30)
        self.next_btn.clicked.connect(self.find_next)
        h_layout.addWidget(self.next_btn)
        self.close_btn = QPushButton("×")
        self.close_btn.setFixedWidth(30)
        self.close_btn.clicked.connect(self.close)
        h_layout.addWidget(self.close_btn)
        layout.addLayout(h_layout)
        self.parent_editor = None
        self.search_format = QTextCharFormat()
        self.search_format.setBackground(QColor("#613214"))

    def set_editor(self, editor):
        self.parent_editor = editor
        self.perform_search()

    def perform_search(self):
        if not self.parent_editor:
            return
        text = self.search_input.text()
        document = self.parent_editor.document()
        cursor = self.parent_editor.textCursor()
        cursor.beginEditBlock()
        cursor.select(QTextCursor.SelectionType.Document)
        cursor.setCharFormat(QTextCharFormat())
        cursor.endEditBlock()
        if text:
            highlight_cursor = QTextCursor(document)
            while not highlight_cursor.isNull() and not highlight_cursor.atEnd():
                highlight_cursor = document.find(text, highlight_cursor, QTextDocument.FindFlag.FindCaseSensitively)
                if not highlight_cursor.isNull():
                    highlight_cursor.mergeCharFormat(self.search_format)

    def find_next(self):
        if not self.parent_editor or not self.search_input.text():
            return
        self.parent_editor.find(self.search_input.text())

    def find_prev(self):
        if not self.parent_editor or not self.search_input.text():
            return
        flags = QTextDocument.FindFlag.FindBackward
        self.parent_editor.find(self.search_input.text(), flags)

    def closeEvent(self, event):
        if self.parent_editor:
            cursor = self.parent_editor.textCursor()
            cursor.beginEditBlock()
            cursor.select(QTextCursor.SelectionType.Document)
            cursor.setCharFormat(QTextCharFormat())
            cursor.endEditBlock()
        super().closeEvent(event)

class MusicPlayer(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)
        self.playlist = []
        self.current_index = 0
        self.is_playing = False
        self.repeat_mode = 0
        self.shuffle_enabled = False
        self.init_ui()
        self.player.positionChanged.connect(self.position_changed)
        self.player.durationChanged.connect(self.duration_changed)
        self.player.mediaStatusChanged.connect(self.media_status_changed)

    def init_ui(self):
        layout = QVBoxLayout(self)
        info_label = QLabel("Music Player")
        info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(info_label)
        controls_layout = QHBoxLayout()
        self.prev_btn = QPushButton("Prev")
        self.prev_btn.clicked.connect(self.play_previous)
        controls_layout.addWidget(self.prev_btn)
        self.play_btn = QPushButton("Play")
        self.play_btn.clicked.connect(self.toggle_play)
        controls_layout.addWidget(self.play_btn)
        self.next_btn = QPushButton("Next")
        self.next_btn.clicked.connect(self.play_next)
        controls_layout.addWidget(self.next_btn)
        layout.addLayout(controls_layout)
        mode_layout = QHBoxLayout()
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Next", "Repeat One", "Repeat All"])
        self.mode_combo.setCurrentIndex(0)
        self.mode_combo.currentIndexChanged.connect(self.change_repeat_mode)
        mode_layout.addWidget(QLabel("Mode:"))
        mode_layout.addWidget(self.mode_combo)
        layout.addLayout(mode_layout)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.sliderMoved.connect(self.set_position)
        self.slider.sliderPressed.connect(self.slider_pressed)
        self.slider.sliderReleased.connect(self.slider_released)
        self.is_slider_pressed = False
        layout.addWidget(self.slider)
        volume_layout = QHBoxLayout()
        volume_label = QLabel("Volume")
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(50)
        self.volume_slider.valueChanged.connect(self.set_volume)
        volume_layout.addWidget(volume_label)
        volume_layout.addWidget(self.volume_slider)
        layout.addLayout(volume_layout)
        self.load_folder_btn = QPushButton("Load Music Folder")
        self.load_folder_btn.clicked.connect(self.load_folder)
        layout.addWidget(self.load_folder_btn)
        self.current_track_label = QLabel("No track loaded")
        self.current_track_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.current_track_label)
        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.time_label)
        self.playlist_view = QListWidget()
        self.playlist_view.itemDoubleClicked.connect(self.play_selected)
        layout.addWidget(self.playlist_view)
        self.shuffle_box = QCheckBox("Shuffle")
        self.shuffle_box.toggled.connect(lambda value: setattr(self, "shuffle_enabled", value))
        layout.addWidget(self.shuffle_box)
        self.load_files_btn = QPushButton("Add Music Files")
        self.load_files_btn.clicked.connect(self.load_files)
        layout.addWidget(self.load_files_btn)

    def change_repeat_mode(self, index):
        self.repeat_mode = index

    def load_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Music Folder")
        if folder:
            self.playlist = []
            for f in os.listdir(folder):
                if f.lower().endswith(('.mp3', '.wav', '.ogg', '.flac', '.m4a', '.aac')):
                    self.playlist.append(os.path.join(folder, f))
            self.playlist.sort()
            self.refresh_playlist()
            self.current_index = 0
            if self.playlist:
                self.load_track(0)
                self.current_track_label.setText(os.path.basename(self.playlist[0]))

    def load_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Add Music", "", "Audio (*.mp3 *.wav *.ogg *.flac *.m4a *.aac)")
        for path in files:
            if path not in self.playlist:
                self.playlist.append(path)
        self.refresh_playlist()
        if self.playlist and self.player.source().isEmpty():
            self.load_track(0)

    def refresh_playlist(self):
        self.playlist_view.clear()
        self.playlist_view.addItems([os.path.basename(path) for path in self.playlist])

    def play_selected(self, item):
        index = self.playlist_view.row(item)
        self.load_track(index)
        self.player.play()
        self.play_btn.setText("Pause")

    def load_track(self, index):
        if 0 <= index < len(self.playlist):
            self.player.setSource(QUrl.fromLocalFile(self.playlist[index]))
            self.current_index = index
            self.current_track_label.setText(os.path.basename(self.playlist[index]))

    def toggle_play(self):
        if not self.playlist:
            return
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
            self.play_btn.setText("Play")
        else:
            self.player.play()
            self.play_btn.setText("Pause")

    def play_next(self):
        if self.playlist:
            if self.shuffle_enabled and len(self.playlist) > 1:
                import random
                choices = [i for i in range(len(self.playlist)) if i != self.current_index]
                self.load_track(random.choice(choices))
                self.player.play()
                return
            if self.repeat_mode == 1:
                self.player.play()
            elif self.repeat_mode == 2:
                next_index = (self.current_index + 1) % len(self.playlist)
                self.load_track(next_index)
                self.player.play()
            else:
                if self.current_index < len(self.playlist) - 1:
                    next_index = self.current_index + 1
                    self.load_track(next_index)
                    self.player.play()
                else:
                    self.player.stop()

    def play_previous(self):
        if self.playlist:
            if self.current_index > 0:
                prev_index = self.current_index - 1
                self.load_track(prev_index)
                self.player.play()
            else:
                self.load_track(0)
                self.player.play()

    def set_position(self, position):
        if self.player.duration() > 0:
            self.player.setPosition(position)

    def position_changed(self, position):
        if not self.is_slider_pressed and self.player.duration() > 0:
            self.slider.setValue(int(position))
        def stamp(value):
            seconds = max(0, value // 1000)
            return f"{seconds // 60:02d}:{seconds % 60:02d}"
        self.time_label.setText(f"{stamp(position)} / {stamp(self.player.duration())}")

    def duration_changed(self, duration):
        self.slider.setRange(0, duration)

    def slider_pressed(self):
        self.is_slider_pressed = True

    def slider_released(self):
        self.is_slider_pressed = False
        self.set_position(self.slider.value())

    def set_volume(self, value):
        self.audio_output.setVolume(value / 100)

    def media_status_changed(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            self.play_next()

class TerminalWorker(QThread):
    output_received = pyqtSignal(str)
    error_received = pyqtSignal(str)
    finished_signal = pyqtSignal()

    def __init__(self, command):
        super().__init__()
        self.command = command

    def run(self):
        try:
            if sys.platform == "win32":
                process = subprocess.Popen(self.command, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                process = subprocess.Popen(self.command, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            while True:
                output = process.stdout.readline()
                if output == '' and process.poll() is not None:
                    break
                if output:
                    self.output_received.emit(output)
            stderr_output = process.stderr.read()
            if stderr_output:
                self.error_received.emit(stderr_output)
            self.finished_signal.emit()
        except Exception as e:
            self.error_received.emit(f"Error: {str(e)}")
            self.finished_signal.emit()

class TerminalWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.output = QTextEdit()
        self.output.setReadOnly(True)
        self.output.setStyleSheet("background-color: #1e1e1e; color: #ffffff; font-family: Consolas;")
        self.layout.addWidget(self.output)
        self.input_layout = QHBoxLayout()
        self.prompt_label = QLabel(">")
        self.prompt_label.setStyleSheet("font-weight: bold; color: #00ff00;")
        self.input_line = QLineEdit()
        self.input_line.setStyleSheet("background-color: #1e1e1e; color: #ffffff; font-family: Consolas; border: none;")
        self.input_line.setPlaceholderText("Enter command...")
        self.input_line.returnPressed.connect(self.execute_command)
        self.input_layout.addWidget(self.prompt_label)
        self.input_layout.addWidget(self.input_line)
        self.layout.addLayout(self.input_layout)
        self.worker = None

    def execute_command(self):
        command = self.input_line.text()
        if not command.strip():
            return
        self.output.append(f"<span style='color: #00ff00;'>{self.prompt_label.text()} {command}</span>")
        self.input_line.clear()
        self.worker = TerminalWorker(command)
        self.worker.output_received.connect(self.append_output)
        self.worker.error_received.connect(self.append_error)
        self.worker.finished_signal.connect(self.worker_finished)
        self.worker.start()

    def append_output(self, text):
        self.output.append(text)

    def append_error(self, text):
        self.output.append(f"<span style='color: #ff5555;'>{text}</span>")

    def worker_finished(self):
        sb = self.output.verticalScrollBar()
        sb.setValue(sb.maximum())

class AIWorker(QThread):
    response_received = pyqtSignal(str)

    def __init__(self, provider, api_key, model, messages):
        super().__init__()
        self.provider = provider
        self.api_key = api_key
        self.model = model
        self.messages = messages

    def run(self):
        try:
            import requests
            url = ""
            headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
            data = {"model": self.model, "messages": self.messages}
            if self.provider == "Google":
                url = "https://generativelanguage.googleapis.com/v1beta/models/" + self.model + ":generateContent?key=" + self.api_key
                headers = {"Content-Type": "application/json"}
                data = {"contents": [{"parts": [{"text": self.messages[-1]["content"]}]}]}
            elif self.provider == "DeepSeek":
                url = "https://api.deepseek.com/chat/completions"
            elif self.provider == "OpenAI":
                url = "https://api.openai.com/v1/chat/completions"
            elif self.provider == "GapGPT":
                url = "https://api.gapgpt.app/v1/chat/completions"
            elif self.provider == "SahshaAI":
                url = "https://api.sahsha.ai/v1/chat/completions"
            elif self.provider == "Ollama":
                url = "http://localhost:11434/api/chat"
                headers = {}
            response = requests.post(url, headers=headers, json=data, timeout=60)
            response.raise_for_status()
            res_json = response.json()
            content = ""
            if self.provider == "Google":
                content = res_json["candidates"][0]["content"]["parts"][0]["text"]
            elif self.provider == "Ollama":
                content = res_json["message"]["content"]
            else:
                content = res_json["choices"][0]["message"]["content"]
            self.response_received.emit(content)
        except Exception as e:
            self.response_received.emit(f"Error: {str(e)}")

class AISettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("AI Settings")
        self.resize(400, 300)
        self.layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        self.provider_combo = QComboBox()
        self.provider_combo.addItems(["Google", "DeepSeek", "OpenAI", "GapGPT", "SahshaAI", "Ollama (Local)"])
        self.provider_combo.currentIndexChanged.connect(self.on_provider_changed)
        form_layout.addRow("Provider:", self.provider_combo)
        self.api_key_input = QLineEdit()
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        form_layout.addRow("API Key:", self.api_key_input)
        self.model_input = QLineEdit()
        form_layout.addRow("Model:", self.model_input)
        self.layout.addLayout(form_layout)
        self.save_btn = QPushButton("Save")
        self.save_btn.clicked.connect(self.accept)
        self.layout.addWidget(self.save_btn)
        self.on_provider_changed()

    def on_provider_changed(self):
        provider = self.provider_combo.currentText()
        if provider == "Ollama (Local)":
            self.api_key_input.setEnabled(False)
            self.api_key_input.setText("")
            self.model_input.setText("llama3")
        elif provider == "Google":
            self.model_input.setText("gemini-1.5-flash")
        elif provider == "DeepSeek":
            self.model_input.setText("deepseek-chat")
        elif provider == "OpenAI":
            self.model_input.setText("gpt-3.5-turbo")
        elif provider == "GapGPT":
            self.model_input.setText("gapgpt-qwen-3.5")
        elif provider == "SahshaAI":
            self.model_input.setText("sahsha-v1")
        else:
            self.api_key_input.setEnabled(True)

class AIDockWidget(QWidget):
    def __init__(self, main_window, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.layout = QVBoxLayout(self)
        self.chat_history = QTextEdit()
        self.chat_history.setReadOnly(True)
        self.chat_history.setStyleSheet("background-color: #1e1e1e; color: #ffffff; font-family: Consolas;")
        self.layout.addWidget(self.chat_history)
        input_layout = QHBoxLayout()
        self.input_field = QTextEdit()
        self.input_field.setPlaceholderText("Ask AI... (Shift+Enter for new line)")
        self.input_field.setMaximumHeight(100)
        self.input_field.textChanged.connect(self.check_send_shortcut)
        input_layout.addWidget(self.input_field)
        btn_layout = QVBoxLayout()
        self.send_btn = QPushButton("Send")
        self.send_btn.clicked.connect(self.send_message)
        btn_layout.addWidget(self.send_btn)
        self.send_code_btn = QPushButton("Send Code")
        self.send_code_btn.clicked.connect(self.send_code)
        btn_layout.addWidget(self.send_code_btn)
        input_layout.addLayout(btn_layout)
        self.layout.addLayout(input_layout)
        self.settings_btn = QPushButton("Settings")
        self.settings_btn.clicked.connect(self.open_settings)
        self.layout.addWidget(self.settings_btn)
        self.ai_config = {}
        self.load_config()
        self.worker = None
        self.auto_apply_code = False

    def check_send_shortcut(self):
        cursor = self.input_field.textCursor()
        if cursor.block().text().endswith('\n') and QApplication.keyboardModifiers() == Qt.KeyboardModifier.ShiftModifier:
            pass
        elif cursor.block().text().endswith('\n'):
            cursor.deletePreviousChar()
            self.send_message()

    def load_config(self):
        try:
            appdata = self.main_window.get_appdata_path()
            config_path = os.path.join(appdata, "ai_config.json")
            if os.path.exists(config_path):
                with open(config_path, 'r') as f:
                    self.ai_config = json.load(f)
        except:
            pass

    def save_config(self):
        try:
            appdata = self.main_window.get_appdata_path()
            config_path = os.path.join(appdata, "ai_config.json")
            with open(config_path, 'w') as f:
                json.dump(self.ai_config, f)
        except:
            pass

    def open_settings(self):
        dialog = AISettingsDialog(self)
        if "provider" in self.ai_config:
            dialog.provider_combo.setCurrentText(self.ai_config["provider"])
        if "api_key" in self.ai_config:
            dialog.api_key_input.setText(self.ai_config["api_key"])
        if "model" in self.ai_config:
            dialog.model_input.setText(self.ai_config["model"])
        if dialog.exec():
            self.ai_config["provider"] = dialog.provider_combo.currentText()
            self.ai_config["api_key"] = dialog.api_key_input.text()
            self.ai_config["model"] = dialog.model_input.text()
            self.save_config()
            self.chat_history.append("AI Settings Saved.")

    def send_message(self, include_code=False):
        if not self.ai_config:
            self.chat_history.append("Please configure AI settings first.")
            return
        user_text = self.input_field.toPlainText()
        if not user_text and not include_code:
            return
        editor = self.main_window.tabs.currentWidget()
        current_code = ""
        if editor and isinstance(editor, CodeEditor):
            current_code = editor.toPlainText()
        prompt = user_text
        if include_code:
            prompt = f"{user_text}\n\nCurrent Code:\n{current_code}"
        system_prompt = "You Are A Ai Developer\nYou Have Access To Code Tool\nEach Time you Wanted Write Code Write {code} And after finishing the code Write {/code}"
        messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": prompt}]
        self.chat_history.append(f"<b>You:</b> {user_text}")
        self.input_field.clear()
        provider = self.ai_config["provider"]
        if provider == "Ollama (Local)":
            provider = "Ollama"
        self.worker = AIWorker(provider, self.ai_config["api_key"], self.ai_config["model"], messages)
        self.worker.response_received.connect(self.handle_response)
        self.worker.start()

    def send_code(self):
        self.send_message(include_code=True)

    def handle_response(self, response):
        self.chat_history.append(f"<b>AI:</b> {response}")
        start_tag = "{code}"
        end_tag = "{/code}"
        if start_tag in response and end_tag in response:
            start_idx = response.find(start_tag) + len(start_tag)
            end_idx = response.find(end_tag)
            extracted_code = response[start_idx:end_idx].strip()
            if extracted_code:
                if self.auto_apply_code:
                    self.apply_code(extracted_code)
                else:
                    self.ask_apply_code(extracted_code)

    def ask_apply_code(self, code):
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Code Detected")
        msg_box.setText("Do you Want to Apply?")
        msg_box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        dont_ask_btn = msg_box.addButton("Yes Do not Ask again", QMessageBox.ButtonRole.ActionRole)
        result = msg_box.exec()
        if result == QMessageBox.StandardButton.Yes:
            self.apply_code(code)
        elif msg_box.clickedButton() == dont_ask_btn:
            self.auto_apply_code = True
            self.apply_code(code)

    def apply_code(self, code):
        editor = self.main_window.tabs.currentWidget()
        if editor and isinstance(editor, CodeEditor):
            cursor = editor.textCursor()
            cursor.beginEditBlock()
            cursor.select(QTextCursor.SelectionType.Document)
            cursor.insertText(code)
            cursor.endEditBlock()
            self.chat_history.append("Code applied successfully.")

class AdvancedSettingsDialog(QDialog):
    """VS Code-style local settings editor for the legacy PyQt workbench."""
    def __init__(self, main_window):
        super().__init__(main_window)
        self.main_window = main_window
        self.store = main_window.settings
        self.setWindowTitle("Sahsha Settings")
        self.resize(900, 650)
        root = QVBoxLayout(self); root.setContentsMargins(0, 0, 0, 0)
        header = QLabel("Settings\nOnly controls connected to implemented workbench, editor, file and terminal behavior are listed.")
        header.setObjectName("settingsHeader"); root.addWidget(header)
        self.search = QLineEdit(); self.search.setPlaceholderText("Search settings")
        self.search.setObjectName("settingsSearch"); root.addWidget(self.search)
        body = QSplitter(Qt.Orientation.Horizontal); root.addWidget(body, 1)
        self.categories = QListWidget(); self.categories.setMaximumWidth(190); body.addWidget(self.categories)
        self.pages = QStackedWidget(); body.addWidget(self.pages); body.setSizes([180, 700])
        self.controls = {}
        definitions = {
            "Workbench": [("Dark theme", "workbench/dark", "check", True), ("Animated UI", "workbench/animated", "check", True)],
            "Editor": [("Font family", "editor/font", "font", "Cascadia Code"), ("Font size", "editor/fontSize", "spin", (9, 32, 14)), ("Tab size", "editor/tabSize", "spin", (1, 12, 4)), ("Word wrap", "editor/wordWrap", "check", False), ("Render whitespace", "editor/whitespace", "check", False), ("Autocomplete", "editor/autocomplete", "check", True)],
            "Files": [("Auto save", "files/autoSave", "check", False), ("Smart backup", "files/backup", "check", True)],
            "Terminal": [("Font size", "terminal/fontSize", "spin", (9, 28, 12))],
        }
        for category, fields in definitions.items():
            self.categories.addItem(category)
            page = QWidget(); form = QFormLayout(page); form.setContentsMargins(24, 20, 24, 20); form.setSpacing(14)
            title = QLabel(category); title.setObjectName("settingsPageTitle"); form.addRow(title)
            for label, key, kind, fallback in fields:
                if kind == "check":
                    control = QCheckBox(); control.setChecked(self.store.value(key, fallback, type=bool))
                elif kind == "font":
                    control = QFontComboBox(); control.setCurrentFont(QFont(str(self.store.value(key, fallback))))
                else:
                    minimum, maximum, default = fallback; control = QSpinBox(); control.setRange(minimum, maximum); control.setValue(self.store.value(key, default, type=int))
                control.setProperty("settingLabel", label.lower()); self.controls[key] = control; form.addRow(label, control)
            form.addRow(QWidget())
            self.pages.addWidget(page)
        self.categories.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.categories.setCurrentRow(0)
        self.search.textChanged.connect(self.filter_settings)
        actions = QHBoxLayout(); actions.addStretch()
        reset = QPushButton("Reset All"); reset.clicked.connect(self.reset_all); actions.addWidget(reset)
        cancel = QPushButton("Cancel"); cancel.clicked.connect(self.reject); actions.addWidget(cancel)
        save = QPushButton("Apply Settings"); save.setObjectName("primaryButton"); save.clicked.connect(self.save_settings); actions.addWidget(save)
        root.addLayout(actions)

    def filter_settings(self, text):
        query = text.strip().lower()
        for index in range(self.categories.count()):
            page = self.pages.widget(index)
            visible = not query or query in self.categories.item(index).text().lower()
            for control in page.findChildren(QWidget):
                if query and query in str(control.property("settingLabel") or ""):
                    visible = True
            self.categories.item(index).setHidden(not visible)

    def reset_all(self):
        for key in list(self.controls):
            self.store.remove(key)
        self.main_window.apply_advanced_settings()
        self.accept()

    def save_settings(self):
        for key, control in self.controls.items():
            if isinstance(control, QCheckBox): value = control.isChecked()
            elif isinstance(control, QFontComboBox): value = control.currentFont().family()
            else: value = control.value()
            self.store.setValue(key, value)
        self.main_window.apply_advanced_settings()
        self.accept()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sahsha IDLE++")
        self.resize(1440, 900)
        self.settings = QSettings("Sahsha", "IDLE++")
        self.setDockNestingEnabled(True)
        self.setAnimated(True)
        self.theme_manager = ThemeManager()
        self.is_dark_mode = True
        self.auto_save_enabled = False
        self.auto_backup_enabled = True
        self.current_file_path = None
        self.current_folder_path = None
        self.workspace_completion_words = set()
        self.file_content_cache = {}
        self.unsaved_changes = {}
        self.process = None
        self._process_phase = "idle"
        self._pending_artifact = None
        self._diagnostics_worker = None
        self.child_windows = []
        self.plugin_manager = PluginManager(self)
        self.backup_manager = SmartBackupManager(os.path.join(self.get_appdata_path(), "smart-backups"))
        self.dock_widgets = {}
        self.terminal_process = None
        self.init_ui()
        self.vsix_manager = VSIXManager(os.path.join(self.get_appdata_path(), "vscode-extensions"))
        self.extension_bridge = ExtensionBridge(os.path.join(self.get_appdata_path(), "vscode-extensions"))
        self.extension_scan_worker = None
        self.plugin_manager.load_plugins()
        self.diagnostics_timer = QTimer(self)
        self.diagnostics_timer.setSingleShot(True)
        self.diagnostics_timer.setInterval(700)
        self.diagnostics_timer.timeout.connect(self.run_diagnostics)
        self.smart_backup_timer = QTimer(self)
        self.smart_backup_timer.setSingleShot(True)
        self.smart_backup_timer.setInterval(1800)
        self.smart_backup_timer.timeout.connect(lambda: self.create_backup(reason="smart-auto"))
        self.apply_theme(True)
        self.apply_advanced_settings()
        self.setup_shortcuts()
        self.load_recent_files()
        self.search_dialog = SearchDialog(self)
        self.search_dialog.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.create_welcome_dashboard()
        QTimer.singleShot(0, self.restore_workbench_layout)
        QTimer.singleShot(250, self.start_extension_scan)
    def refresh_installed_plugins(self):
        self.plugin_manager.load_plugins()
        self.start_extension_scan()

    def start_extension_scan(self):
        if self.extension_scan_worker and self.extension_scan_worker.isRunning():
            return
        self.refresh_ext_btn.setEnabled(False)
        self.refresh_ext_btn.setText("Scanning…")
        self.extension_scan_worker = ExtensionScanWorker(self.extension_bridge, self)
        self.extension_scan_worker.completed.connect(self.on_extensions_scanned)
        self.extension_scan_worker.start()

    def on_extensions_scanned(self, records):
        self.refresh_ext_btn.setEnabled(True)
        self.refresh_ext_btn.setText("Rescan All")
        sources = {record.source for record in records}
        current = self.extension_source.currentText()
        for source in sorted(sources):
            if self.extension_source.findText(source) < 0:
                self.extension_source.addItem(source)
        self.extension_source.setCurrentText(current)
        self.render_extension_list()
        selected_theme = self.extension_theme_combo.currentText()
        self.extension_theme_combo.blockSignals(True)
        self.extension_theme_combo.clear()
        self.extension_theme_combo.addItem("Sahsha Neon Dark", None)
        for theme in self.extension_bridge.themes():
            self.extension_theme_combo.addItem(f'{theme["label"]} · {theme["extension"]}', theme)
        theme_index = self.extension_theme_combo.findText(selected_theme)
        if theme_index >= 0:
            self.extension_theme_combo.setCurrentIndex(theme_index)
        self.extension_theme_combo.blockSignals(False)
        clis = ", ".join(self.extension_bridge.available_clis()) or "none"
        self.debug_widget.append(f"Extension Bridge: {len(records)} external/global packages discovered. CLIs: {clis}")
        editor = self.tabs.currentWidget()
        if isinstance(editor, CodeEditor) and editor.file_path:
            ext = os.path.splitext(editor.file_path)[1]
            editor.update_completer_model(self.extension_bridge.snippets(ext))

    def render_extension_list(self, *_):
        if not hasattr(self, "installed_ext_list"):
            return
        query = self.extension_search.text().lower() if hasattr(self, "extension_search") else ""
        source_filter = self.extension_source.currentText() if hasattr(self, "extension_source") else "All sources"
        self.installed_ext_list.clear()
        if source_filter in {"All sources", "Built-in"}:
            for title, description, badge in BUILTIN_EXTENSIONS:
                if query and query not in f"{title} {description}".lower():
                    continue
                item = QListWidgetItem(f"◆ {title}\n   {description}")
                item.setData(Qt.ItemDataRole.UserRole, {"kind": "builtin", "name": title, "description": description})
                self.installed_ext_list.addItem(item)
        if source_filter in {"All sources", "Native Python"}:
            for name, module in self.plugin_manager.loaded_plugins.items():
                if query and query not in name.lower(): continue
                item = QListWidgetItem(f"◇ {name}  v{getattr(module, 'version', '?')}\n   Native Python extension")
                item.setData(Qt.ItemDataRole.UserRole, {"kind": "native", "name": name})
                self.installed_ext_list.addItem(item)
        for record in self.extension_bridge.records:
            if source_filter != "All sources" and record.source != source_filter:
                continue
            haystack = f"{record.name} {record.identity} {record.description} {record.source}".lower()
            if query and query not in haystack:
                continue
            enabled = self.extension_bridge.is_enabled(record)
            marker = "●" if enabled else "○"
            kind = "VS Code extension" if record.vscode_extension else "global npm package"
            item = QListWidgetItem(f"{marker} {record.name}  v{record.version}\n   {record.source} · {kind}")
            item.setData(Qt.ItemDataRole.UserRole, record)
            self.installed_ext_list.addItem(item)
        self.extensions_dock.setWindowTitle(f"Extensions ({self.installed_ext_list.count()})")

    def show_extension_details(self, current, previous=None):
        if not current:
            return
        data = current.data(Qt.ItemDataRole.UserRole)
        if isinstance(data, ExtensionRecord):
            contributions = ", ".join(data.contributions) or "No portable contributions"
            state = "Enabled" if self.extension_bridge.is_enabled(data) else "Disabled"
            self.extension_details.setText(f"{data.identity}\n{data.publisher} · {data.source} · {state}\n{contributions}\n{data.description}")
            self.toggle_extension_btn.setEnabled(True)
            self.toggle_extension_btn.setText("Disable" if state == "Enabled" else "Enable")
        elif isinstance(data, dict):
            self.extension_details.setText(f"{data.get('name', '')}\n{data.get('description', 'Always available built-in extension')}")
            self.toggle_extension_btn.setEnabled(False)

    def toggle_selected_extension(self):
        item = self.installed_ext_list.currentItem()
        record = item.data(Qt.ItemDataRole.UserRole) if item else None
        if not isinstance(record, ExtensionRecord):
            return
        self.extension_bridge.set_enabled(record, not self.extension_bridge.is_enabled(record))
        self.render_extension_list()

    def install_extension_with_cli(self):
        clis = self.extension_bridge.available_clis()
        if not clis:
            QMessageBox.warning(self, "Extension Bridge", "No VS Code, Cursor, or VSCodium CLI was found in PATH.")
            return
        target, ok = QInputDialog.getText(self, "Install Extension", "Marketplace ID or VSIX path:")
        if not ok or not target.strip(): return
        cli, ok = QInputDialog.getItem(self, "Choose Extension Host", "Install with:", list(clis), 0, False)
        if not ok: return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            result = self.extension_bridge.install_with_cli(target.strip(), cli)
        except Exception as exc:
            QMessageBox.critical(self, "Install failed", str(exc)); return
        finally:
            QApplication.restoreOverrideCursor()
        output = (result.stdout + "\n" + result.stderr).strip()
        if result.returncode == 0:
            QMessageBox.information(self, "Extension installed", output or "Installation completed.")
            self.start_extension_scan()
        else:
            QMessageBox.critical(self, "Install failed", output or f"Exit code {result.returncode}")

    def apply_selected_extension_theme(self, index):
        theme = self.extension_theme_combo.itemData(index)
        if not theme:
            self.apply_theme(True)
            return
        colors = self.extension_bridge.theme_colors(theme)
        if not colors:
            self.statusBar().showMessage("This extension theme could not be parsed", 3000)
            return
        pick = lambda key, fallback: colors.get(key, fallback)
        editor_bg = pick("editor.background", "#1f1f1f")
        editor_fg = pick("editor.foreground", "#d4d4d4")
        sidebar = pick("sideBar.background", "#181818")
        activity = pick("activityBar.background", sidebar)
        panel = pick("panel.background", editor_bg)
        status = pick("statusBar.background", "#007acc")
        accent = pick("focusBorder", "#007acc")
        tab = pick("tab.activeBackground", editor_bg)
        self.setStyleSheet(self.styleSheet() + f"""
            QMainWindow {{ background:{editor_bg}; color:{editor_fg}; }}
            QTextEdit, QTableWidget, QTabWidget::pane {{ background:{editor_bg}; color:{editor_fg}; }}
            QDockWidget, QTreeWidget, QListWidget {{ background:{sidebar}; color:{editor_fg}; }}
            QToolBar#activityBar {{ background:{activity}; }}
            QToolBar#commandBar, QMenuBar {{ background:{sidebar}; }}
            QTabBar::tab:selected {{ background:{tab}; border-top:1px solid {accent}; }}
            QStatusBar {{ background:{status}; }}
            QDockWidget#dock_console {{ background:{panel}; }}
        """)
        self.statusBar().showMessage(f'Applied extension theme: {theme["label"]}', 3000)

    def launch_full_extension_host(self):
        clis = self.extension_bridge.available_clis()
        if not clis:
            QMessageBox.warning(self, "Extension Host", "Install VS Code, Cursor, or VSCodium and make its CLI available first.")
            return
        cli, ok = QInputDialog.getItem(self, "Full Extension Host", "Launch workspace with:", list(clis), 0, False)
        if not ok: return
        workspace = self.current_folder_path or (os.path.dirname(self.current_file_path) if self.current_file_path else os.getcwd())
        launch_result = QProcess.startDetached(clis[cli], [workspace])
        started = launch_result[0] if isinstance(launch_result, tuple) else launch_result
        if not started:
            QMessageBox.critical(self, "Extension Host", f"Could not launch {cli}.")
        else:
            self.statusBar().showMessage(f"Workspace launched in {cli} with its full extension runtime", 4000)

    def open_plugin_store(self):
        dialog = PluginStoreDialog(self, self.plugin_manager)
        dialog.exec()

    def import_vsix(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import VS Code / Cursor Extension", "", "VS Code Extensions (*.vsix)")
        if not path:
            return
        try:
            manifest = self.vsix_manager.install(path)
            name = manifest.get('displayName', manifest.get('name', 'Extension'))
            self.debug_widget.append(f"Imported VSIX: {name}. Declarative contributions are enabled.")
            self.refresh_installed_plugins()
            editor = self.tabs.currentWidget()
            if isinstance(editor, CodeEditor) and editor.file_path:
                ext = os.path.splitext(editor.file_path)[1]
                editor.update_completer_model(self.vsix_manager.snippets(ext) | self.extension_bridge.snippets(ext))
            QMessageBox.information(self, "Extension imported", f"{name} was imported.\n\nSnippets and metadata are supported. Extensions that execute JavaScript require the Microsoft VS Code Extension Host and cannot run inside PyQt.")
        except Exception as exc:
            QMessageBox.critical(self, "VSIX import failed", str(exc))
    def get_appdata_path(self):
        if sys.platform == 'win32':
            path = os.path.join(os.getenv('APPDATA'), 'SahshaIDLE')
        else:
            path = os.path.join(os.path.expanduser('~'), '.sashshaidle')
        if not os.path.exists(path):
            os.makedirs(path)
        return path

    def init_ui(self):
        self.create_menu()
        self.create_central_widget()
        self.create_docks()
        self.create_workbench_chrome()
        self.create_run_bar()
        menubar = self.menuBar()
        view_menu = None
        for action in menubar.actions():
            if action.text() == "View":
                view_menu = action.menu()
                break
        if view_menu:
            self.populate_view_menu(view_menu)

    def create_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("File")
        new_file_act = QAction("New File", self)
        new_file_act.triggered.connect(self.new_file_tab)
        file_menu.addAction(new_file_act)
        new_window_act = QAction("New Window", self)
        new_window_act.triggered.connect(self.new_window)
        file_menu.addAction(new_window_act)
        open_folder_act = QAction("Open Folder", self)
        open_folder_act.triggered.connect(self.open_folder)
        file_menu.addAction(open_folder_act)
        open_file_act = QAction("Open File", self)
        open_file_act.triggered.connect(self.open_file)
        file_menu.addAction(open_file_act)
        self.recent_menu = file_menu.addMenu("Open Recent")
        self.update_recent_menu()
        save_act = QAction("Save", self)
        save_act.setShortcut(QKeySequence.StandardKey.Save)
        save_act.triggered.connect(self.save_file)
        file_menu.addAction(save_act)
        save_as_act = QAction("Save As", self)
        save_as_act.triggered.connect(self.save_file_as)
        file_menu.addAction(save_as_act)
        save_as_copy_act = QAction("Save As Copy", self)
        save_as_copy_act.triggered.connect(self.save_as_copy)
        file_menu.addAction(save_as_copy_act)
        self.auto_save_act = QAction("Auto Save", self, checkable=True)
        self.auto_save_act.triggered.connect(self.toggle_auto_save)
        file_menu.addAction(self.auto_save_act)
        edit_menu = menubar.addMenu("Edit")
        undo_act = QAction("Undo", self)
        undo_act.setShortcut(QKeySequence.StandardKey.Undo)
        undo_act.triggered.connect(self.undo_action)
        edit_menu.addAction(undo_act)
        redo_act = QAction("Redo", self)
        redo_act.setShortcut(QKeySequence.StandardKey.Redo)
        redo_act.triggered.connect(self.redo_action)
        edit_menu.addAction(redo_act)
        cut_act = QAction("Cut", self)
        cut_act.setShortcut(QKeySequence.StandardKey.Cut)
        cut_act.triggered.connect(self.cut_action)
        edit_menu.addAction(cut_act)
        copy_act = QAction("Copy", self)
        copy_act.setShortcut(QKeySequence.StandardKey.Copy)
        copy_act.triggered.connect(self.copy_action)
        edit_menu.addAction(copy_act)
        paste_act = QAction("Paste", self)
        paste_act.setShortcut(QKeySequence.StandardKey.Paste)
        paste_act.triggered.connect(self.paste_action)
        edit_menu.addAction(paste_act)
        find_act = QAction("Find", self)
        find_act.setShortcut(QKeySequence.StandardKey.Find)
        find_act.triggered.connect(self.show_search)
        edit_menu.addAction(find_act)
        toggle_autocomplete_act = QAction("Toggle Autocomplete", self)
        toggle_autocomplete_act.triggered.connect(self.toggle_autocomplete)
        edit_menu.addAction(toggle_autocomplete_act)
        edit_menu.addSeparator()
        settings_act = QAction("Settings...", self)
        settings_act.setShortcut(QKeySequence("Ctrl+,"))
        settings_act.triggered.connect(self.open_advanced_settings)
        edit_menu.addAction(settings_act)
        backup_menu = menubar.addMenu("Backup")
        self.auto_backup_act = QAction("Auto Backup", self, checkable=True)
        self.auto_backup_act.setChecked(True)
        self.auto_backup_act.triggered.connect(self.toggle_auto_backup)
        backup_menu.addAction(self.auto_backup_act)
        new_backup_act = QAction("New Backup", self)
        new_backup_act.triggered.connect(self.create_manual_backup)
        backup_menu.addAction(new_backup_act)
        backup_list_act = QAction("Backup List", self)
        backup_list_act.triggered.connect(self.show_backup_list)
        backup_menu.addAction(backup_list_act)
        mirrors_menu = menubar.addMenu("Mirrors")
        mirror_list_act = QAction("Open Mirror Auto", self)
        mirror_list_act.triggered.connect(self.open_mirror_auto)
        mirrors_menu.addAction(mirror_list_act)
        view_menu = menubar.addMenu("View")
        theme_act = QAction("Toggle Theme", self)
        theme_act.triggered.connect(self.toggle_theme)
        view_menu.addAction(theme_act)
        view_menu.addSeparator()
        palette_act = QAction("Command Palette...", self)
        palette_act.setShortcut(QKeySequence("Ctrl+Shift+P"))
        palette_act.triggered.connect(self.show_command_palette)
        view_menu.addAction(palette_act)
        quick_open_act = QAction("Quick Open File...", self)
        quick_open_act.setShortcut(QKeySequence("Ctrl+P"))
        quick_open_act.triggered.connect(self.quick_open)
        view_menu.addAction(quick_open_act)
        appearance_menu = view_menu.addMenu("Appearance")
        primary_menu = appearance_menu.addMenu("Primary Side Bar Position")
        primary_left = QAction("Left", self); primary_left.triggered.connect(lambda: self.move_primary_sidebar(Qt.DockWidgetArea.LeftDockWidgetArea)); primary_menu.addAction(primary_left)
        primary_right = QAction("Right", self); primary_right.triggered.connect(lambda: self.move_primary_sidebar(Qt.DockWidgetArea.RightDockWidgetArea)); primary_menu.addAction(primary_right)
        panel_menu = appearance_menu.addMenu("Panel Position")
        for label, area in (("Bottom", Qt.DockWidgetArea.BottomDockWidgetArea), ("Top", Qt.DockWidgetArea.TopDockWidgetArea), ("Left", Qt.DockWidgetArea.LeftDockWidgetArea), ("Right", Qt.DockWidgetArea.RightDockWidgetArea)):
            action = QAction(label, self); action.triggered.connect(lambda checked=False, target=area: self.move_panel(target)); panel_menu.addAction(action)
        secondary_menu = appearance_menu.addMenu("Secondary Side Bar Position")
        secondary_left = QAction("Left", self); secondary_left.triggered.connect(lambda: self.move_secondary_sidebar(Qt.DockWidgetArea.LeftDockWidgetArea)); secondary_menu.addAction(secondary_left)
        secondary_right = QAction("Right", self); secondary_right.triggered.connect(lambda: self.move_secondary_sidebar(Qt.DockWidgetArea.RightDockWidgetArea)); secondary_menu.addAction(secondary_right)
        appearance_menu.addSeparator()
        whitespace_act = QAction("Render Whitespace", self, checkable=True)
        whitespace_act.triggered.connect(self.toggle_whitespace)
        appearance_menu.addAction(whitespace_act)
        wrap_act = QAction("Word Wrap", self, checkable=True)
        wrap_act.triggered.connect(self.toggle_word_wrap)
        appearance_menu.addAction(wrap_act)
        save_layout_act = QAction("Save Workbench Layout", self); save_layout_act.triggered.connect(self.save_workbench_layout); appearance_menu.addAction(save_layout_act)
        reset_layout_act = QAction("Reset Workbench Layout", self); reset_layout_act.triggered.connect(self.reset_workbench_layout); appearance_menu.addAction(reset_layout_act)
        extensions_menu = menubar.addMenu("Extensions")
        store_act = QAction("Extension Store", self)
        store_act.triggered.connect(self.open_plugin_store)
        extensions_menu.addAction(store_act)
        extensions_menu.addSeparator()
        import_vsix_act = QAction("Import VSIX (VS Code / Cursor)", self)
        import_vsix_act.triggered.connect(self.import_vsix)
        extensions_menu.addAction(import_vsix_act)
        tools_menu = menubar.addMenu("Tools")
        rest_act = QAction("REST Client", self); rest_act.setShortcut(QKeySequence("Ctrl+Alt+R")); rest_act.triggered.connect(self.open_rest_client); tools_menu.addAction(rest_act)
        ai_act = QAction("AI Assistant", self); ai_act.triggered.connect(lambda: self.show_secondary("AI Assistant")); tools_menu.addAction(ai_act)
        music_act = QAction("Music Player", self); music_act.triggered.connect(lambda: self.show_secondary("Music Player")); tools_menu.addAction(music_act)
        mirror_auto_act = QAction("Mirror Auto", self); mirror_auto_act.triggered.connect(self.open_mirror_auto); tools_menu.addAction(mirror_auto_act)
        terminal_act = QAction("Toggle Terminal", self); terminal_act.setShortcut(QKeySequence("Ctrl+`")); terminal_act.triggered.connect(lambda: self.console_dock.setVisible(not self.console_dock.isVisible())); tools_menu.addAction(terminal_act)

    def populate_view_menu(self, menu):
        for name, dock in self.dock_widgets.items():
            act = QAction(name, self, checkable=True)
            act.setChecked(dock.isVisible())
            act.triggered.connect(lambda checked, d=dock: d.setVisible(checked))
            dock.visibilityChanged.connect(lambda visible, a=act: a.setChecked(visible))
            menu.addAction(act)

    def create_run_bar(self):
        self.run_bar_widget = QWidget()
        self.run_bar_layout = QHBoxLayout(self.run_bar_widget)
        self.run_bar_layout.setContentsMargins(0, 0, 0, 0)
        self.run_bar_widget.hide()
        self.stop_btn = QPushButton()
        self.stop_btn.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DialogCancelButton))
        self.stop_btn.clicked.connect(self.stop_code)
        self.run_bar_layout.addWidget(self.stop_btn)
        self.pause_btn = QPushButton()
        self.pause_btn.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPause))
        self.pause_btn.clicked.connect(self.pause_code)
        self.run_bar_layout.addWidget(self.pause_btn)
        self.restart_btn = QPushButton()
        self.restart_btn.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload))
        self.restart_btn.clicked.connect(self.restart_code)
        self.run_bar_layout.addWidget(self.restart_btn)
        self.run_status_label = QLabel("Running...")
        self.run_bar_layout.addWidget(self.run_status_label)
        self.run_bar_layout.addStretch()
        self.central_widget_layout().insertWidget(0, self.run_bar_widget)

    def central_widget_layout(self):
        return self.centralWidget().layout()

    def create_central_widget(self):
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.breadcrumb_bar = QLabel("⌂  SAHSHA  ›  WELCOME")
        self.breadcrumb_bar.setObjectName("breadcrumbBar")
        self.main_layout.addWidget(self.breadcrumb_bar)
        self.splitter = QSplitter(Qt.Orientation.Vertical)
        self.main_layout.addWidget(self.splitter)
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.on_tab_changed)
        self.splitter.addWidget(self.tabs)

    def create_welcome_dashboard(self):
        if self.tabs.count():
            return
        page = QWidget(); page.setObjectName("welcomePage")
        root = QVBoxLayout(page); root.setContentsMargins(70, 45, 70, 45); root.setSpacing(14)
        root.addStretch()
        logo = QLabel("S")
        logo.setObjectName("welcomeLogo"); logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(logo, alignment=Qt.AlignmentFlag.AlignHCenter)
        title = QLabel("SAHSHA IDLE++")
        title.setObjectName("welcomeTitle"); title.setAlignment(Qt.AlignmentFlag.AlignCenter); root.addWidget(title)
        subtitle = QLabel("Code. Debug. Create. Ship. — one seriously powerful workspace.")
        subtitle.setObjectName("welcomeSubtitle"); subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter); root.addWidget(subtitle)
        actions = QGridLayout(); actions.setSpacing(10)
        cards = [
            ("＋  New File", self.new_file_tab), ("◫  Open File", self.open_file),
            ("▱  Open Folder", self.open_folder), ("⇄  REST Client", self.open_rest_client),
            ("◎  Mirror Auto", self.open_mirror_auto), ("✦  AI Assistant", lambda: self.show_secondary("AI Assistant")),
        ]
        for position, (label, callback) in enumerate(cards):
            button = QPushButton(label); button.setObjectName("welcomeCard"); button.clicked.connect(callback)
            actions.addWidget(button, position // 3, position % 3)
        root.addLayout(actions)
        hint = QLabel("Ctrl+Shift+P  Command Palette     Ctrl+P  Quick Open     F5  Run     F6  Smart Debug")
        hint.setObjectName("welcomeHint"); hint.setAlignment(Qt.AlignmentFlag.AlignCenter); root.addWidget(hint)
        root.addStretch()
        index = self.tabs.addTab(page, "Welcome")
        self.tabs.setCurrentIndex(index)

    def create_workbench_chrome(self):
        """Build the VS Code-like activity, title/command and layout bars."""
        self.activity_bar = QToolBar("Activity Bar", self)
        self.activity_bar.setObjectName("activityBar")
        self.activity_bar.setMovable(False)
        self.activity_bar.setFloatable(False)
        self.activity_bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.activity_bar.setIconSize(QSize(24, 24))
        self.addToolBar(Qt.ToolBarArea.LeftToolBarArea, self.activity_bar)
        activities = [
            ("▱", "Explorer", lambda: self.show_activity("Explorer")),
            ("⌕", "Search", lambda: self.show_activity("Search")),
            ("⑂", "Source Control", lambda: self.show_activity("Source Control")),
            ("▷", "Run and Debug", lambda: self.show_activity("Run And Debug")),
            ("◫", "Extensions", lambda: self.show_activity("Extensions")),
            ("⇄", "REST Client", self.open_rest_client),
            ("◎", "Mirror Auto", self.open_mirror_auto),
            ("♫", "Music Player", lambda: self.show_secondary("Music Player")),
            ("✦", "AI Assistant", lambda: self.show_secondary("AI Assistant")),
        ]
        for glyph, tooltip, callback in activities:
            action = QAction(glyph, self)
            action.setToolTip(tooltip)
            action.triggered.connect(callback)
            self.activity_bar.addAction(action)
        spacer = QWidget(); spacer.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        self.activity_bar.addWidget(spacer)
        settings_action = QAction("⚙", self); settings_action.setToolTip("Manage / Settings"); settings_action.triggered.connect(self.open_advanced_settings)
        self.activity_bar.addAction(settings_action)

        self.command_bar = QToolBar("Command Center", self)
        self.command_bar.setObjectName("commandBar")
        self.command_bar.setMovable(False)
        self.command_bar.setFloatable(False)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.command_bar)
        back = QAction("‹", self); back.setToolTip("Navigate Back"); self.command_bar.addAction(back)
        forward = QAction("›", self); forward.setToolTip("Navigate Forward"); self.command_bar.addAction(forward)
        left_space = QWidget(); left_space.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred); self.command_bar.addWidget(left_space)
        self.command_center = QLineEdit()
        self.command_center.setObjectName("commandCenter")
        self.command_center.setPlaceholderText("Search files or type > for commands")
        self.command_center.setMaximumWidth(620); self.command_center.setMinimumWidth(360)
        self.command_center.returnPressed.connect(self.handle_command_center)
        self.command_bar.addWidget(self.command_center)
        right_space = QWidget(); right_space.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred); self.command_bar.addWidget(right_space)
        panel_action = QAction("▰", self); panel_action.setToolTip("Toggle Panel"); panel_action.triggered.connect(lambda: self.console_dock.setVisible(not self.console_dock.isVisible())); self.command_bar.addAction(panel_action)
        side_action = QAction("◧", self); side_action.setToolTip("Toggle Secondary Side Bar"); side_action.triggered.connect(lambda: self.ai_dock.setVisible(not self.ai_dock.isVisible())); self.command_bar.addAction(side_action)

    def show_activity(self, name):
        left_names = ("Explorer", "Search", "Source Control", "Run And Debug", "Extensions")
        target = self.dock_widgets.get(name)
        if not target:
            return
        was_visible = target.isVisible()
        for item in left_names:
            dock = self.dock_widgets.get(item)
            if dock:
                dock.hide()
        if not was_visible:
            target.show(); target.raise_()

    def show_secondary(self, name):
        dock = self.dock_widgets.get(name)
        if dock:
            dock.show(); dock.raise_()

    def move_primary_sidebar(self, area):
        docks = [self.dock_widgets[name] for name in ("Explorer", "Search", "Source Control", "Run And Debug", "Extensions")]
        for dock in docks:
            self.addDockWidget(area, dock)
        for dock in docks[1:]:
            self.tabifyDockWidget(docks[0], dock)
        docks[0].show(); docks[0].raise_()
        self.save_workbench_layout()

    def move_secondary_sidebar(self, area):
        self.addDockWidget(area, self.ai_dock)
        self.addDockWidget(area, self.music_dock)
        self.tabifyDockWidget(self.ai_dock, self.music_dock)
        self.ai_dock.show(); self.ai_dock.raise_()
        self.save_workbench_layout()

    def move_panel(self, area):
        self.addDockWidget(area, self.console_dock)
        self.console_dock.show(); self.console_dock.raise_()
        self.save_workbench_layout()

    def save_workbench_layout(self):
        self.settings.setValue("workbench/geometry", self.saveGeometry())
        self.settings.setValue("workbench/state", self.saveState(2))
        self.statusBar().showMessage("Workbench layout saved", 2000)

    def restore_workbench_layout(self):
        geometry = self.settings.value("workbench/geometry")
        state = self.settings.value("workbench/state")
        if geometry:
            self.restoreGeometry(geometry)
        if state:
            self.restoreState(state, 2)

    def reset_workbench_layout(self):
        self.move_primary_sidebar(Qt.DockWidgetArea.LeftDockWidgetArea)
        self.move_panel(Qt.DockWidgetArea.BottomDockWidgetArea)
        self.move_secondary_sidebar(Qt.DockWidgetArea.RightDockWidgetArea)
        self.resizeDocks([self.explorer_dock, self.ai_dock], [260, 340], Qt.Orientation.Horizontal)
        self.resizeDocks([self.console_dock], [240], Qt.Orientation.Vertical)
        self.settings.remove("workbench/state")
        self.settings.remove("workbench/geometry")

    def open_rest_client(self):
        client = RestClientWidget(self.get_appdata_path(), self)
        self.replace_central_tab(client, "REST Client")

    def open_mirror_auto(self):
        widget = MirrorAutoWidget(self)
        self.replace_central_tab(widget, "Mirror Auto")

    def handle_command_center(self):
        text = self.command_center.text().strip()
        if text.startswith(">"):
            self.show_command_palette()
        elif text:
            self.project_search_input.setText(text)
            self.show_activity("Search")
            self.search_project()
        self.command_center.clear()

    def search_project(self):
        query = self.project_search_input.text().strip()
        self.project_search_results.clear()
        if not query or not self.current_folder_path:
            return
        hits = 0
        for root, dirs, files in os.walk(self.current_folder_path):
            dirs[:] = [name for name in dirs if name not in {'.git', 'node_modules', '__pycache__', 'build', 'dist'}]
            for filename in files:
                path = os.path.join(root, filename)
                try:
                    with open(path, 'r', encoding='utf-8', errors='ignore') as handle:
                        for number, line in enumerate(handle, 1):
                            if query.lower() in line.lower():
                                relative = os.path.relpath(path, self.current_folder_path)
                                item = QListWidgetItem(f"{relative}:{number}  {line.strip()[:100]}")
                                item.setData(Qt.ItemDataRole.UserRole, (path, number))
                                self.project_search_results.addItem(item)
                                hits += 1
                                if hits >= 500:
                                    return
                except OSError:
                    continue

    def open_project_search_result(self, item):
        path, line = item.data(Qt.ItemDataRole.UserRole)
        self.load_file(path)
        editor = self.tabs.currentWidget()
        if isinstance(editor, CodeEditor):
            cursor = editor.textCursor(); cursor.movePosition(QTextCursor.MoveOperation.Start)
            cursor.movePosition(QTextCursor.MoveOperation.Down, QTextCursor.MoveMode.MoveAnchor, max(0, line - 1))
            editor.setTextCursor(cursor); editor.setFocus()

    def refresh_git_status(self):
        self.scm_list.clear()
        if not self.current_folder_path:
            return
        try:
            result = subprocess.run(["git", "status", "--short"], cwd=self.current_folder_path, capture_output=True, text=True, timeout=5)
            if result.returncode != 0:
                self.scm_summary.setText("This folder is not a Git repository")
                return
            lines = result.stdout.splitlines()
            self.scm_summary.setText(f"{len(lines)} changed file(s)")
            self.scm_list.addItems(lines or ["No changes"])
        except (OSError, subprocess.TimeoutExpired):
            self.scm_summary.setText("Git is not available")

    def create_docks(self):
        self.explorer_dock = QDockWidget("Explorer", self)
        self.explorer_dock.setAllowedAreas(Qt.DockWidgetArea.AllDockWidgetAreas)
        explorer_container = QWidget()
        explorer_layout = QVBoxLayout(explorer_container)
        explorer_layout.setContentsMargins(0, 0, 0, 0)
        toolbar_layout = QHBoxLayout()
        add_btn = QPushButton("+")
        add_btn.setFixedWidth(25)
        add_btn.clicked.connect(self.create_new_file_explorer_root)
        toolbar_layout.addWidget(add_btn)
        rename_btn = QPushButton("R")
        rename_btn.setFixedWidth(25)
        rename_btn.clicked.connect(self.rename_selected_item)
        toolbar_layout.addWidget(rename_btn)
        delete_btn = QPushButton("-")
        delete_btn.setFixedWidth(25)
        delete_btn.clicked.connect(self.delete_selected_item)
        toolbar_layout.addWidget(delete_btn)
        toolbar_layout.addStretch()
        explorer_layout.addLayout(toolbar_layout)
        self.explorer_tree = QTreeWidget()
        self.explorer_tree.setHeaderLabel("Project Files")
        self.explorer_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.explorer_tree.customContextMenuRequested.connect(self.explorer_context_menu)
        self.explorer_tree.itemClicked.connect(self.on_explorer_click)
        self.explorer_tree.itemExpanded.connect(self.on_explorer_item_expanded)
        explorer_layout.addWidget(self.explorer_tree)
        self.explorer_dock.setWidget(explorer_container)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.explorer_dock)
        self.dock_widgets["Explorer"] = self.explorer_dock

        self.search_dock = QDockWidget("Search", self)
        search_container = QWidget()
        search_layout = QVBoxLayout(search_container)
        search_layout.setContentsMargins(6, 6, 6, 6)
        self.project_search_input = QLineEdit()
        self.project_search_input.setPlaceholderText("Search across files")
        self.project_search_input.returnPressed.connect(self.search_project)
        search_layout.addWidget(self.project_search_input)
        self.project_search_results = QListWidget()
        self.project_search_results.itemDoubleClicked.connect(self.open_project_search_result)
        search_layout.addWidget(self.project_search_results)
        self.search_dock.setWidget(search_container)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.search_dock)
        self.dock_widgets["Search"] = self.search_dock

        self.scm_dock = QDockWidget("Source Control", self)
        scm_container = QWidget(); scm_layout = QVBoxLayout(scm_container)
        scm_layout.setContentsMargins(6, 6, 6, 6)
        self.scm_summary = QLabel("Open a Git repository to view changes")
        self.scm_summary.setWordWrap(True)
        scm_layout.addWidget(self.scm_summary)
        self.scm_list = QListWidget(); scm_layout.addWidget(self.scm_list)
        scm_refresh = QPushButton("Refresh Git Status"); scm_refresh.clicked.connect(self.refresh_git_status); scm_layout.addWidget(scm_refresh)
        self.scm_dock.setWidget(scm_container)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.scm_dock)
        self.dock_widgets["Source Control"] = self.scm_dock
        self.run_debug_dock = QDockWidget("Run And Debug", self)
        self.run_debug_dock.setAllowedAreas(Qt.DockWidgetArea.AllDockWidgetAreas)
        run_widget = QWidget()
        run_layout = QVBoxLayout(run_widget)
        self.run_btn = QPushButton("Run (F5)")
        self.run_btn.clicked.connect(self.run_code)
        run_layout.addWidget(self.run_btn)
        self.debug_btn = QPushButton("Smart Debug (F6)")
        self.debug_btn.clicked.connect(self.debug_code)
        run_layout.addWidget(self.debug_btn)
        check_btn = QPushButton("Analyze Current File")
        check_btn.clicked.connect(self.run_diagnostics)
        run_layout.addWidget(check_btn)
        self.run_debug_dock.setWidget(run_widget)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.run_debug_dock)
        self.dock_widgets["Run And Debug"] = self.run_debug_dock
        self.extensions_dock = QDockWidget("Extensions", self)
        self.extensions_dock.setAllowedAreas(Qt.DockWidgetArea.AllDockWidgetAreas)
        ext_container = QWidget()
        ext_layout = QVBoxLayout(ext_container)
        ext_layout.setContentsMargins(6, 6, 6, 6)
        self.extension_search = QLineEdit()
        self.extension_search.setPlaceholderText("Search installed extensions")
        self.extension_search.textChanged.connect(self.render_extension_list)
        ext_layout.addWidget(self.extension_search)
        self.extension_source = QComboBox()
        self.extension_source.addItems(["All sources", "Built-in", "Sahsha VSIX", "VS Code", "Cursor", "npm global", "Native Python"])
        self.extension_source.currentTextChanged.connect(self.render_extension_list)
        ext_layout.addWidget(self.extension_source)
        self.extension_theme_combo = QComboBox()
        self.extension_theme_combo.addItem("Sahsha Neon Dark", None)
        self.extension_theme_combo.currentIndexChanged.connect(self.apply_selected_extension_theme)
        ext_layout.addWidget(self.extension_theme_combo)
        self.installed_ext_list = QListWidget()
        self.installed_ext_list.currentItemChanged.connect(self.show_extension_details)
        ext_layout.addWidget(self.installed_ext_list)
        self.extension_details = QLabel("Select an extension to inspect its source and contributions.")
        self.extension_details.setWordWrap(True)
        self.extension_details.setObjectName("extensionDetails")
        ext_layout.addWidget(self.extension_details)
        self.toggle_extension_btn = QPushButton("Disable / Enable")
        self.toggle_extension_btn.clicked.connect(self.toggle_selected_extension)
        ext_layout.addWidget(self.toggle_extension_btn)
        
        btn_layout = QHBoxLayout()
        
        self.refresh_ext_btn = QPushButton("Rescan All")
        self.refresh_ext_btn.clicked.connect(self.refresh_installed_plugins)
        btn_layout.addWidget(self.refresh_ext_btn)
        
        add_ext_btn = QPushButton("Extension Store")
        add_ext_btn.clicked.connect(self.open_plugin_store)
        btn_layout.addWidget(add_ext_btn)
        import_vsix_btn = QPushButton("Import VSIX")
        import_vsix_btn.clicked.connect(self.import_vsix)
        btn_layout.addWidget(import_vsix_btn)
        
        ext_layout.addLayout(btn_layout)
        cli_install_btn = QPushButton("Install with VS Code / Cursor CLI")
        cli_install_btn.clicked.connect(self.install_extension_with_cli)
        ext_layout.addWidget(cli_install_btn)
        host_btn = QPushButton("Launch Full Extension Host")
        host_btn.setObjectName("primaryButton")
        host_btn.clicked.connect(self.launch_full_extension_host)
        ext_layout.addWidget(host_btn)
        
        ext_container.setLayout(ext_layout)
        self.extensions_dock.setWidget(ext_container)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.extensions_dock)
        self.dock_widgets["Extensions"] = self.extensions_dock
        self.console_dock = QDockWidget("Console", self)
        self.console_dock.setAllowedAreas(Qt.DockWidgetArea.AllDockWidgetAreas)
        self.console_container = QWidget()
        self.console_layout = QVBoxLayout(self.console_container)
        self.console_layout.setContentsMargins(0, 0, 0, 0)
        self.console_tabs = QTabWidget()
        self.console_tabs.setTabsClosable(False)
        self.terminal_widget = TerminalWidget(self)
        self.console_tabs.addTab(self.terminal_widget, "Terminal")
        self.output_widget = QTextEdit()
        self.output_widget.setReadOnly(True)
        self.output_widget.setStyleSheet("background-color: #1e1e1e; color: #ffffff; font-family: Consolas;")
        self.console_tabs.addTab(self.output_widget, "Output")
        self.problems_widget = QTextEdit()
        self.problems_widget.setReadOnly(True)
        self.problems_widget.setStyleSheet("background-color: #1e1e1e; color: #ff5555; font-family: Consolas;")
        self.console_tabs.addTab(self.problems_widget, "Problems")
        self.debug_widget = QTextEdit()
        self.debug_widget.setReadOnly(True)
        self.debug_widget.setStyleSheet("background-color: #1e1e1e; color: #00ff00; font-family: Consolas;")
        self.console_tabs.addTab(self.debug_widget, "Debug Console")
        self.console_layout.addWidget(self.console_tabs)
        self.console_dock.setWidget(self.console_container)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.console_dock)
        self.dock_widgets["Console"] = self.console_dock
        self.music_dock = QDockWidget("Music Player", self)
        self.music_dock.setAllowedAreas(Qt.DockWidgetArea.AllDockWidgetAreas)
        self.music_player = MusicPlayer()
        self.music_dock.setWidget(self.music_player)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.music_dock)
        self.dock_widgets["Music Player"] = self.music_dock
        self.ai_dock = QDockWidget("AI Assistant", self)
        self.ai_dock.setAllowedAreas(Qt.DockWidgetArea.AllDockWidgetAreas)
        self.ai_widget = AIDockWidget(self)
        self.ai_dock.setWidget(self.ai_widget)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.ai_dock)
        self.dock_widgets["AI Assistant"] = self.ai_dock
        self.tabifyDockWidget(self.ai_dock, self.music_dock)
        self.ai_dock.raise_()

        for dock in (self.search_dock, self.scm_dock, self.run_debug_dock, self.extensions_dock):
            self.tabifyDockWidget(self.explorer_dock, dock)
            dock.hide()
        for name, dock in self.dock_widgets.items():
            dock.setObjectName("dock_" + name.lower().replace(" ", "_"))
            dock.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetClosable | QDockWidget.DockWidgetFeature.DockWidgetMovable | QDockWidget.DockWidgetFeature.DockWidgetFloatable)

        self.language_status = QLabel("Plain Text")
        self.position_status = QLabel("Ln 1, Col 1")
        self.indent_status = QLabel("Spaces: 4")
        self.diagnostics_status = QLabel("✓ 0   ⚠ 0")
        self.remote_status = QLabel("⇄ Local")
        self.branch_status = QLabel("⑂ main")
        self.statusBar().addWidget(self.remote_status)
        self.statusBar().addWidget(self.branch_status)
        self.statusBar().addPermanentWidget(self.diagnostics_status)
        self.statusBar().addPermanentWidget(self.position_status)
        self.statusBar().addPermanentWidget(self.indent_status)
        self.statusBar().addPermanentWidget(self.language_status)

        
    def setup_shortcuts(self):
        self.run_shortcut = QAction(self)
        self.run_shortcut.setShortcut(QKeySequence("F5"))
        self.run_shortcut.triggered.connect(self.run_code)
        self.addAction(self.run_shortcut)
        self.run_shortcut_ctrl = QAction(self)
        self.run_shortcut_ctrl.setShortcut(QKeySequence("Ctrl+R"))
        self.run_shortcut_ctrl.triggered.connect(self.run_code)
        self.addAction(self.run_shortcut_ctrl)
        self.debug_shortcut = QAction(self)
        self.debug_shortcut.setShortcut(QKeySequence("F6"))
        self.debug_shortcut.triggered.connect(self.debug_code)
        self.addAction(self.debug_shortcut)

    def apply_theme(self, is_dark):
        self.is_dark_mode = is_dark
        self.theme_manager.apply_theme(QApplication.instance(), is_dark)
        style = """
            QMainWindow { background-color: #0d1117; color: #c9d1d9; }
            QWidget { font-family: "Segoe UI"; }
            QTextEdit { background: #0d1117; color: #d6deeb; border: none; selection-background-color: #264f78; }
            QTabWidget::pane { border: 0; background: #0d1117; }
            QTabBar { background:#0b0f14; border-bottom:1px solid #252c35; }
            QTabBar::tab { background: #11161d; color: #a8b2bd; min-width:180px; max-width:260px; padding: 9px 16px; border-right: 1px solid #252c35; }
            QTabBar::tab:selected { background: #0d1117; color: #f0f6fc; border-top: 2px solid #2f81f7; }
            QTabBar::close-button:hover { background:#30363d; border-radius:4px; }
            QDockWidget { color: #cccccc; titlebar-close-icon: none; titlebar-normal-icon: none; }
            QDockWidget::title { background: #11161d; padding: 8px; text-transform: uppercase; border-bottom:1px solid #252c35; }
            QTreeWidget, QListWidget { background-color: #11161d; color: #c9d1d9; border: none; outline: 0; }
            QTreeWidget::item { min-height:23px; }
            QTreeWidget::item:hover, QListWidget::item:hover { background:#1c222b; }
            QTreeWidget::item:selected, QListWidget::item:selected { background: #1f3b5b; border-left:2px solid #58a6ff; }
            QMenuBar { background-color: #0b0f14; color: #c9d1d9; border-bottom: 1px solid #252c35; }
            QMenuBar::item:selected { background-color: #21262d; border-radius:4px; }
            QMenu { background-color: #161b22; color: #c9d1d9; border: 1px solid #30363d; padding:5px; }
            QMenu::item { padding:6px 24px 6px 12px; border-radius:4px; }
            QMenu::item:selected { background-color: #1f6feb; color:white; }
            QPushButton { background: #21262d; color: #c9d1d9; border: 1px solid #30363d; border-radius:5px; padding: 6px 11px; }
            QPushButton:hover { background: #30363d; border-color:#484f58; }
            QStatusBar { background: #0969da; color: white; }
            QStatusBar QLabel { color: white; padding: 0 8px; }
            QSplitter::handle { background: #252c35; }
            QSplitter::handle:hover { background:#2f81f7; }
            QToolBar#activityBar { background: #0b0f14; border: 0; border-right: 1px solid #252c35; spacing: 3px; padding: 4px 0; }
            QToolBar#activityBar QToolButton { color: #7d8590; background: transparent; border: 0; border-radius:6px; font-size: 24px; min-width: 46px; min-height: 44px; }
            QToolBar#activityBar QToolButton:hover { color: white; background: #1c222b; }
            QToolBar#commandBar { background: #0b0f14; border: 0; border-bottom: 1px solid #252c35; padding: 3px; }
            QToolBar#commandBar QToolButton { background: transparent; border: 0; font-size: 18px; min-width: 28px; }
            QLineEdit#commandCenter { background: #161b22; color: #c9d1d9; border: 1px solid #30363d; border-radius: 7px; padding: 5px 12px; }
            QLineEdit#commandCenter:focus { border:1px solid #2f81f7; }
            QPushButton#primaryButton { background: #1f6feb; color: white; border: 1px solid #388bfd; border-radius:6px; font-weight: 600; padding: 7px 18px; }
            QPushButton#primaryButton:hover { background: #2f81f7; }
            QLineEdit, QComboBox { background: #0d1117; color: #d6deeb; border: 1px solid #30363d; border-radius: 5px; padding: 6px; }
            QLineEdit:focus, QComboBox:focus { border-color: #2f81f7; }
            QTableWidget { background: #1f1f1f; color: #cccccc; border: 1px solid #2b2b2b; gridline-color: #333333; selection-background-color: #094771; }
            QHeaderView::section { background: #252526; color: #cccccc; border: 0; border-right: 1px solid #333333; border-bottom: 1px solid #333333; padding: 6px; }
            QTabWidget QTabBar::tab { min-height: 20px; }
            QScrollBar:vertical { background: transparent; width: 11px; margin: 0; }
            QScrollBar::handle:vertical { background: #424242; min-height: 28px; border-radius: 5px; }
            QScrollBar::handle:vertical:hover { background: #5a5a5a; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QScrollBar:horizontal { background: transparent; height: 11px; }
            QScrollBar::handle:horizontal { background: #424242; min-width: 28px; border-radius: 5px; }
            QToolTip { background: #252526; color: #f1f1f1; border: 1px solid #454545; padding: 4px; }
            QLabel#breadcrumbBar { background:#0d1117; color:#8b949e; border-bottom:1px solid #161b22; padding:6px 12px; font-size:11px; }
            QWidget#welcomePage { background:qradialgradient(cx:0.5, cy:0.42, radius:0.75, fx:0.5, fy:0.42, stop:0 #17243a, stop:0.45 #11161d, stop:1 #0d1117); }
            QLabel#welcomeLogo { color:white; background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #00a8ff,stop:0.5 #7c3aed,stop:1 #ec4899); border-radius:24px; min-width:72px; min-height:72px; max-width:72px; max-height:72px; font-size:38px; font-weight:800; }
            QLabel#welcomeTitle { color:#f8fafc; font-size:30px; font-weight:800; letter-spacing:3px; }
            QLabel#welcomeSubtitle { color:#94a3b8; font-size:13px; padding-bottom:16px; }
            QPushButton#welcomeCard { text-align:left; color:#e2e8f0; background:rgba(30,41,59,210); border:1px solid #334155; border-radius:8px; padding:14px 18px; min-width:150px; }
            QPushButton#welcomeCard:hover { background:#1e3a5f; border-color:#38bdf8; color:white; }
            QLabel#welcomeHint { color:#64748b; padding-top:14px; }
            QLabel#extensionDetails { background:#161b22; color:#9da7b3; border:1px solid #30363d; border-radius:6px; padding:8px; }
            QLabel#settingsHeader { color:#f0f6fc; background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #161b22,stop:1 #0d1117); border-bottom:1px solid #30363d; padding:22px 28px; font-size:16px; font-weight:600; }
            QLineEdit#settingsSearch { margin:14px 22px; padding:9px 12px; border:1px solid #2f81f7; border-radius:6px; background:#0d1117; }
            QLabel#settingsPageTitle { color:#f0f6fc; font-size:22px; font-weight:600; padding-bottom:12px; }
            QDialog QListWidget { background:#0d1117; border-right:1px solid #252c35; padding:8px; }
            QDialog QListWidget::item { padding:8px; border-radius:5px; }
            QDialog QListWidget::item:selected { background:#1f3b5b; border-left:2px solid #58a6ff; }
            QSpinBox, QFontComboBox { background:#0d1117; color:#d6deeb; border:1px solid #30363d; border-radius:5px; padding:6px; min-width:180px; }
        """ if is_dark else """
            QMainWindow { background-color: #f0f0f0; color: #000000; }
            QTabWidget::pane { border: 1px solid #ccc; }
            QTabBar::tab { background: #e0e0e0; color: #000; padding: 5px; }
            QTabBar::tab:selected { background: #fff; }
            QDockWidget { color: #000; }
            QTreeWidget, QListWidget { background-color: #ffffff; color: #000; border: 1px solid #ccc; }
            QMenuBar { background-color: #f0f0f0; color: black; }
            QMenuBar::item:selected { background-color: #007acc; color: white; }
            QMenu { background-color: #ffffff; color: black; }
            QMenu::item:selected { background-color: #007acc; color: white; }
        """
        self.setStyleSheet(style)

    def toggle_theme(self):
        self.apply_theme(not self.is_dark_mode)

    def open_advanced_settings(self):
        AdvancedSettingsDialog(self).exec()

    def apply_advanced_settings(self):
        dark = self.settings.value("workbench/dark", True, type=bool)
        self.setAnimated(self.settings.value("workbench/animated", True, type=bool))
        self.auto_save_enabled = self.settings.value("files/autoSave", False, type=bool)
        self.auto_backup_enabled = self.settings.value("files/backup", True, type=bool)
        self.auto_save_act.setChecked(self.auto_save_enabled)
        self.auto_backup_act.setChecked(self.auto_backup_enabled)
        font_family = str(self.settings.value("editor/font", "Cascadia Code"))
        font_size = self.settings.value("editor/fontSize", 14, type=int)
        tab_size = self.settings.value("editor/tabSize", 4, type=int)
        word_wrap = self.settings.value("editor/wordWrap", False, type=bool)
        whitespace = self.settings.value("editor/whitespace", False, type=bool)
        autocomplete = self.settings.value("editor/autocomplete", True, type=bool)
        for index in range(self.tabs.count()):
            editor = self.tabs.widget(index)
            if not isinstance(editor, CodeEditor):
                continue
            editor.setFont(QFont(font_family, font_size))
            editor.setTabStopDistance(QFontMetricsF(editor.font()).horizontalAdvance(' ') * tab_size)
            editor.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth if word_wrap else QTextEdit.LineWrapMode.NoWrap)
            editor.set_whitespace_visible(whitespace)
            editor.autocomplete_enabled = autocomplete
        if dark != self.is_dark_mode:
            self.apply_theme(dark)
        terminal_size = self.settings.value("terminal/fontSize", 12, type=int)
        terminal_font = self.terminal_widget.font(); terminal_font.setPointSize(terminal_size); self.terminal_widget.setFont(terminal_font)
        self.statusBar().showMessage("Settings applied locally", 3000)

    def toggle_whitespace(self, checked):
        for index in range(self.tabs.count()):
            editor = self.tabs.widget(index)
            if isinstance(editor, CodeEditor):
                editor.set_whitespace_visible(checked)

    def toggle_word_wrap(self, checked):
        mode = QTextEdit.LineWrapMode.WidgetWidth if checked else QTextEdit.LineWrapMode.NoWrap
        for index in range(self.tabs.count()):
            editor = self.tabs.widget(index)
            if isinstance(editor, CodeEditor):
                editor.setLineWrapMode(mode)

    def show_command_palette(self):
        commands = {
            "File: New File": self.new_file_tab,
            "File: Open File": self.open_file,
            "File: Open Folder": self.open_folder,
            "File: Save": self.save_file,
            "Run: Run Active File": self.run_code,
            "Run: Smart Debug": self.debug_code,
            "Analyze: Check Active File": self.run_diagnostics,
            "Extensions: Import VSIX": self.import_vsix,
            "Preferences: Open Settings": self.open_advanced_settings,
            "View: Toggle Theme": self.toggle_theme,
            "View: Find": self.show_search,
        }
        choice, ok = QInputDialog.getItem(self, "Command Palette", ">", list(commands), 0, False)
        if ok and choice:
            commands[choice]()

    def quick_open(self):
        if not self.current_folder_path:
            self.open_file()
            return
        files = []
        for root, dirs, names in os.walk(self.current_folder_path):
            dirs[:] = [name for name in dirs if not name.startswith('.') and name not in {'node_modules', '__pycache__', 'build', 'dist'}]
            for name in names:
                if not name.startswith('.'):
                    full_path = os.path.join(root, name)
                    files.append(os.path.relpath(full_path, self.current_folder_path))
            if len(files) > 5000:
                break
        choice, ok = QInputDialog.getItem(self, "Quick Open", "File:", sorted(files), 0, False)
        if ok and choice:
            self.load_file(os.path.join(self.current_folder_path, choice))

    def toggle_autocomplete(self):
        editor = self.tabs.currentWidget()
        if isinstance(editor, CodeEditor):
            editor.autocomplete_enabled = not editor.autocomplete_enabled
            status = "enabled" if editor.autocomplete_enabled else "disabled"
            self.debug_widget.append(f"Autocomplete {status}")

    def update_tab_title(self, editor):
        if not editor:
            return
        file_name = os.path.basename(editor.file_path) if editor.file_path else "Untitled"
        is_unsaved = self.unsaved_changes.get(editor.file_path, False)
        title = f"*{file_name}" if is_unsaved else file_name
        index = self.tabs.indexOf(editor)
        if index != -1:
            self.tabs.setTabText(index, title)

    def configure_editor(self, editor):
        editor.setStyleSheet("QTextEdit { background:#0d1117; color:#d6deeb; padding:10px; border:0; selection-background-color:#264f78; }")
        editor.cursorPositionChanged.connect(self.update_cursor_status)
        if editor.file_path:
            ext = os.path.splitext(editor.file_path)[1]
            extension_words = self.vsix_manager.snippets(ext) | self.extension_bridge.snippets(ext)
            editor.update_completer_model(extension_words | self.workspace_completion_words)

    def index_workspace_completions(self):
        """Build a bounded, network-free symbol/dependency index for the completer."""
        root = self.current_folder_path
        if not root:
            self.workspace_completion_words = set()
            return
        words = set()
        source_extensions = {'.py', '.pyi', '.js', '.jsx', '.ts', '.tsx', '.java', '.c', '.h', '.cpp', '.hpp', '.cs', '.go', '.rs', '.rb', '.php', '.lua', '.swift', '.kt', '.dart', '.sql'}
        ignored = {'.git', 'node_modules', '__pycache__', '.venv', 'venv', 'dist', 'build', 'target', 'bin', 'obj'}
        scanned = 0
        token_pattern = QRegularExpression(r"[A-Za-z_$][A-Za-z0-9_$]{2,}")
        for folder, directories, files in os.walk(root):
            directories[:] = [name for name in directories if name not in ignored]
            for name in files:
                if scanned >= 250:
                    break
                path = os.path.join(folder, name)
                if os.path.splitext(name)[1].lower() not in source_extensions:
                    continue
                try:
                    if os.path.getsize(path) > 600_000:
                        continue
                    with open(path, 'r', encoding='utf-8', errors='ignore') as stream:
                        text = stream.read()
                    iterator = token_pattern.globalMatch(text)
                    while iterator.hasNext() and len(words) < 8000:
                        words.add(iterator.next().captured(0))
                    scanned += 1
                except OSError:
                    continue
            if scanned >= 250:
                break
        for manifest in ('package.json', 'requirements.txt', 'pyproject.toml', 'Cargo.toml', 'go.mod', 'composer.json'):
            path = os.path.join(root, manifest)
            try:
                with open(path, 'r', encoding='utf-8', errors='ignore') as stream:
                    iterator = token_pattern.globalMatch(stream.read())
                    while iterator.hasNext():
                        words.add(iterator.next().captured(0))
            except OSError:
                pass
        self.workspace_completion_words = words
        self.statusBar().showMessage(f"Offline IntelliSense indexed {scanned} files and {len(words)} symbols", 4500)

    def _save_editor(self, editor):
        """Persist a specific editor without depending on the selected tab."""
        if not isinstance(editor, CodeEditor) or not editor.file_path:
            return False
        try:
            content = editor.toPlainText()
            with open(editor.file_path, 'w', encoding='utf-8') as stream:
                stream.write(content)
            self.unsaved_changes[editor.file_path] = False
            self.file_content_cache[editor.file_path] = content
            if self.auto_backup_enabled:
                try:
                    self.backup_manager.snapshot(editor.file_path, content, "save")
                except Exception as backup_error:
                    self.debug_widget.append(f"Smart backup failed: {backup_error}")
            self.debug_widget.append(f"Saved: {editor.file_path}")
            return True
        except Exception as error:
            self.debug_widget.append(f"Error saving file: {error}")
            QMessageBox.critical(self, "Save failed", str(error))
            return False

    def replace_central_tab(self, widget, title):
        """Add an independent central tab without replacing existing editors."""
        index = self.tabs.indexOf(widget)
        if index == -1:
            index = self.tabs.addTab(widget, title)
        else:
            self.tabs.setTabText(index, title)
        self.tabs.setCurrentIndex(index)
        return index

    def update_cursor_status(self):
        editor = self.tabs.currentWidget()
        if not isinstance(editor, CodeEditor):
            return
        cursor = editor.textCursor()
        self.position_status.setText(f"Ln {cursor.blockNumber() + 1}, Col {cursor.positionInBlock() + 1}")

    def on_text_changed(self, editor):
        if editor.file_path:
            self.unsaved_changes[editor.file_path] = True
            self.update_tab_title(editor)
            if self.auto_save_enabled:
                self.save_file()
            self.scan_for_imports(editor)
            if editor is self.tabs.currentWidget():
                self.diagnostics_timer.start()
                if self.auto_backup_enabled:
                    self.smart_backup_timer.start()

    def scan_for_imports(self, editor):
        text = editor.toPlainText()
        imports = []
        lines = text.split('\n')
        for line in lines:
            if line.strip().startswith('import ') or line.strip().startswith('from '):
                parts = line.split()
                if 'import' in parts:
                    idx = parts.index('import')
                    if idx + 1 < len(parts):
                        imports.append(parts[idx+1].replace(',', ''))
                elif 'from' in parts:
                    idx = parts.index('from')
                    if idx + 1 < len(parts):
                        imports.append(parts[idx+1])
        editor.update_completer_model(imports)

    def new_file_tab(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Create New File", "", "Source Files (*.py *.js *.ts *.tsx *.java *.c *.cpp *.cs *.go *.rs *.php *.rb *.lua *.dart *.kt *.swift);;Web Files (*.html *.css *.scss *.vue *.svelte);;Data Files (*.json *.yaml *.yml *.xml *.sql *.md);;All Files (*)")
        if file_path:
            try:
                open(file_path, 'w').close()
                editor = CodeEditor(file_path)
                self.configure_editor(editor)
                index = self.replace_central_tab(editor, os.path.basename(file_path))
                if index == -1:
                    return
                self.current_file_path = file_path
                self.file_content_cache[file_path] = ""
                self.unsaved_changes[file_path] = False
                editor.text_changed.connect(lambda: self.on_text_changed(editor))
                self.debug_widget.append(f"Created and opened: {file_path}")
                self.refresh_explorer()
                self.add_to_recent(file_path)
            except Exception as e:
                self.debug_widget.append(f"Error creating file: {e}")

    def new_window(self):
        new_win = MainWindow()
        self.child_windows.append(new_win)
        new_win.show()

    def open_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Open Folder")
        if folder:
            self.current_folder_path = folder
            self.explorer_tree.clear()
            root = QTreeWidgetItem(self.explorer_tree, [os.path.basename(folder)])
            root.setData(0, Qt.ItemDataRole.UserRole, folder)
            self.populate_tree(folder, root)
            self.explorer_tree.expandItem(root)
            self.refresh_git_status()
            self.index_workspace_completions()

    def populate_tree(self, path, parent):
        loaded_role = int(Qt.ItemDataRole.UserRole) + 1
        parent.takeChildren()
        try:
            entries = sorted(os.scandir(path), key=lambda entry: (not entry.is_dir(follow_symlinks=False), entry.name.lower()))
            for entry in entries:
                full_path = entry.path
                tree_item = QTreeWidgetItem(parent, [entry.name])
                tree_item.setData(0, Qt.ItemDataRole.UserRole, full_path)
                if entry.is_dir(follow_symlinks=False):
                    tree_item.setData(0, loaded_role, False)
                    QTreeWidgetItem(tree_item, ["Loading…"])
            parent.setData(0, loaded_role, True)
        except Exception as e:
            error_item = QTreeWidgetItem(parent, [f"Unable to read folder: {e}"])
            error_item.setDisabled(True)
            parent.setData(0, loaded_role, True)

    def on_explorer_item_expanded(self, item):
        try:
            path = item.data(0, Qt.ItemDataRole.UserRole)
            loaded_role = int(Qt.ItemDataRole.UserRole) + 1
            if path and os.path.isdir(path) and not item.data(0, loaded_role):
                self.populate_tree(path, item)
        except Exception as e:
            self.debug_widget.append(f"Error reading folder: {e}")

    def refresh_explorer(self):
        if self.current_folder_path:
            self.explorer_tree.clear()
            root = QTreeWidgetItem(self.explorer_tree, [os.path.basename(self.current_folder_path)])
            root.setData(0, Qt.ItemDataRole.UserRole, self.current_folder_path)
            self.populate_tree(self.current_folder_path, root)
            self.explorer_tree.expandItem(root)
        elif self.current_file_path:
            self.explorer_tree.clear()
            root = QTreeWidgetItem(self.explorer_tree, [os.path.basename(self.current_file_path)])
            root.setData(0, Qt.ItemDataRole.UserRole, self.current_file_path)

    def open_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Open File")
        if file_path:
            self.load_file(file_path)

    def load_file(self, file_path):
        try:
            normalized = os.path.normcase(os.path.abspath(file_path))
            for index in range(self.tabs.count()):
                existing = self.tabs.widget(index)
                if isinstance(existing, CodeEditor) and existing.file_path and os.path.normcase(os.path.abspath(existing.file_path)) == normalized:
                    self.tabs.setCurrentIndex(index)
                    return
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            editor = CodeEditor(file_path)
            self.configure_editor(editor)
            editor.setText(content)
            index = self.replace_central_tab(editor, os.path.basename(file_path))
            if index == -1:
                return
            self.current_file_path = file_path
            self.file_content_cache[file_path] = content
            self.unsaved_changes[file_path] = False
            editor.text_changed.connect(lambda: self.on_text_changed(editor))
            self.add_to_recent(file_path)
            self.scan_for_imports(editor)
        except Exception as e:
            self.debug_widget.append(f"Error opening file: {e}")

    def on_explorer_click(self, item, column):
        try:
            path = item.data(0, Qt.ItemDataRole.UserRole)
            if path and os.path.isfile(path):
                self.load_file(path)
        except Exception as e:
            pass

    def explorer_context_menu(self, position):
        item = self.explorer_tree.itemAt(position)
        if not item:
            return
        path = item.data(0, Qt.ItemDataRole.UserRole)
        menu = QMenu()
        open_act = QAction("Open", self)
        open_act.triggered.connect(lambda: self.load_file(path))
        menu.addAction(open_act)
        rename_act = QAction("Rename", self)
        rename_act.triggered.connect(lambda: self.rename_item(item, path))
        menu.addAction(rename_act)
        delete_act = QAction("Delete", self)
        delete_act.triggered.connect(lambda: self.delete_item(item, path))
        menu.addAction(delete_act)
        new_file_act = QAction("New File", self)
        new_file_act.triggered.connect(lambda: self.create_new_file_explorer(item, path))
        menu.addAction(new_file_act)
        menu.exec(self.explorer_tree.viewport().mapToGlobal(position))

    def rename_item(self, item, path):
        if not path:
            return
        new_name, ok = QInputDialog.getText(self, "Rename", "Enter new name:", text=os.path.basename(path))
        if ok and new_name:
            try:
                new_path = os.path.join(os.path.dirname(path), new_name)
                os.rename(path, new_path)
                item.setText(0, new_name)
                item.setData(0, Qt.ItemDataRole.UserRole, new_path)
                self.debug_widget.append(f"Renamed to {new_path}")
            except Exception as e:
                self.debug_widget.append(f"Error renaming: {e}")

    def delete_item(self, item, path):
        if not path:
            return
        confirm = QMessageBox.question(self, "Delete", "Are you sure you want to delete this?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if confirm == QMessageBox.StandardButton.Yes:
            try:
                if os.path.isfile(path):
                    os.remove(path)
                elif os.path.isdir(path):
                    shutil.rmtree(path)
                parent = item.parent()
                if parent:
                    parent.removeChild(item)
                else:
                    index = self.explorer_tree.indexOfTopLevelItem(item)
                    self.explorer_tree.takeTopLevelItem(index)
                self.debug_widget.append(f"Deleted: {path}")
            except Exception as e:
                self.debug_widget.append(f"Error deleting: {e}")

    def create_new_file_explorer_root(self):
        if not self.current_folder_path:
            self.debug_widget.append("No folder open.")
            return
        self.create_new_file_explorer(None, self.current_folder_path)

    def rename_selected_item(self):
        item = self.explorer_tree.currentItem()
        if item:
            path = item.data(0, Qt.ItemDataRole.UserRole)
            self.rename_item(item, path)

    def delete_selected_item(self):
        item = self.explorer_tree.currentItem()
        if item:
            path = item.data(0, Qt.ItemDataRole.UserRole)
            self.delete_item(item, path)

    def create_new_file_explorer(self, parent_item, parent_path):
        if not parent_path:
            return
        if os.path.isfile(parent_path):
            parent_path = os.path.dirname(parent_path)
        file_name, ok = QInputDialog.getText(self, "New File", "Enter file name:")
        if ok and file_name:
            try:
                new_file_path = os.path.join(parent_path, file_name)
                open(new_file_path, 'w').close()
                if parent_item:
                    new_item = QTreeWidgetItem(parent_item, [file_name])
                else:
                    new_item = QTreeWidgetItem(self.explorer_tree, [file_name])
                new_item.setData(0, Qt.ItemDataRole.UserRole, new_file_path)
                if parent_item:
                    parent_item.setExpanded(True)
                self.debug_widget.append(f"Created file: {new_file_path}")
            except Exception as e:
                self.debug_widget.append(f"Error creating file: {e}")

    def save_file(self):
        editor = self.tabs.currentWidget()
        if not isinstance(editor, CodeEditor):
            return
        if not editor.file_path:
            self.save_file_as()
            return
        self.current_file_path = editor.file_path
        if self._save_editor(editor):
            self.update_tab_title(editor)

    def save_file_as(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Save As")
        if file_path:
            editor = self.tabs.currentWidget()
            old_path = editor.file_path if isinstance(editor, CodeEditor) else None
            self.current_file_path = file_path
            self.tabs.setTabText(self.tabs.currentIndex(), os.path.basename(file_path))
            if editor:
                editor.file_path = file_path
                editor.apply_highlighter()
                ext = os.path.splitext(file_path)[1]
                editor.update_completer_model(self.vsix_manager.snippets(ext) | self.extension_bridge.snippets(ext))
            if old_path and old_path != file_path:
                self.unsaved_changes.pop(old_path, None)
                self.file_content_cache.pop(old_path, None)
            self.unsaved_changes[file_path] = True
            self.save_file()

    def save_as_copy(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Save As Copy")
        if file_path:
            editor = self.tabs.currentWidget()
            if editor:
                try:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(editor.toPlainText())
                    self.debug_widget.append(f"Copy saved to: {file_path}")
                except Exception as e:
                    self.debug_widget.append(f"Error saving copy: {e}")

    def toggle_auto_save(self):
        self.auto_save_enabled = self.auto_save_act.isChecked()
        status = "enabled" if self.auto_save_enabled else "disabled"
        self.debug_widget.append(f"Auto Save {status}")

    def undo_action(self):
        editor = self.tabs.currentWidget()
        if editor:
            editor.undo()

    def redo_action(self):
        editor = self.tabs.currentWidget()
        if editor:
            editor.redo()

    def cut_action(self):
        editor = self.tabs.currentWidget()
        if editor:
            editor.cut()

    def copy_action(self):
        editor = self.tabs.currentWidget()
        if editor:
            editor.copy()

    def paste_action(self):
        editor = self.tabs.currentWidget()
        if editor:
            editor.paste()

    def show_search(self):
        editor = self.tabs.currentWidget()
        if editor:
            self.search_dialog.set_editor(editor)
            self.search_dialog.show()
            self.search_dialog.raise_()
            self.search_dialog.activateWindow()

    def toggle_auto_backup(self):
        self.auto_backup_enabled = self.auto_backup_act.isChecked()
        status = "enabled" if self.auto_backup_enabled else "disabled"
        self.debug_widget.append(f"Auto Backup {status}")

    def create_backup(self, content=None, reason="manual"):
        editor = self.tabs.currentWidget()
        if not isinstance(editor, CodeEditor) or not editor.file_path:
            return None
        if content is None:
            content = editor.toPlainText()
        try:
            snapshot = self.backup_manager.snapshot(editor.file_path, content, reason)
            if snapshot:
                ratio = snapshot.compressed_size / max(1, snapshot.size)
                self.debug_widget.append(f"Smart backup: {snapshot.id} ({ratio:.0%} compressed)")
            return snapshot
        except Exception as e:
            self.debug_widget.append(f"Smart backup failed: {e}")
            return None

    def create_manual_backup(self):
        snapshot = self.create_backup(reason="manual")
        if snapshot:
            self.statusBar().showMessage("Smart backup snapshot created", 3000)

    def show_backup_list(self):
        editor = self.tabs.currentWidget()
        if not isinstance(editor, CodeEditor) or not editor.file_path:
            QMessageBox.information(self, "Smart Backup", "Open a file first.")
            return
        snapshots = self.backup_manager.list_snapshots(editor.file_path)
        if not snapshots:
            QMessageBox.information(self, "Backup", "No backups found.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Smart Backup Timeline")
        dialog.resize(950, 650)
        layout = QVBoxLayout(dialog)
        list_widget = QListWidget()
        for snapshot in snapshots:
            item = QListWidgetItem(f"{snapshot.created_at}   {snapshot.reason}   {snapshot.size} bytes")
            item.setData(Qt.ItemDataRole.UserRole, snapshot)
            list_widget.addItem(item)
        diff_viewer = DiffViewer()
        def show_selected_diff():
            selected = list_widget.currentItem()
            if selected:
                try:
                    backup_content = self.backup_manager.read(selected.data(Qt.ItemDataRole.UserRole))
                    current_content = editor.toPlainText()
                    diff_viewer.show_diff(backup_content, current_content)
                except Exception as e:
                    diff_viewer.setText(f"Error reading backup: {e}")
        def restore_selected():
            selected = list_widget.currentItem()
            if not selected:
                return
            answer = QMessageBox.question(dialog, "Restore Snapshot", "Restore this version into the editor? The current content will be snapshotted first.")
            if answer == QMessageBox.StandardButton.Yes:
                self.create_backup(reason="before-restore")
                editor.setPlainText(self.backup_manager.read(selected.data(Qt.ItemDataRole.UserRole)))
                dialog.accept()
        list_widget.itemClicked.connect(show_selected_diff)
        layout.addWidget(list_widget)
        layout.addWidget(QLabel("Timeline Diff — green added, red removed"))
        layout.addWidget(diff_viewer)
        restore_btn = QPushButton("Restore Selected Snapshot")
        restore_btn.clicked.connect(restore_selected)
        layout.addWidget(restore_btn)
        dialog.exec()

    def show_mirror_list(self):
        mirrors = {
            "RunFlare": "https://mirror-pypi.runflare.com/simple",
            "Goverment": "https://archive.ito.gov.ir/",
            "Liara": "https://liara.ir/mirrors/",
            "CDN": "https://edge34.10.ir.cdn.ir/repository/pypi/"
        }
        dialog = QDialog(self)
        dialog.setWindowTitle("Mirror List")
        layout = QVBoxLayout(dialog)
        list_widget = QListWidget()
        for name, url in mirrors.items():
            item = QListWidgetItem(f"{name} - {url}")
            list_widget.addItem(item)
        def open_link():
            selected = list_widget.currentItem()
            if selected:
                try:
                    url = selected.text().split(" - ")[1]
                    import webbrowser
                    webbrowser.open(url)
                except Exception:
                    pass
        list_widget.itemDoubleClicked.connect(open_link)
        layout.addWidget(list_widget)
        dialog.exec()

    def run_diagnostics(self):
        editor = self.tabs.currentWidget()
        if not isinstance(editor, CodeEditor) or not editor.file_path:
            return
        if self._diagnostics_worker and self._diagnostics_worker.isRunning():
            return
        self.diagnostics_status.setText("↻ analyzing…")
        self._diagnostics_worker = DiagnosticsWorker(editor.file_path, editor.toPlainText(), self)
        self._diagnostics_worker.completed.connect(self.show_diagnostics)
        self._diagnostics_worker.start()

    def show_diagnostics(self, path, diagnostics):
        editor = self.tabs.currentWidget()
        if not isinstance(editor, CodeEditor) or editor.file_path != path:
            return
        self.problems_widget.clear()
        errors = sum(item.severity == 'error' for item in diagnostics)
        warnings = len(diagnostics) - errors
        self.diagnostics_status.setText(f"× {errors}   ⚠ {warnings}")
        if not diagnostics:
            self.problems_widget.append("No problems detected.")
            return
        for item in diagnostics:
            color = "#f48771" if item.severity == "error" else "#cca700"
            message = html_lib.escape(item.message)
            source = html_lib.escape(item.source)
            self.problems_widget.append(
                f'<span style="color:{color}">{item.severity.upper()}</span> '
                f'{source} [{item.line}:{item.column}] {message}'
            )
        self.console_tabs.setCurrentWidget(self.problems_widget)

    def debug_code(self):
        """Run diagnostics, then execute Python with development runtime checks."""
        editor = self.tabs.currentWidget()
        if not isinstance(editor, CodeEditor) or not editor.file_path:
            return
        self.run_diagnostics()
        if language_for(editor.file_path).name == "Python":
            if self.unsaved_changes.get(editor.file_path):
                self.save_file()
            self.output_widget.clear()
            self.problems_widget.clear()
            self.output_widget.append("Smart Debug: Python development mode + fault handler enabled.")
            self.console_tabs.setCurrentWidget(self.output_widget)
            self.start_process([PYTHON_RUNTIME, "-X", "dev", "-X", "faulthandler", editor.file_path], os.path.dirname(editor.file_path), "running")
        else:
            self.output_widget.append("Smart Debug: static analysis completed; starting the configured runtime.")
            self.run_code()

    def run_code(self):
        editor = self.tabs.currentWidget()
        if not isinstance(editor, CodeEditor) or not editor.file_path:
            self.output_widget.append("Save the file before running it.")
            return
        self.current_file_path = editor.file_path
        if self.unsaved_changes.get(editor.file_path):
            self.save_file()
        ext = os.path.splitext(editor.file_path)[1].lower()
        self.output_widget.clear()
        self.problems_widget.clear()
        language = language_for(editor.file_path)
        self.output_widget.append(f"Running {language.name}: {editor.file_path}")
        self.console_tabs.setCurrentWidget(self.output_widget)
        self.run_diagnostics()
        if ext in ['.html', '.htm']:
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.abspath(editor.file_path)))
            self.output_widget.append("Preview opened in your browser.")
            return
        command, error, compiles = available_command(editor.file_path)
        if error:
            self.problems_widget.append(error)
            self.console_tabs.setCurrentWidget(self.problems_widget)
            return
        artifact = os.path.join(os.path.dirname(editor.file_path), f".{os.path.splitext(os.path.basename(editor.file_path))[0]}_sahsha_run")
        if os.name == 'nt':
            artifact += '.exe'
        self._pending_artifact = artifact if compiles else None
        self.start_process(command, os.path.dirname(editor.file_path), "compiling" if compiles else "running")

    def start_process(self, command, working_directory, phase="running"):
        self.run_bar_widget.show()
        self._process_phase = phase
        self.run_status_label.setText("Compiling..." if phase == "compiling" else "Running...")
        if self.process:
            self.process.kill()
            self.process = None
        self.process = QProcess(self)
        self.process.setWorkingDirectory(working_directory or os.getcwd())
        self.process.readyReadStandardOutput.connect(self.read_process_stdout)
        self.process.readyReadStandardError.connect(self.read_process_stderr)
        self.process.finished.connect(self.on_process_finished)
        self.output_widget.append("$ " + " ".join(command))
        self.process.start(command[0], command[1:])

    def read_process_stdout(self):
        if self.process:
            text = bytes(self.process.readAllStandardOutput()).decode('utf-8', errors='replace')
            self.output_widget.moveCursor(QTextCursor.MoveOperation.End)
            self.output_widget.insertPlainText(text)

    def read_process_stderr(self):
        if self.process:
            text = bytes(self.process.readAllStandardError()).decode('utf-8', errors='replace')
            self.problems_widget.moveCursor(QTextCursor.MoveOperation.End)
            self.problems_widget.insertPlainText(text)

    def stop_code(self):
        if self.process:
            self.process.kill()
            self.output_widget.append("Process stopped.")
            self.run_bar_widget.hide()

    def pause_code(self):
        if self.process:
            self.process.kill()
            self.output_widget.append("Process paused (stopped).")

    def restart_code(self):
        self.stop_code()
        self.run_code()

    def on_process_finished(self, exit_code, exit_status):
        if self._process_phase == "compiling" and exit_code == 0 and self._pending_artifact:
            artifact = self._pending_artifact
            self._pending_artifact = None
            self.output_widget.append("\nBuild succeeded. Starting program…")
            self.process = None
            self.start_process([artifact], os.path.dirname(artifact), "running")
            return
        self._process_phase = "idle"
        self.run_status_label.setText(f"Finished ({exit_code})")
        if exit_code != 0:
            self.problems_widget.append(f"<span style='color: #ff5555;'>Process exited with code {exit_code}</span>")
            self.console_tabs.setCurrentWidget(self.problems_widget)
        else:
            self.output_widget.append("\nProcess finished successfully.")
        QTimer.singleShot(2000, self.run_bar_widget.hide)

    def close_tab(self, index):
        editor = self.tabs.widget(index)
        if isinstance(editor, CodeEditor) and self.unsaved_changes.get(editor.file_path, False):
            answer = QMessageBox.question(self, "Unsaved changes", f"Save changes to {os.path.basename(editor.file_path)}?", QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel)
            if answer == QMessageBox.StandardButton.Cancel:
                return
            if answer == QMessageBox.StandardButton.Save:
                self.tabs.setCurrentIndex(index)
                self.save_file()
        self.tabs.removeTab(index)

    def on_tab_changed(self, index):
        editor = self.tabs.widget(index)
        if isinstance(editor, CodeEditor):
            self.current_file_path = editor.file_path
            self.search_dialog.set_editor(editor)
            self.language_status.setText(language_for(editor.file_path).name)
            self.update_cursor_status()
            self.diagnostics_timer.start()
            folder = os.path.basename(self.current_folder_path) if self.current_folder_path else "workspace"
            self.breadcrumb_bar.setText(f"⌂  {folder}  ›  {os.path.basename(editor.file_path or 'Untitled')}")
        elif editor:
            self.current_file_path = None
            tool_name = self.tabs.tabText(index).replace("*", "")
            self.language_status.setText(tool_name)
            self.position_status.setText("Tool")
            self.breadcrumb_bar.setText(f"⌂  SAHSHA  ›  {tool_name.upper()}")

    def add_to_recent(self, file_path):
        appdata = self.get_appdata_path()
        recent_file = os.path.join(appdata, 'recent_files.json')
        recent_list = []
        if os.path.exists(recent_file):
            try:
                with open(recent_file, 'r', encoding='utf-8') as f:
                    recent_list = json.load(f)
            except:
                pass
        if file_path in recent_list:
            recent_list.remove(file_path)
        recent_list.insert(0, file_path)
        recent_list = recent_list[:10]
        try:
            with open(recent_file, 'w', encoding='utf-8') as f:
                json.dump(recent_list, f)
        except:
            pass
        self.update_recent_menu()

    def load_recent_files(self):
        self.update_recent_menu()

    def update_recent_menu(self):
        self.recent_menu.clear()
        appdata = self.get_appdata_path()
        recent_file = os.path.join(appdata, 'recent_files.json')
        if os.path.exists(recent_file):
            try:
                with open(recent_file, 'r', encoding='utf-8') as f:
                    recent_list = json.load(f)
                for path in recent_list:
                    if os.path.exists(path):
                        act = QAction(os.path.basename(path), self)
                        act.setData(path)
                        act.triggered.connect(lambda checked, p=path: self.load_file(p))
                        self.recent_menu.addAction(act)
            except Exception:
                pass

    def closeEvent(self, event):
        dirty = []
        for index in range(self.tabs.count()):
            editor = self.tabs.widget(index)
            if isinstance(editor, CodeEditor) and self.unsaved_changes.get(editor.file_path, False):
                dirty.append((index, editor))
        if dirty:
            names = ", ".join(os.path.basename(editor.file_path or "Untitled") for _, editor in dirty[:4])
            if len(dirty) > 4:
                names += f" and {len(dirty) - 4} more"
            answer = QMessageBox.question(self, "Unsaved changes", f"Save changes before closing?\n{names}", QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel)
            if answer == QMessageBox.StandardButton.Cancel:
                event.ignore()
                return
            if answer == QMessageBox.StandardButton.Save:
                for index, editor in dirty:
                    self.tabs.setCurrentIndex(index)
                    self.current_file_path = editor.file_path
                    self.save_file()
        if self.search_dialog:
            self.search_dialog.close()
        if self.process:
            self.process.kill()
            self.process.waitForFinished(1000)
        if self._diagnostics_worker and self._diagnostics_worker.isRunning():
            if not self._diagnostics_worker.wait(1500):
                self._diagnostics_worker.terminate()
                self._diagnostics_worker.wait()
        if self.extension_scan_worker and self.extension_scan_worker.isRunning():
            if not self.extension_scan_worker.wait(2500):
                self.extension_scan_worker.terminate()
                self.extension_scan_worker.wait()
        self.save_workbench_layout()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
