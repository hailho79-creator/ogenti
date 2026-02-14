/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  output: 'standalone',
  images: {
    domains: ['localhost', 'via.placeholder.com'],
    unoptimized: true,
  },
  env: {
    NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:4000',
    NEXT_PUBLIC_WS_URL: process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:4000',
    NEXT_PUBLIC_STRIPE_KEY: process.env.NEXT_PUBLIC_STRIPE_KEY || 'pk_test_51SxkwOGVGCL5zN1hrDL0fxjEIvjB3spAqCt7nJ7cMmWhNeFQuNqQHaLNswrHh7AlBHKBv7AgcsK4DlPKcZt1cxbs009FPTlst0',
  },
};

module.exports = nextConfig;
