const { app, BrowserWindow, dialog, ipcMain, shell } = require('electron')
const { spawn, execFile } = require('node:child_process')
const fs = require('node:fs/promises')
const fsSync = require('node:fs')
const path = require('node:path')
const os = require('node:os')
const { promisify } = require('node:util')

const execFileAsync = promisify(execFile)
let win
let activeProcess = null
let sessionRevision = 0

const ignored = new Set(['node_modules', '.git', '__pycache__', 'dist', 'build', '.venv', 'venv', 'target', 'bin', 'obj'])
const sourceExtensions = new Set([
  '.py', '.pyw', '.js', '.jsx', '.mjs', '.cjs', '.ts', '.tsx', '.java', '.c', '.h', '.cpp', '.cc', '.cxx', '.hpp',
  '.cs', '.go', '.rs', '.rb', '.php', '.lua', '.swift', '.kt', '.kts', '.dart', '.r', '.pl', '.sh', '.ps1',
  '.sql', '.html', '.css', '.scss', '.less', '.vue', '.svelte', '.json', '.yaml', '.yml', '.xml', '.md'
])

function createWindow() {
  const smokeTest = process.env.SAHSHA_SMOKE_TEST === '1'
  win = new BrowserWindow({
    width: 1500,
    height: 940,
    minWidth: 920,
    minHeight: 620,
    frame: false,
    backgroundColor: '#0d1117',
    show: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.cjs'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true
    }
  })
  process.env.VITE_DEV_SERVER_URL
    ? win.loadURL(process.env.VITE_DEV_SERVER_URL)
    : win.loadFile(path.join(__dirname, '..', 'dist', 'index.html'))
  if (smokeTest) win.webContents.once('did-finish-load', () => setTimeout(async () => {
    try {
      const smokeRoot = JSON.stringify(path.join(__dirname, '..'))
      const ready = await win.webContents.executeJavaScript(`(async () => {
        const nodes = await window.sahsha.tree(${smokeRoot})
        const source = nodes.find(node => node.name === 'src' && node.directory)
        return Boolean(
          document.querySelector('.app-shell') &&
          document.querySelector('.tabs') &&
          window.sahsha &&
          typeof window.sahsha.loadSession === 'function' &&
          typeof window.sahsha.saveSessionSync === 'function' &&
          typeof window.sahsha.diagnoseSource === 'function' &&
          source && source.children === null &&
          nodes.some(node => node.name === 'package.json' && !node.directory)
        )
      })()`)
      if (!ready) return app.exit(1)
      app.quit()
    } catch { app.exit(1) }
  }, 800))
  else win.once('ready-to-show', () => win.show())
}

app.whenReady().then(createWindow)
app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit() })

ipcMain.handle('window-action', (_event, action) => {
  if (action === 'minimize') win.minimize()
  if (action === 'maximize') win.isMaximized() ? win.unmaximize() : win.maximize()
  if (action === 'close') win.close()
})

async function buildTree(root) {
  let entries = await fs.readdir(root, { withFileTypes: true })
  entries = entries
    .sort((a, b) => Number(b.isDirectory()) - Number(a.isDirectory()) || a.name.localeCompare(b.name))
  return entries.map(entry => {
    const filePath = path.join(root, entry.name)
    return {
      name: entry.name,
      path: filePath,
      directory: entry.isDirectory(),
      children: entry.isDirectory() ? null : undefined
    }
  })
}

ipcMain.handle('open-folder', async () => {
  const result = await dialog.showOpenDialog(win, {
    title: 'Open Project Folder',
    buttonLabel: 'Open Folder',
    properties: ['openDirectory']
  })
  if (result.canceled) return null
  const root = result.filePaths[0]
  return { root, name: path.basename(root), children: await buildTree(root) }
})
ipcMain.handle('read-tree', (_event, root) => buildTree(root))
ipcMain.handle('open-file-dialog', async () => {
  const result = await dialog.showOpenDialog(win, { properties: ['openFile'] })
  return result.canceled ? null : result.filePaths[0]
})
ipcMain.handle('read-file', async (_event, file) => ({ path: file, content: await fs.readFile(file, 'utf8') }))
ipcMain.handle('save-file', async (_event, payload) => {
  await fs.writeFile(payload.path, payload.content, 'utf8')
  return true
})

