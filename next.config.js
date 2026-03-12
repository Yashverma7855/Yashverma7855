const nextConfig = {
  output: 'standalone',
  images: {
    unoptimized: true,
  },
  experimental: {
    // Remove if not using Server Components
    serverComponentsExternalPackages: ['mongodb'],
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
      // Proxy video file serving for streaming support
      {
        source: '/api/video-file/:path*',
        destination: 'http://localhost:8001/api/video-file/:path*',
      },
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
