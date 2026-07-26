const fs = require('node:fs')
const path = require('node:path')
const { spawn } = require('node:child_process')

const root = path.resolve(__dirname, '..')
const electronPackage = path.join(root, 'node_modules', 'electron')
const pathFile = path.join(electronPackage, 'path.txt')
let electronBinary = null

try {
  const binaryName = fs.readFileSync(pathFile, 'utf8').trim()
  const candidate = path.join(electronPackage, 'dist', binaryName)
  if (binaryName && fs.existsSync(candidate)) electronBinary = candidate
} catch {}

function run(command, args) {
  const env = { ...process.env }
  if (command === electronBinary) delete env.ELECTRON_RUN_AS_NODE
  const child = spawn(command, args, { cwd: root, stdio: 'inherit', shell: false, windowsHide: false, env })
  child.on('error', error => {
    console.error(`Could not start ${command}: ${error.message}`)
    process.exitCode = 1
  })
  child.on('exit', code => { process.exitCode = code ?? 0 })
}

if (process.env.SAHSHA_SMOKE_TEST === '1') {
  console.log(`Offline launcher target: ${electronBinary ? 'Electron' : 'PyQt'}`)
} else if (electronBinary) {
  run(electronBinary, ['.'])
} else {
  console.log('Local Electron binary is unavailable; starting the fully offline PyQt workbench.')
  if (process.platform === 'win32') run('python.exe', ['e23.py'])
  else run('python3', ['e23.py'])
}
