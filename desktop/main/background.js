/**
 * Logic Lab — Electron Main Process (background.js)
 * 
 * Responsibilities:
 * 1. Create the main BrowserWindow
 * 2. Start FastAPI sidecar backend
 * 3. Manage system tray icon with status
 * 4. Handle native macOS notifications
 * 5. OAuth window management
 */
const path = require('path');
const { app, BrowserWindow, ipcMain, Notification } = require('electron');
const serve = require('electron-serve');
const Store = require('electron-store');
const { createTray, updateTrayStatus } = require('./tray');
const { startBackend, stopBackend, isBackendRunning } = require('./sidecar');
const { showNotification } = require('./notifications');

const store = new Store();
const isProd = process.env.NODE_ENV === 'production';

let mainWindow;

if (isProd) {
  serve({ directory: 'app' });
}

function createMainWindow() {
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1024,
    minHeight: 700,
    titleBarStyle: 'hiddenInset',
    backgroundColor: '#08090d',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
    icon: path.join(__dirname, '..', 'resources', 'icon.png'),
  });

  if (isProd) {
    mainWindow.loadURL('app://./home');
  } else {
    const port = process.argv[2] || 3000;
    mainWindow.loadURL(`http://localhost:${port}`);
    mainWindow.webContents.openDevTools({ mode: 'detach' });
  }

  mainWindow.on('closed', () => {
    mainWindow = null;
  });

  return mainWindow;
}

// ── App Lifecycle ──

app.on('ready', async () => {
  // Start FastAPI backend sidecar
  try {
    await startBackend();
    console.log('[Logic Lab] Backend sidecar started');
  } catch (err) {
    console.error('[Logic Lab] Backend start failed:', err);
  }

  // Check for saved OAuth token
  const tokenExists = store.get('youtube_token_saved', false);
  if (!tokenExists) {
    console.log('[Logic Lab] No YouTube token — will prompt on first upload');
  }

  // Create main window
  createMainWindow();

  // Create system tray
  createTray(mainWindow);
  updateTrayStatus('idle');
});

app.on('window-all-closed', () => {
  // On macOS, keep app in dock
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

app.on('activate', () => {
  if (!mainWindow) {
    createMainWindow();
  }
});

app.on('before-quit', async () => {
  await stopBackend();
});

// ── IPC Handlers ──

ipcMain.handle('get-backend-status', async () => {
  return { running: isBackendRunning() };
});

ipcMain.handle('show-notification', async (_event, { title, body }) => {
  showNotification(title, body);
});

ipcMain.on('update-tray-status', (_event, status) => {
  updateTrayStatus(status);
});

ipcMain.on('open-oauth-window', (_event, authUrl) => {
  const oauthWin = new BrowserWindow({
    width: 600,
    height: 700,
    parent: mainWindow,
    modal: true,
    webPreferences: { nodeIntegration: false },
  });

  oauthWin.loadURL(authUrl);

  // Listen for OAuth redirect
  oauthWin.webContents.on('will-redirect', (event, url) => {
    if (url.includes('code=')) {
      const code = new URL(url).searchParams.get('code');
      if (code) {
        mainWindow.webContents.send('oauth-code', code);
        store.set('youtube_token_saved', true);
        oauthWin.close();
      }
    }
  });
});
