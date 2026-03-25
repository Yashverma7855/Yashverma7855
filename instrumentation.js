// instrumentation.js - Auto-start FastAPI backend when Next.js starts
export async function register() {
  if (process.env.NEXT_RUNTIME === 'nodejs') {
    // Dynamic import to avoid Edge runtime bundling issues
    const childProcess = await import('child_process');
    const { spawn, execSync } = childProcess;
    
    // Check if FastAPI is already running on port 8001
    try {
      execSync('curl -s --max-time 2 http://localhost:8001/health', { stdio: 'pipe' });
      console.log('[Logic Lab] FastAPI backend already running on port 8001');
      return;
    } catch {
      console.log('[Logic Lab] Starting FastAPI backend on port 8001...');
    }

    // Kill any zombie processes on port 8001
    try {
      execSync('fuser -k 8001/tcp 2>/dev/null', { stdio: 'pipe' });
    } catch {}

    // Start FastAPI backend
    const proc = spawn('bash', ['/app/start_backend.sh'], {
      stdio: ['ignore', 'pipe', 'pipe'],
      detached: true,
    });

    proc.stdout.on('data', (data) => {
      console.log(`[FastAPI] ${data.toString().trim()}`);
    });
    proc.stderr.on('data', (data) => {
      console.log(`[FastAPI] ${data.toString().trim()}`);
    });

    proc.unref();

    // Wait for FastAPI to be ready (up to 30s)
    for (let i = 0; i < 15; i++) {
      try {
        execSync('curl -s --max-time 2 http://localhost:8001/health', { stdio: 'pipe' });
        console.log('[Logic Lab] FastAPI backend is ready!');
        return;
      } catch {
        await new Promise(r => setTimeout(r, 2000));
      }
    }
    console.warn('[Logic Lab] FastAPI backend did not start within 30s');
  }
}
