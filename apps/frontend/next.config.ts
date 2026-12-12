import type { NextConfig } from "next";

const backendUrl = process.env.BACKEND_URL || 'http://localhost:8000';

const nextConfig: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  images: {
    remotePatterns: [
      { protocol: "https", hostname: "upload.wikimedia.org" },
      { protocol: "https", hostname: "canada1.discourse-cdn.com" },
    ],
  },
  async rewrites() {
    return [
      {
        // Proxy all /api/:path* requests to the backend
        source: '/api/:path*',
        destination: `${backendUrl}/api/:path*`,
      },
      {
        // Proxy /token (auth endpoint)
        source: '/token',
        destination: `${backendUrl}/token`,
      },
      {
        // Proxy /stats
        source: '/stats',
        destination: `${backendUrl}/stats`,
      },
      {
        // Proxy /config
        source: '/config',
        destination: `${backendUrl}/config`,
      },
      {
        // Proxy /control
        source: '/control',
        destination: `${backendUrl}/control`,
      },
      {
        // Proxy /trade/:path*
        source: '/trade/:path*',
        destination: `${backendUrl}/trade/:path*`,
      },
      {
        // Proxy /symbols/:path*
        source: '/symbols/:path*',
        destination: `${backendUrl}/symbols/:path*`,
      },
      {
        // Proxy /strategies/:path*
        source: '/strategies/:path*',
        destination: `${backendUrl}/strategies/:path*`,
      },
      {
        // Proxy /health
        source: '/health',
        destination: `${backendUrl}/health`,
      },
    ];
  },
};

export default nextConfig;
