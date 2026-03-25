/**
 * Logic Lab — System Tray (Menu Bar) Icon
 * 
 * Shows current status in macOS menu bar:
 * - "Logic Lab: Idle"
 * - "Logic Lab: Generating [Video Name]..."
 * - "Logic Lab: Upload Complete"
 */
const { Tray, Menu, nativeImage } = require('electron');
const path = require('path');

let tray = null;
let currentStatus = 'idle';
let mainWindowRef = null;

function createTray(mainWindow) {
  mainWindowRef = mainWindow;

  // Create a 16x16 template icon for macOS menu bar
  const iconPath = path.join(__dirname, '..', 'resources', 'tray-icon.png');
  let icon;
  try {
    icon = nativeImage.createFromPath(iconPath).resize({ width: 16, height: 16 });
    icon.setTemplateImage(true);
  } catch {
    // Fallback: create a simple icon
    icon = nativeImage.createEmpty();
  }

  tray = new Tray(icon);
  tray.setToolTip('Logic Lab — YouTube Automation');
  updateTrayMenu();

  tray.on('click', () => {
    if (mainWindowRef) {
      mainWindowRef.show();
      mainWindowRef.focus();
    }
  });
}

function updateTrayStatus(status, videoName) {
  currentStatus = status;
  let tooltip;
  switch (status) {
    case 'generating':
      tooltip = `Logic Lab: Generating${videoName ? ` "${videoName}"` : ''}...`;
      break;
    case 'uploading':
      tooltip = `Logic Lab: Uploading${videoName ? ` "${videoName}"` : ''}...`;
      break;
    case 'complete':
      tooltip = 'Logic Lab: Video Ready for Review';
      break;
    case 'error':
      tooltip = 'Logic Lab: Generation Failed';
      break;
    default:
      tooltip = 'Logic Lab: Idle';
  }

  if (tray) {
    tray.setToolTip(tooltip);
    updateTrayMenu();
  }
}

function updateTrayMenu() {
  if (!tray) return;

  const statusLabel = {
    idle: '● Idle',
    generating: '◉ Generating...',
    uploading: '◉ Uploading...',
    complete: '✓ Ready for Review',
    error: '✗ Error',
  }[currentStatus] || '● Idle';

  const contextMenu = Menu.buildFromTemplate([
    { label: 'Logic Lab', enabled: false },
    { type: 'separator' },
    { label: `Status: ${statusLabel}`, enabled: false },
    { type: 'separator' },
    {
      label: 'Open Dashboard',
      click: () => {
        if (mainWindowRef) {
          mainWindowRef.show();
          mainWindowRef.focus();
        }
      },
    },
    {
      label: 'Review Queue',
      click: () => {
        if (mainWindowRef) {
          mainWindowRef.show();
          mainWindowRef.webContents.send('navigate', 'review');
        }
      },
    },
    { type: 'separator' },
    { label: 'Quit Logic Lab', click: () => require('electron').app.quit() },
  ]);

  tray.setContextMenu(contextMenu);
}

module.exports = { createTray, updateTrayStatus };
