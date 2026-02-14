const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electronAPI', {
  // App controls
  minimize: () => ipcRenderer.invoke('app:minimize'),
  maximize: () => ipcRenderer.invoke('app:maximize'),
  close: () => ipcRenderer.invoke('app:close'),
  quit: () => ipcRenderer.invoke('app:quit'),
  getAppConfig: () => ipcRenderer.invoke('app:get-config'),
  openExternal: (url) => ipcRenderer.invoke('app:open-external', url),
  getPath: (name) => ipcRenderer.invoke('app:get-path', name),
  restartServices: () => ipcRenderer.invoke('app:restart-services'),

  // Events
  on: (channel, callback) => {
    const validChannels = ['service-status', 'backend-log', 'runtime-log'];
    if (validChannels.includes(channel)) {
      ipcRenderer.on(channel, (_, data) => callback(data));
    }
  },
  removeListener: (channel, callback) => {
    ipcRenderer.removeListener(channel, callback);
  },
});
