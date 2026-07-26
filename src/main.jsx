import React, { useEffect, useMemo, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import Editor, { loader } from '@monaco-editor/react'
import * as monaco from 'monaco-editor'
import EditorWorker from 'monaco-editor/esm/vs/editor/editor.worker?worker'
import JsonWorker from 'monaco-editor/esm/vs/language/json/json.worker?worker'
import CssWorker from 'monaco-editor/esm/vs/language/css/css.worker?worker'
import HtmlWorker from 'monaco-editor/esm/vs/language/html/html.worker?worker'
import TsWorker from 'monaco-editor/esm/vs/language/typescript/ts.worker?worker'
import {
  Files, Search, GitBranch, Bug, Blocks, RadioTower, Settings, Play, X, Minus,
  Square, PanelBottom, PanelRight, ChevronRight, ChevronDown, Folder, FolderOpen, FileCode2,
  RefreshCw, MoreHorizontal, Check, Braces, TerminalSquare, ExternalLink
} from 'lucide-react'
import './workbench.css'

self.MonacoEnvironment = {
  getWorker(_moduleId, label) {
    if (label === 'json') return new JsonWorker()
    if (['css', 'scss', 'less'].includes(label)) return new CssWorker()
    if (['html', 'handlebars', 'razor'].includes(label)) return new HtmlWorker()
    if (['typescript', 'javascript'].includes(label)) return new TsWorker()
    return new EditorWorker()
  }
}
loader.config({ monaco })

const mirrors = [
  ['ITO', 'Python · npm · Yarn · Linux', 'https://repo-portal.ito.gov.ir/repo'],
  ['Jamko', 'Maven · Gradle · NuGet · Composer · pip', 'https://jamko.ir'],
  ['Runflare', 'PyPI · npm · Go · Maven · Docker', 'https://runflare.com/mirrors/'],
  ['Liara', 'PyPI · npm · Go · GitHub · Docker', 'https://liara.ir/mirrors'],
  ['CHRepo', 'npm · PyPI · NuGet · Maven · Docker', 'https://npm.chrepo.ir/'],
  ['Kargadan', 'NuGet · PyPI · Docker · Maven · Go', 'https://mirror.kargadan.ir/'],
  ['Hyperclouds', 'Cargo · Go · PyPI · Docker · RubyGems', 'https://mirrors.hyperclouds.ir/'],
  ['PardisCo', 'PyPI · npm · Go · NuGet · Docker', 'https://mirrors.pardisco.co'],
  ['Chabokan', 'npm · Python · PHP · Docker · NuGet', 'https://iran.chabokan.net/'],
  ['ArvanCloud', 'Ubuntu · Debian · Alpine · Arch · CentOS', 'https://mirror.arvancloud.ir'],
  ['IUT', 'Debian · Ubuntu · Arch · Rocky · Fedora', 'https://repo.iut.ac.ir'],
  ['MobinHost', 'Docker', 'https://docker.mobinhost.com']
]

const languageByExtension = {
  py: 'python', pyw: 'python', js: 'javascript', jsx: 'javascript', mjs: 'javascript', cjs: 'javascript',
  ts: 'typescript', tsx: 'typescript', json: 'json', jsonc: 'json', html: 'html', htm: 'html', css: 'css',
  scss: 'scss', sass: 'scss', less: 'less', md: 'markdown', markdown: 'markdown', cpp: 'cpp', cc: 'cpp',
  cxx: 'cpp', hpp: 'cpp', c: 'c', h: 'c', cs: 'csharp', java: 'java', go: 'go', rs: 'rust', php: 'php',
  rb: 'ruby', sql: 'sql', xml: 'xml', svg: 'xml', yaml: 'yaml', yml: 'yaml', vue: 'html', svelte: 'html',
  lua: 'lua', swift: 'swift', kt: 'kotlin', kts: 'kotlin', dart: 'dart', r: 'r', pl: 'perl', sh: 'shell',
  bash: 'shell', zsh: 'shell', ps1: 'powershell', dockerfile: 'dockerfile', toml: 'ini', ini: 'ini',
  graphql: 'graphql', gql: 'graphql', proto: 'protobuf', sol: 'solidity', ex: 'elixir', exs: 'elixir',
  fs: 'fsharp', fsx: 'fsharp', vb: 'vb', asm: 'asm', tex: 'latex', bat: 'bat'
}
const language = file => {
  const base = file?.split(/[\\/]/).pop()?.toLowerCase() || ''
  if (base === 'dockerfile') return 'dockerfile'
  return languageByExtension[base.split('.').pop()] || 'plaintext'
}
const nameOf = file => file?.split(/[\\/]/).pop() || 'Untitled'

const keywordSets = {
  python: 'and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield True False None print len range enumerate zip map filter list dict set tuple str int float bool open super self cls __init__ pathlib json os sys asyncio dataclass typing pytest'.split(' '),
  javascript: 'async await break case catch class const continue debugger default delete do else export extends false finally for from function get if import in instanceof let new null of return set static super switch this throw true try typeof undefined var void while with yield console document window Promise Array Object String Number Boolean Map Set'.split(' '),
  typescript: 'abstract any as asserts async await boolean break case catch class const constructor continue declare default delete do else enum export extends false finally for from function get if implements import in infer instanceof interface keyof let namespace never new null number object of private protected public readonly return set static string super switch symbol this throw true try type typeof undefined unique unknown var void while yield Promise Array Record Partial Pick Omit'.split(' '),
  cpp: 'alignas auto bool break case catch char class const constexpr continue default delete do double else enum explicit export extern false float for friend if inline int long namespace new noexcept nullptr operator private protected public return short signed sizeof static struct switch template this throw true try typedef typename union unsigned using virtual void volatile while std string vector map unordered_map set unique_ptr shared_ptr cout cin endl'.split(' '),
  c: 'auto break case char const continue default do double else enum extern float for goto if int long register return short signed sizeof static struct switch typedef union unsigned void volatile while printf scanf malloc calloc realloc free FILE'.split(' '),
  java: 'abstract assert boolean break byte case catch char class const continue default do double else enum extends final finally float for if implements import instanceof int interface long native new package private protected public return short static strictfp super switch synchronized this throw throws transient try void volatile while true false null String System ArrayList HashMap Optional Stream'.split(' '),
  go: 'break default func interface select case defer go map struct chan else goto package switch const fallthrough if range type continue for import return var true false nil make append len cap error'.split(' '),
  rust: 'as async await break const continue crate dyn else enum extern false fn for if impl in let loop match mod move mut pub ref return self Self static struct super trait true type unsafe use where while String Vec Option Result Some None Ok Err'.split(' '),
  php: 'abstract and array as break callable case catch class clone const continue declare default die do echo else elseif empty extends final finally fn for foreach function global if implements include instanceof interface isset match namespace new null or print private protected public require return static switch throw trait try unset use while yield'.split(' '),
  ruby: 'alias and begin break case class def defined do else elsif end ensure false for if in module next nil not or redo rescue retry return self super then true undef unless until when while yield require attr_reader attr_writer'.split(' '),
  csharp: 'abstract as base bool break byte case catch char checked class const continue decimal default delegate do double else enum event explicit extern false finally fixed float for foreach if implicit in int interface internal is lock long namespace new null object operator out override params private protected public readonly ref return sealed short static string struct switch this throw true try typeof uint ulong unchecked unsafe ushort using virtual void volatile while async await Task List Dictionary'.split(' '),
  sql: 'SELECT FROM WHERE INSERT UPDATE DELETE CREATE TABLE DROP ALTER JOIN INNER LEFT RIGHT FULL ON GROUP BY ORDER HAVING LIMIT OFFSET DISTINCT AS AND OR NOT NULL VALUES INTO SET INDEX VIEW PRIMARY KEY FOREIGN KEY UNION WITH CASE WHEN THEN ELSE END'.split(' '),
  html: 'html head body title meta link script style main header footer nav section article aside div span button input form label table thead tbody tr th td canvas template'.split(' '),
  css: 'display position color background margin padding border width height min max flex grid gap align justify font transform transition animation overflow opacity z-index content'.split(' '),
  shell: 'if then else elif fi for while do done case esac function in export local readonly echo printf read source return exit'.split(' '),
  powershell: 'function param begin process end if elseif else switch foreach for while do try catch finally throw return break continue class enum filter workflow Write-Output Write-Host Get-ChildItem Set-Location'.split(' '),
  kotlin: 'as break class continue do else false for fun if in interface is null object package return super this throw true try typealias typeof val var when while data sealed suspend'.split(' '),
  dart: 'abstract as assert async await break case catch class const continue covariant default deferred do dynamic else enum export extends extension external factory false final finally for function get hide if implements import in interface is late library mixin new null on operator part rethrow return set show static super switch sync this throw true try typedef var void while with yield'.split(' '),
  lua: 'and break do else elseif end false for function goto if in local nil not or repeat return then true until while require pairs ipairs print'.split(' ')
}

const snippets = {
  python: [['def', 'def ${1:name}(${2:args}):\n    ${0:pass}'], ['class', 'class ${1:Name}:\n    def __init__(self):\n        ${0:pass}'], ['main', 'if __name__ == "__main__":\n    ${0:main()}'], ['try', 'try:\n    ${1:pass}\nexcept ${2:Exception} as exc:\n    ${0:raise}']],
  javascript: [['function', 'function ${1:name}(${2:args}) {\n\t${0}\n}'], ['arrow', 'const ${1:name} = (${2:args}) => {\n\t${0}\n}'], ['try', 'try {\n\t${1}\n} catch (error) {\n\t${0:console.error(error)}\n}']],
  typescript: [['interface', 'interface ${1:Name} {\n\t${0}\n}'], ['function', 'function ${1:name}(${2:args}): ${3:void} {\n\t${0}\n}']],
  cpp: [['main', '#include <iostream>\n\nint main() {\n    ${0}\n    return 0;\n}'], ['for', 'for (${1:int i = 0}; ${2:i < count}; ${3:++i}) {\n    ${0}\n}']],
  c: [['main', '#include <stdio.h>\n\nint main(void) {\n    ${0}\n    return 0;\n}']],
  java: [['class', 'public class ${1:Name} {\n    public static void main(String[] args) {\n        ${0}\n    }\n}']],
  go: [['main', 'package main\n\nimport "fmt"\n\nfunc main() {\n\t${0}\n}'], ['func', 'func ${1:name}(${2}) ${3} {\n\t${0}\n}']],
  rust: [['main', 'fn main() {\n    ${0}\n}'], ['match', 'match ${1:value} {\n    ${2:pattern} => ${0},\n}']],
  csharp: [['class', 'public class ${1:Name}\n{\n    ${0}\n}'], ['main', 'public static void Main(string[] args)\n{\n    ${0}\n}']],
  html: [['html', '<!doctype html>\n<html lang="en">\n<head>\n  <meta charset="UTF-8">\n  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n  <title>${1:Document}</title>\n</head>\n<body>\n  ${0}\n</body>\n</html>']]
}

let completionIndex = { shared: [], byLanguage: {}, libraries: [] }
let extensionSnippetIndex = {}
let monacoConfigured = false
const modelSymbolCache = new WeakMap()
function updateCompletionIndex(index) { completionIndex = index || { shared: [], byLanguage: {}, libraries: [] } }
function updateExtensionContributions(items) {
  const next = {}
  items.filter(item => item.enabled).forEach(item => (item.snippets || []).forEach(snippet => {
    if (!next[snippet.language]) next[snippet.language] = []
    next[snippet.language].push(snippet)
  }))
  extensionSnippetIndex = next
}

const defaultSettings = {
  colorTheme: 'midnight', accent: '#2f81f7', density: 'default', commandCenter: true,
  fontFamily: "Cascadia Code, JetBrains Mono, Fira Code, Consolas, monospace", fontSize: 14, lineHeight: 23,
  fontLigatures: true, tabSize: 4, insertSpaces: true, minimap: true, wordWrap: 'off', stickyScroll: true,
  bracketPairs: true, smoothScrolling: true, renderWhitespace: 'selection', cursorStyle: 'line', cursorBlinking: 'smooth',
  formatOnPaste: true, formatOnType: true, formatOnSave: false, autoSave: 'off', autoSaveDelay: 1000,
  quickSuggestions: true, folding: true, linkedEditing: true,
  terminalFontSize: 13, accessibilitySupport: 'auto', reducedMotion: false
}

const settingDefinitions = [
  ['Workbench', 'colorTheme', 'Color Theme', 'Controls the complete workbench color palette.', 'select', [['midnight', 'Sahsha Midnight'], ['darker', 'Abyss Black'], ['contrast', 'High Contrast']]],
  ['Workbench', 'accent', 'Accent Color', 'Used for focus, active tabs and status indicators.', 'color'],
  ['Workbench', 'density', 'UI Density', 'Changes spacing across tabs, sidebars and controls.', 'select', [['compact', 'Compact'], ['default', 'Default'], ['comfortable', 'Comfortable']]],
  ['Workbench', 'commandCenter', 'Command Center', 'Show the command center in the title bar.', 'boolean'],
  ['Editor', 'fontFamily', 'Font Family', 'Controls the editor font family list.', 'text'],
  ['Editor', 'fontSize', 'Font Size', 'Controls the editor font size in pixels.', 'number', [10, 32]],
  ['Editor', 'lineHeight', 'Line Height', 'Controls the editor line height in pixels.', 'number', [16, 44]],
  ['Editor', 'fontLigatures', 'Font Ligatures', 'Enables programming font ligatures.', 'boolean'],
  ['Editor', 'minimap', 'Minimap', 'Show the source overview on the editor edge.', 'boolean'],
  ['Editor', 'wordWrap', 'Word Wrap', 'Controls how long lines wrap.', 'select', [['off', 'Off'], ['on', 'On'], ['wordWrapColumn', 'At Column'], ['bounded', 'Bounded']]],
  ['Editor', 'stickyScroll', 'Sticky Scroll', 'Pins scope headers while scrolling.', 'boolean'],
  ['Editor', 'bracketPairs', 'Bracket Pair Colorization', 'Colorizes matching bracket pairs and guides.', 'boolean'],
  ['Editor', 'smoothScrolling', 'Smooth Scrolling', 'Animates editor scrolling.', 'boolean'],
  ['Editor', 'renderWhitespace', 'Render Whitespace', 'Controls visible whitespace characters.', 'select', [['none', 'None'], ['selection', 'Selection'], ['boundary', 'Boundary'], ['all', 'All']]],
  ['Editor', 'cursorStyle', 'Cursor Style', 'Controls the editor caret shape.', 'select', [['line', 'Line'], ['block', 'Block'], ['underline', 'Underline'], ['line-thin', 'Thin Line'], ['block-outline', 'Block Outline']]],
  ['Editor', 'cursorBlinking', 'Cursor Blinking', 'Controls the caret animation.', 'select', [['blink', 'Blink'], ['smooth', 'Smooth'], ['phase', 'Phase'], ['expand', 'Expand'], ['solid', 'Solid']]],
  ['Editor', 'quickSuggestions', 'Quick Suggestions', 'Show suggestions while typing.', 'boolean'],
  ['Editor', 'folding', 'Code Folding', 'Enable folding controls in the gutter.', 'boolean'],
  ['Editor', 'linkedEditing', 'Linked Editing', 'Edit linked tags and symbols together.', 'boolean'],
  ['Files', 'tabSize', 'Tab Size', 'Number of spaces represented by a tab.', 'number', [1, 12]],
  ['Files', 'insertSpaces', 'Insert Spaces', 'Use spaces when pressing Tab.', 'boolean'],
  ['Files', 'formatOnPaste', 'Format On Paste', 'Format supported content after paste.', 'boolean'],
  ['Files', 'formatOnType', 'Format On Type', 'Format the current line while typing.', 'boolean'],
  ['Files', 'formatOnSave', 'Format On Save', 'Run the registered formatter before saving.', 'boolean'],
  ['Files', 'autoSave', 'Auto Save', 'Controls automatic file saving.', 'select', [['off', 'Off'], ['afterDelay', 'After Delay'], ['onFocusChange', 'On Focus Change']]],
  ['Files', 'autoSaveDelay', 'Auto Save Delay', 'Delay in milliseconds before auto save.', 'number', [200, 10000]],
  ['Terminal', 'terminalFontSize', 'Terminal Font Size', 'Controls integrated terminal text size.', 'number', [10, 28]],
  ['Accessibility', 'accessibilitySupport', 'Accessibility Support', 'Optimizes the editor for screen readers.', 'select', [['auto', 'Auto'], ['on', 'On'], ['off', 'Off']]],
  ['Accessibility', 'reducedMotion', 'Reduced Motion', 'Disables non-essential UI animations.', 'boolean']
]

function loadSettings() {
  try { return { ...defaultSettings, ...JSON.parse(localStorage.getItem('sahsha.settings') || '{}') } } catch { return defaultSettings }
}

const defaultLayout = { primaryDock: 'left', secondaryDock: 'right', panelDock: 'bottom', sideWidth: 268, rightWidth: 320, panelHeight: 210 }
function loadLayout() {
  try {
    const saved = { ...defaultLayout, ...JSON.parse(localStorage.getItem('sahsha.layout') || '{}') }
    return {
      primaryDock: ['left', 'right'].includes(saved.primaryDock) ? saved.primaryDock : 'left',
      secondaryDock: ['left', 'right'].includes(saved.secondaryDock) ? saved.secondaryDock : 'right',
      panelDock: ['top', 'bottom'].includes(saved.panelDock) ? saved.panelDock : 'bottom',
      sideWidth: Math.max(190, Math.min(700, Number(saved.sideWidth) || 268)),
      rightWidth: Math.max(220, Math.min(700, Number(saved.rightWidth) || 320)),
      panelHeight: Math.max(110, Math.min(700, Number(saved.panelHeight) || 210))
    }
  } catch { return defaultLayout }
}

function configureMonaco(m) {
  if (monacoConfigured) return
  monacoConfigured = true
  m.languages.typescript.typescriptDefaults.setCompilerOptions({
    allowNonTsExtensions: true,
    allowJs: true,
    checkJs: true,
    jsx: m.languages.typescript.JsxEmit.ReactJSX,
    moduleResolution: m.languages.typescript.ModuleResolutionKind.NodeJs,
    target: m.languages.typescript.ScriptTarget.ES2022,
    module: m.languages.typescript.ModuleKind.ESNext
  })
  m.languages.typescript.javascriptDefaults.setCompilerOptions({ allowJs: true, checkJs: true, target: m.languages.typescript.ScriptTarget.ES2022 })

  const symbolsForModel = model => {
    let cached = modelSymbolCache.get(model)
    const rebuild = () => {
      const counts = new Map()
      for (const match of model.getValue().matchAll(/[A-Za-z_$][\w$]{2,}/g)) counts.set(match[0], (counts.get(match[0]) || 0) + 1)
      const declared = new Map()
      const pattern = /\b(class|interface|type|enum|def|function|func|fn|const|let|var|struct|trait|module|namespace)\s+([A-Za-z_$][\w$]*)/g
      for (const match of model.getValue().matchAll(pattern)) declared.set(match[2], match[1])
      cached.symbols = [...counts].map(([label, frequency]) => ({ label, frequency, declaration: declared.get(label) }))
        .sort((a, b) => Number(Boolean(b.declaration)) - Number(Boolean(a.declaration)) || b.frequency - a.frequency || a.label.localeCompare(b.label))
        .slice(0, 1400)
    }
    if (!cached) {
      cached = { symbols: [], timer: null, dispose: null }
      modelSymbolCache.set(model, cached)
      rebuild()
      cached.dispose = model.onDidChangeContent(() => {
        clearTimeout(cached.timer)
        cached.timer = setTimeout(rebuild, 90)
      })
      model.onWillDispose(() => { clearTimeout(cached.timer); cached.dispose?.(); modelSymbolCache.delete(model) })
    }
    return cached.symbols
  }
  const matchRank = (label, prefix) => {
    if (!prefix) return 3
    const value = label.toLowerCase()
    const needle = prefix.toLowerCase()
    if (value === needle) return 0
    if (value.startsWith(needle)) return 1
    if (value.includes(needle)) return 2
    let index = 0
    for (const char of value) if (char === needle[index]) index += 1
    return index === needle.length ? 3 : 4
  }
  const supported = new Set([...Object.values(languageByExtension), ...Object.keys(keywordSets), 'plaintext'])
  supported.forEach(lang => {
    m.languages.registerCompletionItemProvider(lang, {
      triggerCharacters: ['.', ':', '>', '/', '"', "'", '@', '#'],
      provideCompletionItems(model, position) {
        const word = model.getWordUntilPosition(position)
        const prefix = word.word || ''
        const range = new m.Range(position.lineNumber, word.startColumn, position.lineNumber, word.endColumn)
        const projectWords = completionIndex.byLanguage?.[lang] || []
        const items = new Map()
        const add = (label, kind, sourceRank, detail, frequency = 0) => {
          if (!label || items.has(label)) return
          const rank = matchRank(label, prefix)
          if (prefix.length > 1 && rank === 4) return
          const frequencyRank = String(Math.max(0, 9999 - frequency)).padStart(4, '0')
          items.set(label, { label, insertText: label, kind, sortText: `${rank}-${sourceRank}-${frequencyRank}-${label.toLowerCase()}`, filterText: label, detail, range, preselect: rank === 0 })
        }
        symbolsForModel(model).forEach(symbol => add(symbol.label, symbol.declaration === 'class' ? m.languages.CompletionItemKind.Class : ['function', 'def', 'func', 'fn'].includes(symbol.declaration) ? m.languages.CompletionItemKind.Function : m.languages.CompletionItemKind.Variable, '0', symbol.declaration ? `Local ${symbol.declaration}` : 'Current file symbol', symbol.frequency))
        ;(snippets[lang] || []).forEach(([label, insertText]) => items.set(`snippet:${label}`, {
          label, insertText, range, detail: `${lang} built-in snippet`, sortText: `${matchRank(label, prefix)}-1-0000-${label}`,
          kind: m.languages.CompletionItemKind.Snippet,
          insertTextRules: m.languages.CompletionItemInsertTextRule.InsertAsSnippet
        }))
        ;(extensionSnippetIndex[lang] || []).forEach(snippet => items.set(`extension:${snippet.prefix}:${snippet.label}`, {
          label: snippet.prefix, insertText: snippet.body, range, detail: `${snippet.description} · installed extension snippet`, sortText: `${matchRank(snippet.prefix, prefix)}-1-0000-${snippet.prefix}`,
          kind: m.languages.CompletionItemKind.Snippet,
          insertTextRules: m.languages.CompletionItemInsertTextRule.InsertAsSnippet
        }))
        ;(keywordSets[lang] || []).forEach(x => add(x, m.languages.CompletionItemKind.Keyword, '2', `${lang} keyword`))
        projectWords.forEach(x => add(x, m.languages.CompletionItemKind.Reference, '3', 'Workspace language symbol · offline index'))
        ;(completionIndex.shared || []).forEach(x => add(x, m.languages.CompletionItemKind.Reference, '4', 'Workspace declaration · offline index'))
        ;(completionIndex.libraries || []).forEach(x => add(x, m.languages.CompletionItemKind.Module, '5', 'Local project dependency · offline index'))
        return { suggestions: [...items.values()].sort((a, b) => a.sortText.localeCompare(b.sortText)).slice(0, 1800) }
      }
    })
  })
}

function fileTone(path) {
  const lang = language(path)
  if (lang === 'python') return 'python'
  if (['javascript', 'typescript'].includes(lang)) return 'js'
  if (['html', 'xml'].includes(lang)) return 'html'
  if (['css', 'scss', 'less'].includes(lang)) return 'css'
  if (['cpp', 'c', 'csharp'].includes(lang)) return 'native'
  return 'default'
}

function TreeNode({ node, openFile, active, childrenLoaded }) {
  const [expanded, setExpanded] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const toggle = async () => {
    const next = !expanded
    setExpanded(next)
    if (!next || Array.isArray(node.children) || loading) return
    setLoading(true)
    setError('')
    try {
      const children = await window.sahsha.tree(node.path)
      childrenLoaded(node.path, children)
    } catch (failure) { setError(failure.message || 'Could not read folder') }
    finally { setLoading(false) }
  }
  if (node.directory) return <div>
    <button className="tree-row" onClick={toggle} title={node.path}>
      {expanded ? <ChevronDown /> : <ChevronRight />}{expanded ? <FolderOpen className="folder" /> : <Folder className="folder" />}<span>{node.name}</span>
    </button>
    {expanded && <div className="tree-children">{loading && <div className="tree-state"><RefreshCw /> Loading folder…</div>}{error && <div className="tree-state error">{error}</div>}{Array.isArray(node.children) && !node.children.length && <div className="tree-state">Empty folder</div>}{node.children?.map(child => <TreeNode key={child.path} node={child} openFile={openFile} active={active} childrenLoaded={childrenLoaded} />)}</div>}
  </div>
  return <button className={`tree-row file ${active === node.path ? 'current' : ''}`} onClick={() => openFile(node.path)} title={node.path}>
    <span className="tree-indent" /><FileCode2 className={`file-${fileTone(node.path)}`} /><span>{node.name}</span>
  </button>
}

function Activity({ icon: Icon, label, active, onClick, badge }) {
  return <button className={`activity ${active ? 'active' : ''}`} title={label} aria-label={label} onClick={onClick}><Icon />{badge && <b>{badge}</b>}</button>
}

function App() {
  const initialLayout = useMemo(loadLayout, [])
  const [view, setView] = useState('explorer')
  const [sidebar, setSidebar] = useState(true)
  const [right, setRight] = useState(false)
  const [panel, setPanel] = useState(true)
  const [sideWidth, setSideWidth] = useState(initialLayout.sideWidth)
  const [rightWidth, setRightWidth] = useState(initialLayout.rightWidth)
  const [panelHeight, setPanelHeight] = useState(initialLayout.panelHeight)
  const [primaryDock, setPrimaryDock] = useState(initialLayout.primaryDock)
  const [secondaryDock, setSecondaryDock] = useState(initialLayout.secondaryDock)
  const [panelDock, setPanelDock] = useState(initialLayout.panelDock)
  const [draggingPane, setDraggingPane] = useState(null)
  const [primaryMaximized, setPrimaryMaximized] = useState(false)
  const [secondaryMaximized, setSecondaryMaximized] = useState(false)
  const [panelMaximized, setPanelMaximized] = useState(false)
  const [focusMode, setFocusMode] = useState(false)
  const [workspace, setWorkspace] = useState(null)
  const [active, setActive] = useState(null)
  const [openTabs, setOpenTabs] = useState([])
  const [centerView, setCenterView] = useState('welcome')
  const [selectedExtension, setSelectedExtension] = useState(null)
  const [settingsState, setSettingsState] = useState(loadSettings)
  const [ideHosts, setIdeHosts] = useState([])
  const [docs, setDocs] = useState({})
  const [dirty, setDirty] = useState({})
  const [loadingFiles, setLoadingFiles] = useState({})
  const [output, setOutput] = useState('Sahsha IDLE++ · Offline Output\n')
  const [panelTab, setPanelTab] = useState('TERMINAL')
  const [terminal, setTerminal] = useState('')
  const [termInput, setTermInput] = useState('')
  const [extensions, setExtensions] = useState([])
  const [extQuery, setExtQuery] = useState('')
  const [command, setCommand] = useState(false)
  const [quick, setQuick] = useState(false)
  const [query, setQuery] = useState('')
  const [indexState, setIndexState] = useState({ loading: false, files: 0, libraries: 0 })
  const [cursor, setCursor] = useState({ lineNumber: 1, column: 1 })
  const [indentInfo, setIndentInfo] = useState({ tabSize: settingsState.tabSize, insertSpaces: settingsState.insertSpaces, level: 0 })
  const [running, setRunning] = useState(false)
  const [problems, setProblems] = useState([])
  const [gitState, setGitState] = useState({ available: null, repository: false, branch: null, changes: [] })
  const editorRef = useRef(null)
  const activeRef = useRef(null)
  const workspaceRef = useRef(null)
  const openTabsRef = useRef([])
  const docsRef = useRef({})
  const dirtyRef = useRef({})
  const requestedActiveRef = useRef(null)
  const loadingTabsRef = useRef(new Set())
  const sessionReadyRef = useRef(false)
  const markerListenerRef = useRef(null)
  const diagnosticDecorationsRef = useRef(null)
  const restoredSizesRef = useRef({ side: initialLayout.sideWidth, right: initialLayout.rightWidth, panel: initialLayout.panelHeight })

  useEffect(() => { activeRef.current = active }, [active])
  useEffect(() => { workspaceRef.current = workspace }, [workspace])
  useEffect(() => { openTabsRef.current = openTabs }, [openTabs])
  useEffect(() => { docsRef.current = docs }, [docs])
  useEffect(() => { dirtyRef.current = dirty }, [dirty])
  const sessionSnapshot = () => {
    const dirtyDocuments = {}
    for (const file of openTabsRef.current) if (dirtyRef.current[file]) dirtyDocuments[file] = docsRef.current[file] || ''
    return { version: 1, workspaceRoot: workspaceRef.current?.root || null, openTabs: openTabsRef.current, active: activeRef.current, dirtyDocuments }
  }
  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const session = await window.sahsha.loadSession()
        if (cancelled || !session) return
        const restoredWorkspace = session.workspaceRoot ? await window.sahsha.restoreWorkspace(session.workspaceRoot) : null
        if (cancelled) return
        if (restoredWorkspace) {
          workspaceRef.current = restoredWorkspace
          setWorkspace(restoredWorkspace)
          window.sahsha.gitStatus(restoredWorkspace.root).then(setGitState).catch(() => setGitState({ available: false, repository: false, branch: null, changes: [] }))
          setIndexState({ loading: true, files: 0, libraries: 0 })
          window.sahsha.languageIndex(restoredWorkspace.root).then(index => {
            updateCompletionIndex(index)
            setIndexState({ loading: false, files: index.files || 0, libraries: index.libraries?.length || 0 })
          }).catch(() => setIndexState({ loading: false, files: 0, libraries: 0 }))
        }
        const restoredDocs = {}
        const restoredDirty = {}
        const restoredTabs = []
        for (const file of session.openTabs || []) {
          if (Object.prototype.hasOwnProperty.call(session.dirtyDocuments || {}, file)) {
            restoredDocs[file] = session.dirtyDocuments[file]
            restoredDirty[file] = true
            restoredTabs.push(file)
            continue
          }
          try {
            const result = await window.sahsha.readFile(file)
            restoredDocs[file] = result.content
            restoredDirty[file] = false
            restoredTabs.push(file)
          } catch {}
        }
        if (cancelled) return
        const restoredActive = restoredTabs.includes(session.active) ? session.active : restoredTabs.at(-1) || null
        docsRef.current = restoredDocs
        dirtyRef.current = restoredDirty
        openTabsRef.current = restoredTabs
        activeRef.current = restoredActive
        setDocs(restoredDocs)
        setDirty(restoredDirty)
        setOpenTabs(restoredTabs)
        setActive(restoredActive)
        setCenterView(restoredActive ? 'editor' : 'welcome')
      } finally { sessionReadyRef.current = true }
    })()
    return () => { cancelled = true }
  }, [])
  useEffect(() => {
    if (!sessionReadyRef.current) return
    const timer = setTimeout(() => window.sahsha.saveSession(sessionSnapshot()).catch(() => {}), 250)
    return () => clearTimeout(timer)
  }, [workspace?.root, openTabs, active, docs, dirty])
  useEffect(() => {
    const saveBeforeClose = () => { if (sessionReadyRef.current) window.sahsha.saveSessionSync(sessionSnapshot()) }
    window.addEventListener('beforeunload', saveBeforeClose)
    return () => window.removeEventListener('beforeunload', saveBeforeClose)
  }, [])
  useEffect(() => {
    localStorage.setItem('sahsha.settings', JSON.stringify(settingsState))
    document.documentElement.dataset.theme = settingsState.colorTheme
    document.documentElement.dataset.density = settingsState.density
    document.documentElement.dataset.motion = settingsState.reducedMotion ? 'reduced' : 'full'
    document.documentElement.style.setProperty('--blue', settingsState.accent)
    document.documentElement.style.setProperty('--blue-bright', settingsState.accent)
  }, [settingsState])
  useEffect(() => { window.sahsha.ideHosts().then(setIdeHosts).catch(() => setIdeHosts([])) }, [])
  useEffect(() => {
    localStorage.setItem('sahsha.layout', JSON.stringify({
      primaryDock, secondaryDock, panelDock,
      sideWidth: primaryMaximized ? restoredSizesRef.current.side : sideWidth,
      rightWidth: secondaryMaximized ? restoredSizesRef.current.right : rightWidth,
      panelHeight: panelMaximized ? restoredSizesRef.current.panel : panelHeight
    }))
  }, [primaryDock, secondaryDock, panelDock, sideWidth, rightWidth, panelHeight, primaryMaximized, secondaryMaximized, panelMaximized])

  const savePath = async path => {
    if (!path || !dirtyRef.current[path]) return true
    let content = docsRef.current[path] || ''
    if (settingsState.formatOnSave && path === activeRef.current && editorRef.current) {
      try { await editorRef.current.getAction('editor.action.formatDocument')?.run(); content = editorRef.current.getValue() } catch {}
      docsRef.current = { ...docsRef.current, [path]: content }
      setDocs(d => ({ ...d, [path]: content }))
    }
    await window.sahsha.saveFile(path, content)
    dirtyRef.current = { ...dirtyRef.current, [path]: false }
    setDirty(d => ({ ...d, [path]: false }))
    return true
  }

  const openFile = async path => {
    if (!path) return
    requestedActiveRef.current = path
    if (Object.prototype.hasOwnProperty.call(docsRef.current, path)) {
      activeRef.current = path
      setActive(path)
      setCenterView('editor')
      setSelectedExtension(null)
      return
    }
    if (loadingTabsRef.current.has(path)) {
      activeRef.current = path
      setActive(path)
      setCenterView('editor')
      setSelectedExtension(null)
      return
    }
    loadingTabsRef.current.add(path)
    if (!openTabsRef.current.includes(path)) {
      openTabsRef.current = [...openTabsRef.current, path]
      setOpenTabs(openTabsRef.current)
    }
    activeRef.current = path
    setActive(path)
    setCenterView('editor')
    setSelectedExtension(null)
    setProblems([])
    setCursor({ lineNumber: 1, column: 1 })
    setLoadingFiles(current => ({ ...current, [path]: true }))
    try {
      const result = await window.sahsha.readFile(path)
      if (!openTabsRef.current.includes(path)) return
      docsRef.current = { ...docsRef.current, [path]: result.content }
      dirtyRef.current = { ...dirtyRef.current, [path]: false }
      setDocs(d => ({ ...d, [path]: result.content }))
      setDirty(d => ({ ...d, [path]: false }))
      if (requestedActiveRef.current === path) {
        activeRef.current = path
        setActive(path)
        setCenterView('editor')
        setSelectedExtension(null)
        setProblems([])
        setCursor({ lineNumber: 1, column: 1 })
      }
    } catch (error) {
      openTabsRef.current = openTabsRef.current.filter(file => file !== path)
      setOpenTabs(openTabsRef.current)
      if (activeRef.current === path) {
        const next = openTabsRef.current.at(-1) || null
        activeRef.current = next
        setActive(next)
        setCenterView(next ? 'editor' : 'welcome')
      }
      setPanel(true); setPanelTab('OUTPUT')
      setOutput(text => `${text}\nCould not open ${nameOf(path)}: ${error.message}\n`)
    } finally {
      loadingTabsRef.current.delete(path)
      setLoadingFiles(current => { const next = { ...current }; delete next[path]; return next })
    }
  }

  const selectTab = path => {
    if (!openTabsRef.current.includes(path)) return
    requestedActiveRef.current = path
    activeRef.current = path
    setActive(path)
    setCenterView('editor')
    setSelectedExtension(null)
  }

  const closeTab = async (target = null) => {
    const explicitFile = typeof target === 'string'
    if (centerView !== 'editor' && !explicitFile) {
      setCenterView(activeRef.current ? 'editor' : 'welcome')
      setSelectedExtension(null)
      return
    }
    const path = explicitFile ? target : activeRef.current
    if (!path) return
    await savePath(path)
    const currentTabs = openTabsRef.current
    const index = currentTabs.indexOf(path)
    const remaining = currentTabs.filter(file => file !== path)
    openTabsRef.current = remaining
    const nextDocs = { ...docsRef.current }
    const nextDirty = { ...dirtyRef.current }
    delete nextDocs[path]
    delete nextDirty[path]
    docsRef.current = nextDocs
    dirtyRef.current = nextDirty
    setOpenTabs(remaining)
    setDocs(nextDocs)
    setDirty(nextDirty)
    if (activeRef.current === path) {
      const next = remaining[Math.min(index, remaining.length - 1)] || null
      requestedActiveRef.current = next
      activeRef.current = next
      setActive(next)
      setCenterView(next ? 'editor' : 'welcome')
      setProblems([])
    }
  }
  const cycleTab = delta => {
    const tabs = openTabsRef.current
    if (!tabs.length) return
    const index = Math.max(0, tabs.indexOf(activeRef.current))
    selectTab(tabs[(index + delta + tabs.length) % tabs.length])
  }

  const openSettings = () => {
    setSelectedExtension(null)
    setCenterView('settings')
  }

  const openExtension = extension => {
    setSelectedExtension(extension)
    setCenterView('extension')
  }

  const updateSetting = (key, value) => setSettingsState(current => ({ ...current, [key]: value }))
  const resetSettings = () => setSettingsState({ ...defaultSettings })
  const toggleExtension = async extension => {
    const enabled = !extension.enabled
    await window.sahsha.setExtensionEnabled(extension.id, enabled)
    setExtensions(items => {
      const next = items.map(item => item.id === extension.id ? { ...item, enabled } : item)
      updateExtensionContributions(next)
      return next
    })
    setSelectedExtension(current => current?.id === extension.id ? { ...current, enabled } : current)
  }
  const refreshExtensions = async () => {
    const items = await window.sahsha.extensions()
    updateExtensionContributions(items)
    setExtensions(items)
  }
  const importVsix = async () => {
    try {
      const result = await window.sahsha.importVsix()
      if (result) { await refreshExtensions(); setView('extensions'); setSidebar(true) }
    } catch (error) {
      setPanel(true); setPanelTab('OUTPUT'); setOutput(text => `${text}\nVSIX import failed: ${error.message}\n`)
    }
  }
  const launchHost = async host => {
    try { await window.sahsha.launchIdeHost(host.command, workspace?.root) }
    catch (error) { setPanel(true); setPanelTab('OUTPUT'); setOutput(text => `${text}\nCould not launch ${host.name}: ${error.message}\n`) }
  }

  const openFolder = async () => {
    const result = await window.sahsha.openFolder()
    if (!result) return
    for (const file of openTabsRef.current) await savePath(file)
    activeRef.current = null
    openTabsRef.current = []
    docsRef.current = {}
    dirtyRef.current = {}
    setActive(null)
    setOpenTabs([])
    setDocs({})
    setDirty({})
    setCenterView('welcome')
    workspaceRef.current = result
    setWorkspace(result)
    setView('explorer')
    setSidebar(true)
    setIndexState({ loading: true, files: 0, libraries: 0 })
    window.sahsha.gitStatus(result.root).then(setGitState).catch(() => setGitState({ available: false, repository: false, branch: null, changes: [] }))
    window.sahsha.languageIndex(result.root).then(index => {
      updateCompletionIndex(index)
      setIndexState({ loading: false, files: index.files || 0, libraries: index.libraries?.length || 0 })
    }).catch(() => setIndexState({ loading: false, files: 0, libraries: 0 }))
  }

  const childrenLoaded = (folderPath, children) => {
    const updateNodes = nodes => nodes.map(node => node.path === folderPath ? { ...node, children } : node.directory && Array.isArray(node.children) ? { ...node, children: updateNodes(node.children) } : node)
    setWorkspace(current => {
      if (!current) return current
      const next = { ...current, children: updateNodes(current.children || []) }
      workspaceRef.current = next
      return next
    })
  }

  const chooseFile = async () => {
    const path = await window.sahsha.openFileDialog()
    if (path) openFile(path)
  }
  const save = () => savePath(activeRef.current)

  useEffect(() => {
    if (settingsState.autoSave !== 'afterDelay' || !active || !dirty[active]) return
    const timer = setTimeout(() => savePath(active), settingsState.autoSaveDelay)
    return () => clearTimeout(timer)
  }, [active, dirty, docs, settingsState.autoSave, settingsState.autoSaveDelay])
  useEffect(() => {
    if (settingsState.autoSave !== 'onFocusChange') return
    const blur = () => savePath(activeRef.current)
    window.addEventListener('blur', blur)
    return () => window.removeEventListener('blur', blur)
  }, [settingsState.autoSave])
  const run = async () => {
    const path = activeRef.current
    if (!path || running) return
    await savePath(path)
    setPanel(true); setPanelTab('OUTPUT'); setRunning(true)
    setOutput(text => `${text}\n❯ Running ${nameOf(path)} · ${language(path)} · offline\n`)
    try {
      const result = await window.sahsha.runFile(path)
      if (!result.ok) setOutput(text => `${text}${result.error}\n`)
    } finally { setRunning(false) }
  }
  const stopRun = async () => { await window.sahsha.stopRun(); setRunning(false) }
  const runTerminal = async () => {
    if (!termInput.trim()) return
    const cmd = termInput
    setTermInput('')
    setTerminal(text => `${text}PS ${workspace?.root || 'workspace'}> ${cmd}\n`)
    const result = await window.sahsha.terminal(cmd, workspace?.root)
    setTerminal(text => `${text}${result.output}${result.output.endsWith('\n') ? '' : '\n'}`)
    if (workspace?.root) window.sahsha.gitStatus(workspace.root).then(setGitState).catch(() => {})
  }

  const refreshGit = () => workspace?.root && window.sahsha.gitStatus(workspace.root).then(setGitState).catch(() => setGitState({ available: false, repository: false, branch: null, changes: [] }))

  useEffect(() => window.sahsha.onRunOutput(payload => {
    setOutput(text => text + payload.text)
    if (payload.type === 'exit') setRunning(false)
  }), [])
  useEffect(() => {
    if (view !== 'extensions' || extensions.length) return
    window.sahsha.extensions().then(items => { updateExtensionContributions(items); setExtensions(items) }).catch(error => {
      setPanel(true); setPanelTab('OUTPUT'); setOutput(text => `${text}\nExtension scan failed: ${error.message}\n`)
    })
  }, [view, extensions.length])
  useEffect(() => { if (view === 'git') refreshGit() }, [view, workspace?.root])
  useEffect(() => {
    const key = event => {
      const mod = event.ctrlKey || event.metaKey
      if (mod && event.shiftKey && event.key.toLowerCase() === 'p') { event.preventDefault(); setCommand(true) }
      else if (mod && event.key.toLowerCase() === 'p') { event.preventDefault(); setQuick(true) }
      else if (mod && event.key.toLowerCase() === 's') { event.preventDefault(); save() }
      else if (mod && event.key === 'Tab') { event.preventDefault(); cycleTab(event.shiftKey ? -1 : 1) }
      else if (mod && event.key === ',') { event.preventDefault(); openSettings() }
      else if (mod && event.key === '`') { event.preventDefault(); setPanel(x => !x); setPanelTab('TERMINAL') }
      else if (mod && event.key.toLowerCase() === 'w') { event.preventDefault(); closeTab() }
      else if (event.key === 'F5') { event.preventDefault(); run() }
      else if (event.key === 'Escape') { setCommand(false); setQuick(false); if (focusMode) setFocusMode(false) }
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  })

  const resizeSide = (paneName, dock, event) => {
    event.preventDefault()
    const startX = event.clientX
    const startWidth = paneName === 'primary' ? sideWidth : rightWidth
    const minimum = paneName === 'primary' ? 190 : 220
    const otherWidth = paneName === 'primary' ? (right ? rightWidth : 0) : (sidebar ? sideWidth : 0)
    const maximum = Math.max(minimum, innerWidth - otherWidth - 270)
    const previousCursor = document.body.style.cursor
    const previousSelection = document.body.style.userSelect
    document.body.style.cursor = 'ew-resize'
    document.body.style.userSelect = 'none'
    const move = ev => {
      const delta = (ev.clientX - startX) * (dock === 'left' ? 1 : -1)
      const width = Math.max(minimum, Math.min(maximum, startWidth + delta))
      if (paneName === 'primary') { setSideWidth(width); setPrimaryMaximized(false) }
      else { setRightWidth(width); setSecondaryMaximized(false) }
    }
    const up = () => {
      removeEventListener('pointermove', move); removeEventListener('pointerup', up); removeEventListener('pointercancel', up)
      document.body.style.cursor = previousCursor
      document.body.style.userSelect = previousSelection
    }
    addEventListener('pointermove', move); addEventListener('pointerup', up)
    addEventListener('pointercancel', up)
  }
  const resizePanel = event => {
    event.preventDefault()
    const startY = event.clientY
    const startHeight = panelHeight
    const previousCursor = document.body.style.cursor
    const previousSelection = document.body.style.userSelect
    document.body.style.cursor = 'ns-resize'
    document.body.style.userSelect = 'none'
    const move = ev => {
      const delta = (ev.clientY - startY) * (panelDock === 'top' ? 1 : -1)
      setPanelHeight(Math.max(110, Math.min(innerHeight - 190, startHeight + delta)))
      setPanelMaximized(false)
    }
    const up = () => {
      removeEventListener('pointermove', move); removeEventListener('pointerup', up); removeEventListener('pointercancel', up)
      document.body.style.cursor = previousCursor
      document.body.style.userSelect = previousSelection
    }
    addEventListener('pointermove', move); addEventListener('pointerup', up)
    addEventListener('pointercancel', up)
  }
  const togglePaneMaximize = paneName => {
    if (paneName === 'primary') {
      if (primaryMaximized) setSideWidth(restoredSizesRef.current.side)
      else { restoredSizesRef.current.side = sideWidth; setSideWidth(Math.max(190, Math.min(innerWidth - (right ? rightWidth : 0) - 270, Math.max(520, innerWidth * .48)))) }
      setPrimaryMaximized(value => !value)
    } else if (paneName === 'secondary') {
      if (secondaryMaximized) setRightWidth(restoredSizesRef.current.right)
      else { restoredSizesRef.current.right = rightWidth; setRightWidth(Math.max(220, Math.min(innerWidth - (sidebar ? sideWidth : 0) - 270, Math.max(520, innerWidth * .48)))) }
      setSecondaryMaximized(value => !value)
    } else {
      if (panelMaximized) setPanelHeight(restoredSizesRef.current.panel)
      else { restoredSizesRef.current.panel = panelHeight; setPanelHeight(Math.max(260, innerHeight - 190)) }
      setPanelMaximized(value => !value)
    }
  }
  const startPaneDrag = (paneName, event) => {
    setDraggingPane(paneName)
    event.dataTransfer.effectAllowed = 'move'
    event.dataTransfer.setData('text/plain', paneName)
  }
  const finishPaneDrag = () => setDraggingPane(null)
  const dropPane = target => {
    if (draggingPane === 'primary' && ['left', 'right'].includes(target)) { setPrimaryDock(target); setSidebar(true) }
    if (draggingPane === 'secondary' && ['left', 'right'].includes(target)) { setSecondaryDock(target); setRight(true) }
    if (draggingPane === 'panel' && ['top', 'bottom'].includes(target)) { setPanelDock(target); setPanel(true) }
    setDraggingPane(null)
  }
  const resetLayout = () => {
    setPrimaryDock('left'); setSecondaryDock('right'); setPanelDock('bottom')
    setSideWidth(268); setRightWidth(320); setPanelHeight(210)
    setPrimaryMaximized(false); setSecondaryMaximized(false); setPanelMaximized(false); setFocusMode(false)
    setSidebar(true); setRight(true); setPanel(true)
  }
  const switchView = next => {
    if (view === next && sidebar) setSidebar(false)
    else { setView(next); setSidebar(true) }
  }
  const allPaths = useMemo(() => {
    const out = []
    const walk = nodes => nodes?.forEach(node => node.directory ? walk(node.children) : out.push(node.path))
    walk(workspace?.children)
    return out
  }, [workspace])
  const commands = [
    ['File: Open Folder', openFolder], ['File: Open File', chooseFile], ['File: Save', save], ['File: Close Editor', closeTab],
    ['View: Toggle Terminal', () => setPanel(!panel)], ['View: Toggle Secondary Side Bar', () => setRight(!right)],
    ['View: Toggle Editor Focus Mode', () => setFocusMode(value => !value)], ['View: Reset Dock Layout', resetLayout],
    ['Preferences: Open Settings', openSettings], ['Preferences: Reset Settings', resetSettings],
    ['Run: Run Active File', run], ['Run: Stop', stopRun], ['Developer: Local Extensions', () => switchView('extensions')],
    ['Extensions: Import VSIX', importVsix], ['Tools: Mirror Auto', () => switchView('mirrors')]
  ]
  const breadcrumb = active ? active.replace(workspace?.root || '', '').split(/[\\/]/).filter(Boolean) : []
  const sidebarTitle = ({ explorer: 'EXPLORER', search: 'FILE NAME SEARCH', git: 'GIT SOURCE CONTROL', run: 'RUN', extensions: 'EXTENSIONS', mirrors: 'ONLINE MIRROR LINKS' })[view] || 'PRIMARY SIDE BAR'
  const primaryPane = !focusMode && sidebar ? <DockedSidePane name="primary" title={sidebarTitle} dock={primaryDock} width={sideWidth} maximized={primaryMaximized} resize={event => resizeSide('primary', primaryDock, event)} maximize={() => togglePaneMaximize('primary')} move={() => setPrimaryDock(primaryDock === 'left' ? 'right' : 'left')} close={() => setSidebar(false)} dragStart={event => startPaneDrag('primary', event)} dragEnd={finishPaneDrag}>
    <Sidebar view={view} workspace={workspace} active={active} openFolder={openFolder} openFile={openFile} childrenLoaded={childrenLoaded} query={query} setQuery={setQuery} allPaths={allPaths} extensions={extensions} extQuery={extQuery} setExtQuery={setExtQuery} run={run} running={running} stopRun={stopRun} openExtension={openExtension} selectedExtension={selectedExtension} importVsix={importVsix} refreshExtensions={refreshExtensions} ideHosts={ideHosts} launchHost={launchHost} gitState={gitState} refreshGit={refreshGit} />
  </DockedSidePane> : null
  const secondaryPane = !focusMode && right ? <DockedSidePane name="secondary" title="WORKSPACE SYMBOL INDEX" dock={secondaryDock} width={rightWidth} maximized={secondaryMaximized} resize={event => resizeSide('secondary', secondaryDock, event)} maximize={() => togglePaneMaximize('secondary')} move={() => setSecondaryDock(secondaryDock === 'left' ? 'right' : 'left')} close={() => setRight(false)} dragStart={event => startPaneDrag('secondary', event)} dragEnd={finishPaneDrag}>
    <div className="ai-empty"><span className="ai-orb"><Search /></span><h3>Static local index</h3><p>Suggestions are extracted from bounded workspace source files, dependency names, local TypeScript declarations and Python stubs. This is not a language server.</p><div className="index-card"><b>{indexState.loading ? 'Indexing…' : `${indexState.files} source files scanned`}</b><span>{indexState.libraries} dependency names detected</span></div></div>
  </DockedSidePane> : null

  return <div className="app-shell">
    <header className="titlebar">
      <div className="brand"><span className="brand-mark"><Braces /></span><b>Sahsha</b></div>
      {settingsState.commandCenter && <button className="command-center" onClick={() => setCommand(true)}><Search /> <span>{workspace?.name || 'Sahsha IDLE++'}</span><kbd>Ctrl Shift P</kbd></button>}
      <div className="layout-actions"><button title="Toggle primary side bar" onClick={() => setSidebar(!sidebar)}><PanelRight /></button><button title="Toggle panel" onClick={() => setPanel(!panel)}><PanelBottom /></button></div>
      <div className="window-actions"><button onClick={() => window.sahsha.window('minimize')}><Minus /></button><button onClick={() => window.sahsha.window('maximize')}><Square /></button><button className="close" onClick={() => window.sahsha.window('close')}><X /></button></div>
    </header>
    <div className="workbench">
      {!focusMode && <aside className="activitybar">
        <div><Activity icon={Files} label="Explorer" active={view === 'explorer' && sidebar} onClick={() => switchView('explorer')} /><Activity icon={Search} label="File Name Search" active={view === 'search' && sidebar} onClick={() => switchView('search')} /><Activity icon={GitBranch} label="Git Source Control" active={view === 'git' && sidebar} onClick={() => switchView('git')} badge={gitState.changes?.length || null} /><Activity icon={Play} label="Run" active={view === 'run' && sidebar} onClick={() => switchView('run')} /><Activity icon={Blocks} label="Installed Extensions" active={view === 'extensions' && sidebar} onClick={() => switchView('extensions')} /><Activity icon={RadioTower} label="Online Mirrors" active={view === 'mirrors' && sidebar} onClick={() => switchView('mirrors')} /></div>
        <div><Activity icon={Settings} label="Manage Settings" active={centerView === 'settings'} onClick={openSettings} /></div>
      </aside>}
      {primaryDock === 'left' && primaryPane}
      {secondaryDock === 'left' && secondaryPane}
      <main className="main-area">
        <div className="tabs-row">
          <div className="tabs">
            {openTabs.map(path => <div key={path} className={`tab ${centerView === 'editor' && active === path ? 'selected' : ''}`} title={path} onClick={() => selectTab(path)} onAuxClick={event => { if (event.button === 1) closeTab(path) }}><FileCode2 className={`file-${fileTone(path)}`} /><span>{nameOf(path)}</span><button className={dirty[path] ? 'dirty-close' : ''} title={dirty[path] ? 'Save and close editor' : 'Close editor'} onClick={event => { event.stopPropagation(); closeTab(path) }}>{dirty[path] ? <i className="dirty-dot" /> : <X />}</button></div>)}
            {centerView === 'settings' && <div className="tab selected utility-tab"><Settings /><span>Settings</span><button onClick={() => closeTab()}><X /></button></div>}
            {centerView === 'extension' && selectedExtension && <div className="tab selected utility-tab"><Blocks /><span>Extension: {selectedExtension.name}</span><button onClick={() => closeTab()}><X /></button></div>}
          </div>
          <div className="editor-actions">{centerView === 'editor' && <><button className={running ? 'running' : ''} title={running ? 'Program is running' : 'Run file (F5)'} onClick={run}><Play /></button>{running && <button title="Stop" onClick={stopRun}><Square /></button>}</>}<button className={focusMode ? 'focus-active' : ''} title={focusMode ? 'Exit editor focus mode (Esc)' : 'Maximize editor / focus mode'} onClick={() => setFocusMode(value => !value)}><Square /></button><button title="More actions" onClick={() => setCommand(true)}><MoreHorizontal /></button></div>
        </div>
        {!focusMode && panel && panelDock === 'top' && <><BottomPanel height={panelHeight} fontSize={settingsState.terminalFontSize} tab={panelTab} setTab={setPanelTab} problems={problems} output={output} terminal={terminal} input={termInput} setInput={setTermInput} runTerminal={runTerminal} running={running} stopRun={stopRun} close={() => setPanel(false)} dock={panelDock} maximized={panelMaximized} maximize={() => togglePaneMaximize('panel')} move={() => setPanelDock('bottom')} dragStart={event => startPaneDrag('panel', event)} dragEnd={finishPaneDrag} /><div className="resize-h" onPointerDown={resizePanel} /></>}
        <div className="breadcrumbs">{centerView === 'editor' && active ? <><span>{workspace?.name || 'FILE'}</span>{breadcrumb.map((part, index) => <React.Fragment key={`${part}-${index}`}><ChevronRight /><span>{part}</span></React.Fragment>)}</> : centerView === 'settings' ? <><span>MANAGE</span><ChevronRight /><span>Settings</span></> : centerView === 'extension' ? <><span>EXTENSIONS</span><ChevronRight /><span>{selectedExtension?.name}</span></> : <span>WELCOME</span>}</div>
        <div className="editor-space">{centerView === 'editor' && active && loadingFiles[active] ? <div className="editor-loading"><RefreshCw /><strong>Opening {nameOf(active)}</strong><span>Reading the selected file from disk…</span></div> : centerView === 'editor' && active ? <Editor
          key={active}
          path={active}
          keepCurrentModel
          language={language(active)}
          value={docs[active] || ''}
          onChange={value => {
            const next = value || ''
            docsRef.current = { ...docsRef.current, [active]: next }
            dirtyRef.current = { ...dirtyRef.current, [active]: true }
            setDocs(d => ({ ...d, [active]: next })); setDirty(d => ({ ...d, [active]: true }))
          }}
          onMount={(editor, m) => {
            editorRef.current = editor
            configureMonaco(m)
            m.editor.defineTheme('sahsha-midnight', {
              base: 'vs-dark', inherit: true,
              rules: [{ token: 'comment', foreground: '7A8B99', fontStyle: 'italic' }, { token: 'keyword', foreground: 'D2A8FF' }, { token: 'string', foreground: 'A5D6FF' }, { token: 'number', foreground: '79C0FF' }, { token: 'type', foreground: '7EE787' }],
              colors: { 'editor.background': '#0D1117', 'editor.foreground': '#D6DEEB', 'editor.lineHighlightBackground': '#161B22', 'editorCursor.foreground': '#58A6FF', 'editor.selectionBackground': '#264F78', 'editor.inactiveSelectionBackground': '#1F3A52', 'editorIndentGuide.background1': '#21262D', 'editorIndentGuide.activeBackground1': '#484F58', 'editorGutter.background': '#0D1117', 'editorSuggestWidget.background': '#161B22', 'editorSuggestWidget.border': '#30363D', 'editorWidget.background': '#161B22', 'editorHoverWidget.background': '#161B22', 'editorHoverWidget.border': '#30363D', 'minimap.background': '#0D1117' }
            })
            m.editor.defineTheme('sahsha-darker', {
              base: 'vs-dark', inherit: true,
              rules: [{ token: 'comment', foreground: '697386', fontStyle: 'italic' }, { token: 'keyword', foreground: 'C792EA' }, { token: 'string', foreground: 'ADD7FF' }, { token: 'number', foreground: '82AAFF' }, { token: 'type', foreground: 'C3E88D' }],
              colors: { 'editor.background': '#05070A', 'editor.foreground': '#D6DEEB', 'editor.lineHighlightBackground': '#0D1117', 'editorCursor.foreground': settingsState.accent, 'editor.selectionBackground': '#1F3A52', 'editorIndentGuide.background1': '#161B22', 'editorGutter.background': '#05070A', 'minimap.background': '#05070A' }
            })
            m.editor.defineTheme('sahsha-contrast', {
              base: 'hc-black', inherit: true,
              rules: [{ token: 'comment', foreground: '7EE787' }, { token: 'keyword', foreground: 'FF7B72', fontStyle: 'bold' }, { token: 'string', foreground: 'A5D6FF' }],
              colors: { 'editor.background': '#000000', 'editor.foreground': '#FFFFFF', 'editorCursor.foreground': '#FFFFFF', 'editor.selectionBackground': '#264F78', 'editorGutter.background': '#000000' }
            })
            m.editor.setTheme(`sahsha-${settingsState.colorTheme}`)
            markerListenerRef.current?.dispose()
            diagnosticDecorationsRef.current?.clear()
            const model = editor.getModel()
            let syntaxTimer = null
            const runLocalSyntaxCheck = async () => {
              if (language(active) !== 'python') return
              const version = model.getVersionId()
              try {
                const diagnostics = await window.sahsha.diagnoseSource(active, model.getValue(), language(active))
                if (model.getVersionId() !== version) return
                m.editor.setModelMarkers(model, 'sahsha-syntax', diagnostics.map(item => ({
                  message: item.message,
                  severity: item.severity || m.MarkerSeverity.Error,
                  source: item.source || 'Local syntax checker',
                  startLineNumber: item.line || 1,
                  startColumn: item.column || 1,
                  endLineNumber: item.endLine || item.line || 1,
                  endColumn: Math.max((item.column || 1) + 1, item.endColumn || 1)
                })))
              } catch {}
            }
            const syntaxListener = model.onDidChangeContent(() => {
              clearTimeout(syntaxTimer)
              syntaxTimer = setTimeout(runLocalSyntaxCheck, 280)
            })
            const refreshIndent = position => {
              const options = model.getOptions()
              const leading = model.getLineContent(position.lineNumber).match(/^[\t ]*/)?.[0] || ''
              let columns = 0
              for (const char of leading) columns += char === '\t' ? options.tabSize - (columns % options.tabSize) : 1
              setCursor(position)
              setIndentInfo({ tabSize: options.tabSize, insertSpaces: options.insertSpaces, level: Math.floor(columns / options.tabSize) })
            }
            editor.onDidChangeCursorPosition(event => refreshIndent(event.position))
            refreshIndent(editor.getPosition())
            const refreshMarkers = () => {
              const markers = m.editor.getModelMarkers({ resource: model.uri })
              setProblems(markers.map(marker => ({ message: marker.message, severity: marker.severity, line: marker.startLineNumber, column: marker.startColumn, source: marker.source || language(active) })))
              const lines = new Set()
              const decorations = []
              for (const marker of [...markers].sort((a, b) => b.severity - a.severity).slice(0, 200)) {
                if (lines.has(marker.startLineNumber)) continue
                lines.add(marker.startLineNumber)
                const error = marker.severity >= m.MarkerSeverity.Error
                const message = marker.message.replace(/\s+/g, ' ').slice(0, 140)
                const column = model.getLineMaxColumn(marker.startLineNumber)
                decorations.push({
                  range: new m.Range(marker.startLineNumber, column, marker.startLineNumber, column),
                  options: {
                    isWholeLine: false,
                    glyphMarginClassName: error ? 'diagnostic-glyph-error' : 'diagnostic-glyph-warning',
                    glyphMarginHoverMessage: { value: marker.message },
                    hoverMessage: { value: marker.message },
                    after: { content: `  ${error ? '⨯' : '⚠'} ${message}`, inlineClassName: error ? 'diagnostic-inline-error' : 'diagnostic-inline-warning' },
                    overviewRuler: { color: error ? '#f85149' : '#d29922', position: m.editor.OverviewRulerLane.Right }
                  }
                })
              }
              diagnosticDecorationsRef.current?.clear()
              diagnosticDecorationsRef.current = editor.createDecorationsCollection(decorations)
            }
            markerListenerRef.current = m.editor.onDidChangeMarkers(resources => { if (resources.some(resource => resource.toString() === model.uri.toString())) refreshMarkers() })
            refreshMarkers()
            runLocalSyntaxCheck()
            editor.onDidDispose?.(() => { clearTimeout(syntaxTimer); syntaxListener.dispose(); markerListenerRef.current?.dispose(); markerListenerRef.current = null; diagnosticDecorationsRef.current?.clear(); diagnosticDecorationsRef.current = null })
            setTimeout(() => editor.focus(), 0)
          }}
          options={{
            fontFamily: settingsState.fontFamily, fontSize: settingsState.fontSize, lineHeight: settingsState.lineHeight,
            fontLigatures: settingsState.fontLigatures, tabSize: settingsState.tabSize, insertSpaces: settingsState.insertSpaces, detectIndentation: false,
            minimap: { enabled: settingsState.minimap, showSlider: 'mouseover', scale: 1 }, smoothScrolling: settingsState.smoothScrolling,
            cursorStyle: settingsState.cursorStyle, cursorSmoothCaretAnimation: settingsState.reducedMotion ? 'off' : 'on', cursorBlinking: settingsState.cursorBlinking,
            padding: { top: 14, bottom: 14 }, renderWhitespace: settingsState.renderWhitespace, wordWrap: settingsState.wordWrap,
            bracketPairColorization: { enabled: settingsState.bracketPairs, independentColorPoolPerBracketType: true }, guides: { bracketPairs: settingsState.bracketPairs, indentation: true, highlightActiveIndentation: true },
            automaticLayout: true, stickyScroll: { enabled: settingsState.stickyScroll }, suggest: { preview: true, previewMode: 'subwordSmart', showStatusBar: true, snippetsPreventQuickSuggestions: false, localityBonus: true, shareSuggestSelections: true },
            quickSuggestions: settingsState.quickSuggestions ? { other: 'on', comments: 'off', strings: 'on' } : false, suggestOnTriggerCharacters: true, wordBasedSuggestions: 'allDocuments', inlineSuggest: { enabled: false },
            formatOnPaste: settingsState.formatOnPaste, formatOnType: settingsState.formatOnType, linkedEditing: settingsState.linkedEditing, colorDecorators: true, codeLens: false, folding: settingsState.folding, foldingHighlight: true,
            accessibilitySupport: settingsState.accessibilitySupport, mouseWheelZoom: true, scrollBeyondLastLine: false, renderLineHighlight: 'all', roundedSelection: true, semanticHighlighting: { enabled: true },
            glyphMargin: true, renderValidationDecorations: 'on'
          }}
        /> : centerView === 'settings' ? <SettingsEditor settings={settingsState} update={updateSetting} reset={resetSettings} /> : centerView === 'extension' && selectedExtension ? <ExtensionDetails extension={selectedExtension} toggle={() => toggleExtension(selectedExtension)} hosts={ideHosts} workspace={workspace} launchHost={launchHost} /> : <Welcome openFolder={openFolder} openFile={chooseFile} mirror={() => switchView('mirrors')} assistant={() => setRight(true)} settings={openSettings} />}</div>
        {!focusMode && panel && panelDock === 'bottom' && <><div className="resize-h" onPointerDown={resizePanel} /><BottomPanel height={panelHeight} fontSize={settingsState.terminalFontSize} tab={panelTab} setTab={setPanelTab} problems={problems} output={output} terminal={terminal} input={termInput} setInput={setTermInput} runTerminal={runTerminal} running={running} stopRun={stopRun} close={() => setPanel(false)} dock={panelDock} maximized={panelMaximized} maximize={() => togglePaneMaximize('panel')} move={() => setPanelDock('top')} dragStart={event => startPaneDrag('panel', event)} dragEnd={finishPaneDrag} /></>}
      </main>
      {secondaryDock === 'right' && secondaryPane}
      {primaryDock === 'right' && primaryPane}
      {draggingPane && <DockDropZones pane={draggingPane} drop={dropPane} />}
    </div>
    <footer className="statusbar"><div><span className="remote"><TerminalSquare /></span><span><GitBranch /> {gitState.repository ? gitState.branch || 'detached' : 'No Git repository'}</span><span className="status-ok">{problems.length ? <><X /> {problems.length}</> : <><Check /> 0</>}</span></div><div><span>{indexState.loading ? 'Indexing workspace…' : centerView === 'settings' ? 'Settings stored locally' : 'Cached offline suggestions'}</span>{centerView === 'editor' && <><span>Ln {cursor.lineNumber}, Col {cursor.column}</span><span>{indentInfo.insertSpaces ? 'Spaces' : 'Tab'}: {indentInfo.tabSize} · Indent {indentInfo.level}</span><span>UTF-8 on save</span><span className="language-status">{language(active)}</span></>}</div></footer>
    {(command || quick) && <Palette title={quick ? 'Go to File' : 'Command Palette'} items={quick ? allPaths.map(path => [path, () => openFile(path)]) : commands} close={() => { setCommand(false); setQuick(false) }} />}
  </div>
}

