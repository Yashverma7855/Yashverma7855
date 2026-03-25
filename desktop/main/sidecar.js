/**
 * Logic Lab — FastAPI Sidecar Process Manager
 * 
 * Starts the Python/FastAPI backend as a child process.
 * In production, the backend is bundled inside the app resources.
 * In development, it runs from the local backend/ directory.
 */
const { spawn, execSync } = require('child_process');
const path = require('path');
const http = require('http');

const isProd = process.env.NODE_ENV === 'production';
const BACKEND_PORT = 8001;
const HEALTH_URL = `http://localhost:${BACKEND_PORT}/health`;

let backendProcess = null;

function getBackendPath() {
  if (isProd) {
    // In production, backend is in app resources
    return path.join(process.resourcesPath, 'backend');
  }
  // In development, use local backend directory
  return path.join(__dirname, '..', '..', 'backend');
}

function getPythonPath() {
  // Try common Python paths
  const candidates = ['python3', 'python', '/usr/bin/python3', '/usr/local/bin/python3'];
  for (const cmd of candidates) {
    try {
      execSync(`${cmd} --version`, { stdio: 'pipe' });
      return cmd;
    } catch {}
  }
  return 'python3';
}

async function startBackend() {
  // Check if already running
  if (await checkHealth()) {
    console.log('[Sidecar] Backend already running');
    return;
  }

  const backendDir = getBackendPath();
  const python = getPythonPath();

  console.log(`[Sidecar] Starting backend from: ${backendDir}`);
  console.log(`[Sidecar] Python: ${python}`);

  // Set environment variables
  const env = {
    ...process.env,
    PYTHONPATH: backendDir,
  };

  // Load .env files
  try {
    const dotenv = require('dotenv');
    const rootEnv = path.join(backendDir, '..', '.env');
    const backendEnv = path.join(backendDir, '.env');
    dotenv.config({ path: rootEnv });
    dotenv.config({ path: backendEnv });
    Object.assign(env, process.env);
  } catch {}

  backendProcess = spawn(
    python,
    ['-m', 'uvicorn', 'main:app', '--host', '0.0.0.0', '--port', String(BACKEND_PORT)],
    {
      cwd: backendDir,
      env,
      stdio: ['ignore', 'pipe', 'pipe'],
    }
  );

  backendProcess.stdout.on('data', (data) => {
    console.log(`[FastAPI] ${data.toString().trim()}`);
  });
  backendProcess.stderr.on('data', (data) => {
    console.log(`[FastAPI] ${data.toString().trim()}`);
  });
  backendProcess.on('exit', (code) => {
    console.log(`[Sidecar] Backend exited with code ${code}`);
    backendProcess = null;
  });

  // Wait for backend to be ready
  for (let i = 0; i < 20; i++) {
    await sleep(2000);
    if (await checkHealth()) {
      console.log('[Sidecar] Backend is ready!');
      return;
    }
  }
  throw new Error('Backend failed to start within 40s');
}

async function stopBackend() {
  if (backendProcess) {
    console.log('[Sidecar] Stopping backend...');
    backendProcess.kill('SIGTERM');
    await sleep(2000);
    if (backendProcess && !backendProcess.killed) {
      backendProcess.kill('SIGKILL');
    }
    backendProcess = null;
  }
}

function isBackendRunning() {
  return backendProcess !== null && !backendProcess.killed;
}

function checkHealth() {
  return new Promise((resolve) => {
    const req = http.get(HEALTH_URL, { timeout: 3000 }, (res) => {
      resolve(res.statusCode === 200);
    });
    req.on('error', () => resolve(false));
    req.on('timeout', () => { req.destroy(); resolve(false); });
  });
}

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

module.exports = { startBackend, stopBackend, isBackendRunning };
