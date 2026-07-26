const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('sahsha', {
  window: action => ipcRenderer.invoke('window-action', action),
  openFolder: () => ipcRenderer.invoke('open-folder'),
  openFileDialog: () => ipcRenderer.invoke('open-file-dialog'),
  readFile: path => ipcRenderer.invoke('read-file', path),
  saveFile: (path, content) => ipcRenderer.invoke('save-file', { path, content }),
  loadSession: () => ipcRenderer.invoke('load-session'),
  saveSession: session => ipcRenderer.invoke('save-session', session),
  saveSessionSync: session => ipcRenderer.sendSync('save-session-sync', session),
  restoreWorkspace: root => ipcRenderer.invoke('restore-workspace', root),
  tree: path => ipcRenderer.invoke('read-tree', path),
  languageIndex: root => ipcRenderer.invoke('language-index', root),
  diagnoseSource: (path, content, language) => ipcRenderer.invoke('diagnose-source', { path, content, language }),
  runFile: path => ipcRenderer.invoke('run-file', path),
  stopRun: () => ipcRenderer.invoke('stop-run'),
  terminal: (command, cwd) => ipcRenderer.invoke('terminal-command', { command, cwd }),
  gitStatus: root => ipcRenderer.invoke('git-status', root),
  extensions: () => ipcRenderer.invoke('scan-extensions'),
  importVsix: () => ipcRenderer.invoke('import-vsix'),
  setExtensionEnabled: (id, enabled) => ipcRenderer.invoke('set-extension-enabled', { id, enabled }),
  ideHosts: () => ipcRenderer.invoke('detect-ide-hosts'),
  launchIdeHost: (command, workspace) => ipcRenderer.invoke('launch-ide-host', { command, workspace }),
  openExternal: url => ipcRenderer.invoke('open-external', url),
  onRunOutput: callback => {
    const listener = (_event, payload) => callback(payload)
    ipcRenderer.on('run-output', listener)
    return () => ipcRenderer.removeListener('run-output', listener)
  },
  platform: process.platform
})
