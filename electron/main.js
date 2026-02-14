/**
 * ogenti — Electron Main Process
 * Embeds backend + frontend as a local desktop application.
 */

const { app, BrowserWindow, ipcMain, Tray, Menu, dialog, shell, nativeImage } = require('electron');
const path = require('path');
const fs = require('fs');
const http = require('http');
const { execSync } = require('child_process');
const Store = require('electron-store');
const { launchBackend, stopBackend } = require('./backend-launcher');
const { launchRuntime, stopRuntime } = require('./runtime-launcher');
const { launchFrontend, stopFrontend } = require('./frontend-launcher');

// ── Config Store ──────────────────────────────────────────
const store = new Store({
  defaults: {
    backendPort: 4000,
    frontendPort: 3000,
    runtimePort: 5000,
    dbPath: '',
    llmProvider: '',
    llmModel: '',
    llmApiKey: '',
    llmBaseUrl: '',
    autoLaunch: true,
    minimizeToTray: true,
    theme: 'dark',
  },
});

// ── State ─────────────────────────────────────────────────
let mainWindow = null;
let tray = null;
let backendProcess = null;
let runtimeProcess = null;
let frontendProcess = null;
let isQuitting = false;

const isDev = process.argv.includes('--dev');
const resourcesPath = isDev
  ? path.resolve(__dirname, '..')
  : process.resourcesPath;

// ── Helpers ───────────────────────────────────────────────
function debugLog(msg) {
  const timestamp = new Date().toISOString();
  const line = `[${timestamp}] [Main] ${msg}`;
  console.log(line);
  try {
    const logPath = path.join(app.getPath('userData'), 'ogenti-debug.log');
    fs.appendFileSync(logPath, line + '\n');
  } catch {}
}

function getBackendPath() {
  return isDev
    ? path.resolve(__dirname, '..', 'backend')
    : path.join(resourcesPath, 'backend');
}

function getFrontendPath() {
  return isDev
    ? path.resolve(__dirname, '..', 'frontend')
    : path.join(resourcesPath, 'frontend');
  // In production, standalone output is at: resourcesPath/frontend/standalone/frontend/server.js
}

function getRuntimePath() {
  return isDev
    ? path.resolve(__dirname, '..', 'agent-runtime')
    : path.join(resourcesPath, 'agent-runtime');
}

function getDBPath() {
  const userDataPath = app.getPath('userData');
  return path.join(userDataPath, 'data', 'ogenti.db');
}

function killProcessesOnPorts() {
  const ports = [3000, 4000, 5000];
  const myPid = process.pid;
  debugLog(`Cleaning up processes on ports: ${ports.join(', ')} (my PID: ${myPid})`);
  
  if (process.platform === 'win32') {
    try {
      // Use netstat (universally available, no admin needed) to find PIDs
      const output = execSync('netstat -ano', { windowsHide: true, encoding: 'utf8', timeout: 5000 });
      const pidsToKill = new Set();
      
      output.split('\n').forEach(line => {
        ports.forEach(port => {
          // Match LISTENING state on our ports
          const match = line.match(new RegExp(`:\\s*${port}\\s+.*?LISTENING\\s+(\\d+)`));
          if (match) {
            const pid = parseInt(match[1]);
            if (pid && pid !== myPid && pid !== 0) {
              pidsToKill.add(pid);
            }
          }
        });
      });
      
      pidsToKill.forEach(pid => {
        try {
          execSync(`taskkill /F /PID ${pid}`, { windowsHide: true, timeout: 3000 });
          debugLog(`Killed PID ${pid}`);
        } catch {}
      });
    } catch (error) {
      debugLog(`Port cleanup error: ${error.message}`);
    }
  } else {
    ports.forEach(port => {
      try {
        execSync(`lsof -ti:${port} | grep -v ${myPid} | xargs kill -9 2>/dev/null || true`, { shell: true });
      } catch {}
    });
  }
  
  debugLog('Port cleanup completed');
}

function ensureDataDir() {
  const dataDir = path.dirname(getDBPath());
  if (!fs.existsSync(dataDir)) {
    fs.mkdirSync(dataDir, { recursive: true });
  }
  
  const dbDest = getDBPath();
  const seedDb = isDev
    ? path.resolve(__dirname, '..', 'backend', 'prisma', 'dev.db')
    : path.join(resourcesPath, 'backend', 'prisma', 'dev.db');

  // CRITICAL FIX: Only copy seed DB when NO user database exists yet.
  // Previously, this compared file sizes/dates and overwrote the user DB 
  // on every restart, wiping all user accounts, settings, and data.
  // The seed DB contains default agent definitions which are schema-migrated,
  // NOT runtime data that needs to be refreshed.
  if (fs.existsSync(seedDb) && !fs.existsSync(dbDest)) {
    fs.copyFileSync(seedDb, dbDest);
    console.log(`[DB] Initial seed database copied to ${dbDest}`);
  } else if (fs.existsSync(dbDest)) {
    console.log(`[DB] Using existing database at ${dbDest} (${fs.statSync(dbDest).size} bytes)`);
  }
}

