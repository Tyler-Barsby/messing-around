const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('api', {
  selectRepo:  ()               => ipcRenderer.invoke('select-repo'),
  getRepoRoot: ()               => ipcRenderer.invoke('get-repo-root'),
  getFileTree: ()               => ipcRenderer.invoke('get-file-tree'),
  readFile:    (path)           => ipcRenderer.invoke('read-file', path),
  writeFile:   (path, content)  => ipcRenderer.invoke('write-file', path, content),
  runScript:   (script)         => ipcRenderer.invoke('run-script', script),
  onScriptOutput: (callback)    => ipcRenderer.on('script-output', (_, data) => callback(data)),
  removeScriptOutputListeners:  () => ipcRenderer.removeAllListeners('script-output'),
});
