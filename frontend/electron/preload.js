const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('electronAPI', {
  pickOutputFolder: () => ipcRenderer.invoke('pick-output-folder')
})