function getIconPath() {
  const ext = process.platform === 'win32' ? 'ico' : 'png';
  const iconPath = path.join(__dirname, 'resources', `icon.${ext}`);
  if (fs.existsSync(iconPath)) return iconPath;
  return undefined;
}

// ── Window Creation ───────────────────────────────────────
function createMainWindow() {
  const backendPort = store.get('backendPort');
  const frontendPort = store.get('frontendPort');

  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    minWidth: 1024,
    minHeight: 700,
    backgroundColor: '#0a0a0f',
    icon: getIconPath(),
    frame: false,
    titleBarStyle: 'hidden',
    titleBarOverlay: process.platform === 'win32' ? {
      color: '#0a0a0f',
      symbolColor: '#ffffff',
      height: 40,
    } : undefined,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      nodeIntegration: false,
      contextIsolation: true,
    },
  });

  // Clear browser cache to ensure fresh frontend assets
  mainWindow.webContents.session.clearCache().then(() => {
    console.log('[Cache] Cleared browser cache');
  }).catch(() => {});

  // Window will be loaded later (loading page first, then frontend)

  mainWindow.on('close', (e) => {
    if (!isQuitting && store.get('minimizeToTray')) {
      e.preventDefault();
      mainWindow.hide();
    }
  });

  mainWindow.on('closed', () => { mainWindow = null; });

  if (isDev) {
    mainWindow.webContents.openDevTools({ mode: 'detach' });
  }
}

// ── Tray ──────────────────────────────────────────────────
function createTray() {
  const iconPath = getIconPath();
  if (!iconPath) {
    tray = new Tray(nativeImage.createEmpty());
  } else {
    tray = new Tray(iconPath);
  }

  const contextMenu = Menu.buildFromTemplate([
    {
      label: 'Open ogenti',
      click: () => {
        if (mainWindow) {
          mainWindow.show();
          mainWindow.focus();
        }
      },
    },
    { type: 'separator' },
    {
      label: 'Settings',
      click: () => {
        if (mainWindow) {
          mainWindow.show();
          mainWindow.loadURL(`http://localhost:${store.get('frontendPort')}/settings`);
        }
      },
    },
    { type: 'separator' },
    {
      label: 'Quit',
      click: () => {
        isQuitting = true;
        app.quit();
      },
    },
  ]);

  tray.setToolTip('ogenti');
  tray.setContextMenu(contextMenu);
  tray.on('double-click', () => {
    if (mainWindow) {
      mainWindow.show();
      mainWindow.focus();
    }
  });
}