function DockHeader({ title, dock, maximized, move, maximize, close, dragStart, dragEnd }) {
  return <div className="dock-header">
    <span className="dock-grip" draggable onDragStart={dragStart} onDragEnd={dragEnd} title="Drag to move this section"><MoreHorizontal /></span>
    <b>{title}</b>
    <div className="dock-actions"><button title={`Move to ${dock === 'left' ? 'right' : 'left'}`} onClick={move}><PanelRight /></button><button title={maximized ? 'Restore size' : 'Maximize section'} onClick={maximize}><Square /></button><button title="Collapse section" onClick={close}><X /></button></div>
  </div>
}

function DockedSidePane({ name, title, dock, width, maximized, resize, maximize, move, close, dragStart, dragEnd, children }) {
  const pane = <aside className={`dock-side ${name === 'primary' ? 'sidebar' : 'secondary'} dock-${dock} ${maximized ? 'maximized' : ''}`} style={{ width }}><DockHeader title={title} dock={dock} maximized={maximized} maximize={maximize} move={move} close={close} dragStart={dragStart} dragEnd={dragEnd} /><div className="dock-content">{children}</div></aside>
  return <>{dock === 'right' && <div className="resize-v" onPointerDown={resize} />}{pane}{dock === 'left' && <div className="resize-v" onPointerDown={resize} />}</>
}

