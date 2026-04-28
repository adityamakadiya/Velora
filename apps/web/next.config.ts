import type { NextConfig } from 'next';

const nextConfig: NextConfig = {
  transpilePackages: ['@velora/ui', '@velora/shared'],
};

export default nextConfig;