function sessionPath() {
  return path.join(app.getPath('userData'), 'workbench-session.json')
}

function normalizeSession(session) {
  if (!session || typeof session !== 'object') return null
  const openTabs = Array.isArray(session.openTabs) ? session.openTabs.filter(item => typeof item === 'string').slice(0, 100) : []
  const dirtyDocuments = {}
  if (session.dirtyDocuments && typeof session.dirtyDocuments === 'object') {
    for (const file of openTabs) {
      if (typeof session.dirtyDocuments[file] === 'string') dirtyDocuments[file] = session.dirtyDocuments[file]
    }
  }
  return {
    version: 1,
    workspaceRoot: typeof session.workspaceRoot === 'string' ? session.workspaceRoot : null,
    openTabs,
    active: openTabs.includes(session.active) ? session.active : openTabs.at(-1) || null,
    dirtyDocuments
  }
}

ipcMain.handle('load-session', async () => {
  try { return normalizeSession(JSON.parse(await fs.readFile(sessionPath(), 'utf8'))) }
  catch { return null }
})
ipcMain.handle('save-session', async (_event, session) => {
  const normalized = normalizeSession(session)
  if (!normalized) return false
  const revision = ++sessionRevision
  await fs.mkdir(path.dirname(sessionPath()), { recursive: true })
  const temporary = `${sessionPath()}.${process.pid}.${revision}.tmp`
  await fs.writeFile(temporary, JSON.stringify(normalized), 'utf8')
  if (revision !== sessionRevision) { await fs.rm(temporary, { force: true }); return true }
  try { fsSync.renameSync(temporary, sessionPath()) }
  catch {
    fsSync.rmSync(sessionPath(), { force: true })
    fsSync.renameSync(temporary, sessionPath())
  }
  return true
})
ipcMain.on('save-session-sync', (event, session) => {
  try {
    sessionRevision += 1
    const normalized = normalizeSession(session)
    if (!normalized) throw new Error('Invalid session payload.')
    fsSync.mkdirSync(path.dirname(sessionPath()), { recursive: true })
    fsSync.writeFileSync(sessionPath(), JSON.stringify(normalized), 'utf8')
    event.returnValue = true
  } catch { event.returnValue = false }
})
ipcMain.handle('restore-workspace', async (_event, root) => {
  if (typeof root !== 'string' || !root) return null
  try {
    const stat = await fs.stat(root)
    if (!stat.isDirectory()) return null
    return { root, name: path.basename(root), children: await buildTree(root) }
  } catch { return null }
})
ipcMain.handle('open-external', (_event, url) => shell.openExternal(url))

function languageForFile(file) {
  const ext = path.extname(file).toLowerCase()
  return ({
    '.py': 'python', '.pyw': 'python', '.js': 'javascript', '.jsx': 'javascript', '.mjs': 'javascript', '.cjs': 'javascript',
    '.ts': 'typescript', '.tsx': 'typescript', '.java': 'java', '.c': 'c', '.h': 'c', '.cpp': 'cpp', '.cc': 'cpp',
    '.cxx': 'cpp', '.hpp': 'cpp', '.cs': 'csharp', '.go': 'go', '.rs': 'rust', '.rb': 'ruby', '.php': 'php',
    '.lua': 'lua', '.swift': 'swift', '.kt': 'kotlin', '.kts': 'kotlin', '.dart': 'dart', '.r': 'r', '.pl': 'perl',
    '.sh': 'shell', '.ps1': 'powershell', '.sql': 'sql', '.html': 'html', '.css': 'css', '.scss': 'scss',
    '.less': 'less', '.vue': 'vue', '.svelte': 'svelte', '.json': 'json', '.yaml': 'yaml', '.yml': 'yaml',
    '.xml': 'xml', '.md': 'markdown'
  })[ext] || 'plaintext'
}