function DockDropZones({ pane, drop }) {
  const targets = pane === 'panel' ? [['top', 'Dock panel at top'], ['bottom', 'Dock panel at bottom']] : [['left', 'Dock section left'], ['right', 'Dock section right']]
  return <div className="dock-drop-overlay">{targets.map(([target, label]) => <div key={target} className={`dock-drop-zone ${target}`} onDragOver={event => { event.preventDefault(); event.dataTransfer.dropEffect = 'move' }} onDrop={event => { event.preventDefault(); drop(target) }}><span>{label}</span></div>)}</div>
}

function Sidebar({ view, workspace, active, openFolder, openFile, childrenLoaded, query, setQuery, allPaths, extensions, extQuery, setExtQuery, run, running, stopRun, openExtension, selectedExtension, importVsix, refreshExtensions, ideHosts, launchHost, gitState, refreshGit }) {
  if (view === 'explorer') return <><div className="sidebar-tools"><button onClick={openFolder}><FolderOpen /> Open Folder</button></div>{workspace ? <><div className="section-head"><ChevronDown />{workspace.name.toUpperCase()}</div><div className="tree">{workspace.children.map(node => <TreeNode key={node.path} node={node} openFile={openFile} active={active} childrenLoaded={childrenLoaded} />)}</div></> : <Empty text="Open a folder to edit and index your project fully offline." action="Open Folder" click={openFolder} />}</>
  if (view === 'search') {
    const results = query ? allPaths.filter(path => nameOf(path).toLowerCase().includes(query.toLowerCase())).slice(0, 100) : []
    return <><div className="searchbox"><Search /><input autoFocus value={query} onChange={event => setQuery(event.target.value)} placeholder="Search files by name" /></div><div className="search-results">{results.map(path => <button key={path} onClick={() => openFile(path)}><FileCode2 /><span>{nameOf(path)}<small>{path}</small></span></button>)}{query && !results.length && <p className="muted pad">No matching files.</p>}</div></>
  }
  if (view === 'git') return <><div className="git-toolbar"><button onClick={refreshGit}><RefreshCw /> Refresh</button></div>{!workspace ? <Empty text="Open a folder to inspect its Git status." action="Open Folder" click={openFolder} /> : gitState.available === false ? <div className="feature-card"><GitBranch /><h3>Git executable not found</h3><p>Install Git locally and add it to PATH to enable this panel.</p></div> : !gitState.repository ? <div className="feature-card"><GitBranch /><h3>Not a Git repository</h3><p>The open folder has no Git repository. No repository actions are simulated.</p></div> : <div className="git-status"><div className="section-head"><GitBranch /> {gitState.branch || 'DETACHED'} <b>{gitState.changes.length}</b></div>{gitState.changes.length ? gitState.changes.map((change, index) => <div className="git-change" key={`${change.path}-${index}`}><FileCode2 /><span title={change.path}>{change.path}</span><b>{change.status}</b></div>) : <div className="git-clean"><Check /> Working tree clean</div>}</div>}</>
  if (view === 'run') return <><div className="run-card"><button className="primary" onClick={running ? stopRun : run}>{running ? <Square /> : <Play />}{running ? 'Stop Program' : 'Run Active File'}</button><div className="run-config"><b>Local runtime execution</b><span>The selected file runs only when a matching runtime is found locally.</span></div><p className="muted">This panel does not provide a debugger or breakpoints.</p></div></>
  if (view === 'extensions') {
    return <ExtensionsSidebar extensions={extensions} query={extQuery} setQuery={setExtQuery} openExtension={openExtension} selected={selectedExtension} importVsix={importVsix} refresh={refreshExtensions} hosts={ideHosts} launchHost={launchHost} />
  }
  if (view === 'mirrors') return <><p className="muted pad">These buttons open external websites and require network access.</p><div className="mirror-list">{mirrors.map(item => <button className="mirror" key={item[0]} onClick={() => window.sahsha.openExternal(item[2])}><div><strong>{item[0]}</strong><p>{item[1]}</p></div><ExternalLink /></button>)}</div></>
  return null
}

