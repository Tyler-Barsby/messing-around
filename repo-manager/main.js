const { app, BrowserWindow, ipcMain, dialog } = require('electron');
const path = require('path');
const fs = require('fs');
const { spawn } = require('child_process');

const EDITABLE_EXTENSIONS = ['.md'];
const SCRIPT_EXTENSIONS = ['.py', '.js', '.ts', '.jsx', '.tsx', '.mjs', '.cjs'];

let mainWindow;
let repoRoot = null;

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 820,
    minWidth: 900,
    minHeight: 600,
    titleBarStyle: 'hiddenInset',
    backgroundColor: '#0f0f0f',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  mainWindow.loadFile('index.html');
}

app.whenReady().then(createWindow);
app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });
app.on('activate', () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });

// ── Repo root selection ─────────────────────────────────────────────────────

ipcMain.handle('select-repo', async () => {
  const result = await dialog.showOpenDialog(mainWindow, {
    properties: ['openDirectory'],
    title: 'Select your repo root folder',
  });
  if (result.canceled) return null;
  repoRoot = result.filePaths[0];
  return repoRoot;
});

ipcMain.handle('get-repo-root', () => repoRoot);

// ── File tree ───────────────────────────────────────────────────────────────

function buildFileTree(dirPath, relativeTo) {
  const entries = fs.readdirSync(dirPath, { withFileTypes: true });
  const result = [];

  const ignored = ['node_modules', '.git', '__pycache__', '.DS_Store'];

  for (const entry of entries) {
    if (ignored.includes(entry.name)) continue;

    const fullPath = path.join(dirPath, entry.name);
    const relPath = path.relative(relativeTo, fullPath);
    const ext = path.extname(entry.name).toLowerCase();

    if (entry.isDirectory()) {
      result.push({
        name: entry.name,
        path: relPath,
        type: 'directory',
        children: buildFileTree(fullPath, relativeTo),
      });
    } else {
      result.push({
        name: entry.name,
        path: relPath,
        type: 'file',
        ext,
        editable: EDITABLE_EXTENSIONS.includes(ext),
        isScript: SCRIPT_EXTENSIONS.includes(ext),
      });
    }
  }

  return result.sort((a, b) => {
    if (a.type !== b.type) return a.type === 'directory' ? -1 : 1;
    return a.name.localeCompare(b.name);
  });
}

ipcMain.handle('get-file-tree', () => {
  if (!repoRoot) return null;
  return buildFileTree(repoRoot, repoRoot);
});

// ── File read / write ───────────────────────────────────────────────────────

ipcMain.handle('read-file', (_, relPath) => {
  if (!repoRoot) throw new Error('No repo selected');
  const fullPath = path.join(repoRoot, relPath);
  return fs.readFileSync(fullPath, 'utf-8');
});

ipcMain.handle('write-file', (_, relPath, content) => {
  if (!repoRoot) throw new Error('No repo selected');
  const ext = path.extname(relPath).toLowerCase();
  if (!EDITABLE_EXTENSIONS.includes(ext)) {
    throw new Error(`Cannot write to ${ext} files — only .md files are editable.`);
  }
  const fullPath = path.join(repoRoot, relPath);
  fs.writeFileSync(fullPath, content, 'utf-8');
  return true;
});

// ── Run scripts ─────────────────────────────────────────────────────────────

ipcMain.handle('run-script', (_, scriptName) => {
  if (!repoRoot) throw new Error('No repo selected');

  const scriptPath = path.join(repoRoot, scriptName);
  if (!fs.existsSync(scriptPath)) throw new Error(`Script not found: ${scriptName}`);

  return new Promise((resolve) => {
    const ext = path.extname(scriptName).toLowerCase();
    const command = ext === '.py' ? 'python' : 'node';
    const proc = spawn(command, [scriptPath], { cwd: repoRoot });

    let output = '';
    let errorOutput = '';

    proc.stdout.on('data', (data) => {
      output += data.toString();
      mainWindow.webContents.send('script-output', { text: data.toString(), type: 'stdout' });
    });

    proc.stderr.on('data', (data) => {
      errorOutput += data.toString();
      mainWindow.webContents.send('script-output', { text: data.toString(), type: 'stderr' });
    });

    proc.on('close', (code) => {
      resolve({ code, output, errorOutput });
    });
  });
});