// ── Backend & Runtime Launch ──────────────────────────────
async function startServices() {
  ensureDataDir();
  debugLog('Starting services...');

  const backendPort = store.get('backendPort');
  const frontendPort = store.get('frontendPort');
  const runtimePort = store.get('runtimePort');
  const dbPath = getDBPath();

  debugLog(`Ports: backend=${backendPort}, frontend=${frontendPort}, runtime=${runtimePort}`);
  debugLog(`DB Path: ${dbPath}`);
  debugLog(`Backend Path: ${getBackendPath()}`);
  debugLog(`Frontend Path: ${getFrontendPath()}`);
  debugLog(`Resources Path: ${resourcesPath}`);
  debugLog(`isDev: ${isDev}`);

  const env = {
    NODE_ENV: 'production',
    PORT: String(backendPort),
    DATABASE_URL: `file:${dbPath}`,
    JWT_SECRET: store.get('jwtSecret') || generateSecret(),
    JWT_REFRESH_SECRET: store.get('jwtRefreshSecret') || generateSecret(),
    FRONTEND_URL: `http://localhost:${frontendPort}`,
    BACKEND_URL: `http://localhost:${backendPort}`,
    AGENT_RUNTIME_URL: `http://127.0.0.1:${runtimePort}`,
    CORS_ORIGINS: `http://localhost:${frontendPort}`,
    STRIPE_SECRET_KEY: store.get('stripeSecretKey') || process.env.STRIPE_SECRET_KEY || '',
    STRIPE_PUBLISHABLE_KEY: store.get('stripePublishableKey') || process.env.STRIPE_PUBLISHABLE_KEY || '',
    STRIPE_WEBHOOK_SECRET: store.get('stripeWebhookSecret') || process.env.STRIPE_WEBHOOK_SECRET || '',
    AGENT_RUNTIME_SECRET: store.get('agentRuntimeSecret') || process.env.AGENT_RUNTIME_SECRET || 'agent-runtime-secret',
  };

  // Store generated secrets
  if (!store.get('jwtSecret')) {
    store.set('jwtSecret', env.JWT_SECRET);
    store.set('jwtRefreshSecret', env.JWT_REFRESH_SECRET);
  }

  // Launch backend
  backendProcess = await launchBackend(getBackendPath(), env, isDev);

  // Launch agent runtime
  const runtimeEnv = {
    BACKEND_URL: `http://localhost:${backendPort}`,
    RUNTIME_PORT: String(runtimePort),
    AGENT_RUNTIME_SECRET: env.AGENT_RUNTIME_SECRET || 'agent-runtime-secret',
    LOG_LEVEL: 'INFO',
  };
  runtimeProcess = await launchRuntime(getRuntimePath(), runtimeEnv, isDev);

  // Launch frontend (Next.js standalone)
  const frontendEnv = {
    PORT: String(frontendPort),
    NEXT_PUBLIC_API_URL: `http://localhost:${backendPort}/api`,
    NEXT_PUBLIC_WS_URL: `ws://localhost:${backendPort}`,
  };
  frontendProcess = await launchFrontend(getFrontendPath(), frontendEnv, isDev);

  debugLog('All services launched, waiting for health checks...');

  // Wait for backend to be ready
  await waitForService(`http://localhost:${backendPort}/health`, 60000);

  // Wait for frontend to be ready
  await waitForService(`http://localhost:${frontendPort}`, 60000);

  // Wait for agent runtime (optional — don't fail if it's not available)
  try {
    await waitForService(`http://localhost:${runtimePort}/health`, 15000);
    debugLog('Agent runtime is ready');
  } catch {
    debugLog('Agent runtime not ready (optional — will retry on execution)');
  }

  debugLog('All services are ready!');
  return { backendPort, frontendPort, runtimePort };
}

async function waitForService(url, timeout = 30000) {
  const start = Date.now();
  const urlObj = new URL(url);
  debugLog(`Waiting for service: ${url} (timeout ${timeout}ms)`);

  while (Date.now() - start < timeout) {
    try {
      await new Promise((resolve, reject) => {
        const req = http.get({
          hostname: '127.0.0.1',
          port: parseInt(urlObj.port),
          path: urlObj.pathname || '/',
          timeout: 3000,
        }, (res) => {
          res.resume(); // consume response
          if (res.statusCode >= 200 && res.statusCode < 400) {
            resolve();
          } else {
            reject(new Error(`HTTP ${res.statusCode}`));
          }
        });
        req.on('error', reject);
        req.on('timeout', () => { req.destroy(); reject(new Error('timeout')); });
      });
      debugLog(`Service ready: ${url} (${Date.now() - start}ms)`);
      return true;
    } catch {}
    await new Promise(r => setTimeout(r, 500));
  }
  throw new Error(`Service at ${url} did not start within ${timeout}ms`);
}

function generateSecret() {
  const chars = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
  let result = '';
  for (let i = 0; i < 64; i++) {
    result += chars.charAt(Math.floor(Math.random() * chars.length));
  }
  return result;
}

// ── IPC Handlers ──────────────────────────────────────────

// App control handlers
ipcMain.handle('app:minimize', () => mainWindow?.minimize());
ipcMain.handle('app:maximize', () => {
  if (mainWindow?.isMaximized()) mainWindow.unmaximize();
  else mainWindow?.maximize();
});
ipcMain.handle('app:close', () => {
  if (store.get('minimizeToTray')) mainWindow?.hide();
  else { isQuitting = true; app.quit(); }
});
ipcMain.handle('app:quit', () => { isQuitting = true; app.quit(); });

ipcMain.handle('app:get-config', () => ({
  backendPort: store.get('backendPort'),
  frontendPort: store.get('frontendPort'),
  runtimePort: store.get('runtimePort'),
  isDev,
  version: app.getVersion(),
  platform: process.platform,
}));

ipcMain.handle('app:open-external', (_, url) => shell.openExternal(url));
ipcMain.handle('app:get-path', (_, name) => app.getPath(name));

ipcMain.handle('app:restart-services', async () => {
  await stopFrontend(frontendProcess);
  await stopBackend(backendProcess);
  await stopRuntime(runtimeProcess);
  const result = await startServices();
  return result;
});