function ExtensionsSidebar({ extensions, query, setQuery, openExtension, selected, importVsix, refresh, hosts, launchHost }) {
  const [filter, setFilter] = useState('all')
  const list = extensions.filter(item => {
    const text = `${item.name}${item.description}${item.source}${item.publisher}`.toLowerCase()
    return text.includes(query.toLowerCase()) && (filter === 'all' || item.compatibility === filter || (filter === 'active-snippets' && item.snippets?.length && item.enabled))
  })
  return <div className="extensions-sidebar">
    <div className="extension-toolbar"><button onClick={importVsix} title="Import snippets and metadata from VSIX"><Blocks /> Import VSIX</button><button onClick={refresh} title="Rescan supported local IDE folders"><RefreshCw /></button></div>
    <div className="searchbox"><Search /><input value={query} onChange={event => setQuery(event.target.value)} placeholder="Search installed extensions" /></div>
    <select className="extension-filter" value={filter} onChange={event => setFilter(event.target.value)}><option value="all">All detected ({extensions.length})</option><option value="active-snippets">Active snippets</option><option value="snippets-supported">Snippets supported</option><option value="host-required">Executable VS Code extensions</option><option value="external-only">JetBrains plugins</option><option value="metadata-only">Metadata only</option></select>
    <div className="extension-list">{list.map((item, index) => <button className={`extension ${selected?.path === item.path ? 'selected' : ''}`} onClick={() => openExtension(item)} key={`${item.source}-${item.path}-${index}`}><div className="ext-icon">{item.name[0]?.toUpperCase()}</div><div><strong>{item.name}</strong><p>{item.description || item.id}</p><small>{item.source} · v{item.version}</small><span className={`compat-dot ${item.compatibility}`}>{item.compatibility === 'snippets-supported' ? `${item.snippets.length} snippets` : item.compatibility === 'host-required' ? (item.snippets?.length ? `${item.snippets.length} snippets; runtime external` : 'Runtime external only') : item.compatibility === 'external-only' ? 'JetBrains only' : 'Metadata only'}</span></div>{item.snippets?.length ? <i className={item.enabled ? 'enabled' : ''} title={item.enabled ? 'Snippets active' : 'Snippets disabled'} /> : <i title="No in-process feature active" />}</button>)}</div>
    <div className="host-strip"><b>DETECTED IDE LAUNCHERS</b>{hosts.length ? hosts.map(host => <button key={host.command} onClick={() => launchHost(host)}><ExternalLink /> Open {host.name}</button>) : <span>No supported IDE command was found in PATH.</span>}</div>
  </div>
}