async function collectWorkspaceFiles(root, limit = 350) {
  const files = []
  async function walk(folder, depth) {
    if (depth > 8 || files.length >= limit) return
    let entries = []
    try { entries = await fs.readdir(folder, { withFileTypes: true }) } catch { return }
    for (const entry of entries) {
      if (files.length >= limit || ignored.has(entry.name) || entry.name.startsWith('.git')) continue
      const candidate = path.join(folder, entry.name)
      if (entry.isDirectory()) await walk(candidate, depth + 1)
      else if (sourceExtensions.has(path.extname(entry.name).toLowerCase())) files.push(candidate)
    }
  }
  await walk(root, 0)
  return files
}

function addWords(target, text) {
  for (const match of text.matchAll(/[A-Za-z_$][\w$]{2,}/g)) target.add(match[0])
}

async function packageLibraries(root) {
  const libraries = new Set()
  const read = async name => { try { return await fs.readFile(path.join(root, name), 'utf8') } catch { return '' } }
  try {
    const pkg = JSON.parse(await read('package.json'))
    Object.keys({ ...(pkg.dependencies || {}), ...(pkg.devDependencies || {}), ...(pkg.peerDependencies || {}) }).forEach(x => libraries.add(x))
  } catch {}
  ;(await read('requirements.txt')).split(/\r?\n/).forEach(line => {
    const name = line.trim().match(/^([A-Za-z0-9_.-]+)/)?.[1]
    if (name) libraries.add(name.replace(/-/g, '_'))
  })
  for (const manifest of ['pyproject.toml', 'Cargo.toml', 'go.mod', 'composer.json']) addWords(libraries, await read(manifest))
  return libraries
}

async function localDefinitionWords(root, libraries) {
  const typed = new Set()
  const python = new Set()
  for (const library of [...libraries].slice(0, 120)) {
    const packageRoot = path.join(root, 'node_modules', ...library.split('/'))
    try {
      const manifest = JSON.parse(await fs.readFile(path.join(packageRoot, 'package.json'), 'utf8'))
      const declarations = manifest.types || manifest.typings || 'index.d.ts'
      const declarationPath = path.resolve(packageRoot, declarations)
      const stat = await fs.stat(declarationPath)
      if (stat.size <= 1_000_000) addWords(typed, await fs.readFile(declarationPath, 'utf8'))
    } catch {}
  }
  const stubRoots = process.platform === 'win32'
    ? [path.join(root, '.venv', 'Lib', 'site-packages'), path.join(root, 'venv', 'Lib', 'site-packages')]
    : [path.join(root, '.venv', 'lib'), path.join(root, 'venv', 'lib')]
  for (const stubRoot of stubRoots) {
    let entries = []
    try { entries = await fs.readdir(stubRoot, { withFileTypes: true }) } catch { continue }
    for (const entry of entries.slice(0, 180)) {
      const candidate = entry.isDirectory() ? path.join(stubRoot, entry.name, '__init__.pyi') : path.join(stubRoot, entry.name)
      if (!candidate.endsWith('.pyi')) continue
      try {
        const stat = await fs.stat(candidate)
        if (stat.size <= 700_000) addWords(python, await fs.readFile(candidate, 'utf8'))
      } catch {}
    }
  }
  return { typed: [...typed].slice(0, 7000), python: [...python].slice(0, 7000) }
}

