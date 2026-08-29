/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  output: "standalone",
  // Allow the Cloud Agent / VNC browser to hit the dev server via 127.0.0.1.
  allowedDevOrigins: ["127.0.0.1", "0.0.0.0"],
  async rewrites() {
    // Proxy /api/* to the backend so the web app works with one origin in dev.
    const api = process.env.API_PROXY_URL || "http://127.0.0.1:8000";
    return [{ source: "/api/:path*", destination: `${api}/api/:path*` }];
  },
};

export default nextConfig;