function SettingsEditor({ settings, update, reset }) {
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('All')
  const categories = ['All', ...new Set(settingDefinitions.map(item => item[0]))]
  const visible = settingDefinitions.filter(item => (category === 'All' || item[0] === category) && `${item[1]} ${item[2]} ${item[3]}`.toLowerCase().includes(query.toLowerCase()))
  return <div className="settings-editor">
    <header className="settings-header"><div><h1>Settings</h1><p>Customize Sahsha across the workbench, editor, files, terminal and extensions.</p></div><button className="settings-reset" onClick={reset}><RefreshCw /> Reset All</button></header>
    <div className="settings-search"><Search /><input autoFocus value={query} onChange={event => setQuery(event.target.value)} placeholder={`Search ${settingDefinitions.length} implemented settings`} /><kbd>Ctrl ,</kbd></div>
    <div className="settings-layout"><nav>{categories.map(item => <button className={category === item ? 'active' : ''} key={item} onClick={() => setCategory(item)}>{item}<span>{item === 'All' ? settingDefinitions.length : settingDefinitions.filter(x => x[0] === item).length}</span></button>)}</nav>
      <div className="settings-content"><div className="settings-count">{visible.length} settings found</div>{visible.map(definition => <SettingRow key={definition[1]} definition={definition} value={settings[definition[1]]} update={update} modified={settings[definition[1]] !== defaultSettings[definition[1]]} />)}{!visible.length && <div className="settings-empty"><Search /><h3>No settings found</h3><p>Try a different search term or category.</p></div>}</div>
    </div>
  </div>
}

