/** @type {import('next').NextConfig} */
const nextConfig = {
  // This app has its own lockfile. Pinning the root avoids Next.js treating the
  // empty repository-level lockfile as a monorepo workspace boundary.
  turbopack: {
    root: __dirname,
  },
  async rewrites() {
    return [
      {
        source: '/backend-api/:path*',
        destination: `${process.env.API_PROXY_TARGET || 'http://127.0.0.1:8000'}/:path*`,
      },
    ];
  },
};

module.exports = nextConfig;
