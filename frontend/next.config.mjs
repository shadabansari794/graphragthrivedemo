/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Emit a minimal self-contained server (.next/standalone) for a slim Docker runtime image.
  output: "standalone",
};

export default nextConfig;