function SettingRow({ definition, value, update, modified }) {
  const [category, key, title, description, type, options] = definition
  let control
  if (type === 'boolean') control = <label className="switch"><input type="checkbox" checked={Boolean(value)} onChange={event => update(key, event.target.checked)} /><span /></label>
  else if (type === 'select') control = <select value={value} onChange={event => update(key, event.target.value)}>{options.map(([optionValue, label]) => <option value={optionValue} key={optionValue}>{label}</option>)}</select>
  else if (type === 'number') control = <div className="number-control"><input type="number" min={options[0]} max={options[1]} value={value} onChange={event => update(key, Math.max(options[0], Math.min(options[1], Number(event.target.value))))} /><span>{options[0]}–{options[1]}</span></div>
  else if (type === 'color') control = <div className="color-control"><input type="color" value={value} onChange={event => update(key, event.target.value)} /><code>{value}</code></div>
  else control = <input className="setting-text" value={value} onChange={event => update(key, event.target.value)} />
  return <section className={`setting-row ${modified ? 'modified' : ''}`}><div className="setting-copy"><div><code>{category.toLowerCase()}.{key}</code>{modified && <b>Modified</b>}</div><h3>{title}</h3><p>{description}</p></div><div className="setting-control">{control}{modified && <button title="Reset setting" onClick={() => update(key, defaultSettings[key])}><RefreshCw /></button>}</div></section>
}

