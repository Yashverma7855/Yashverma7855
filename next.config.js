const nextConfig = {
  output: 'standalone',
  images: {
    unoptimized: true,
  },
  experimental: {
    serverComponentsExternalPackages: ['mongodb'],
    instrumentationHook: true,
  },
  webpack(config, { dev }) {
    if (dev) {
      // Reduce CPU/memory from file watching
      config.watchOptions = {
        poll: 2000, // check every 2 seconds
        aggregateTimeout: 300, // wait before rebuilding
        ignored: ['**/node_modules'],
      };
    }
    return config;
  },
  onDemandEntries: {
    maxInactiveAge: 10000,
    pagesBufferLength: 2,
  },
  async rewrites() {
    return [
      // Proxy OAuth routes to FastAPI backend (port 8001)
      {
        source: '/auth/google',
        destination: 'http://localhost:8001/auth/google',
      },
      {
        source: '/callback',
        destination: 'http://localhost:8001/callback',
      },
      // Video file serving handled by Next.js API route at /app/api/video-file/[...path]/route.js
      // Proxy generate-video to FastAPI (bypasses Next.js fetch issues)
      {
        source: '/api/backend/generate-video',
        destination: 'http://localhost:8001/api/generate-video',
      },
      // Proxy video list and details to FastAPI
      {
        source: '/api/backend/videos',
        destination: 'http://localhost:8001/api/videos',
      },
      {
        source: '/api/backend/videos/:id/seo',
        destination: 'http://localhost:8001/api/videos/:id/seo',
      },
      {
        source: '/api/backend/videos/:id/download-seo',
        destination: 'http://localhost:8001/api/videos/:id/download-seo',
      },
      {
        source: '/api/backend/videos/:id',
        destination: 'http://localhost:8001/api/videos/:id',
      },
      // Series management
      {
        source: '/api/backend/series',
        destination: 'http://localhost:8001/api/series',
      },
      {
        source: '/api/backend/series/stats',
        destination: 'http://localhost:8001/api/series/stats',
      },
      {
        source: '/api/backend/series/:id/generate',
        destination: 'http://localhost:8001/api/series/:id/generate',
      },
      {
        source: '/api/backend/series/:id',
        destination: 'http://localhost:8001/api/series/:id',
      },
      // Topic suggestions
      {
        source: '/api/backend/suggest-topics',
        destination: 'http://localhost:8001/api/suggest-topics',
      },
      // Voices list
      {
        source: '/api/backend/voices',
        destination: 'http://localhost:8001/api/voices',
      },
      // Hypernatural status
      {
        source: '/api/backend/hypernatural/status',
        destination: 'http://localhost:8001/api/hypernatural/status',
      },
      // YouTube integration
      {
        source: '/api/backend/youtube/status',
        destination: 'http://localhost:8001/api/youtube/status',
      },
      {
        source: '/api/backend/youtube/auth-url',
        destination: 'http://localhost:8001/api/youtube/auth-url',
      },
      {
        source: '/api/backend/youtube/callback',
        destination: 'http://localhost:8001/api/youtube/callback',
      },
      {
        source: '/api/backend/youtube/upload',
        destination: 'http://localhost:8001/api/youtube/upload',
      },
      // Video metadata
      {
        source: '/api/backend/videos/:id/metadata',
        destination: 'http://localhost:8001/api/videos/:id/metadata',
      },
      // Scheduler (Auto-Pilot)
      {
        source: '/api/backend/scheduler/status',
        destination: 'http://localhost:8001/api/scheduler/status',
      },
      {
        source: '/api/backend/scheduler/schedule',
        destination: 'http://localhost:8001/api/scheduler/schedule',
      },
      {
        source: '/api/backend/scheduler/log',
        destination: 'http://localhost:8001/api/scheduler/log',
      },
      {
        source: '/api/backend/scheduler/start',
        destination: 'http://localhost:8001/api/scheduler/start',
      },
      {
        source: '/api/backend/scheduler/stop',
        destination: 'http://localhost:8001/api/scheduler/stop',
      },
      {
        source: '/api/backend/scheduler/trigger/:id',
        destination: 'http://localhost:8001/api/scheduler/trigger/:id',
      },
    ];
  },
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          { key: "X-Frame-Options", value: "ALLOWALL" },
          { key: "Content-Security-Policy", value: "frame-ancestors *;" },
          { key: "Access-Control-Allow-Origin", value: process.env.CORS_ORIGINS || "*" },
          { key: "Access-Control-Allow-Methods", value: "GET, POST, PUT, DELETE, OPTIONS" },
          { key: "Access-Control-Allow-Headers", value: "*" },
        ],
      },
    ];
  },
};

module.exports = nextConfig;