// ── Loading Page HTML ─────────────────────────────────────
function getLoadingHTML() {
  return `<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    background: #000000;
    color: #ffffff;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    height: 100vh;
    -webkit-app-region: drag;
    overflow: hidden;
    position: relative;
  }

  /* Subtle grid background */
  body::before {
    content: '';
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgba(255,255,255,0.02) 1px, transparent 1px),
      linear-gradient(90deg, rgba(255,255,255,0.02) 1px, transparent 1px);
    background-size: 64px 64px;
    pointer-events: none;
  }

  /* Radial glow */
  body::after {
    content: '';
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    width: 600px;
    height: 600px;
    background: radial-gradient(circle, rgba(255,255,255,0.03) 0%, transparent 70%);
    pointer-events: none;
  }

  .container {
    position: relative;
    z-index: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 32px;
  }

  .logo-text {
    font-size: 22px;
    font-weight: 600;
    letter-spacing: -0.5px;
    color: #ffffff;
    margin-top: 16px;
    animation: textIn 0.6s cubic-bezier(0.16, 1, 0.3, 1) 0.3s both;
  }
  @keyframes textIn {
    from { opacity: 0; transform: translateY(8px); }
    to { opacity: 1; transform: translateY(0); }
  }

  /* Progress bar */
  .progress-wrap {
    width: 200px;
    animation: textIn 0.6s cubic-bezier(0.16, 1, 0.3, 1) 0.5s both;
  }
  .progress-track {
    width: 100%;
    height: 2px;
    background: #1a1a1a;
    border-radius: 2px;
    overflow: hidden;
  }
  .progress-bar {
    height: 100%;
    width: 30%;
    background: #ffffff;
    border-radius: 2px;
    animation: loading 2s ease-in-out infinite;
  }
  @keyframes loading {
    0% { width: 0%; margin-left: 0%; }
    50% { width: 40%; margin-left: 30%; }
    100% { width: 0%; margin-left: 100%; }
  }

  .status {
    font-size: 12px;
    font-weight: 400;
    color: #555555;
    letter-spacing: 0.3px;
    margin-top: 8px;
    text-align: center;
    animation: textIn 0.6s cubic-bezier(0.16, 1, 0.3, 1) 0.7s both;
  }

  /* Bottom footer */
  .footer {
    position: absolute;
    bottom: 24px;
    font-size: 11px;
    color: #333333;
    letter-spacing: 0.5px;
    animation: textIn 0.6s cubic-bezier(0.16, 1, 0.3, 1) 0.9s both;
  }
</style></head><body>
  <div class="container">
    <div class="logo-text">ogenti</div>
    <div class="progress-wrap">
      <div class="progress-track">
        <div class="progress-bar"></div>
      </div>
      <div class="status">Initializing services</div>
    </div>
  </div>
  <div class="footer">DESKTOP CLIENT</div>
</body></html>`;
}

// ── App Lifecycle ─────────────────────────────────────────
app.whenReady().then(async () => {
  debugLog(`ogenti starting. execPath=${process.execPath}`);
  debugLog(`userData=${app.getPath('userData')}`);

  // Show loading window immediately
  createMainWindow();
  mainWindow.loadURL(`data:text/html;charset=utf-8,${encodeURIComponent(getLoadingHTML())}`);
  createTray();

  try {
    // Kill any existing processes on our ports before starting
    killProcessesOnPorts();
    await startServices();
    // Navigate to the actual frontend
    const frontendPort = store.get('frontendPort');
    mainWindow.loadURL(`http://localhost:${frontendPort}`);
    debugLog('App fully initialized');
  } catch (error) {
    debugLog(`STARTUP ERROR: ${error.stack || error.message}`);
    dialog.showErrorBox('ogenti — Startup Error', 
      `Failed to start services: ${error.message}\n\nCheck log: ${path.join(app.getPath('userData'), 'ogenti-debug.log')}`);
    app.quit();
  }
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin' && isQuitting) {
    app.quit();
  }
});

app.on('activate', () => {
  if (mainWindow) {
    mainWindow.show();
  }
});

app.on('before-quit', (e) => {
  isQuitting = true;
  // Electron does NOT await async handlers in before-quit.
  // We must preventDefault, run cleanup, then force-quit.
  e.preventDefault();
  Promise.all([
    stopFrontend(frontendProcess).catch(() => {}),
    stopBackend(backendProcess).catch(() => {}),
    stopRuntime(runtimeProcess).catch(() => {}),
  ]).finally(() => {
    // Force-kill any remaining processes on our ports
    try { killProcessesOnPorts(); } catch {}
    app.exit(0);
  });
});

// Prevent multiple instances
const gotTheLock = app.requestSingleInstanceLock();
if (!gotTheLock) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.show();
      mainWindow.focus();
    }
  });
}