function ExtensionDetails({ extension, toggle, hosts, workspace, launchHost }) {
  const [tab, setTab] = useState('Overview')
  const source = extension.source.toLowerCase()
  const compatibleHosts = hosts.filter(host => {
    const name = host.name.toLowerCase()
    if (source.includes('visual studio code') || source === 'vs code') return name === 'vs code'
    if (source.includes('cursor')) return name === 'cursor'
    if (source.includes('windsurf')) return name === 'windsurf'
    if (source.includes('vscodium')) return name === 'vscodium'
    if (source.includes('intellij') || source.includes('idea')) return name.includes('intellij')
    if (source.includes('pycharm')) return name.includes('pycharm')
    if (source.includes('webstorm')) return name.includes('webstorm')
    return false
  })
  const snippetCount = extension.snippets?.length || 0
  return <div className="extension-details">
    <header className="extension-hero"><div className="extension-logo">{extension.name[0]?.toUpperCase()}</div><div className="extension-title"><h1>{extension.name}</h1><p>{extension.description || 'No description provided by the extension.'}</p><div className="extension-meta"><b>{extension.publisher}</b><span>v{extension.version}</span><span>{extension.source}</span><span className={`compat-badge ${extension.compatibility}`}>{extension.compatibilityLabel}</span></div><div className="extension-actions">{snippetCount > 0 && <button className="primary" onClick={toggle}>{extension.enabled ? <Check /> : <Blocks />}{extension.enabled ? `${snippetCount} snippets active` : `Enable ${snippetCount} snippets`}</button>}{compatibleHosts.map(host => <button key={host.command} onClick={() => launchHost(host)}><ExternalLink /> Open installed host: {host.name}</button>)}</div></div></header>
    <nav className="extension-tabs">{['Overview', 'Contributions', 'Compatibility'].map(item => <button key={item} className={tab === item ? 'active' : ''} onClick={() => setTab(item)}>{item}</button>)}</nav>
    <div className="extension-detail-body">{tab === 'Overview' && <><section className="detail-card"><h2>About this extension</h2><p>{extension.description || 'No description provided by the extension manifest.'}</p><dl><dt>Identifier</dt><dd>{extension.id}</dd><dt>Installed path</dt><dd><code>{extension.path}</code></dd><dt>Engine</dt><dd>{extension.engine || 'Not specified in detected metadata'}</dd><dt>Workspace</dt><dd>{workspace?.root || 'No folder open'}</dd></dl></section><section className="security-note"><Bug /><div><h3>Extension isolation</h3><p>Sahsha never executes extension runtime code. Use the extension's original IDE host for its native APIs.</p></div></section></>}
      {tab === 'Contributions' && <section className="detail-card"><h2>Manifest declarations</h2><p>Items below are declarations found in the extension manifest. Only parsed snippets are executed inside Sahsha.</p>{extension.contributions?.length ? <div className="contribution-grid">{extension.contributions.map(item => <span key={item}><Check /> {item}</span>)}</div> : <p>No VS Code contribution keys were found.</p>}<h3>Actually integrated</h3><p>{snippetCount ? `${snippetCount} snippet entries are parsed and offered by Monaco when enabled.` : 'No feature from this extension is executed inside Sahsha.'}</p><h3>Activation events (not executed by Sahsha)</h3>{extension.activationEvents?.length ? <pre>{extension.activationEvents.join('\n')}</pre> : <p>No activation events reported.</p>}</section>}
      {tab === 'Compatibility' && <section className="detail-card"><h2>Verified compatibility report</h2><div className="compat-matrix"><div><b>Inside Sahsha / Monaco</b><span className={snippetCount ? 'yes' : 'no'}>{snippetCount ? `${snippetCount} parsed snippets` : 'No executable integration'}</span></div><div><b>Matching installed IDE host</b><span className={compatibleHosts.length ? 'yes' : 'no'}>{compatibleHosts.length ? compatibleHosts.map(host => host.name).join(', ') : 'CLI not detected or source unmatched'}</span></div><div><b>Extension runtime code</b><span className="no">Never executed by Sahsha</span></div><div><b>Local metadata access</b><span className="yes">Read from installed files</span></div></div><p className="compat-explanation">Opening a detected IDE only launches that product with the current workspace. It does not convert, install, or emulate an extension. VS Code Node extensions and JetBrains JVM plugins execute only if their original IDE has them installed and enabled.</p></section>}</div>
  </div>
}

function Empty({ text, action, click }) { return <div className="empty"><p>{text}</p><button className="primary" onClick={click}>{action}</button></div> }
function Welcome({ openFolder, openFile, mirror, assistant, settings }) {
  return <div className="welcome"><div className="welcome-hero"><span className="welcome-mark"><Braces /></span><div><h1>Sahsha IDLE++</h1><h2>Local-first development workbench</h2></div></div><div className="welcome-grid"><section><h3>Implemented actions</h3><button onClick={openFile}><FileCode2 /> Open File…</button><button onClick={openFolder}><FolderOpen /> Open Folder…</button></section><section><h3>Tools</h3><button onClick={settings}><Settings /> Implemented Settings</button><button onClick={assistant}><Search /> Static Workspace Index</button><button onClick={mirror}><RadioTower /> Open Online Mirror Links</button></section></div><div className="walkthrough"><span><Check /></span><div><strong>No simulated controls</strong><p>Unavailable features are omitted. External runtimes and websites are identified explicitly.</p></div><ChevronRight /></div><div className="shortcut-row"><kbd>Ctrl P</kbd><span>Quick Open</span><kbd>Ctrl Shift P</kbd><span>Commands</span><kbd>Ctrl ,</kbd><span>Settings</span></div></div>
}
function BottomPanel({ height, fontSize, tab, setTab, problems, output, terminal, input, setInput, runTerminal, running, stopRun, close, dock, maximized, maximize, move, dragStart, dragEnd }) {
  const selectedTab = tab === 'DEBUG CONSOLE' ? 'PROBLEMS' : tab
  return <section className={`panel panel-${dock} ${maximized ? 'maximized' : ''}`} style={{ height }}><div className="panel-tabs"><button className="panel-grip" draggable onDragStart={dragStart} onDragEnd={dragEnd} title="Drag to move panel"><MoreHorizontal /></button>{['PROBLEMS', 'OUTPUT', 'TERMINAL'].map(item => <button className={selectedTab === item ? 'active' : ''} onClick={() => setTab(item)} key={item}>{item}{item === 'PROBLEMS' && problems.length ? ` (${problems.length})` : ''}</button>)}<span />{running && <button className="panel-stop" onClick={stopRun}><Square /> Stop</button>}<button title={`Move panel to ${dock === 'top' ? 'bottom' : 'top'}`} onClick={move}><PanelBottom /></button><button title={maximized ? 'Restore panel size' : 'Maximize panel'} onClick={maximize}><Square /></button><button title="Collapse panel" onClick={close}><X /></button></div><div className="panel-body" style={{ fontSize }}>{selectedTab === 'TERMINAL' ? <><pre>{terminal || 'Sahsha integrated terminal · local shell\n'}</pre><div className="term-line"><b>PS ›</b><input autoFocus value={input} onChange={event => setInput(event.target.value)} onKeyDown={event => event.key === 'Enter' && runTerminal()} /></div></> : selectedTab === 'OUTPUT' ? <pre>{output}</pre> : problems.length ? <div className="problem-list">{problems.map((problem, index) => <div key={`${problem.line}-${problem.column}-${index}`}><span className={problem.severity >= 8 ? 'error' : 'warning'}>{problem.severity >= 8 ? 'Error' : 'Warning'}</span><b>Ln {problem.line}:{problem.column}</b><p>{problem.message}</p><small>{problem.source}</small></div>)}</div> : <pre>No Monaco diagnostics are currently reported for the active model.</pre>}</div></section>
}
function Palette({ title, items, close }) {
  const [query, setQuery] = useState('')
  const shown = items.filter(item => item[0].toLowerCase().includes(query.toLowerCase())).slice(0, 14)
  return <div className="overlay" onMouseDown={close}><div className="palette" onMouseDown={event => event.stopPropagation()}><div className="palette-input"><ChevronRight /><input autoFocus placeholder={title} value={query} onChange={event => setQuery(event.target.value)} onKeyDown={event => { if (event.key === 'Enter' && shown[0]) { shown[0][1](); close() } }} /></div><div>{shown.map((item, index) => <button key={item[0]} className={index === 0 ? 'selected' : ''} onClick={() => { item[1](); close() }}><FileCode2 /><span>{item[0]}</span></button>)}</div></div></div>
}

createRoot(document.getElementById('root')).render(<App />)