ipcMain.handle('language-index', async (_event, root) => {
  if (!root) return { shared: [], byLanguage: {}, libraries: [] }
  const shared = new Set()
  const byLanguage = {}
  const files = await collectWorkspaceFiles(root)
  let cursor = 0
  const indexFile = async file => {
    try {
      const stat = await fs.stat(file)
      if (stat.size > 700_000) return
      const text = await fs.readFile(file, 'utf8')
      const lang = languageForFile(file)
      const words = byLanguage[lang] || (byLanguage[lang] = new Set())
      addWords(words, text)
      const declarations = text.match(/(?:class|interface|type|enum|def|function|func|fn|const|let|var|struct|trait|module|namespace)\s+([A-Za-z_$][\w$]*)/g) || []
      declarations.forEach(item => addWords(shared, item))
    } catch {}
  }
  const workers = Array.from({ length: Math.min(12, files.length) }, async () => {
    while (cursor < files.length) {
      const file = files[cursor++]
      await indexFile(file)
    }
  })
  await Promise.all(workers)
  const libraries = await packageLibraries(root)
  const definitions = await localDefinitionWords(root, libraries)
  const jsWords = byLanguage.javascript || (byLanguage.javascript = new Set())
  const tsWords = byLanguage.typescript || (byLanguage.typescript = new Set())
  const pyWords = byLanguage.python || (byLanguage.python = new Set())
  definitions.typed.forEach(word => { jsWords.add(word); tsWords.add(word) })
  definitions.python.forEach(word => pyWords.add(word))
  libraries.forEach(x => shared.add(x))
  return {
    shared: [...shared].slice(0, 2500),
    byLanguage: Object.fromEntries(Object.entries(byLanguage).map(([key, value]) => [key, [...value].slice(0, 5000)])),
    libraries: [...libraries].slice(0, 1000),
    files: files.length
  }
})

async function executable(candidates) {
  for (const candidate of candidates) {
    try {
      const lookup = process.platform === 'win32' ? 'where.exe' : 'which'
      const { stdout } = await execFileAsync(lookup, [candidate], { timeout: 2500, windowsHide: true })
      const found = stdout.split(/\r?\n/).find(Boolean)
      if (found) return found.trim()
    } catch {}
  }
  return null
}

function runPythonSyntaxCheck(command, content) {
  return new Promise(resolve => {
    const checker = [
      'import json, sys',
      'source = sys.stdin.read()',
      'try:',
      '    compile(source, "<editor>", "exec")',
      'except SyntaxError as exc:',
      '    print(json.dumps({"message": exc.msg, "line": exc.lineno or 1, "column": exc.offset or 1, "endLine": exc.end_lineno or exc.lineno or 1, "endColumn": exc.end_offset or (exc.offset or 1) + 1}))'
    ].join('\n')
    const child = spawn(command, ['-c', checker], { shell: false, windowsHide: true })
    let stdout = ''
    child.stdout.on('data', data => { stdout += data.toString() })
    child.once('error', () => resolve([]))
    child.once('close', () => {
      try {
        const diagnostic = JSON.parse(stdout.trim())
        resolve([{ ...diagnostic, severity: 8, source: 'Python syntax' }])
      } catch { resolve([]) }
    })
    child.stdin.end(content)
  })
}

let pythonExecutablePromise = null
ipcMain.handle('diagnose-source', async (_event, { language, content }) => {
  if (language !== 'python' || typeof content !== 'string') return []
  pythonExecutablePromise ||= executable(['python', 'python3'])
  const python = await pythonExecutablePromise
  return python ? runPythonSyntaxCheck(python, content) : []
})

function emitRun(type, text) {
  if (win && !win.isDestroyed()) win.webContents.send('run-output', { type, text })
}

function spawnAndWait(command, args, cwd) {
  return new Promise(resolve => {
    const child = spawn(command, args, { cwd, shell: false, windowsHide: true })
    activeProcess = child
    child.stdout.on('data', data => emitRun('stdout', data.toString()))
    child.stderr.on('data', data => emitRun('stderr', data.toString()))
    child.on('error', error => { emitRun('stderr', `${error.message}\n`); resolve(-1) })
    child.on('close', code => { if (activeProcess === child) activeProcess = null; resolve(code ?? -1) })
  })
}

