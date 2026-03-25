/**
 * Logic Lab — Preload Script
 * 
 * Exposes a secure bridge between the renderer (Next.js) and
 * the main Electron process via contextBridge.
 */
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('logicLab', {
  // Backend status
  getBackendStatus: () => ipcRenderer.invoke('get-backend-status'),

  // Notifications
  showNotification: (title, body) =>
    ipcRenderer.invoke('show-notification', { title, body }),

  // Tray status updates
  updateTrayStatus: (status, videoName) =>
    ipcRenderer.send('update-tray-status', status, videoName),

  // OAuth
  openOAuthWindow: (authUrl) =>
    ipcRenderer.send('open-oauth-window', authUrl),

  // Listen for events from main process
  onOAuthCode: (callback) =>
    ipcRenderer.on('oauth-code', (_event, code) => callback(code)),

  onNavigate: (callback) =>
    ipcRenderer.on('navigate', (_event, tab) => callback(tab)),

  // Platform info
  platform: process.platform,
  isDesktop: true,
});
