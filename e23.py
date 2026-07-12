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
import importlib
import inspect
from PyQt6.QtWidgets import QGridLayout
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QMenuBar, QMenu, QFileDialog, QTabWidget, QTextEdit,
                             QTreeWidget, QTreeWidgetItem, QSplitter, QDockWidget,
                             QListWidget, QListWidgetItem, QPushButton, QLabel,
                             QInputDialog, QMessageBox, QTextBrowser, QFrame, QCheckBox, QDialog, QCompleter, QAbstractItemView, QLineEdit, QSlider, QStyle, QComboBox, QFormLayout, QGroupBox, QScrollArea)
from PyQt6.QtCore import Qt, QProcess, QDir, QTimer, QSize, pyqtSignal, QRegularExpression, QStringListModel, QPoint, QUrl, QThread, QMutex, QWaitCondition
from PyQt6.QtGui import QAction, QIcon, QSyntaxHighlighter, QTextCharFormat, QColor, QFont, QPalette, QKeySequence, QTextDocument, QTextCursor, QWheelEvent, QDesktopServices, QTextBlock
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

class CodeEditor(QTextEdit):
    text_changed = pyqtSignal()
    def __init__(self, file_path=None, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        self.setFont(QFont("Consolas", 12))
        self.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        self.highlighter = None
        self.completer = None
        self.autocomplete_enabled = True
        self.apply_highlighter()
        self.setup_completer()
        self.textChanged.connect(self.text_changed.emit)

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
        elif ext == '.js':
            self.highlighter = JsHighlighter(self.document())
        else:
            self.highlighter = None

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
        elif event.key() == Qt.Key.Key_Return:
            cursor = self.textCursor()
            text = cursor.block().text()
            pos = cursor.positionInBlock()
            ext = ""
            if self.file_path:
                ext = os.path.splitext(self.file_path)[1].lower()
            
            indent = ""
            prev_text = text
            for char in prev_text:
                if char in (' ', '\t'):
                    indent += char
                else:
                    break
            
            if ext == '.py':
                if pos > 0 and text[pos-1] == ':':
                    indent += "    "
                elif pos > 0 and text[pos-1] in (')', ']', '}'):
                    pass
            elif ext in ('.js', '.css'):
                stripped_text = text[:pos].strip()
                if stripped_text and not stripped_text.endswith(';') and not stripped_text.endswith('{') and not stripped_text.endswith('}'):
                    cursor.movePosition(QTextCursor.MoveOperation.StartOfLine)
                    cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, pos)
                    cursor.insertText(';')
                    cursor = self.textCursor()
                    cursor.movePosition(QTextCursor.MoveOperation.EndOfLine)
                
                if pos > 0 and text[pos-1] in ('{', '('):
                    indent += "    "
            
            cursor = self.textCursor()
            cursor.insertText("\n" + indent)
            
            if ext in ('.js', '.css') and pos > 0 and text[pos-1] in ('{', '('):
                open_char = text[pos-1]
                close_char = '}' if open_char == '{' else ')'
                cursor.insertText("\n" + indent[:-4] + close_char)
                cursor.movePosition(QTextCursor.MoveOperation.Up)
                cursor.movePosition(QTextCursor.MoveOperation.EndOfLine)
        else:
            super().keyPressEvent(event)
            if self.autocomplete_enabled and self.completer:
                try:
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
                    prefix = self.text_under_cursor()
                    if len(prefix) >= 1:
                        self.completer.setCompletionPrefix(prefix)
                        popup = self.completer.popup()
                        popup.setCurrentIndex(self.completer.completionModel().index(0, 0))
                        cr = self.cursorRect()
                        cr.setWidth(popup.sizeHintForColumn(0) + popup.verticalScrollBar().sizeHint().width())
                        self.completer.complete(cr)
                    else:
                        self.completer.popup().hide()
                except Exception:
                    pass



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

    def change_repeat_mode(self, index):
        self.repeat_mode = index

    def load_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Music Folder")
        if folder:
            self.playlist = []
            for f in os.listdir(folder):
                if f.lower().endswith(('.mp3', '.wav')):
                    self.playlist.append(os.path.join(folder, f))
            self.playlist.sort()
            self.current_index = 0
            if self.playlist:
                self.load_track(0)
                self.current_track_label.setText(os.path.basename(self.playlist[0]))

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

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sahsha IDLE")
        self.resize(1200, 800)
        self.theme_manager = ThemeManager()
        self.is_dark_mode = True
        self.auto_save_enabled = False
        self.auto_backup_enabled = False
        self.current_file_path = None
        self.current_folder_path = None
        self.file_content_cache = {}
        self.unsaved_changes = {}
        self.process = None
        self.plugin_manager = PluginManager(self)
        self.plugin_manager.load_plugins()
        self.dock_widgets = {}
        self.terminal_process = None
        self.init_ui()
        self.apply_theme(True)
        self.setup_shortcuts()
        self.load_recent_files()
        self.search_dialog = SearchDialog(self)
        self.search_dialog.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.dock_widgets = {}
    def refresh_installed_plugins(self):
        self.installed_ext_list.clear()
        
        self.plugin_manager.load_plugins()
        
        for name, module in self.plugin_manager.loaded_plugins.items():
            version = getattr(module, 'version', 'Unknown')
            item_text = f"{name} (v{version})"
            self.installed_ext_list.addItem(item_text)
            
        self.debug_widget.append("Plugin list refreshed.")
    def open_plugin_store(self):
        dialog = PluginStoreDialog(self, self.plugin_manager)
        dialog.exec()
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
        backup_menu = menubar.addMenu("Backup")
        self.auto_backup_act = QAction("Auto Backup", self, checkable=True)
        self.auto_backup_act.triggered.connect(self.toggle_auto_backup)
        backup_menu.addAction(self.auto_backup_act)
        new_backup_act = QAction("New Backup", self)
        new_backup_act.triggered.connect(self.create_manual_backup)
        backup_menu.addAction(new_backup_act)
        backup_list_act = QAction("Backup List", self)
        backup_list_act.triggered.connect(self.show_backup_list)
        backup_menu.addAction(backup_list_act)
        mirrors_menu = menubar.addMenu("Mirrors")
        mirror_list_act = QAction("Mirror List", self)
        mirror_list_act.triggered.connect(self.show_mirror_list)
        mirrors_menu.addAction(mirror_list_act)
        view_menu = menubar.addMenu("View")
        theme_act = QAction("Toggle Theme", self)
        theme_act.triggered.connect(self.toggle_theme)
        view_menu.addAction(theme_act)
        view_menu.addSeparator()
        extensions_menu = menubar.addMenu("Extensions")
        store_act = QAction("Extension Store", self)
        store_act.triggered.connect(self.open_plugin_store)
        extensions_menu.addAction(store_act)
        extensions_menu.addSeparator()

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
        self.splitter = QSplitter(Qt.Orientation.Vertical)
        self.main_layout.addWidget(self.splitter)
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.on_tab_changed)
        self.splitter.addWidget(self.tabs)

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
        self.explorer_tree.itemDoubleClicked.connect(self.on_explorer_double_click)
        explorer_layout.addWidget(self.explorer_tree)
        self.explorer_dock.setWidget(explorer_container)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.explorer_dock)
        self.dock_widgets["Explorer"] = self.explorer_dock
        self.run_debug_dock = QDockWidget("Run And Debug", self)
        self.run_debug_dock.setAllowedAreas(Qt.DockWidgetArea.AllDockWidgetAreas)
        run_widget = QWidget()
        run_layout = QVBoxLayout(run_widget)
        self.run_btn = QPushButton("Run (F5)")
        self.run_btn.clicked.connect(self.run_code)
        run_layout.addWidget(self.run_btn)
        self.run_debug_dock.setWidget(run_widget)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.run_debug_dock)
        self.dock_widgets["Run And Debug"] = self.run_debug_dock
        self.extensions_dock = QDockWidget("Extensions", self)
        self.extensions_dock.setAllowedAreas(Qt.DockWidgetArea.AllDockWidgetAreas)
        ext_container = QWidget()
        ext_layout = QVBoxLayout(ext_container)
        ext_layout.setContentsMargins(0, 0, 0, 0)
        
        self.installed_ext_list = QListWidget()
        ext_layout.addWidget(self.installed_ext_list)
        
        btn_layout = QHBoxLayout()
        
        self.refresh_ext_btn = QPushButton("Refresh List")
        self.refresh_ext_btn.clicked.connect(self.refresh_installed_plugins)
        btn_layout.addWidget(self.refresh_ext_btn)
        
        add_ext_btn = QPushButton("Extension Store")
        add_ext_btn.clicked.connect(self.open_plugin_store)
        btn_layout.addWidget(add_ext_btn)
        
        ext_layout.addLayout(btn_layout)
        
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
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.music_dock)
        self.dock_widgets["Music Player"] = self.music_dock
        self.ai_dock = QDockWidget("AI Assistant", self)
        self.ai_dock.setAllowedAreas(Qt.DockWidgetArea.AllDockWidgetAreas)
        self.ai_widget = AIDockWidget(self)
        self.ai_dock.setWidget(self.ai_widget)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.ai_dock)
        self.dock_widgets["AI Assistant"] = self.ai_dock

        
    def setup_shortcuts(self):
        self.run_shortcut = QAction(self)
        self.run_shortcut.setShortcut(QKeySequence("F5"))
        self.run_shortcut.triggered.connect(self.run_code)
        self.addAction(self.run_shortcut)
        self.run_shortcut_ctrl = QAction(self)
        self.run_shortcut_ctrl.setShortcut(QKeySequence("Ctrl+R"))
        self.run_shortcut_ctrl.triggered.connect(self.run_code)
        self.addAction(self.run_shortcut_ctrl)

    def apply_theme(self, is_dark):
        self.is_dark_mode = is_dark
        self.theme_manager.apply_theme(QApplication.instance(), is_dark)
        style = """
            QMainWindow { background-color: #2b2b2b; color: #ffffff; }
            QTabWidget::pane { border: 1px solid #444; }
            QTabBar::tab { background: #333; color: #fff; padding: 5px; }
            QTabBar::tab:selected { background: #007acc; }
            QDockWidget { color: #fff; }
            QTreeWidget, QListWidget { background-color: #1e1e1e; color: #ddd; border: none; }
            QMenuBar { background-color: #2b2b2b; color: white; }
            QMenuBar::item:selected { background-color: #007acc; }
            QMenu { background-color: #2b2b2b; color: white; }
            QMenu::item:selected { background-color: #007acc; }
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

    def on_text_changed(self, editor):
        if editor.file_path:
            self.unsaved_changes[editor.file_path] = True
            self.update_tab_title(editor)
            if self.auto_save_enabled:
                self.save_file()
            self.scan_for_imports(editor)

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
        file_path, _ = QFileDialog.getSaveFileName(self, "Create New File", "", "Python Files (*.py);;HTML Files (*.html);;CSS Files (*.css);;JavaScript Files (*.js);;All Files (*)")
        if file_path:
            try:
                open(file_path, 'w').close()
                editor = CodeEditor(file_path)
                index = self.tabs.addTab(editor, os.path.basename(file_path))
                self.tabs.setCurrentIndex(index)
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

    def populate_tree(self, path, parent):
        try:
            for item in os.listdir(path):
                full_path = os.path.join(path, item)
                tree_item = QTreeWidgetItem(parent, [item])
                tree_item.setData(0, Qt.ItemDataRole.UserRole, full_path)
                if os.path.isdir(full_path):
                    self.populate_tree(full_path, tree_item)
        except Exception as e:
            pass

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
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            editor = CodeEditor(file_path)
            editor.setText(content)
            index = self.tabs.addTab(editor, os.path.basename(file_path))
            self.tabs.setCurrentIndex(index)
            self.current_file_path = file_path
            self.file_content_cache[file_path] = content
            self.unsaved_changes[file_path] = False
            editor.text_changed.connect(lambda: self.on_text_changed(editor))
            self.refresh_explorer()
            self.add_to_recent(file_path)
            self.scan_for_imports(editor)
        except Exception as e:
            self.debug_widget.append(f"Error opening file: {e}")

    def on_explorer_double_click(self, item, column):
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
        if not self.current_file_path:
            self.save_file_as()
            return
        editor = self.tabs.currentWidget()
        if editor:
            try:
                content = editor.toPlainText()
                with open(self.current_file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                self.debug_widget.append(f"Saved: {self.current_file_path}")
                self.unsaved_changes[self.current_file_path] = False
                self.update_tab_title(editor)
                if self.auto_backup_enabled:
                    self.create_backup(content)
                self.file_content_cache[self.current_file_path] = content
            except Exception as e:
                self.debug_widget.append(f"Error saving file: {e}")

    def save_file_as(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Save As")
        if file_path:
            self.current_file_path = file_path
            self.tabs.setTabText(self.tabs.currentIndex(), os.path.basename(file_path))
            editor = self.tabs.currentWidget()
            if editor:
                editor.file_path = file_path
                editor.apply_highlighter()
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

    def get_backup_dir(self):
        if not self.current_file_path:
            return None
        base_dir = os.path.dirname(self.current_file_path)
        backup_root = os.path.join(base_dir, "backups")
        if self.current_folder_path:
            project_name = os.path.basename(self.current_folder_path)
        else:
            project_name = os.path.splitext(os.path.basename(self.current_file_path))[0]
        backup_dir = os.path.join(backup_root, project_name)
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)
        return backup_dir

    def create_backup(self, content=None):
        if not self.current_file_path:
            return
        if content is None:
            editor = self.tabs.currentWidget()
            if editor:
                content = editor.toPlainText()
            else:
                return
        backup_dir = self.get_backup_dir()
        if backup_dir:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"backup_{timestamp}.txt"
            backup_path = os.path.join(backup_dir, filename)
            try:
                with open(backup_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                self.debug_widget.append(f"Backup created: {backup_path}")
            except Exception as e:
                self.debug_widget.append(f"Backup failed: {e}")

    def create_manual_backup(self):
        self.create_backup()

    def show_backup_list(self):
        backup_dir = self.get_backup_dir()
        if not backup_dir or not os.path.exists(backup_dir):
            QMessageBox.information(self, "Backup", "No backups found.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Backup List")
        dialog.resize(800, 600)
        layout = QVBoxLayout(dialog)
        list_widget = QListWidget()
        try:
            backups = sorted(os.listdir(backup_dir), reverse=True)
            for b in backups:
                list_widget.addItem(b)
        except Exception:
            pass
        diff_viewer = DiffViewer()
        def show_selected_diff():
            selected = list_widget.currentItem()
            if selected:
                backup_path = os.path.join(backup_dir, selected.text())
                try:
                    with open(backup_path, 'r', encoding='utf-8') as f:
                        backup_content = f.read()
                    current_content = self.file_content_cache.get(self.current_file_path, "")
                    diff_viewer.show_diff(backup_content, current_content)
                except Exception as e:
                    diff_viewer.setText(f"Error reading backup: {e}")
        list_widget.itemClicked.connect(show_selected_diff)
        layout.addWidget(list_widget)
        layout.addWidget(QLabel("Diff View (Green: Added, Red: Removed, Blue: Header)"))
        layout.addWidget(diff_viewer)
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

    def run_code(self):
        editor = self.tabs.currentWidget()
        if not editor:
            return
        code = editor.toPlainText()
        ext = ""
        if self.current_file_path:
            ext = os.path.splitext(self.current_file_path)[1].lower()
        self.output_widget.clear()
        self.problems_widget.clear()
        self.output_widget.append("Running...")
        self.console_tabs.setCurrentWidget(self.output_widget)
        if ext == '.py':
            self.run_python(code)
        elif ext in ['.html', '.css', '.js']:
            self.run_web(code, ext)
        else:
            self.output_widget.append("File type not supported for direct execution.")

    def run_python(self, code):
        self.run_bar_widget.show()
        self.run_status_label.setText("Running...")
        if self.process:
            self.process.kill()
            self.process = None
        self.process = QProcess(self)
        self.process.readyReadStandardOutput.connect(lambda: self.output_widget.append(str(self.process.readAllStandardOutput(), encoding='utf-8')))
        self.process.readyReadStandardError.connect(lambda: self.problems_widget.append(str(self.process.readAllStandardError(), encoding='utf-8')))
        self.process.finished.connect(self.on_process_finished)
        temp_file = "temp_run.py"
        with open(temp_file, 'w', encoding='utf-8') as f:
            f.write(code)
        self.process.start("python", [temp_file])

    def run_web(self, code, ext):
        temp_file = f"temp_run{ext}"
        with open(temp_file, 'w', encoding='utf-8') as f:
            f.write(code)
        import webbrowser
        file_url = f"file:///{os.path.abspath(temp_file)}"
        webbrowser.open(file_url)
        self.output_widget.append(f"Opened {ext} file in browser.")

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
        self.run_status_label.setText("Finished")
        if exit_code != 0:
            self.problems_widget.append(f"<span style='color: #ff5555;'>Process exited with code {exit_code}</span>")
        QTimer.singleShot(2000, self.run_bar_widget.hide)

    def close_tab(self, index):
        self.tabs.removeTab(index)

    def on_tab_changed(self, index):
        editor = self.tabs.widget(index)
        if editor:
            self.current_file_path = editor.file_path
            self.search_dialog.set_editor(editor)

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
        if self.search_dialog:
            self.search_dialog.close()
        if self.process:
            self.process.kill()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