async function localNodeTool(file, tool) {
  let folder = path.dirname(file)
  while (true) {
    const suffix = process.platform === 'win32' ? `${tool}.cmd` : tool
    const candidate = path.join(folder, 'node_modules', '.bin', suffix)
    try { await fs.access(candidate); return candidate } catch {}
    const parent = path.dirname(folder)
    if (parent === folder) return null
    folder = parent
  }
}

async function interpretedRunner(ext, file) {
  const table = {
    '.py': [['python', 'python3', 'py'], []], '.pyw': [['python', 'python3', 'py'], []],
    '.js': [['node', 'bun'], []], '.mjs': [['node', 'bun'], []], '.cjs': [['node', 'bun'], []],
    '.go': [['go'], ['run']], '.rb': [['ruby'], []], '.php': [['php'], []], '.lua': [['lua', 'luajit'], []],
    '.ps1': [['pwsh', 'powershell'], ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File']],
    '.sh': [['bash', 'sh'], []], '.pl': [['perl'], []], '.r': [['Rscript'], []], '.swift': [['swift'], []],
    '.dart': [['dart'], ['run']], '.kts': [['kotlinc'], ['-script']], '.java': [['java'], []]
  }
  const spec = table[ext]
  if (!spec) return null
  const command = await executable(spec[0])
  if (!command && ['.js', '.mjs'].includes(ext)) {
    const deno = await executable(['deno'])
    return deno ? [deno, ['run', file]] : { missing: 'node, bun, or deno' }
  }
  return command ? [command, [...spec[1], file]] : { missing: spec[0].join(' / ') }
}

ipcMain.handle('run-file', async (_event, file) => {
  if (activeProcess) return { ok: false, error: 'A program is already running. Stop it before starting another one.' }
  const ext = path.extname(file).toLowerCase()
  const cwd = path.dirname(file)
  if (['.html', '.htm'].includes(ext)) { await shell.openPath(file); return { ok: true, external: true } }

  let runner = await interpretedRunner(ext, file)
  if (ext === '.ts' || ext === '.tsx' || ext === '.jsx') {
    const tsx = await localNodeTool(file, 'tsx')
    const bun = await executable(['bun'])
    const deno = await executable(['deno'])
    runner = tsx ? [tsx, [file]] : bun ? [bun, [file]] : deno ? [deno, ['run', file]] : { missing: 'local tsx, bun, or deno' }
  }
  if (runner && !runner.missing) {
    const code = await spawnAndWait(runner[0], runner[1], cwd)
    emitRun('exit', `\nProcess exited with code ${code}\n`)
    return { ok: true, code }
  }

  const compiled = {
    '.c': [['gcc', 'clang'], []], '.cpp': [['g++', 'clang++'], []], '.cc': [['g++', 'clang++'], []],
    '.cxx': [['g++', 'clang++'], []], '.rs': [['rustc'], []]
  }[ext]
  if (compiled) {
    const compiler = await executable(compiled[0])
    if (!compiler) return { ok: false, error: `Offline runner unavailable: install ${compiled[0].join(' or ')} and add it to PATH.` }
    const output = path.join(os.tmpdir(), `sahsha-${path.basename(file, ext)}-${process.pid}${process.platform === 'win32' ? '.exe' : ''}`)
    const args = ext === '.rs' ? [file, '-o', output] : [file, '-o', output, ...compiled[1]]
    emitRun('stdout', `Compiling with ${path.basename(compiler)}…\n`)
    const compileCode = await spawnAndWait(compiler, args, cwd)
    if (compileCode !== 0) { emitRun('exit', `\nBuild failed with code ${compileCode}\n`); return { ok: true, code: compileCode } }
    const code = await spawnAndWait(output, [], cwd)
    emitRun('exit', `\nProcess exited with code ${code}\n`)
    fs.unlink(output).catch(() => {})
    return { ok: true, code }
  }

  if (ext === '.cs') {
    const dotnet = await executable(['dotnet'])
    let folder = cwd
    let project = null
    while (!project) {
      try { project = (await fs.readdir(folder)).find(x => x.endsWith('.csproj')); if (project) project = path.join(folder, project) } catch {}
      const parent = path.dirname(folder)
      if (parent === folder || folder === path.parse(folder).root) break
      folder = parent
    }
    if (dotnet && project) {
      const code = await spawnAndWait(dotnet, ['run', '--project', project], path.dirname(project))
      emitRun('exit', `\nProcess exited with code ${code}\n`)
      return { ok: true, code }
    }
    return { ok: false, error: 'Offline C# runner needs the .NET SDK and a .csproj project.' }
  }

  const missing = runner?.missing
  return { ok: false, error: missing
    ? `Offline runner unavailable: ${missing} was not found in PATH.`
    : `No offline runner is configured for ${ext || 'this file type'}.` }
})

ipcMain.handle('stop-run', () => {
  if (!activeProcess) return false
  if (process.platform === 'win32' && activeProcess.pid) {
    spawn('taskkill.exe', ['/pid', String(activeProcess.pid), '/T', '/F'], { windowsHide: true, shell: false })
  } else activeProcess.kill('SIGTERM')
  activeProcess = null
  emitRun('exit', '\nProcess stopped by user.\n')
  return true
})

ipcMain.handle('terminal-command', async (_event, { command, cwd }) => {
  const shellCommand = process.platform === 'win32' ? 'powershell.exe' : (process.env.SHELL || '/bin/sh')
  const args = process.platform === 'win32' ? ['-NoProfile', '-Command', command] : ['-lc', command]
  try {
    const { stdout, stderr } = await execFileAsync(shellCommand, args, { cwd: cwd || process.cwd(), timeout: 60_000, windowsHide: true })
    return { ok: true, output: stdout + stderr }
  } catch (error) {
    return { ok: false, output: (error.stdout || '') + (error.stderr || '') + error.message }
  }
})

ipcMain.handle('git-status', async (_event, root) => {
  if (!root) return { available: false, repository: false, branch: null, changes: [] }
  const git = await executable(['git'])
  if (!git) return { available: false, repository: false, branch: null, changes: [] }
  try {
    const { stdout } = await execFileAsync(git, ['status', '--porcelain=v1', '--branch'], { cwd: root, timeout: 8000, windowsHide: true, maxBuffer: 2 * 1024 * 1024 })
    const lines = stdout.split(/\r?\n/).filter(Boolean)
    const branchLine = lines.shift() || ''
    const branch = branchLine.replace(/^##\s*/, '').split(/\.\.\.|\s/)[0] || null
    const changes = lines.slice(0, 500).map(line => ({ status: line.slice(0, 2).trim() || '?', path: line.slice(3).trim() }))
    return { available: true, repository: true, branch, changes }
  } catch (error) {
    const message = String(error.stderr || error.message || '')
    return { available: true, repository: false, branch: null, changes: [], error: message.includes('not a git repository') ? null : message }
  }
})

async function manifests(root, source, scoped = false) {
  const out = []
  try {
    for (const entry of await fs.readdir(root, { withFileTypes: true })) {
      if (!entry.isDirectory()) continue
      if (scoped && entry.name.startsWith('@')) { out.push(...await manifests(path.join(root, entry.name), source)); continue }
      try {
        const folder = path.join(root, entry.name)
        const data = JSON.parse(await fs.readFile(path.join(folder, 'package.json'), 'utf8'))
        const contributionNames = Object.keys(data.contributes || {})
        const executableExtension = Boolean(data.main || data.browser)
        const portableSnippets = []
        for (const contribution of (data.contributes?.snippets || []).slice(0, 80)) {
          try {
            const snippetPath = path.resolve(folder, contribution.path)
            if (!snippetPath.startsWith(path.resolve(folder) + path.sep)) continue
            const snippetData = JSON.parse(await fs.readFile(snippetPath, 'utf8'))
            for (const [label, snippet] of Object.entries(snippetData).slice(0, 400)) {
              const prefix = Array.isArray(snippet.prefix) ? snippet.prefix[0] : snippet.prefix
              const body = Array.isArray(snippet.body) ? snippet.body.join('\n') : snippet.body
              if (prefix && body) portableSnippets.push({ language: contribution.language, label, prefix, body, description: snippet.description || label })
            }
          } catch {}
        }
        const snippetSupport = portableSnippets.length > 0
        out.push({
          name: data.displayName || data.name || entry.name,
          id: `${data.publisher || 'npm'}.${data.name || entry.name}`,
          version: data.version || '?', description: data.description || '', source, path: folder,
          publisher: data.publisher || source,
          categories: data.categories || [],
          contributions: contributionNames,
          snippets: portableSnippets,
          activationEvents: data.activationEvents || [],
          engine: data.engines?.vscode || null,
          compatibility: executableExtension ? 'host-required' : snippetSupport ? 'snippets-supported' : 'metadata-only',
          compatibilityLabel: executableExtension ? (snippetSupport ? `${portableSnippets.length} snippets supported; runtime only in ${source}` : `Executable only in ${source}`) : snippetSupport ? `${portableSnippets.length} snippets supported in Sahsha` : 'Detected metadata; no executable integration'
        })
      } catch {}
    }
  } catch {}
  return out
}

async function extensionState() {
  try { return JSON.parse(await fs.readFile(path.join(app.getPath('userData'), 'extension-state.json'), 'utf8')) } catch { return {} }
}

async function saveExtensionState(state) {
  await fs.writeFile(path.join(app.getPath('userData'), 'extension-state.json'), JSON.stringify(state, null, 2), 'utf8')
}

async function jetBrainsPlugins() {
  const out = []
  const vendorRoot = path.join(process.env.APPDATA || path.join(os.homedir(), 'AppData', 'Roaming'), 'JetBrains')
  let products = []
  try { products = await fs.readdir(vendorRoot, { withFileTypes: true }) } catch { return out }
  for (const product of products.filter(x => x.isDirectory())) {
    const pluginsRoot = path.join(vendorRoot, product.name, 'plugins')
    let plugins = []
    try { plugins = await fs.readdir(pluginsRoot, { withFileTypes: true }) } catch { continue }
    for (const plugin of plugins.filter(x => x.isDirectory())) {
      const pluginRoot = path.join(pluginsRoot, plugin.name)
      let xml = ''
      try { xml = await fs.readFile(path.join(pluginRoot, 'META-INF', 'plugin.xml'), 'utf8') } catch {
        try {
          const lib = (await fs.readdir(path.join(pluginRoot, 'lib'))).find(x => x.endsWith('.xml'))
          if (lib) xml = await fs.readFile(path.join(pluginRoot, 'lib', lib), 'utf8')
        } catch {}
      }
      const tag = name => xml.match(new RegExp(`<${name}[^>]*>([\\s\\S]*?)<\\/${name}>`, 'i'))?.[1]?.replace(/<[^>]+>/g, '').trim()
      out.push({
        name: tag('name') || plugin.name,
        id: tag('id') || `jetbrains.${plugin.name}`,
        version: tag('version') || '?',
        description: tag('description') || `Installed for ${product.name}`,
        publisher: tag('vendor') || 'JetBrains ecosystem', source: product.name, path: pluginRoot,
        categories: ['JetBrains'], contributions: [], activationEvents: [], engine: 'IntelliJ Platform',
        compatibility: 'external-only', compatibilityLabel: `Not executable in Sahsha; installed in ${product.name}`
      })
    }
  }
  return out
}

ipcMain.handle('scan-extensions', async () => {
  const home = os.homedir()
  let all = []
  for (const [source, root] of [
    ['VS Code', path.join(home, '.vscode', 'extensions')], ['Cursor', path.join(home, '.cursor', 'extensions')],
    ['VSCodium', path.join(home, '.vscode-oss', 'extensions')], ['Windsurf', path.join(home, '.windsurf', 'extensions')],
    ['Sahsha VSIX', path.join(app.getPath('userData'), 'imported-extensions')]
  ]) all.push(...await manifests(root, source))
  all.push(...await jetBrainsPlugins())
  const state = await extensionState()
  const unique = new Map()
  for (const item of all) if (!unique.has(`${item.source}:${item.id}`)) unique.set(`${item.source}:${item.id}`, { ...item, enabled: state[item.id] !== false })
  return [...unique.values()].sort((a, b) => a.name.localeCompare(b.name))
})

ipcMain.handle('set-extension-enabled', async (_event, { id, enabled }) => {
  const state = await extensionState()
  state[id] = Boolean(enabled)
  await saveExtensionState(state)
  return true
})

ipcMain.handle('import-vsix', async () => {
  const selected = await dialog.showOpenDialog(win, { title: 'Import VS Code Extension', filters: [{ name: 'VS Code Extension', extensions: ['vsix'] }], properties: ['openFile'] })
  if (selected.canceled) return null
  const archive = selected.filePaths[0]
  const tar = await executable(['tar'])
  if (!tar) throw new Error('A local tar/bsdtar executable is required to unpack VSIX files offline.')
  const importedRoot = path.resolve(app.getPath('userData'), 'imported-extensions')
  const tempRoot = path.resolve(app.getPath('temp'), `sahsha-vsix-${process.pid}-${Date.now()}`)
  await fs.mkdir(importedRoot, { recursive: true })
  await fs.mkdir(tempRoot, { recursive: true })
  try {
    await execFileAsync(tar, ['-xf', archive, '-C', tempRoot], { timeout: 60_000, windowsHide: true, maxBuffer: 10 * 1024 * 1024 })
    const extracted = path.join(tempRoot, 'extension')
    const data = JSON.parse(await fs.readFile(path.join(extracted, 'package.json'), 'utf8'))
    const safeId = `${data.publisher || 'local'}.${data.name || path.basename(archive, '.vsix')}`.replace(/[^A-Za-z0-9._-]/g, '-')
    const target = path.resolve(importedRoot, `${safeId}-${data.version || '0'}`)
    if (!target.startsWith(importedRoot + path.sep)) throw new Error('Unsafe VSIX destination path.')
    await fs.rm(target, { recursive: true, force: true })
    await fs.cp(extracted, target, { recursive: true })
    return { ok: true, id: safeId, name: data.displayName || data.name, version: data.version || '?' }
  } finally {
    if (tempRoot.startsWith(path.resolve(app.getPath('temp')) + path.sep)) await fs.rm(tempRoot, { recursive: true, force: true }).catch(() => {})
  }
})

const hostCandidates = [
  ['VS Code', ['code', 'code-insiders'], 'vscode'], ['Cursor', ['cursor'], 'vscode'],
  ['Windsurf', ['windsurf'], 'vscode'], ['VSCodium', ['codium'], 'vscode'],
  ['IntelliJ IDEA', ['idea64', 'idea'], 'jetbrains'], ['PyCharm', ['pycharm64', 'pycharm'], 'jetbrains'],
  ['WebStorm', ['webstorm64', 'webstorm'], 'jetbrains']
]

ipcMain.handle('detect-ide-hosts', async () => {
  const hosts = []
  for (const [name, candidates, family] of hostCandidates) {
    const command = await executable(candidates)
    if (command) hosts.push({ name, command, family })
  }
  return hosts
})

ipcMain.handle('launch-ide-host', async (_event, { command, workspace }) => {
  const known = (await Promise.all(hostCandidates.map(async ([, candidates]) => executable(candidates)))).filter(Boolean)
  const resolved = path.resolve(command)
  if (!known.some(item => path.resolve(item) === resolved)) throw new Error('Untrusted IDE host command.')
  await new Promise((resolve, reject) => {
    const child = spawn(command, workspace ? [workspace] : [], { detached: true, stdio: 'ignore', windowsHide: false, shell: false })
    child.once('error', reject)
    child.once('spawn', () => { child.unref(); resolve() })
  })
  return true
})
